from __future__ import annotations

import html
import re
from collections.abc import Mapping, Sequence
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from itertools import pairwise
from typing import Any, Literal

from src.agents.analytics.intent import MISSING_SOURCE_CONCEPTS
from src.models.analysis import (
    AnalysisContext,
    AnalysisVerification,
    VerificationFinding,
    VerifiedFact,
)
from src.models.artifacts import QueryArtifact, ResponsePackage
from src.utils.schema_context import TPCH_DATE_ROLES

from .common import _coerce_context, _question_requests_next_checks
from .metric_proofs import (
    _TWO_DEC,
    _is_metric_alias,
)
from .period_mapping import _format_period_label
from .sql_expression import _is_approx_equal_double
from .sql_scope import _add_month


def _reconcile_series_trend(
    text: str, verification: AnalysisVerification, ctx: AnalysisContext | None,
) -> tuple[str, bool]:
    """Check claims of consecutive movement against every requested bucket."""
    if not ctx or not ctx.time_grain or not ctx.period or not ctx.period.start or not ctx.period.end_exclusive:
        return text, False
    claim = re.compile(r"\b(?P<neg>không\s+)?(?P<direction>tăng|giảm)\s+(?:đều|liên\s+tục)\b", re.IGNORECASE)
    step = {"month": 1, "quarter": 3, "year": 12}[ctx.time_grain]
    labels: list[str] = []
    cursor = ctx.period.start
    if cursor.day == 1 and (cursor.month - 1) % step == 0:
        while cursor < ctx.period.end_exclusive and len(labels) < 1200:
            labels.append(_format_period_label(cursor, ctx.time_grain))
            cursor = _add_month(cursor, step)
    changed = False

    def check_sentence(match: re.Match[str]) -> str:
        nonlocal changed
        sentence = match.group()
        found = claim.search(sentence)
        if not found or sentence.rstrip().endswith("?"):
            return sentence
        metric_ids = {m.metric_id for m in ctx.metrics}
        mentions = {
            mid for _, _, mid in _detect_metric_mentions_in_text(sentence, verification, ctx)
            if mid in metric_ids
        }
        metric = next(iter(mentions)) if len(mentions) == 1 else (
            next(iter(metric_ids)) if len(metric_ids) == 1 else None
        )
        values: list[Decimal] = []
        sources: set[str] = set()
        if metric and len(labels) >= 2:
            for label in labels:
                candidates = [
                    f for f in verification.facts
                    if f.metric_or_measure == metric and f.period_label == label
                    and f.verdict == "verified" and f.canonical_value is not None
                    and not f.entity_key and f.context_hash == ctx.context_hash and f.source_fingerprint
                ]
                if len(candidates) != 1:
                    break
                try:
                    value = Decimal(candidates[0].canonical_value or "")
                    if not value.is_finite():
                        break
                    values.append(value)
                    sources.add(candidates[0].source_fingerprint or "")
                except InvalidOperation:
                    break
        if len(values) != len(labels) or len(values) < 2 or len(sources) != 1:
            changed = True
            return "Chưa đủ bằng chứng cho mọi kỳ để kết luận xu hướng liên tiếp."
        direction = found.group("direction").lower()
        holds = all(
            a < b if direction == "tăng" else a > b
            for a, b in pairwise(values)
        )
        if bool(found.group("neg")) == (not holds):
            return sentence
        changed = True
        return f"Chuỗi đã xác minh {'không ' if not holds else ''}{direction} đều."

    result = re.sub(r"[^.!?\n]+[.!?]?", check_sentence, text)
    return result, changed


def _display_count(fact: VerifiedFact) -> str:
    """Format verified integer counts for Vietnamese prose."""
    try:
        value = Decimal(fact.canonical_value or "")
        if value.is_finite() and value == value.to_integral_value():
            return _display_count_value(value)
    except InvalidOperation:
        pass
    return fact.display_value


def _localize_verified_counts(text: str, ver: AnalysisVerification) -> str:
    """Localize grouped counts next to their verified unit names."""
    counts: dict[str, set[Decimal]] = {}
    for fact in ver.facts:
        if fact.verdict == "verified" and fact.unit == "count" and fact.canonical_value:
            try:
                value = Decimal(fact.canonical_value)
                if value.is_finite() and value == value.to_integral_value():
                    counts.setdefault(fact.metric_or_measure, set()).add(value)
            except InvalidOperation:
                continue

    units = {"đơn hàng": "order_count", "đơn": "order_count",
             "khách hàng": "customer_count", "nhà cung cấp": "supplier_count"}
    pattern = (
        r"\]\([^)]*\)|https?://[^\s)]+|"
        r"(?<![\w.,])(?P<number>\d{1,3}(?:,\d{3})+)"
        r"(?P<separator>[\s*~_`]+)(?P<unit>đơn hàng|đơn|khách hàng|nhà cung cấp)\b"
    )

    def replace(match: re.Match[str]) -> str:
        token, unit = match.group("number"), match.group("unit")
        if not token or not unit:
            return match.group()
        value = Decimal(token.replace(",", ""))
        if value not in counts.get(units[unit.lower()], set()):
            return match.group()
        return _display_count_value(value) + match.group("separator") + unit

    return re.sub(pattern, replace, text, flags=re.IGNORECASE)


def _display_count_value(value: Decimal) -> str:
    return f"{int(value):,}".replace(",", ".")


def _render_fact_headline_summary(
    ver: AnalysisVerification,
    ctx: AnalysisContext | None,
) -> str | None:
    if len(ver.facts) == 1:
        fact = ver.facts[0]
        noun = {"customer_count": "khách hàng", "supplier_count": "nhà cung cấp"}.get(fact.metric_or_measure)
        if noun and fact.verdict == "verified" and not fact.entity_key:
            return f"Có {_display_count(fact)} {noun} trong phạm vi dữ liệu đã truy vấn."
    ranked = sorted(
        (f for f in ver.facts if f.verdict == "verified" and f.rank is not None and f.entity_key),
        key=lambda f: f.rank or 0,
    )
    if (ranked and ctx and ctx.sort and ctx.sort.direction == "desc"
            and all(f.metric_or_measure == "order_count" for f in ranked)
            and len({(f.task_id, f.period_label, f.artifact_key) for f in ranked}) == 1):
        from src.utils.schema_context import get_semantic_metrics

        metric = get_semantic_metrics().get(ranked[0].metric_or_measure)
        if metric and ranked[0].rank == 1:
            leaders = [f for f in ranked if f.rank == 1]
            names = [
                str(f.entity_key.get("name") or f.entity_key.get("value")
                    or next(iter(f.entity_key.values()), ""))
                for f in leaders
            ]
            if all(names):
                subject = " và ".join(names)
                verb = "đồng dẫn đầu" if len(leaders) > 1 else "dẫn đầu"
                return f"{subject} {verb} về số lượng đơn hàng với {_display_count(leaders[0])} đơn."
    base_f = next(
        (
            f
            for f in ver.facts
            if f.metric_or_measure == "baseline_total" and f.verdict == "verified"
        ),
        None,
    )
    focal_f = next(
        (
            f
            for f in ver.facts
            if f.metric_or_measure == "focal_total" and f.verdict == "verified"
        ),
        None,
    )
    delta_f = next(
        (
            f
            for f in ver.facts
            if f.metric_or_measure == "total_delta" and f.verdict == "verified"
        ),
        None,
    )
    pct_f = next(
        (
            f
            for f in ver.facts
            if f.metric_or_measure == "pct_change" and f.verdict == "verified"
        ),
        None,
    )

    parts: list[str] = []
    if base_f and focal_f and delta_f:
        b_lbl = base_f.period_label or "kỳ đối chiếu"
        f_lbl = focal_f.period_label or "kỳ trọng tâm"
        pct_txt = (
            f" ({pct_f.display_value})"
            if pct_f is not None
            else ""
        )
        line = (
            f"Số liệu đã đối soát: {f_lbl} đạt {focal_f.display_value} "
            f"so với {b_lbl} đạt {base_f.display_value}; "
            f"chênh lệch {delta_f.display_value}{pct_txt}."
        )
        if ver.premise_check and ver.premise_check.premise_confirmed is False:
            line = f"{ver.premise_check.explanation} {line}"
        parts.append(line)

    top_contribs = [
        f
        for f in ver.facts
        if f.metric_or_measure == "group_contribution"
        and f.verdict == "verified"
        and f.rank in {1, 2}
    ]
    if top_contribs:
        c_strs = [
            f"hạng {cf.rank}: {cf.entity_key.get('value')} ({cf.display_value})"
            for cf in sorted(top_contribs, key=lambda item: item.rank or 99)
        ]
        parts.append("Đóng góp dẫn đầu theo mức biến động: " + "; ".join(c_strs) + ".")

    top_rates = [
        f
        for f in ver.facts
        if f.numeric_type == "ratio_percent"
        and f.verdict == "verified"
        and f.rank in {1, 2}
    ]
    if top_rates:
        r_strs = []
        for rf in sorted(top_rates, key=lambda item: item.rank or 99):
            ent = rf.entity_key.get("name") or rf.entity_key.get("id") or "nhóm"
            nd_info = (
                f" ({rf.numerator}/{rf.denominator} dòng)"
                if rf.numerator is not None and rf.denominator is not None
                else ""
            )
            tie_info = " [đồng hạng]" if rf.is_tied_rank else ""
            r_strs.append(f"hạng {rf.rank}: {ent} đạt {rf.display_value}{nd_info}{tie_info}")
        parts.append("Xếp hạng chính xác theo dữ liệu: " + "; ".join(r_strs) + ".")

    if not parts:
        verified_pool = [
            f for f in ver.facts
            if f.verdict == "verified" and f.metric_or_measure not in {"group_contribution", "pct_change"}
        ]
        fallback_pool = verified_pool or [
            f for f in ver.facts
            if f.verdict == "unverifiable" and f.metric_or_measure not in {"group_contribution", "pct_change"}
        ]
        is_unverif_only = not verified_pool and bool(fallback_pool)
        if fallback_pool:
            prefix = (
                "Số liệu tham chiếu chưa xác minh đầy đủ: "
                if is_unverif_only
                else "Kết quả đã đối soát: "
            )
            rendered_items: list[str] = []
            seen_lbls: set[str] = set()
            for f in fallback_pool:
                ent_lbl = (
                    f.entity_key.get("name")
                    or f.entity_key.get("value")
                    or f.entity_key.get("id")
                    or next(
                        (
                            str(v)
                            for k, v in f.entity_key.items()
                            if v is not None and k not in {"share_pct", "dimension"}
                        ),
                        None,
                    )
                )
                label = f"{ent_lbl} ({f.metric_or_measure})" if ent_lbl else f.metric_or_measure
                rank_prefix = f"hạng {f.rank}: " if f.rank is not None else ""
                tie_suffix = " [đồng hạng]" if f.is_tied_rank else ""
                item_txt = f"{rank_prefix}{label}: {f.display_value}{tie_suffix}"
                if item_txt not in seen_lbls:
                    seen_lbls.add(item_txt)
                    rendered_items.append(item_txt)
                if len(rendered_items) >= 5:
                    break
            parts.append(prefix + "; ".join(rendered_items) + ".")
    return " ".join(parts) if parts else None

def _build_default_next_checks(ctx: AnalysisContext | None, ver: AnalysisVerification) -> list[str]:
    """Suggest checks from the actual scope and known source limitations."""
    if ctx is None or not ver.facts:
        return []
    checks: list[str] = []
    if ctx.baseline:
        checks.append("Đối chiếu biến động theo từng nhóm trong cùng phạm vi để xác định nơi đóng góp thay đổi. Kết quả quan sát chưa chứng minh quan hệ nhân quả.")
    if ctx.metrics:
        names = ", ".join(m.metric_id for m in ctx.metrics)
        checks.append(f"Kiểm tra độ nhạy của {names} khi thay đổi phạm vi lọc và đối chiếu số dòng nguồn.")
    if ctx.period:
        checks.append("Đối chiếu kết quả với các kỳ liền kề nếu nguồn có dữ liệu tương ứng. Sự thay đổi theo thời gian chưa xác định nguyên nhân.")
    if ver.missing_sources:
        checks.append("Đối chiếu với nguồn bổ sung cho " + ", ".join(ver.missing_sources) + " trước khi kết luận.")
    return checks


_MONTH_NAME_TO_NUM: dict[str, int] = {
    "january": 1,
    "february": 2,
    "march": 3,
    "april": 4,
    "may": 5,
    "june": 6,
    "july": 7,
    "august": 8,
    "september": 9,
    "october": 10,
    "november": 11,
    "december": 12,
}


def _extract_period_spans_with_pos(text: str) -> list[tuple[int, int, date, date]]:
    """Extract ordered calendar period spans `(start_pos, end_pos, start_date, end_exclusive)` in text."""
    if not text:
        return []
    occupied: list[tuple[int, int]] = []
    spans: list[tuple[int, int, date, date]] = []

    def _overlaps(s: int, e: int) -> bool:
        return any(not (e <= os or oe <= s) for os, oe in occupied)

    def _record(s: int, e: int, d_lo: date, d_hi: date) -> None:
        if _overlaps(s, e) or d_lo >= d_hi:
            return
        occupied.append((s, e))
        spans.append((s, e, d_lo, d_hi))

    for m in re.finditer(r"\b(\d{4})-(\d{2})-(\d{2})\b", text):
        try:
            d0 = date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
            _record(m.start(), m.end(), d0, date.fromordinal(d0.toordinal() + 1))
        except ValueError:
            pass
    for m in re.finditer(r"\b(\d{4})-(\d{2})\b", text):
        try:
            d0 = date(int(m.group(1)), int(m.group(2)), 1)
            _record(m.start(), m.end(), d0, _add_month(d0, 1))
        except ValueError:
            pass
    for m in re.finditer(r"\b(?:Q|quý|quarter)\s*([1-4])\s*(?:/|-|năm|of)?\s*(\d{4})\b", text, flags=re.IGNORECASE):
        try:
            q, y = int(m.group(1)), int(m.group(2))
            d0 = date(y, (q - 1) * 3 + 1, 1)
            _record(m.start(), m.end(), d0, _add_month(d0, 3))
        except ValueError:
            pass
    for m in re.finditer(r"\b(?:tháng|month)\s*(\d{1,2})\s*(?:/|-|năm|of)\s*(\d{4})\b", text, flags=re.IGNORECASE):
        try:
            mo, y = int(m.group(1)), int(m.group(2))
            if 1 <= mo <= 12:
                d0 = date(y, mo, 1)
                _record(m.start(), m.end(), d0, _add_month(d0, 1))
        except ValueError:
            pass
    for m in re.finditer(r"\bT(\d{1,2})\s*[/\-]\s*(\d{4})\b", text, flags=re.IGNORECASE):
        try:
            mo, y = int(m.group(1)), int(m.group(2))
            if 1 <= mo <= 12:
                d0 = date(y, mo, 1)
                _record(m.start(), m.end(), d0, _add_month(d0, 1))
        except ValueError:
            pass
    for m in re.finditer(
        r"\b(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{4})\b",
        text,
        flags=re.IGNORECASE,
    ):
        try:
            mo = _MONTH_NAME_TO_NUM[m.group(1).lower()]
            y = int(m.group(2))
            d0 = date(y, mo, 1)
            _record(m.start(), m.end(), d0, _add_month(d0, 1))
        except (KeyError, ValueError):
            pass
    for m in re.finditer(r"\b(?:năm|year)\s*(\d{4})\b", text, flags=re.IGNORECASE):
        try:
            y = int(m.group(1))
            _record(m.start(), m.end(), date(y, 1, 1), date(y + 1, 1, 1))
        except ValueError:
            pass
    spans.sort(key=lambda item: item[0])
    return spans


def _extract_period_spans_in_text(text: str) -> list[tuple[date, date]]:
    """Extract explicit calendar period spans `(start, end_exclusive)` mentioned in prose/labels."""
    out: list[tuple[date, date]] = []
    for _s, _e, d_lo, d_hi in _extract_period_spans_with_pos(text):
        if (d_lo, d_hi) not in out:
            out.append((d_lo, d_hi))
    return out


def _detect_metric_mentions_in_text(
    text: str,
    ver: AnalysisVerification | None = None,
    ctx: AnalysisContext | None = None,
) -> list[tuple[int, int, str]]:
    """Return ordered `(start, end, metric_id)` spans binding prose mentions to catalog/derived/ungrounded tags."""
    if not text:
        return []
    tl = text.lower()
    occupied: list[tuple[int, int]] = []
    hits: list[tuple[int, int, str]] = []

    def _add_match(mid: str, s: int, e: int) -> None:
        if any(not (e <= os or oe <= s) for os, oe in occupied):
            return
        occupied.append((s, e))
        hits.append((s, e, mid))

    # 1. Most specific ungrounded missing-source / budget / cost / target / non-catalog measure compounds first
    missing_phrase_pats: list[str] = []
    for _desc, text_tokens, ref_tokens in MISSING_SOURCE_CONCEPTS.values():
        for tok in (*text_tokens, *ref_tokens):
            t_clean = tok.strip().lower()
            if len(t_clean) >= 3:
                missing_phrase_pats.append(re.escape(t_clean))
    ungrounded_specific_pats: tuple[str, ...] = (
        *(missing_phrase_pats),
        r"\b(?:chỉ\s+tiêu|mục\s+tiêu|kế\s+hoạch|hạn\s+mức|ngân\s+sách|chi\s+phí|vốn\s+đầu\s+tư|chi\s+tiêu)(?:\s+(?:doanh\s+thu|doanh\s+số|bán\s+hàng|marketing|quảng\s+cáo|vận\s+hành|phân\s+bổ|đầu\s+tư))?\b",
        r"\b(?:lợi\s+nhuận\s+ròng|net\s+profit|thị\s+phần|market\s+share|thời\s+gian\s+hoàn\s+vốn|payback(?:\s+period)?|tác\s+động\s+(?:ngân\s+sách|nhân\s+quả|doanh\s+thu))\b",
        r"\b(?:roi|roas|irr|npv|ebitda|ebit|cogs|capex|opex|budget|cac|ltv|arpu|arr|mrr|nps|csat)\b",
    )
    for pat in ungrounded_specific_pats:
        for m in re.finditer(pat, tl):
            _add_match("__ungrounded__", m.start(), m.end())

    # 2. Groundable catalog metrics + dynamic measures present in ctx/ver
    catalog_patterns: tuple[tuple[str, str], ...] = (
        ("revenue_with_tax", r"(?:doanh thu sau thuế|doanh thu có thuế|revenue_with_tax|revenue with tax)"),
        ("gross_revenue", r"(?:doanh thu gộp|tổng giá niêm yết|gross_revenue|gross revenue)"),
        ("average_order_value", r"(?:giá trị đơn hàng trung bình|giá trị trung bình mỗi đơn|average_order_value|average order value|\baov\b)"),
        ("late_delivery_rate", r"(?:tỷ lệ giao trễ|tỷ lệ giao hàng trễ|tỷ lệ trễ hạn|late_delivery_rate|late delivery rate)"),
        ("returned_line_rate", r"(?:tỷ lệ trả hàng|tỷ lệ hoàn hàng|returned_line_rate|return rate)"),
        ("inventory_value", r"(?:giá trị tồn kho|inventory_value|inventory value)"),
        ("gross_profit", r"(?:lợi nhuận gộp|gross_profit|gross profit)"),
        ("total_discount", r"(?:tổng chiết khấu|total_discount|\bchiết khấu\b|\bdiscount\b)"),
        ("total_tax", r"(?:tổng thuế|total_tax|total tax|\bthuế\b)"),
        ("order_count", r"(?:số lượng đơn hàng|số đơn hàng|tổng số đơn|order_count|order count)"),
        ("customer_count", r"(?:số lượng khách hàng|số khách hàng|customer_count|customer count)"),
        ("supplier_count", r"(?:số lượng nhà cung cấp|số nhà cung cấp|supplier_count|supplier count)"),
        ("net_revenue", r"(?:doanh thu thuần|doanh thu ròng|net_revenue|net revenue)"),
    )
    for mid, pat in catalog_patterns:
        for m in re.finditer(pat, tl):
            _add_match(mid, m.start(), m.end())

    dynamic_mids: set[str] = set()
    if ctx is not None:
        dynamic_mids.update(m.metric_id for m in ctx.metrics if m.metric_id)
    if ver is not None:
        internal_roles = {"focal_total", "baseline_total", "total_delta", "pct_change", "group_delta", "group_contribution"}
        dynamic_mids.update(
            f.metric_or_measure for f in ver.facts if f.metric_or_measure and f.metric_or_measure not in internal_roles
        )
    for dmid in sorted(dynamic_mids, key=len, reverse=True):
        d_pat = re.escape(dmid.lower()).replace("_", r"[_ ]")
        for m in re.finditer(rf"\b{d_pat}\b", tl):
            _add_match(dmid.lower(), m.start(), m.end())
    for mid, noun in (("customer_count", "khách hàng"), ("supplier_count", "nhà cung cấp"), ("order_count", "đơn hàng")):
        for m in re.finditer(rf"(?<=\d)\s+{noun}\b", tl):
            _add_match(mid, m.start(), m.end())

    # 3. Valid derived comparison & decomposition role spans (match contribution compounds before pct_change)
    derived_patterns: tuple[tuple[str, str], ...] = (
        ("__derived_contrib__", r"(?:(?:tỷ\s+lệ|tỷ\s+trọng|phần|mức)\s+)?đóng\s+góp(?:\s+dẫn\s+đầu)?(?:\s+theo\s+mức\s+biến\s+động)?|tỷ\s+trọng|group_contribution|contribution|share"),
        ("__derived_pct_change__", r"(?:tỷ\s+lệ|phần\s+trăm|mức)\s+(?:tăng\s+trưởng|biến\s+động|thay\s+đổi|tăng|giảm)|tăng\s+trưởng|pct_change"),
        ("__derived_delta__", r"chênh\s+lệch|biến\s+động(?!\s+từ\b)|mức\s+tăng(?!\s+từ\b)|mức\s+giảm(?!\s+từ\b)|total_delta|group_delta|\bdelta\b"),
    )
    for mid, pat in derived_patterns:
        for m in re.finditer(pat, tl):
            _add_match(mid, m.start(), m.end())

    # 4. Generic ungrounded rate/margin/cost/ratio/efficiency heads NOT already occupied above
    generic_ungrounded_pats: tuple[str, ...] = (
        r"\b(?:tỷ\s+lệ|tỷ\s+suất|hệ\s+số)\s+(?!của\b|cho\b|tại\b|ở\b|trong\b|tháng\b|quý\b|năm\b|đạt\b|là\b|lên\b|tăng\b|giảm\b)[a-zà-ỹ_]+(?:\s+(?!của\b|cho\b|tại\b|ở\b|trong\b|tháng\b|quý\b|năm\b|đạt\b|là\b|lên\b|tăng\b|giảm\b)[a-zà-ỹ_]+){0,2}",
        r"\bbiên\s+[a-zà-ỹ_]+(?:\s+[a-zà-ỹ_]+)?",
        r"\b(?:lợi\s+nhuận|tốc\s+độ|hiệu\s+suất|năng\s+suất|số\s+lượng)\s+(?!đơn\s+hàng\b)[a-zà-ỹ_]+(?:\s+[a-zà-ỹ_]+)?",
        r"\b[a-z_]+\s+(?:rate|ratio|margin|cost|budget|spend|quota|target|uplift|lift)\b",
    )
    for pat in generic_ungrounded_pats:
        for m in re.finditer(pat, tl):
            _add_match("__ungrounded__", m.start(), m.end())

    # 5. Generic revenue fallback (runs after compounds like "chỉ tiêu doanh thu")
    for m in re.finditer(r"\b(?:doanh thu|revenue)\b", tl):
        _add_match("__any_revenue__", m.start(), m.end())

    hits.sort(key=lambda item: item[0])
    return hits


def _infer_comparison_orientation(sent_text: str, ctx: AnalysisContext | None) -> int:
    """Return `+1` if comparison is `focal vs baseline`, or `-1` if sentence compares `baseline vs focal`."""
    if ctx is None or ctx.baseline is None or ctx.period is None:
        return 1
    if not (ctx.baseline.start and ctx.baseline.end_exclusive and ctx.period.start and ctx.period.end_exclusive):
        return 1
    base_span = (ctx.baseline.start, ctx.baseline.end_exclusive)
    focal_span = (ctx.period.start, ctx.period.end_exclusive)
    if base_span == focal_span:
        return 1
    pos_spans = _extract_period_spans_with_pos(sent_text)
    if len(pos_spans) < 2:
        return 1

    sl = sent_text.lower()
    m_sv = re.search(r"\b(?:so với|compared to|compared with|versus|vs\.?)\b", sl)
    if m_sv is not None:
        comma_pos = sl.find(",", m_sv.end())
        # Lead phrase "So với <ref>, <subj> ..."
        if m_sv.start() < 25 and comma_pos != -1 and all(s >= m_sv.end() for s, _e, _d0, _d1 in pos_spans[:1]):
            ref_hits = [(d0, d1) for s, e, d0, d1 in pos_spans if m_sv.end() <= s and e <= comma_pos]
            subj_hits = [(d0, d1) for s, _e, d0, d1 in pos_spans if s > comma_pos]
            if ref_hits and subj_hits and ref_hits[-1] == focal_span and subj_hits[0] == base_span:
                return -1
        else:
            subj_hits = [(d0, d1) for _s, e, d0, d1 in pos_spans if e <= m_sv.start()]
            ref_hits = [(d0, d1) for s, _e, d0, d1 in pos_spans if s >= m_sv.end()]
            if ref_hits and ref_hits[0] == focal_span and (not subj_hits or subj_hits[-1] == base_span):
                return -1

    m_fr = re.search(r"\btừ\b.*?\b(?:sang|đến|tới|lên|xuống)\b", sl)
    if m_fr is not None:
        span_pairs = [(d0, d1) for _s, _e, d0, d1 in pos_spans]
        if span_pairs[0] == focal_span and span_pairs[1] == base_span:
            return -1
    return 1


def _strip_hypothetical_or_negated_trend(tl: str) -> str:
    cleaned = re.sub(
        r"\b(?:không|chưa|chẳng|giả định|kiểm tra(?:\s+xem)?|xem\s+có|liệu\s+có|nếu)\s+(?:đã\s+|đang\s+|hề\s+)?(?:tăng|giảm|sụt|đổi|thay\s+đổi|biến\s+động)\b",
        " ",
        tl,
        flags=re.IGNORECASE,
    )
    cleaned = re.sub(r"\b(?:tăng|giảm)\s*(?:hay|/)\s*(?:giảm|tăng)\b", " ", cleaned, flags=re.IGNORECASE)
    return cleaned


def _classify_trend_direction_cues(text: str) -> tuple[bool, bool, bool]:
    """Return `(has_up, has_down, has_flat)` from factual directional cues in `text`."""
    cleaned = _strip_hypothetical_or_negated_trend(text.lower())
    has_up = bool(
        re.search(
            r"\b(?:tăng(?:\s+trưởng|\s+thêm|\s+lên)?|cao\s+hơn|nhiều\s+hơn|vượt(?:\s+mức)?|đi\s+lên|increase[ds]?|grew|rose|higher)\b",
            cleaned,
        )
    )
    has_down = bool(
        re.search(
            r"\b(?:giảm(?:\s+đi|\s+xuống|\s+mạnh|\s+nhẹ)?|sụt(?:\s+giảm)?|thấp\s+hơn|ít\s+hơn|đi\s+xuống|decrease[ds]?|declined?|dropped|lower|fell)\b",
            cleaned,
        )
    )
    has_flat = bool(
        re.search(r"\b(?:không\s+đổi|không\s+thay\s+đổi|đi\s+ngang|giữ\s+nguyên|unchanged|flat)\b", cleaned)
    )
    return has_up, has_down, has_flat


def _token_delta_cue(local_before: str) -> Literal["up", "down", "delta_neutral", "level"]:
    cleaned = _strip_hypothetical_or_negated_trend(local_before.lower()).strip()
    if re.search(
        r"(?:đạt(?:\s+mức)?|ở\s+mức|là|bằng|từ|lên\s+mức|lên\s+đến|lên|xuống\s+mức|xuống\s+còn|về\s+mức)\s*$",
        cleaned,
    ):
        return "level"
    if re.search(
        r"(?:tăng(?:\s+thêm|\s+trưởng)?|cao\s+hơn|nhiều\s+hơn|increase[ds]?(?:\s+by)?|up\s+by|higher\s+by)\s*$",
        cleaned,
    ):
        return "up"
    if re.search(
        r"(?:giảm(?:\s+đi)?|sụt(?:\s+giảm)?|thấp\s+hơn|ít\s+hơn|decrease[ds]?(?:\s+by)?|declined?(?:\s+by)?|down\s+by|lower\s+by)\s*$",
        cleaned,
    ):
        return "down"
    if re.search(r"(?:chênh\s+lệch|biến\s+động|thay\s+đổi|delta|diff)\s*$", cleaned):
        return "delta_neutral"
    return "level"


def _mask_non_claim_spans(
    text: str,
    ctx: AnalysisContext | None,
    ver: AnalysisVerification,
) -> str:
    """Replace non-claim numeric spans with equal-length spaces to preserve character offsets."""
    out = text or ""

    def _blank_pat(pat: str, target: str, *, flags: int = 0) -> str:
        return re.sub(pat, lambda m: " " * len(m.group(0)), target, flags=flags)

    if ctx and ctx.original_question and ctx.original_question in out:
        out = out.replace(ctx.original_question, " " * len(ctx.original_question))
    for f_lbl in {f.period_label for f in ver.facts if f.period_label}:
        out = out.replace(f_lbl, " " * len(f_lbl))
    # Calendar dates & labels (equal-length masking keeps token offsets aligned with unmasked prose)
    out = _blank_pat(r"\b\d{4}-\d{2}-\d{2}\b", out)
    out = _blank_pat(r"\b\d{4}-\d{2}\b", out)
    out = _blank_pat(r"\bQ[1-4](?:\s*[/\-]\s*\d{4})?\b", out, flags=re.IGNORECASE)
    out = _blank_pat(r"\b(?:năm|year)\s*\d{4}\b", out, flags=re.IGNORECASE)
    out = _blank_pat(r"\b(?:tháng|month)\s*\d{1,2}(?:\s*[/\-]\s*(?:năm\s*)?\d{4})?\b", out, flags=re.IGNORECASE)
    out = _blank_pat(
        r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{4}\b",
        out,
        flags=re.IGNORECASE,
    )
    out = _blank_pat(r"\b(?:quý|quarter)\s*[1-4](?:\s*[/\-]\s*(?:năm\s*)?\d{4})?\b", out, flags=re.IGNORECASE)
    out = _blank_pat(
        r"(?<![.,\d])\b199[2-8](?![.,\d])\b(?=\s*(?:đạt|giảm|tăng|vs|so với|-|–|,|$))",
        out,
        flags=re.IGNORECASE,
    )
    # Ordinals, rank markers, list bullets, technical identifiers
    out = _blank_pat(r"\b(?:hạng|rank|thứ|vị trí|top|bước|lần)\s*\d+\b", out, flags=re.IGNORECASE)
    out = _blank_pat(r"(?m)^\s*\d+[.)]\s+", out)
    out = _blank_pat(r"\bfact_\d+\b|\btask_\d+\b", out, flags=re.IGNORECASE)
    out = _blank_pat(r"\b[A-Za-z_]+#\d+\b", out)
    out = _blank_pat(r"\b(?:1-URGENT|2-HIGH|3-MEDIUM|4-NOT\s+SPECIFIED|5-LOW)\b", out, flags=re.IGNORECASE)
    out = _blank_pat(r"\b\d+\s*(?:chữ số|thập phân)\b", out, flags=re.IGNORECASE)
    out = _blank_pat(r"\b0\s*[–-]\s*100\b", out)
    # Verified preview row-count disclaimer & actual returned row counts
    out = _blank_pat(r"bản xem trước của mô hình chỉ trích\s*15\s*dòng", out, flags=re.IGNORECASE)
    allowed_row_counts = {lin.returned_row_count for lin in ver.artifact_lineage}
    if ver.no_data_valid or ver.artifact_lineage:
        allowed_row_counts.add(0)
    for rc in allowed_row_counts:
        out = _blank_pat(
            rf"(?:gồm đầy đủ|chỉ có|đầy đủ|hoàn tất truy vấn\s*\()\s*{rc}\s*(?:dòng|bản ghi|nhà cung cấp)\)?",
            out,
            flags=re.IGNORECASE,
        )
    if ctx and ctx.sample_floor is not None:
        mc = ctx.sample_floor.min_count
        out = _blank_pat(rf"(?:>=|>|tối thiểu|ngưỡng)\s*{mc}\s*(?:dòng|bản ghi)?", out, flags=re.IGNORECASE)
    return out


def _extract_numeric_tokens_with_context(text: str) -> list[tuple[Decimal, str, str, int, int]]:
    out: list[tuple[Decimal, str, str, int, int]] = []
    for m in re.finditer(r"[-+]?\d[\d.,]*", text):
        raw = m.group(0)
        cleaned = raw.strip().rstrip(".,")
        if not cleaned or cleaned in {"-", "+"}:
            continue
        if "," in cleaned and "." in cleaned:
            if cleaned.rfind(",") > cleaned.rfind("."):
                norm = cleaned.replace(".", "").replace(",", ".")
            else:
                norm = cleaned.replace(",", "")
        elif "," in cleaned:
            parts = cleaned.split(",")
            norm = (
                cleaned.replace(",", ".")
                if len(parts[-1]) in {1, 2, 4} and len(parts) == 2
                else cleaned.replace(",", "")
            )
        elif "." in cleaned:
            parts = cleaned.split(".")
            norm = (
                cleaned.replace(".", "")
                if all(len(p) == 3 for p in parts[1:]) and len(parts) > 2
                else cleaned
            )
        else:
            norm = cleaned
        try:
            val = Decimal(norm)
        except InvalidOperation:
            continue
        trailing = text[m.end() : m.end() + 18]
        out.append((val, raw, trailing, m.start(), m.end()))
    return out


def _fact_entity_tokens(f: VerifiedFact) -> set[str]:
    return {
        " ".join(str(v).split()).lower()
        for k, v in f.entity_key.items()
        if v is not None and k not in {"share_pct", "dimension"} and str(v).strip()
    }


def _fact_accepts_number(
    f: VerifiedFact,
    num: Decimal,
    trailing: str,
    *,
    raw_token: str = "",
    preceding: str = "",
    orientation: int = 1,
    delta_cue: Literal["up", "down", "delta_neutral", "level"] = "level",
) -> bool:
    """Strictly check whether `num` matches verified `f` in value, G1 precision, unit, role, and signed delta."""
    is_pct_tok = bool(re.match(r"^\s*(?:%|phần\s*trăm\b)", trailing, flags=re.IGNORECASE))
    is_curr_tok = bool(
        re.match(r"^\s*(?:\$|(?:USD|đồng|VND|triệu|million|tỷ|billion)\b)", trailing, flags=re.IGNORECASE)
        or re.search(r"(?:\$|\b(?:USD|VND))\s*$", preceding, flags=re.IGNORECASE)
    )
    is_pct_fact = (
        f.unit in {"percent", "ratio"}
        or f.numeric_type == "ratio_percent"
        or f.metric_or_measure in {"pct_change", "group_contribution"}
        or f.metric_or_measure.endswith("_rate")
        or "pct" in f.metric_or_measure.lower()
    )
    if is_curr_tok and f.unit in {"percent", "count", "ratio"}:
        return False
    if f.unit == "count" and re.match(r"^\s*(?:nghìn|ngàn|thousand)\b", trailing, flags=re.IGNORECASE):
        return False

    # When prose explicitly asserts an increase/decrease/delta amount, forbid matching static level facts
    delta_measures = {"total_delta", "pct_change", "group_delta", "group_contribution"}
    if delta_cue != "level" and f.metric_or_measure not in delta_measures:
        return False

    abs_num = abs(num)
    if not is_pct_tok and delta_cue == "level":
        if num >= 0 and f.numerator is not None and abs_num == Decimal(f.numerator):
            return True
        if num >= 0 and f.denominator is not None and abs_num == Decimal(f.denominator):
            return True
    share_raw = f.entity_key.get("share_pct") if f.entity_key else None
    if is_pct_tok and isinstance(share_raw, str):
        for st_val in _extract_numeric_tokens(share_raw):
            eff_share = orientation * st_val
            if delta_cue == "up" and not (eff_share > 0 and num > 0):
                continue
            if delta_cue == "down" and eff_share >= 0:
                continue
            if (num >= 0 or eff_share < 0) and abs_num == abs(eff_share) and (num == eff_share or (num >= 0 and eff_share >= 0)):
                return True

    if is_pct_tok and not is_pct_fact:
        return False
    if f.canonical_value is None:
        return False
    try:
        canon = Decimal(f.canonical_value)
    except InvalidOperation:
        return False

    eff_canon = (orientation * canon) if f.metric_or_measure in delta_measures else canon
    # Enforce strict signed trend & magnitude alignment
    if delta_cue == "up":
        if eff_canon <= 0 or num <= 0:
            return False
    elif delta_cue == "down":
        if eff_canon >= 0:
            return False
    else:
        if num < 0 and eff_canon >= 0:
            return False
        if raw_token.startswith("+") and eff_canon < 0:
            return False
        if num > 0 and eff_canon < 0 and re.search(r"\b(?:tăng|increase|tăng trưởng)\b", _strip_hypothetical_or_negated_trend(preceding.lower())):
            return False
        if eff_canon == 0 and delta_cue == "delta_neutral" and num != 0:
            return False

    abs_canon = abs(eff_canon)
    # A single grouping separator is ambiguous in isolation. Resolve it only
    # for integer counts using the grouped value, even if the decimal reading matches.
    grouped_token = raw_token.rstrip(".,")
    if (f.unit == "count" and eff_canon == eff_canon.to_integral_value()
            and re.fullmatch(r"[+-]?\d{1,3}[.,]\d{3}", grouped_token)):
        return Decimal(grouped_token.replace(".", "").replace(",", "")) == eff_canon
    if abs_num == abs_canon:
        return True
    if f.unit in {"currency", "percent", "ratio", "quantity"} or f.numeric_type in {"decimal", "ratio_percent"}:
        q2 = abs_canon.quantize(_TWO_DEC, rounding=ROUND_HALF_UP)
        if abs_num == q2:
            return True
    if f.numeric_type == "float_approx" and _is_approx_equal_double(abs_num, abs_canon):
        return True
    if not is_pct_tok:
        if (
            re.match(r"^\s*(?:triệu|million)\b", trailing, flags=re.IGNORECASE)
            and (abs_canon / Decimal(1000000)).quantize(_TWO_DEC, rounding=ROUND_HALF_UP) == abs_num
        ):
            return True
        if (
            re.match(r"^\s*(?:tỷ|billion)\b", trailing, flags=re.IGNORECASE)
            and (abs_canon / Decimal(1000000000)).quantize(_TWO_DEC, rounding=ROUND_HALF_UP) == abs_num
        ):
            return True
    return False


_RANK_MARKER_PATTERNS: tuple[tuple[int, Literal["max", "min", "ord"], str], ...] = (
    (1, "max", r"\b(?:cao\s+nhất|lớn\s+nhất|nhiều\s+nhất|highest|largest|biggest)\b"),
    (1, "min", r"\b(?:thấp\s+nhất|nhỏ\s+nhất|bé\s+nhất|lowest|smallest)\b"),
    (1, "min", r"\bít\s+nhất\b(?!\s*[-+]?\d)"),
    (2, "max", r"\b(?:cao|lớn|nhiều)\s+thứ\s+(?:hai|nhì|2)\b"),
    (2, "min", r"\b(?:thấp|nhỏ|ít)\s+thứ\s+(?:hai|nhì|2)\b"),
    (
        1,
        "ord",
        r"\b(?:đồng\s+hạng\s+(?:nhất|1)|đồng\s+hạng\s*1|đứng\s+đầu|dẫn\s+đầu|xếp\s+đầu|hạng\s+nhất|xếp\s+nhất|đứng\s+nhất|(?:hạng|xếp\s+thứ|đứng\s+thứ|vị\s+trí\s+thứ|vị\s+trí|top|rank)\s*1)\b",
    ),
    (
        2,
        "ord",
        r"\b(?:đồng\s+hạng\s+(?:hai|nhì|2)|(?:đứng|xếp|vị\s+trí)\s+thứ\s+(?:hai|nhì|2)|hạng\s+(?:hai|nhì|2)|rank\s*2|(?<!ngày\s)(?<!tuần\s)(?<!lần\s)thứ\s+(?:hai|nhì|2))\b",
    ),
    (
        3,
        "ord",
        r"\b(?:đồng\s+hạng\s+(?:ba|3)|(?:đứng|xếp|vị\s+trí|cao|lớn|thấp|nhỏ)\s+thứ\s+(?:ba|3)|hạng\s+(?:ba|3)|rank\s*3|(?<!ngày\s)(?<!tuần\s)(?<!lần\s)thứ\s+ba)\b",
    ),
)


def _extract_rank_markers_in_text(text: str) -> list[tuple[int, int, int, Literal["max", "min", "ord"]]]:
    """Return ordered `(start, end, claimed_rank, polarity)` spans matching ordinal/superlative rank claims."""
    if not text:
        return []
    tl = text.lower()
    occupied: list[tuple[int, int]] = []
    markers: list[tuple[int, int, int, Literal["max", "min", "ord"]]] = []

    def _record_m(s: int, e: int, rk: int, pol: Literal["max", "min", "ord"]) -> None:
        if any(not (e <= os or oe <= s) for os, oe in occupied):
            return
        occupied.append((s, e))
        markers.append((s, e, rk, pol))

    for rk, pol, pat in _RANK_MARKER_PATTERNS:
        for m in re.finditer(pat, tl):
            _record_m(m.start(), m.end(), rk, pol)
    for m in re.finditer(r"\b(?:hạng|rank|đứng\s+thứ|xếp\s+thứ|vị\s+trí\s+thứ)\s*(\d+)\b", tl):
        rk_val = int(m.group(1))
        if rk_val >= 4:
            _record_m(m.start(), m.end(), rk_val, "ord")
    markers.sort(key=lambda item: item[0])
    return markers


_TPCH_DOMAIN_ENTITY_CI_TERMS: tuple[str, ...] = (
    # c_mktsegment
    "automobile",
    "building",
    "furniture",
    "household",
    "machinery",
    # r_name
    "africa",
    "america",
    "asia",
    "europe",
    "middle east",
    # n_name (25 TPC-H nations)
    "algeria",
    "argentina",
    "brazil",
    "canada",
    "egypt",
    "ethiopia",
    "france",
    "germany",
    "india",
    "indonesia",
    "iran",
    "iraq",
    "japan",
    "jordan",
    "kenya",
    "morocco",
    "mozambique",
    "peru",
    "china",
    "romania",
    "saudi arabia",
    "vietnam",
    "russia",
    "united kingdom",
    "united states",
    # o_orderpriority
    "1-urgent",
    "2-high",
    "3-medium",
    "4-not specified",
    "5-low",
    # l_shipmode (multi-word & non-ambiguous tokens)
    "reg air",
    "fob",
    "truck",
    # l_shipinstruct
    "deliver in person",
    "collect cod",
    "take back return",
)

_TPCH_DOMAIN_ENTITY_CI_REGEX = re.compile(
    r"(?<![a-z0-9_])(?:"
    + "|".join(
        r"\s+".join(re.escape(w) for w in t.split())
        for t in sorted(_TPCH_DOMAIN_ENTITY_CI_TERMS, key=len, reverse=True)
    )
    + r"|(?:standard|small|medium|large|economy|promo)\s+(?:anodized|burnished|plated|polished|brushed)\s+(?:tin|nickel|brass|steel|copper)"
    + r"|(?:sm|med|lg|jumbo|wrap)\s+(?:case|box|bag|jar|pkg|pack|can|drum)"
    + r"|(?:supplier|customer|clerk|brand|manufacturer|part)#\d+"
    + r")(?![a-z0-9_])",
    flags=re.IGNORECASE,
)
_TPCH_DOMAIN_ENTITY_CS_REGEX = re.compile(r"\b(?:AIR|MAIL|RAIL|SHIP)\b")
_TPCH_SHIPMODE_CTX_REGEX = re.compile(
    r"\b(?:phương\s+thức|kênh|l_shipmode|ship\s*mode)\s*[:=]?\s*(reg\s+air|air|mail|rail|ship|fob|truck)\b",
    flags=re.IGNORECASE,
)

_BENIGN_UPPER_NON_ENTITIES: frozenset[str] = frozenset(
    {
        "USD", "VND", "AOV", "SQL", "PII", "TPC", "TPCH", "SLA", "KPI", "TOP",
        "NULL", "ASC", "DESC", "ROI", "ROAS", "EBITDA", "EBIT", "COGS",
        "Q1", "Q2", "Q3", "Q4", "T1", "T2", "T3", "T4", "T5", "T6",
        "T7", "T8", "T9", "T10", "T11", "T12",
    }
)

_GENERIC_ANONYMOUS_RANK_WORDS: frozenset[str] = frozenset(
    {
        "tỷ", "lệ", "giao", "trễ", "hạn", "hàng", "hoàn", "trả", "nhà", "cung", "cấp",
        "khách", "phân", "khúc", "khu", "vực", "quốc", "gia", "linh", "kiện", "mặt",
        "đơn", "nhóm", "mục", "đối", "tượng", "doanh", "thu", "thuần", "gộp", "sau",
        "có", "thuế", "chiết", "khấu", "giá", "trị", "tồn", "kho", "trung", "bình",
        "mỗi", "số", "lượng", "tổng", "biến", "động", "chênh", "lệch", "trọng", "đóng",
        "góp", "phần", "trăm", "mức", "đạt", "là", "ở", "tại", "trong", "với", "của",
        "cho", "về", "thuộc", "theo", "trên", "dưới", "từ", "đến", "tới", "năm", "quý",
        "tháng", "ngày", "kỳ", "này", "đó", "trước", "so", "và", "hay", "hoặc", "các",
        "những", "một", "hai", "ba", "đã", "được", "xác", "minh", "soát", "dữ",
        "liệu", "kết", "quả", "thực", "tế", "đang", "cần", "xem", "nếu", "khi", "cả",
        "hiện", "chỉ", "dòng", "triệu", "đồng", "nghìn", "chính", "không", "còn", "lại",
        "bằng", "nhau", "hơn", "kém", "đầu", "hạng", "thứ", "top", "rank", "lần", "xuất",
        "nhận", "bán", "ròng", "lợi", "nhuận", "thị", "trường", "vận", "chuyển", "phương",
        "thức", "loại", "thương", "hiệu", "sản", "quy", "cách", "ưu", "tiên",
        "xếp", "vị", "trí", "đứng", "dẫn", "chiếm", "ghi", "cao", "lớn", "nhiều",
        "thấp", "nhỏ", "bé", "ít", "nhất", "nhì", "tăng", "giảm", "trưởng", "sụt",
        "giữ", "nguyên", "ổn", "định", "lưu", "ý", "tham", "chiếu", "toàn", "bộ",
        "danh", "sách", "bảng", "kênh", "cờ", "trạng", "thái", "tương", "ứng", "rõ",
        "rệt", "đáng", "kể",
        "net", "gross", "revenue", "with", "tax", "order", "orders", "count", "aov",
        "average", "value", "late", "delivery", "returned", "line", "rate", "inventory",
        "customer", "segment", "supplier", "nation", "region", "part", "ship", "mode",
        "group", "category", "entity", "leader", "highest", "lowest", "the", "is",
        "are", "was", "were", "at", "by", "for", "of", "in", "on", "to", "from",
        "total", "and", "or", "pct", "share", "delta", "change", "tier", "level",
        "usd", "vnd", "million", "billion",
    }
)


def _extract_domain_entities_with_spans(text: str) -> list[tuple[int, int, str]]:
    """Extract canonical `(start, end, lower_entity)` domain entities by longest non-overlapping span first."""
    if not text:
        return []
    candidates: list[tuple[int, int, str]] = []
    for m in _TPCH_DOMAIN_ENTITY_CI_REGEX.finditer(text):
        candidates.append((m.start(), m.end(), " ".join(m.group(0).split()).lower()))
    for m in _TPCH_DOMAIN_ENTITY_CS_REGEX.finditer(text):
        candidates.append((m.start(), m.end(), m.group(0).strip().lower()))
    for m in _TPCH_SHIPMODE_CTX_REGEX.finditer(text):
        candidates.append((m.start(1), m.end(1), " ".join(m.group(1).split()).lower()))

    candidates.sort(key=lambda item: (-(item[1] - item[0]), item[0]))
    accepted: list[tuple[int, int, str]] = []
    occupied: list[tuple[int, int]] = []
    for s, e, canon in candidates:
        if any(not (e <= os or oe <= s) for os, oe in occupied):
            continue
        occupied.append((s, e))
        accepted.append((s, e, canon))
    accepted.sort(key=lambda item: item[0])
    return accepted


def _extract_domain_entities_in_text(text: str) -> set[str]:
    """Extract canonical lowercased TPC-H categorical values & identifiers mentioned in `text`."""
    return {ent for _s, _e, ent in _extract_domain_entities_with_spans(text)}


def _resolve_entity_spans_in_text(
    text: str,
    known_entities: Sequence[str] | set[str],
) -> tuple[list[tuple[int, int, str]], set[str]]:
    """Resolve longest-match non-overlapping entity spans across `known_entities` and TPC-H domain entities."""
    if not text:
        return [], set()
    known_set = {" ".join(str(k).split()).lower() for k in known_entities if k and len(str(k).strip()) >= 2}
    domain_spans = _extract_domain_entities_with_spans(text)
    domain_set = {canon for _s, _e, canon in domain_spans}

    # Tuple layout: `(start, end, canon, is_known, is_domain)` so identical spans merge flags
    raw_by_span: dict[tuple[int, int, str], tuple[bool, bool]] = {}
    for s, e, canon in domain_spans:
        raw_by_span[(s, e, canon)] = (canon in known_set, True)

    for ent in sorted(known_set, key=len, reverse=True):
        parts = ent.split()
        pat = r"\s+".join(re.escape(p) for p in parts)
        for m in re.finditer(rf"(?<![\w#-]){pat}(?![\w#-])", text, flags=re.IGNORECASE):
            key = (m.start(), m.end(), ent)
            prev_k, prev_d = raw_by_span.get(key, (False, False))
            raw_by_span[key] = (prev_k or True, prev_d or (ent in domain_set))

    ordered_cands = sorted(
        ((s, e, canon, ik, idom) for (s, e, canon), (ik, idom) in raw_by_span.items()),
        key=lambda item: (-(item[1] - item[0]), item[0], 0 if item[3] else 1),
    )
    occupied: list[tuple[int, int]] = []
    matched_known: list[tuple[int, int, str]] = []
    unmatched_domain: set[str] = set()
    for s, e, canon, is_k, is_d in ordered_cands:
        if any(not (e <= os or oe <= s) for os, oe in occupied):
            continue
        occupied.append((s, e))
        if is_k:
            matched_known.append((s, e, canon))
        elif is_d:
            unmatched_domain.add(canon)
    matched_known.sort(key=lambda item: item[0])
    return matched_known, unmatched_domain


def _blank_spans(text: str, spans: Sequence[tuple[int, int]]) -> str:
    if not spans or not text:
        return text
    buf = list(text)
    n = len(buf)
    for s, e in spans:
        for i in range(max(0, s), min(n, e)):
            buf[i] = " "
    return "".join(buf)


def _window_has_ungrounded_entity_name(
    win_txt: str,
    used_ent_spans: Sequence[tuple[int, int]],
    ranked_ent_set: set[str],
    ctx_filter_ents: set[str],
    has_matched_ranked_ent: bool,
    ver: AnalysisVerification,
    ctx: AnalysisContext | None,
) -> bool:
    """Return True if `win_txt` names an entity outside ranked facts of the current result/scope."""
    win_l = win_txt.lower()
    domain_spans = _extract_domain_entities_with_spans(win_txt)
    allowed_filter_spans: list[tuple[int, int]] = []
    for ds, de, dent in domain_spans:
        if any(not (de <= us or ue <= ds) for us, ue in used_ent_spans):
            continue
        if dent in ranked_ent_set:
            continue
        is_locative_scope_ctx = bool(
            dent in ctx_filter_ents
            and (
                has_matched_ranked_ent
                or re.search(
                    rf"\b(?:tại|ở|trong|thuộc)\s+(?:khu\s+vực\s+|quốc\s+gia\s+|phân\s+khúc\s+|nhóm\s+)?{re.escape(dent)}\b",
                    win_l,
                )
            )
        )
        if not is_locative_scope_ctx:
            return True
        allowed_filter_spans.append((ds, de))

    blank_list: list[tuple[int, int]] = list(used_ent_spans) + allowed_filter_spans
    blank_list.extend((s, e) for s, e, _d0, _d1 in _extract_period_spans_with_pos(win_txt))
    blank_list.extend((s, e) for s, e, _rk, _pol in _extract_rank_markers_in_text(win_txt))
    for bm in re.finditer(r"`[^`]+`", win_txt):
        blank_list.append((bm.start(), bm.end()))
    res_txt = _blank_spans(win_txt, blank_list)

    if re.search(r"['\"]\s*\S[^'\"\n]{0,28}['\"]", res_txt):
        return True
    for wm in re.finditer(r"[\w#-]+", res_txt):
        core = wm.group(0).strip("#_-")
        if not core or core[0].isdigit():
            continue
        alpha_chars = [ch for ch in core if ch.isalpha()]
        if not alpha_chars:
            continue
        if all(ch.isupper() for ch in alpha_chars):
            if core.upper() not in _BENIGN_UPPER_NON_ENTITIES:
                return True
        elif core[0].isupper() and core.lower() not in _GENERIC_ANONYMOUS_RANK_WORDS:
            return True

    if not has_matched_ranked_ent:
        metric_spans = [(s, e) for s, e, _mid in _detect_metric_mentions_in_text(res_txt, ver=ver, ctx=ctx)]
        res_anon = _blank_spans(res_txt, metric_spans)
        res_anon = re.sub(r"[-+]?\d[\d.,]*\s*(?:%|phần\s*trăm|USD|\$|đồng|VND|triệu|tỷ|million|billion|đơn|dòng)?", " ", res_anon, flags=re.IGNORECASE)
        for wm in re.finditer(r"[\w#-]+", res_anon.lower()):
            w = wm.group(0).strip("#_-")
            if w and w not in _GENERIC_ANONYMOUS_RANK_WORDS:
                return True
    return False


def _sentence_has_rank_violation(
    s_clean: str,
    ranked_facts: Sequence[VerifiedFact],
    entity_to_facts: Mapping[str, Sequence[VerifiedFact]],
    single_ctx_metric_id: str | None,
    ctx: AnalysisContext | None,
    ver: AnalysisVerification,
) -> bool:
    """Validate every rank claim inside `s_clean` independently against bound entity selector, tie status, metric, and direction."""
    if not ranked_facts:
        return False
    all_sent_markers = _extract_rank_markers_in_text(s_clean)
    if not all_sent_markers:
        return False

    ctx_filter_ents: set[str] = set()
    if ctx is not None:
        for flt in ctx.filters:
            for v in (flt.values if flt.values else ([flt.value] if flt.value is not None else [])):
                sval = str(v).strip().lower()
                if sval:
                    ctx_filter_ents.add(sval)

    def _r_fact_matches_mid(f: VerifiedFact, mid: str) -> bool:
        if mid == "__any_revenue__":
            return any(_r_fact_matches_mid(f, rm) for rm in ("net_revenue", "gross_revenue", "revenue_with_tax"))
        mm = (f.metric_or_measure or "").lower()
        if mm == mid or _is_metric_alias(mm, mid):
            return True
        return bool(single_ctx_metric_id == mid and mm in {"group_contribution", "group_delta"})

    def _pool_direction(facts_subset: Sequence[VerifiedFact]) -> Literal["max", "min"] | None:
        if ctx is not None and ctx.sort is not None:
            return "min" if ctx.sort.direction == "asc" else "max"
        r1 = [f for f in facts_subset if f.rank == 1 and f.canonical_value is not None]
        ro = [f for f in facts_subset if f.rank is not None and f.rank > 1 and f.canonical_value is not None]
        if r1 and ro:
            try:
                v1 = Decimal(r1[0].canonical_value)  # type: ignore[arg-type]
                vo = Decimal(ro[0].canonical_value)  # type: ignore[arg-type]
                if v1 > vo:
                    return "max"
                if v1 < vo:
                    return "min"
            except InvalidOperation:
                pass
        return None

    sent_metric_hits = [
        mh for mh in _detect_metric_mentions_in_text(s_clean, ver=ver, ctx=ctx)
        if mh[2] not in {"__ungrounded__", "__derived_pct_change__", "__derived_delta__"}
    ]
    raw_clauses = re.split(
        r"(?<!\d),(?!\d)|;|\b(?:còn|trong khi|nhưng|tuy nhiên|mặc dù|dù|so với|thay vì|chứ không phải|trái lại|ngược lại|theo sau bởi|tiếp theo là|đứng sau|vượt qua|whereas|while|meanwhile|versus|vs\.?|followed by)\b",
        s_clean,
        flags=re.IGNORECASE,
    )
    rank_pieces: list[str] = []
    for rc in raw_clauses:
        rc_s = rc.strip()
        if not rc_s:
            continue
        va_parts = [p.strip() for p in re.split(r"(?<=\D)\s+(?:và|and)\s+(?=\D)", rc_s, flags=re.IGNORECASE) if p.strip()]
        # Split on "và"/"and" only when multiple parts independently carry rank markers (preserve coordinated ties like "A và B đồng hạng nhất")
        if len(va_parts) >= 2 and sum(1 for p in va_parts if _extract_rank_markers_in_text(p)) >= 2:
            rank_pieces.extend(va_parts)
        else:
            rank_pieces.append(rc_s)

    ranked_ent_tokens = sorted(
        {tok for f in ranked_facts for tok in _fact_entity_tokens(f) if tok and len(tok) >= 2},
        key=len,
        reverse=True,
    )
    ranked_ent_set = set(ranked_ent_tokens)

    for piece in rank_pieces:
        markers = _extract_rank_markers_in_text(piece)
        if not markers:
            continue
        distinct_ranks = {m[2] for m in markers}
        if len(distinct_ranks) == 1:
            windows = [(markers[0][2], markers[0][3], piece)]
        else:
            piece_known_spans, piece_unmatched = _resolve_entity_spans_in_text(piece, ranked_ent_set)
            all_piece_starts = [s for s, _e, _t in piece_known_spans]
            for ud in piece_unmatched:
                for ds, _de, dent in _extract_domain_entities_with_spans(piece):
                    if dent == ud:
                        all_piece_starts.append(ds)
            first_ent_pos = min(all_piece_starts, default=-1)
            # Entity-before-marker vs marker-before-entity slicing inside one unsplit clause
            if first_ent_pos != -1 and first_ent_pos < markers[0][0]:
                windows = []
                prev_end = 0
                for _ms, me, crk, cpol in markers:
                    windows.append((crk, cpol, piece[prev_end:me]))
                    prev_end = me
            else:
                windows = []
                for idx_m, (ms, _me, crk, cpol) in enumerate(markers):
                    next_ms = markers[idx_m + 1][0] if idx_m + 1 < len(markers) else len(piece)
                    windows.append((crk, cpol, piece[ms:next_ms]))

        for claimed_rank, polarity, win_txt in windows:
            win_l = win_txt.lower()
            win_metrics = [
                mh[2] for mh in _detect_metric_mentions_in_text(win_txt, ver=ver, ctx=ctx)
                if mh[2] not in {"__ungrounded__", "__derived_pct_change__", "__derived_delta__"}
            ]
            chosen_mids = set(win_metrics) if win_metrics else ({sent_metric_hits[0][2]} if len(sent_metric_hits) == 1 else set())
            if "__derived_contrib__" in chosen_mids:
                scoped_facts = [f for f in ranked_facts if f.metric_or_measure == "group_contribution"]
            elif chosen_mids:
                scoped_facts = [f for f in ranked_facts if any(_r_fact_matches_mid(f, mid) for mid in chosen_mids)]
            else:
                scoped_facts = list(ranked_facts)
            if not scoped_facts:
                return True

            p_dir = _pool_direction(scoped_facts)
            if polarity == "max" and p_dir == "min":
                return True
            if polarity == "min" and p_dir == "max":
                return True

            # Match entities by longest non-overlapping span without splitting multi-word values
            win_spans, _win_unmatched = _resolve_entity_spans_in_text(win_txt, ranked_ent_set)
            used_ent_spans: list[tuple[int, int]] = [(es, ee) for es, ee, _tok in win_spans]
            win_ents: list[str] = list(dict.fromkeys(tok for _es, _ee, tok in win_spans))

            if _window_has_ungrounded_entity_name(
                win_txt,
                used_ent_spans,
                ranked_ent_set,
                ctx_filter_ents,
                bool(win_ents),
                ver,
                ctx,
            ):
                return True

            if win_ents:
                matched_at_rank: list[VerifiedFact] = []
                for ent in win_ents:
                    ent_pool = [
                        f for f in entity_to_facts.get(ent, ())
                        if f in scoped_facts and f.rank == claimed_rank
                    ]
                    if not ent_pool:
                        return True
                    matched_at_rank.extend(ent_pool)
                is_explicit_tie_claim = bool(re.search(r"\bđồng\s+hạng\b", win_l)) and "[đồng hạng]" not in win_l
                if (len(win_ents) > 1 or is_explicit_tie_claim) and not all(f.is_tied_rank for f in matched_at_rank):
                    return True
            else:
                rank_facts = [f for f in scoped_facts if f.rank == claimed_rank]
                if not rank_facts:
                    return True
                # Verify any claimed numeric values in an anonymous rank claim match the claimed rank's facts
                masked_win = _mask_non_claim_spans(win_txt, ctx, ver)
                win_markers_here = _extract_rank_markers_in_text(win_txt)
                masked_win = _blank_spans(masked_win, [(s, e) for s, e, _rk, _pol in win_markers_here])
                for num_val, raw_t, trailing, tok_start, _tok_end in _extract_numeric_tokens_with_context(masked_win):
                    preceding = win_txt[max(0, tok_start - 55) : tok_start]
                    if not any(
                        _fact_accepts_number(
                            rf,
                            num_val,
                            trailing,
                            raw_token=raw_t,
                            preceding=preceding,
                        )
                        for rf in rank_facts
                    ):
                        return True
    return False


def _clause_or_token_asserts_unverified_projection(c_clean: str, local_before: str) -> bool:
    """Return True if a numeric claim asserts a future forecast, expected target, or causal uplift."""
    cl = c_clean.lower()
    lbl = local_before.lower()
    if re.search(
        r"\b(?:dự\s+kiến|dự\s+báo|kỳ\s+vọng|ước\s+tính|tiềm\s+năng\s+đạt|projected|forecast(?:ed)?|expected\s+to)\b",
        cl,
    ):
        return True
    if re.search(
        r"\b(?:sẽ|có\s+thể|giúp)\s+(?:đạt|tăng(?:\s+thêm)?|giảm(?:\s+thêm)?|tạo(?:\s+ra|\s+thêm)?|mang\s+lại|đem\s+lại|sinh\s+ra|cải\s+thiện)\b",
        cl,
    ) or re.search(
        r"\b(?:will|would)\s+(?:generate|add|increase|decrease|yield|reach|bring)\b",
        cl,
    ):
        return True
    return bool(
        re.search(
            r"\b(?:bổ\s+sung|phân\s+bổ(?:\s+thêm)?|đầu\s+tư(?:\s+thêm)?|chi\s+thêm|cấp\s+thêm)\s*$",
            lbl,
        )
    )


def _find_narrative_violations(
    prose_segments: Sequence[tuple[str, int, str]],
    ver: AnalysisVerification,
    ctx: AnalysisContext | None,
) -> tuple[bool, bool]:
    """Return `(has_numeric_mismatch, has_rank_mismatch)` requiring positive fact provenance per claim."""
    groundable_facts = [f for f in ver.facts if f.verdict in {"verified", "unverifiable"}]
    skip_numeric_checks = ctx is None and not ver.facts
    single_ctx_metric_id = ctx.metrics[0].metric_id if (ctx is not None and len(ctx.metrics) == 1) else None
    delta_measure_names = {"total_delta", "pct_change", "group_delta", "group_contribution"}

    entity_to_facts: dict[str, list[VerifiedFact]] = {}
    entity_delta_by_tok: dict[str, Decimal] = {}
    ctx_filter_ents: set[str] = set()
    known_upper_tokens: set[str] = {
        "USD", "VND", "AOV", "SQL", "PII", "TPC", "TPCH", "TOP", "NULL", "ASC", "DESC",
        "Q1", "Q2", "Q3", "Q4", "T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9", "T10", "T11", "T12",
    }
    verified_period_labels: set[str] = set()
    for f in groundable_facts:
        if f.period_label:
            verified_period_labels.add(f.period_label.strip().upper())
        for tok in _fact_entity_tokens(f):
            if tok and len(tok) >= 2:
                entity_to_facts.setdefault(tok, []).append(f)
                if " " not in tok:
                    known_upper_tokens.update(part for part in re.findall(r"[A-Z0-9]+", tok.upper()) if len(part) >= 2)
                if f.metric_or_measure in {"group_delta", "group_contribution"} and f.canonical_value is not None:
                    try:
                        entity_delta_by_tok[tok] = Decimal(f.canonical_value)
                    except InvalidOperation:
                        pass
    if ctx is not None:
        for flt in ctx.filters:
            vals = flt.values if flt.values else ([flt.value] if flt.value is not None else [])
            for v in vals:
                sval = " ".join(str(v).split()).lower()
                if sval:
                    ctx_filter_ents.add(sval)
                    if " " not in sval:
                        known_upper_tokens.update(part for part in re.findall(r"[A-Z0-9]+", str(v).upper()) if len(part) >= 2)

    total_delta_val: Decimal | None = None
    td_fact = next((f for f in groundable_facts if f.metric_or_measure == "total_delta" and f.canonical_value is not None), None)
    if td_fact is not None:
        try:
            total_delta_val = Decimal(td_fact.canonical_value)
        except InvalidOperation:
            total_delta_val = None
    else:
        bf = next((f for f in groundable_facts if f.metric_or_measure == "baseline_total" and f.canonical_value is not None), None)
        ff = next((f for f in groundable_facts if f.metric_or_measure == "focal_total" and f.canonical_value is not None), None)
        if bf is not None and ff is not None:
            try:
                total_delta_val = Decimal(ff.canonical_value) - Decimal(bf.canonical_value)
            except InvalidOperation:
                total_delta_val = None

    allowed_period_spans: set[tuple[date, date]] = set()
    if ctx is not None and ctx.period is not None and ctx.period.start and ctx.period.end_exclusive:
        allowed_period_spans.add((ctx.period.start, ctx.period.end_exclusive))
    if ctx is not None and ctx.baseline is not None and ctx.baseline.start and ctx.baseline.end_exclusive:
        allowed_period_spans.add((ctx.baseline.start, ctx.baseline.end_exclusive))
    for f in groundable_facts:
        if f.period_label:
            for sp in _extract_period_spans_in_text(f.period_label):
                allowed_period_spans.add(sp)

    ranked_facts = [f for f in groundable_facts if f.rank is not None and f.entity_key]

    has_numeric_mismatch = False
    has_rank_mismatch = False

    def _fact_matches_metric(f: VerifiedFact, mid: str) -> bool:
        if mid == "__any_revenue__":
            return any(_fact_matches_metric(f, r_mid) for r_mid in ("net_revenue", "gross_revenue", "revenue_with_tax"))
        if mid == "__derived_pct_change__":
            return f.metric_or_measure == "pct_change"
        if mid == "__derived_contrib__":
            return f.metric_or_measure in {"group_contribution", "group_delta"} or bool(
                f.entity_key and f.entity_key.get("share_pct") is not None
            )
        if mid == "__derived_delta__":
            return f.metric_or_measure in {"total_delta", "group_delta", "group_contribution", "pct_change"}
        mm = (f.metric_or_measure or "").lower()
        if mm == mid or _is_metric_alias(mm, mid):
            return True
        return bool(single_ctx_metric_id == mid and mm in {"focal_total", "baseline_total", "total_delta", "pct_change", "group_delta", "group_contribution"})

    for seg_kind, _seg_idx, raw_seg in prose_segments:
        if not raw_seg or not raw_seg.strip():
            continue
        # Formatting delimiters must not hide units or numeric claims.
        raw_seg = html.unescape(raw_seg)
        raw_seg = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", raw_seg)
        raw_seg = re.sub(r"\*\*|\*|__|~|`", "", raw_seg)
        raw_seg = re.sub(r"(?<!\w)_(.+?)_(?!\w)", r"\1", raw_seg)
        for sent in re.split(r"(?<!\d)\.(?!\d)|[!?]+\s*|\.(?=\s|$)|\n+", raw_seg):
            s_clean = sent.strip()
            if not s_clean:
                continue
            sl = s_clean.lower()

            if _sentence_has_rank_violation(s_clean, ranked_facts, entity_to_facts, single_ctx_metric_id, ctx, ver):
                has_rank_mismatch = True

            if skip_numeric_checks:
                continue
            if "đã hoàn thành phân tích cho:" in sl or "đã hoàn thành truy vấn dữ liệu cho câu hỏi" in sl:
                continue

            all_known_ents = set(entity_to_facts) | ctx_filter_ents
            sent_known_spans, _sent_unmatched = _resolve_entity_spans_in_text(s_clean, all_known_ents)
            sent_ents = list(dict.fromkeys(ent for _s, _e, ent in sent_known_spans if ent in entity_to_facts))
            sent_orientation = _infer_comparison_orientation(s_clean, ctx)
            sent_header_mids: set[str] = set()
            if ":" in s_clean:
                head_part = s_clean.split(":", 1)[0]
                head_hits = [mh[2] for mh in _detect_metric_mentions_in_text(head_part, ver=ver, ctx=ctx)]
                if head_hits and "__ungrounded__" not in head_hits:
                    sent_header_mids = set(head_hits)
            has_verified_summary_hdr = bool(
                re.search(
                    r"^(?:số liệu đã đối soát|kết quả đã đối soát|số liệu tham chiếu|đóng góp dẫn đầu|xếp hạng chính xác|dữ liệu (?:thực tế )?(?:không )?xác nhận)",
                    sl,
                )
            )

            sub_clauses = re.split(
                r"(?<!\d),(?!\d)|;|\b(?:còn|trong khi|so với|meanwhile|whereas|versus)\b|(?<=\D)\s+và\s+(?=\D)",
                s_clean,
                flags=re.IGNORECASE,
            )
            for raw_clause in sub_clauses:
                c_clean = raw_clause.strip()
                if not c_clean:
                    continue
                cl = c_clean.lower()

                c_known_spans, c_unmatched_domain = _resolve_entity_spans_in_text(c_clean, all_known_ents)
                clause_ents = list(dict.fromkeys(ent for _s, _e, ent in c_known_spans if ent in entity_to_facts))
                c_blanked_known = _blank_spans(c_clean, [(es, ee) for es, ee, _ent in c_known_spans])
                unmatched_clause_domain_ents = (
                    c_unmatched_domain
                    if (seg_kind != "next_check" and groundable_facts)
                    else set()
                )
                if unmatched_clause_domain_ents:
                    # An entity absent from returned facts cannot borrow another entity's numeric values
                    base_pool = []
                elif len(clause_ents) == 1:
                    base_pool = entity_to_facts[clause_ents[0]] + [
                        f for f in groundable_facts if not f.entity_key
                    ]
                elif not clause_ents and len(sent_ents) == 1:
                    base_pool = entity_to_facts[sent_ents[0]] + [
                        f for f in groundable_facts if not f.entity_key
                    ]
                else:
                    base_pool = groundable_facts

                clause_rank_markers = _extract_rank_markers_in_text(c_clean)
                distinct_c_ranks = {rm[2] for rm in clause_rank_markers}
                clause_claimed_rank = next(iter(distinct_c_ranks)) if len(distinct_c_ranks) == 1 else None
                if clause_claimed_rank is not None and not clause_ents and ranked_facts:
                    rank_narrowed = [f for f in base_pool if f.rank == clause_claimed_rank]
                    if rank_narrowed:
                        base_pool = rank_narrowed

                if seg_kind != "next_check" and not re.search(r"^(?:kiểm tra|lưu ý)\b", cl):
                    eff_ent = clause_ents[0] if len(clause_ents) == 1 else (sent_ents[0] if not clause_ents and len(sent_ents) == 1 else None)
                    ref_delta: Decimal | None = None
                    if eff_ent is not None and eff_ent in entity_delta_by_tok:
                        ref_delta = sent_orientation * entity_delta_by_tok[eff_ent]
                    elif not clause_ents and not sent_ents and total_delta_val is not None:
                        ref_delta = sent_orientation * total_delta_val
                    if ref_delta is not None:
                        has_up, has_down, has_flat = _classify_trend_direction_cues(c_clean)
                        if (
                            (ref_delta > 0 and (has_down or has_flat) and not has_up)
                            or (ref_delta < 0 and (has_up or has_flat) and not has_down)
                            or (ref_delta == 0 and (has_up or has_down))
                        ):
                            has_numeric_mismatch = True
                            break

                masked_clause = _mask_non_claim_spans(c_clean, ctx, ver)
                toks = _extract_numeric_tokens_with_context(masked_clause)
                if not toks:
                    continue
                if not groundable_facts:
                    has_numeric_mismatch = True
                    continue

                c_spans = _extract_period_spans_in_text(c_clean)
                if allowed_period_spans and c_spans and any(sp not in allowed_period_spans for sp in c_spans):
                    has_numeric_mismatch = True
                    break

                if len(c_spans) == 1:
                    sp0 = c_spans[0]
                    period_matched_pool = [
                        f
                        for f in base_pool
                        if (
                            (f.period_label and sp0 in _extract_period_spans_in_text(f.period_label))
                            or (ctx and ctx.baseline and sp0 == (ctx.baseline.start, ctx.baseline.end_exclusive) and f.metric_or_measure == "baseline_total")
                            or (ctx and ctx.period and sp0 == (ctx.period.start, ctx.period.end_exclusive) and f.metric_or_measure == "focal_total")
                            or (not f.period_label and f.metric_or_measure not in {"baseline_total", "focal_total"})
                        )
                    ]
                    if period_matched_pool:
                        base_pool = period_matched_pool

                metric_hits = _detect_metric_mentions_in_text(c_clean, ver=ver, ctx=ctx)
                prev_tok_end = 0
                prev_tok_was_grounded = False
                for idx_t, (num_val, raw_t, trailing, tok_start, tok_end) in enumerate(toks):
                    next_tok_start = toks[idx_t + 1][3] if idx_t + 1 < len(toks) else len(c_clean)
                    is_pct_tok = bool(re.match(r"^\s*(?:%|phần\s*trăm\b)", trailing, flags=re.IGNORECASE))
                    preceding = c_clean[max(0, tok_start - 55) : tok_start]
                    local_before = c_clean[max(prev_tok_end, tok_start - 55) : tok_start]
                    delta_cue = _token_delta_cue(local_before)

                    if _clause_or_token_asserts_unverified_projection(c_clean, local_before):
                        has_numeric_mismatch = True
                        break

                    # Bind metric/measure cleanly without jumping across neighboring numeric tokens
                    immediate_post_unit_hits = [
                        mh
                        for mh in metric_hits
                        if tok_end <= mh[0] < next_tok_start
                        and re.fullmatch(
                            r"[\s:()\[\],]*(?:USD|\$|đồng|VND|triệu|tỷ|million|billion|%|phần\s*trăm|đơn|dòng)?[\s:()\[\],]*(?:của|về|cho)?\s*",
                            c_clean[tok_end : mh[0]],
                            flags=re.IGNORECASE,
                        )
                    ]
                    prior_hits = [mh for mh in metric_hits if mh[1] <= tok_start]
                    between_or_after_hits = [mh for mh in metric_hits if tok_end <= mh[0] < next_tok_start]
                    if immediate_post_unit_hits:
                        chosen_mids: set[str] = {immediate_post_unit_hits[0][2]}
                    elif prior_hits:
                        chosen_mids = {prior_hits[-1][2]}
                    elif idx_t == 0 and between_or_after_hits:
                        chosen_mids = {between_or_after_hits[0][2]}
                    else:
                        chosen_mids = set(sent_header_mids) if sent_header_mids else set()

                    is_transition_endpoint = bool(
                        re.search(r"\b(?:từ|sang|đến|tới|lên|xuống|from|to)\s*$", local_before.lower())
                    )
                    local_acronym_ctx = c_blanked_known[
                        max(prev_tok_end, tok_start - 55) : min(next_tok_start, tok_end + 25)
                    ]
                    if "__ungrounded__" in chosen_mids:
                        tok_pool: list[VerifiedFact] = []
                    elif chosen_mids and not (
                        is_transition_endpoint
                        and chosen_mids <= {"__derived_delta__", "__derived_pct_change__"}
                    ):
                        if is_pct_tok:
                            rate_mids = {"late_delivery_rate", "returned_line_rate"}
                            if chosen_mids <= rate_mids:
                                narrowed = [
                                    f
                                    for f in base_pool
                                    if any(_fact_matches_metric(f, mid) for mid in chosen_mids)
                                    and f.metric_or_measure not in {"pct_change", "group_contribution"}
                                ]
                            else:
                                narrowed = [
                                    f
                                    for f in base_pool
                                    if any(_fact_matches_metric(f, mid) for mid in chosen_mids)
                                    and (
                                        (f.entity_key and f.entity_key.get("share_pct") is not None)
                                        or f.metric_or_measure in delta_measure_names
                                        or f.unit in {"percent", "ratio"}
                                    )
                                ]
                        else:
                            narrowed = [
                                f
                                for f in base_pool
                                if any(_fact_matches_metric(f, mid) for mid in chosen_mids)
                            ]
                        tok_pool = narrowed
                    elif is_transition_endpoint and not any(
                        up not in known_upper_tokens
                        for up in re.findall(r"\b[A-Z]{2,8}\b", local_acronym_ctx)
                    ):
                        tok_pool = [
                            f
                            for f in base_pool
                            if f.metric_or_measure in {"baseline_total", "focal_total"}
                            or f.metric_or_measure not in delta_measure_names
                        ]
                    else:
                        # No metric/role hit bound -> require explicit positive structural anchor (no blind base_pool fallback)
                        has_unknown_acronym_subject = any(
                            up not in known_upper_tokens
                            for up in re.findall(r"\b[A-Z]{2,8}\b", local_acronym_ctx)
                        )
                        is_paren_pct = is_pct_tok and prev_tok_was_grounded and "(" in local_before
                        is_nd_count = bool(
                            not is_pct_tok
                            and (
                                re.match(r"^\s*/\s*\d", trailing)
                                or (re.search(r"\d+\s*/\s*$", local_before) and re.search(r"^\s*dòng\b", trailing, flags=re.IGNORECASE))
                            )
                        )
                        has_period_shorthand = bool(
                            c_spans
                            or any(lbl in c_clean.upper() for lbl in verified_period_labels)
                        )
                        has_entity_or_rank_anchor = bool(
                            clause_ents
                            or (not clause_ents and len(sent_ents) == 1)
                            or clause_claimed_rank is not None
                            or has_verified_summary_hdr
                            or bool(re.search(r"^(?:hạng\s*\d+|tổng(?:\s+cộng)?)\b", cl))
                        )
                        if has_unknown_acronym_subject:
                            tok_pool = []
                        elif delta_cue != "level":
                            tok_pool = [f for f in base_pool if f.metric_or_measure in delta_measure_names]
                        elif is_paren_pct:
                            tok_pool = [
                                f
                                for f in base_pool
                                if f.metric_or_measure in {"pct_change", "group_contribution"}
                                or bool(f.entity_key and f.entity_key.get("share_pct") is not None)
                            ]
                        elif is_nd_count:
                            tok_pool = [f for f in base_pool if f.numerator is not None or f.denominator is not None]
                        elif has_entity_or_rank_anchor or has_period_shorthand:
                            tok_pool = base_pool
                        else:
                            tok_pool = []

                    accepted = any(
                        _fact_accepts_number(
                            f,
                            num_val,
                            trailing,
                            raw_token=raw_t,
                            preceding=preceding,
                            orientation=sent_orientation,
                            delta_cue=delta_cue,
                        )
                        for f in tok_pool
                    )
                    if not accepted:
                        has_numeric_mismatch = True
                        break
                    prev_tok_end = tok_end
                    prev_tok_was_grounded = True
                if has_numeric_mismatch:
                    break

    return has_numeric_mismatch, has_rank_mismatch


def _extract_numeric_tokens(text: str) -> list[Decimal]:
    return [val for val, _raw, _tr, _s, _e in _extract_numeric_tokens_with_context(text)]


def validate_and_reconcile_narrative(
    package: ResponsePackage,
    verification: AnalysisVerification,
    analysis_context: AnalysisContext | dict[str, Any] | None = None,
    *,
    selected_fact_refs: Sequence[str] | None = None,
    llm_next_checks: Sequence[str] | None = None,
    artifacts: Sequence[QueryArtifact] = (),
) -> tuple[ResponsePackage, AnalysisVerification]:
    """Deterministically check quantitative narrative claims against VerifiedFacts before return/persist."""
    ctx = _coerce_context(analysis_context)
    ver = verification.model_copy(deep=True)
    pkg = package.model_copy(deep=True)
    repairs: list[str] = list(ver.narrative_repairs)
    fact_by_id = {f.fact_id: f for f in ver.facts}
    pkg.direct_answer, trend_changed = _reconcile_series_trend(pkg.direct_answer or "", ver, ctx)
    insights = [_reconcile_series_trend(line, ver, ctx) for line in pkg.detailed_insight]
    pkg.detailed_insight = [line for line, _ in insights]
    if trend_changed or any(changed for _, changed in insights):
        repairs.append("reconciled_consecutive_period_trend")

    # 1. Validate cited fact_refs
    invalid_refs = [ref for ref in (selected_fact_refs or []) if ref not in fact_by_id]
    if invalid_refs:
        ver.findings.append(
            VerificationFinding(
                code="INVALID_FACT_REF_CITATION",
                stage="narrative",
                severity="warning",
                proof_level="proven_contradiction",
                message=f"Model viện dẫn fact_id không tồn tại: {invalid_refs}.",
            )
        )
        repairs.append(f"stripped_invalid_fact_refs:{','.join(invalid_refs)}")

    prose_all = "\n".join([pkg.direct_answer or "", *(pkg.detailed_insight or [])])
    if (
        ver.facts
        and pkg.direct_answer
        and (
            "Đã hoàn thành truy vấn dữ liệu cho câu hỏi" in pkg.direct_answer
            or "Đã hoàn thành phân tích cho:" in pkg.direct_answer
        )
    ):
        headline = _render_fact_headline_summary(ver, ctx)
        if headline:
            pkg.direct_answer = headline
            repairs.append("replaced_synthesizer_fallback_with_verified_headline")
            prose_all = "\n".join([pkg.direct_answer or "", *(pkg.detailed_insight or [])])

    # 2. Detect false preview truncation claims ("chỉ có 15 dòng" when full result has more)
    max_returned = max((lin.returned_row_count for lin in ver.artifact_lineage), default=0)
    if max_returned > 15 and re.search(r"chỉ có\s*15\s*(dòng|bản ghi|nhà cung cấp)", prose_all.lower()):
        note = f"Kết quả thực tế gồm đầy đủ {max_returned} dòng (bản xem trước của mô hình chỉ trích 15 dòng)."
        pkg.direct_answer = re.sub(
            r"chỉ có\s*15\s*(dòng|bản ghi|nhà cung cấp)",
            f"gồm đầy đủ {max_returned} \\1",
            pkg.direct_answer,
            flags=re.IGNORECASE,
        )
        if note not in pkg.detailed_insight:
            pkg.detailed_insight.insert(0, note)
        repairs.append("repaired_preview_row_count_claim")

    # 3. Block turning undefined 0-denominator/0-baseline % into 0%
    has_undefined_pct = any(f.is_undefined for f in ver.facts)
    if has_undefined_pct and re.search(r"\b0([.,]0+)?\s*%", prose_all):
        pkg.direct_answer = re.sub(
            r"\b0([.,]0+)?\s*%",
            "không xác định (mẫu số/kỳ gốc = 0)",
            pkg.direct_answer,
        )
        pkg.detailed_insight = [
            re.sub(r"\b0([.,]0+)?\s*%", "không xác định (mẫu số/kỳ gốc = 0)", line)
            for line in pkg.detailed_insight
        ]
        repairs.append("repaired_undefined_zero_percent")

    # 4. Prohibit unfounded "bất thường" / SLA breach on late_delivery_rate without SLA/baseline
    if (
        ctx
        and any(m.metric_id == "late_delivery_rate" for m in ctx.metrics)
        and ctx.baseline is None
        and re.search(r"bất thường|vượt\s+ngưỡng\s*sla|vi phạm\s*sla", prose_all.lower())
    ):
        pkg.direct_answer = re.sub(
            r"bất thường|vượt\s+ngưỡng\s*sla|vi phạm\s*sla",
            "cao hơn mặt bằng nhóm trong kỳ (chưa có SLA/kỳ gốc để kết luận bất thường)",
            pkg.direct_answer,
            flags=re.IGNORECASE,
        )
        pkg.detailed_insight = [
            re.sub(
                r"bất thường|vượt\s+ngưỡng\s*sla|vi phạm\s*sla",
                "cao hơn trong tập đối chiếu (chưa có SLA/kỳ gốc để kết luận bất thường)",
                line,
                flags=re.IGNORECASE,
            )
            for line in pkg.detailed_insight
        ]
        repairs.append("removed_unfounded_anomaly_sla_claim")

    # 5. False user premise enforcement
    if ver.premise_check and ver.premise_check.premise_confirmed is False:
        expl = ver.premise_check.explanation or "Dữ liệu không xác nhận giả định biến động ban đầu."
        if expl not in pkg.direct_answer and not re.search(r"không\s+giảm|không\s+xác nhận|thực tế\s+tăng", pkg.direct_answer.lower()):
            pkg.direct_answer = f"{expl}\n\n{pkg.direct_answer}".strip()
            repairs.append("prepended_premise_contradiction_correction")

    # 6 & 7. Comprehensive quantitative, precision, entity & rank grounding across direct_answer AND detailed_insight
    groundable_facts = [f for f in ver.facts if f.verdict in {"verified", "unverifiable"}]
    rank1_facts = [f for f in groundable_facts if f.rank == 1 and f.entity_key]
    rank2_facts = [f for f in groundable_facts if f.rank == 2 and f.entity_key]
    if any(f.is_tied_rank for f in rank1_facts + rank2_facts) and "đồng hạng" not in prose_all.lower() and "bằng nhau" not in prose_all.lower():
        pkg.detailed_insight.append("Lưu ý xếp hạng: Có các đối tượng đồng hạng với cùng giá trị chính xác.")
        repairs.append("added_tied_rank_note")

    def _collect_segments(cur_pkg: ResponsePackage) -> list[tuple[str, int, str]]:
        segs: list[tuple[str, int, str]] = [("direct", 0, cur_pkg.direct_answer or "")]
        for i_ins, line in enumerate(cur_pkg.detailed_insight or []):
            segs.append(("insight", i_ins, line))
        return segs

    ans_num_bad, ans_rank_bad = _find_narrative_violations(
        [("direct", 0, pkg.direct_answer or "")], ver, ctx
    )
    ins_num_bad_indices: set[int] = set()
    ins_rank_bad_indices: set[int] = set()
    for i_ins, ins_txt in enumerate(pkg.detailed_insight or []):
        n_bad, r_bad = _find_narrative_violations([("insight", i_ins, ins_txt)], ver, ctx)
        if n_bad:
            ins_num_bad_indices.add(i_ins)
        if r_bad:
            ins_rank_bad_indices.add(i_ins)
    ins_bad_indices = ins_num_bad_indices | ins_rank_bad_indices

    if ans_rank_bad or ins_rank_bad_indices:
        ver.findings.append(
            VerificationFinding(
                code="NARRATIVE_RANK_MISMATCH",
                stage="narrative",
                severity="error",
                proof_level="proven_contradiction",
                message="Văn bản gán sai thứ hạng cao nhất / thứ hai so với dữ liệu gốc đã xác minh.",
            )
        )
        repairs.append("repaired_swapped_rank_claims")
        if ans_rank_bad:
            headline = _render_fact_headline_summary(ver, ctx)
            if headline:
                pkg.direct_answer = f"{headline}\n\n(Đã hiệu chỉnh thứ hạng từ dữ liệu gốc đã xác minh.)"

    if ans_num_bad or ins_num_bad_indices:
        ver.findings.append(
            VerificationFinding(
                code="NARRATIVE_NUMERIC_MISMATCH",
                stage="narrative",
                severity="error",
                proof_level="proven_contradiction",
                message="Phát hiện số liệu hoặc độ chính xác trong câu trả lời/nhận định không khớp với VerifiedFacts.",
            )
        )
        if ans_num_bad:
            headline = _render_fact_headline_summary(ver, ctx)
            if headline:
                pkg.direct_answer = headline
                repairs.append("repaired_conflicting_direct_answer_with_verified_facts")
    if ins_bad_indices:
        pkg.detailed_insight = [
            line for idx_ins, line in enumerate(pkg.detailed_insight) if idx_ins not in ins_bad_indices
        ]
        repairs.append(f"stripped_ungrounded_insights:{len(ins_bad_indices)}")

    # Check period label consistency (e.g. Q1/1995 vs Q2/1995 mentioned if comparison was Q1 vs Q2)
    base_f = next((f for f in ver.facts if f.metric_or_measure == "baseline_total"), None)
    focal_f = next((f for f in ver.facts if f.metric_or_measure == "focal_total"), None)
    if base_f and focal_f and base_f.period_label and focal_f.period_label:
        b_lbl = base_f.period_label
        f_lbl = focal_f.period_label
        if (b_lbl not in pkg.direct_answer or f_lbl not in pkg.direct_answer) and ctx and ctx.baseline is not None:
            headline = _render_fact_headline_summary(ver, ctx)
            if headline and headline not in pkg.direct_answer:
                pkg.direct_answer = f"{headline}\n\n{pkg.direct_answer}".strip()
                repairs.append("injected_verified_period_headline")

    # 8. Next checks requirement enforcement (assemble & audit BEFORE final fail-closed gate)
    req_next_checks = _question_requests_next_checks(ctx.original_question) if ctx else False
    has_next_check_req = req_next_checks or any(
        rv.kind == "next_checks" for rv in ver.requirement_verdicts
    )
    raw_next_candidates = [str(c).strip() for c in (llm_next_checks or []) if str(c).strip()]
    for item in pkg.detailed_insight:
        if any(k in item.lower() for k in ("kiểm tra tiếp", "next check", "bước tiếp theo")) and item not in raw_next_candidates:
            raw_next_candidates.append(item)

    cleaned_next: list[str] = []
    rejected_next: list[str] = []
    for idx_nc, cand_nc in enumerate(raw_next_candidates):
        nc_num_bad, nc_rank_bad = _find_narrative_violations(
            [("next_check", idx_nc, cand_nc)], ver, ctx
        )
        if nc_num_bad or nc_rank_bad:
            rejected_next.append(cand_nc)
        elif cand_nc not in cleaned_next:
            cleaned_next.append(cand_nc)

    if rejected_next:
        ver.findings.append(
            VerificationFinding(
                code="NARRATIVE_NUMERIC_MISMATCH",
                stage="narrative",
                severity="error",
                proof_level="proven_contradiction",
                message="Phát hiện đề xuất kiểm tra tiếp theo chứa số liệu/ROI/thứ hạng thiếu bằng chứng.",
            )
        )
        repairs.append(f"stripped_ungrounded_next_checks:{len(rejected_next)}")

    if has_next_check_req and len(cleaned_next) < 2 and ver.facts:
        synth_checks = _build_default_next_checks(ctx, ver)
        for sc in synth_checks:
            if sc not in cleaned_next:
                cleaned_next.append(sc)
        if synth_checks:
            repairs.append("synthesized_grounded_next_checks")
    ver.next_checks = cleaned_next
    if ver.next_checks and has_next_check_req:
        nc_block = "Hướng kiểm tra tiếp theo:\n" + "\n".join(f"- {nc}" for nc in ver.next_checks)
        if "hướng kiểm tra tiếp theo" not in pkg.direct_answer.lower() and not any(
            "hướng kiểm tra tiếp theo" in d.lower() for d in pkg.detailed_insight
        ):
            pkg.detailed_insight.append(nc_block)

    # Disclose limitations only when the requested objective and evidence warrant it.
    needs_limitations = bool(ctx and any(r.objective_kind == "limitation" for r in ctx.requirements))
    if needs_limitations and not ver.limitations and ctx and ctx.baseline:
        ver.limitations.append("So sánh phản ánh dữ liệu quan sát trong phạm vi truy vấn và chưa xác định quan hệ nhân quả.")
    if needs_limitations and ver.limitations:
        disclosure = "Giới hạn phân tích\n" + "\n".join(f"- {item}" for item in ver.limitations)
        if not all(item in (pkg.direct_answer + "\n".join(pkg.detailed_insight)) for item in ver.limitations):
            pkg.detailed_insight.append(disclosure)

    # 9. Missing warehouse source disclosure enforcement (also BEFORE final fail-closed gate)
    if ver.missing_sources:
        lim_text = "Giới hạn nguồn dữ liệu: " + "; ".join(ver.limitations or ver.missing_sources)
        if not any(tok in prose_all.lower() for tok in ("không có dữ liệu", "thiếu nguồn", "giới hạn nguồn", "chỉ tiêu", "khuyến mãi", "trả hàng", "lịch sử tồn kho")):
            pkg.direct_answer = f"{lim_text}\n\n{pkg.direct_answer}".strip()
            repairs.append("added_missing_source_disclosure")

    # Disclose the applied period after repairs that may replace the answer.
    # Bind it to a verified fact from the current context and successful lineage.
    role_spec = TPCH_DATE_ROLES.get(ctx.date_role or "") if ctx else None
    if ctx and ctx.context_hash and ctx.period and ctx.period.kind == "range" and role_spec:
        successful = {
            (lin.artifact_key, lin.task_id, lin.attempt_id, lin.sql_hash)
            for lin in ver.artifact_lineage
            if lin.status == "SUCCESS" and lin.lineage_valid
        }
        bound = any(
            fact.verdict == "verified"
            and fact.context_hash == ctx.context_hash
            and fact.normalized_scope.get("date_role") in (None, ctx.date_role)
            and (fact.artifact_key, fact.task_id, fact.attempt_id, fact.sql_hash) in successful
            for fact in ver.facts
        )
        default_date_disclosed = any(
            a.field == "date_role" and a.source == "catalog_default" for a in ctx.assumptions
        )
        if bound and not default_date_disclosed:
            date_label = role_spec.period_cues[0] if role_spec.period_cues else role_spec.vietnamese_name.lower()
            disclosure = (
                f"Phạm vi thời gian được lọc theo {date_label}."
            )
            if disclosure not in pkg.direct_answer:
                pkg.direct_answer = f"{pkg.direct_answer}\n\n{disclosure}".strip()
                repairs.append("disclosed_applied_date_role")

    pkg.direct_answer = _localize_verified_counts(pkg.direct_answer, ver)
    pkg.detailed_insight = [_localize_verified_counts(text, ver) for text in pkg.detailed_insight]
    # Post-repair fail-closed verification across ALL final prose AND persisted next_checks
    final_segments = _collect_segments(pkg) + [
        ("next_check", idx_nc, nc) for idx_nc, nc in enumerate(ver.next_checks)
    ]
    rem_num_bad, rem_rank_bad = _find_narrative_violations(final_segments, ver, ctx)
    if rem_num_bad or rem_rank_bad:
        ver.findings.append(
            VerificationFinding(
                code="UNRESOLVED_NARRATIVE_MISMATCH",
                stage="narrative",
                severity="error",
                proof_level="proven_contradiction",
                message="Không thể đối soát số liệu/thứ hạng trong nội dung trả lời với bằng chứng đã xác minh (từ chối báo hoàn thành).",
            )
        )
        if (rem_num_bad or rem_rank_bad) and not groundable_facts:
            pkg.direct_answer = "Không có bằng chứng số liệu đã xác minh để khẳng định các con số định lượng trong câu trả lời."
            pkg.detailed_insight = []
            ver.next_checks = []
            repairs.append("fail_closed_unverified_numeric_claims")

    ver.narrative_checked = True
    ver.narrative_repairs = repairs
    return pkg, ver
