"""Live provider structured-output smoke test for G1-T3 AnalysisIntentDraft."""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.agents.analytics.intent import (
    build_default_resolver_catalog,
    resolve_analysis_intent,
)
from src.config import get_settings
from src.models.analysis import (
    AnalysisContext,
    AnalysisIntentDraft,
    FilterDraft,
    MetricDraft,
    PeriodDraft,
    SourceIdentity,
)
from src.services.llm_service import get_chat_model

DEFAULT_OUT = (
    ROOT / "outputs" / "self-service-analytics" / "gate-1" / "t3-provider-smoke.json"
)
ANALYST_DENIED_PII = frozenset(
    {"c_phone", "c_address", "c_acctbal", "s_phone", "s_address", "s_acctbal"}
)


def _synthetic_base_context(
    source_identity: SourceIdentity, reference_date: date
) -> AnalysisContext:
    catalog = build_default_resolver_catalog()
    base = resolve_analysis_intent(
        "Doanh thu thuần tháng 1 năm 1996 cho phân khúc MACHINERY",
        AnalysisIntentDraft(
            metrics=[MetricDraft(metric_ref="net_revenue")],
            period=PeriodDraft(
                kind="range",
                start="1996-01-01",
                end_exclusive="1996-02-01",
                grain="month",
            ),
            date_role="order_date",
            filters=[
                FilterDraft(
                    column="customer.c_mktsegment", operator="eq", value="MACHINERY"
                )
            ],
        ),
        catalog=catalog,
        denied_columns=set(ANALYST_DENIED_PII),
        source_identity=source_identity,
        business_reference_date=reference_date,
    )
    if base.status != "resolved" or base.context is None:
        raise RuntimeError(f"Failed to build synthetic base context: {base}")
    return base.context


async def run_smoke(output_path: Path) -> int:
    settings = get_settings()
    model = get_chat_model("tier2")
    if model is None:
        raise RuntimeError(
            f"Configured provider '{settings.llm_provider}' has no active chat model credentials"
        )

    catalog = build_default_resolver_catalog()
    reference_date = date(1996, 7, 1)
    source_identity = SourceIdentity(
        source_id="duckdb:smoke_synthetic",
        source_kind="duckdb",
        connector_generation=1,
        snapshot_fingerprint="sha256:smoke_synthetic_snapshot",
        is_trusted=True,
        metric_catalog_versions={
            mid: info.version for mid, info in catalog.metrics.items()
        },
    )
    base_context = _synthetic_base_context(source_identity, reference_date)

    catalog_metrics_hint = ", ".join(sorted(catalog.metrics))
    catalog_dims_hint = ", ".join(sorted(catalog.dimension_specs))
    catalog_context_hint = (
        f"Catalog metric_id hợp lệ: [{catalog_metrics_hint}]. "
        f"Dimension_id hợp lệ: [{catalog_dims_hint}]. "
        "Không bịa metric_ref hoặc dimension không nằm trong catalog (nếu người dùng chưa nêu rõ dimension cụ thể như 'nhóm nào', để dimensions=null)."
    )

    structured = model.with_structured_output(AnalysisIntentDraft)
    prompts: list[dict[str, Any]] = [
        {
            "case": "comparison_breakdown_ranking",
            "prompt": (
                f"Trích xuất AnalysisIntentDraft (không sinh SQL trả lời). {catalog_context_hint} "
                "Câu hỏi: So sánh doanh thu thuần quý 2 năm 1996 với quý 1 năm 1996 "
                "theo phân khúc khách hàng, xếp giảm dần."
            ),
            "question": "So sánh doanh thu thuần quý 2 năm 1996 với quý 1 năm 1996 theo phân khúc khách hàng, xếp giảm dần.",
            "inherit": False,
            "expected_statuses": {"resolved"},
        },
        {
            "case": "followup_clear_and_set_filter",
            "prompt": (
                f"Trích xuất AnalysisIntentDraft cho lượt hỏi tiếp (scope_action='inherit'). {catalog_context_hint} "
                "Ngữ cảnh cũ đang lọc customer.c_mktsegment = 'MACHINERY'. "
                "Để null các trường không thay đổi; dùng clear_filter_columns để bỏ bộ lọc phân khúc khách hàng, "
                "và filters để lọc lineitem.l_shipmode = 'AIR'. "
                "Câu hỏi: Giữ nguyên chỉ số và kỳ trước, bỏ bộ lọc phân khúc khách hàng và chỉ lọc phương thức vận chuyển AIR."
            ),
            "question": "Giữ nguyên chỉ số và kỳ trước, bỏ bộ lọc phân khúc khách hàng và chỉ lọc phương thức vận chuyển AIR.",
            "inherit": True,
            "expected_statuses": {"resolved"},
        },
        {
            "case": "adhoc_expression_and_supplier_region",
            "prompt": (
                f"Trích xuất AnalysisIntentDraft. {catalog_context_hint} "
                "Khi người dùng viết biểu thức SQL mới, đặt nó vào metrics[0].expression và giữ metrics[0].metric_ref=null; "
                "với chiều khu vực nhà cung cấp dùng dimension_id 'supplier_region'. "
                "Câu hỏi: Tính tổng SUM(l_extendedprice - l_discount) theo khu vực nhà cung cấp trong tháng 3 năm 1996."
            ),
            "question": "Tính tổng SUM(l_extendedprice - l_discount) theo khu vực nhà cung cấp trong tháng 3 năm 1996.",
            "inherit": False,
            "expected_statuses": {"resolved", "clarification_required"},
        },
        {
            "case": "missing_period_clarification",
            "prompt": (
                f"Trích xuất AnalysisIntentDraft. {catalog_context_hint} "
                "Nếu thiếu kỳ thời gian, để period=null và ghi 'period' vào missing_user_inputs. "
                "Câu hỏi: Doanh thu đang giảm ở nhóm nào?"
            ),
            "question": "Doanh thu đang giảm ở nhóm nào?",
            "inherit": False,
            "expected_statuses": {"clarification_required"},
            "expected_missing_fields": {"period"},
        },
    ]

    results: list[dict[str, Any]] = []
    all_passed = True
    for item in prompts:
        draft = await structured.ainvoke(item["prompt"])
        if not isinstance(draft, AnalysisIntentDraft):
            raise TypeError(
                f"Expected AnalysisIntentDraft, got {type(draft).__name__}"
            )
        resolution = resolve_analysis_intent(
            item["question"],
            draft,
            catalog=catalog,
            denied_columns=set(ANALYST_DENIED_PII),
            inherited_context=base_context if item["inherit"] else None,
            reference_turn_id="turn_smoke_base" if item["inherit"] else None,
            source_identity=source_identity,
            business_reference_date=reference_date,
        )
        expected_missing = item.get("expected_missing_fields", set())
        passed = resolution.status in item[
            "expected_statuses"
        ] and expected_missing.issubset(set(resolution.missing_fields))
        if not passed:
            all_passed = False
        results.append(
            {
                "case": item["case"],
                "question": item["question"],
                "draft": draft.model_dump(mode="json"),
                "resolution_status": resolution.status,
                "expected_statuses": sorted(item["expected_statuses"]),
                "passed": passed,
                "missing_fields": resolution.missing_fields,
                "validation_errors": resolution.validation_errors,
                "resolved_context_summary": (
                    {
                        "metrics": [
                            m.model_dump(mode="json")
                            for m in resolution.context.metrics
                        ],
                        "period": (
                            resolution.context.period.model_dump(mode="json")
                            if resolution.context.period
                            else None
                        ),
                        "baseline": (
                            resolution.context.baseline.model_dump(mode="json")
                            if resolution.context.baseline
                            else None
                        ),
                        "date_role": resolution.context.date_role,
                        "dimensions": resolution.context.dimensions,
                        "filters": [
                            f.model_dump(mode="json")
                            for f in resolution.context.filters
                        ],
                        "field_provenance": resolution.context.field_provenance,
                    }
                    if resolution.context is not None
                    else None
                ),
            }
        )

    payload = {
        "created_at": datetime.now(UTC).isoformat(),
        "provider": settings.llm_provider,
        "model": settings.tier2_model,
        "schema_title": AnalysisIntentDraft.model_json_schema().get("title"),
        "all_passed": all_passed,
        "cases": results,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        json.dumps(
            {
                "provider": payload["provider"],
                "model": payload["model"],
                "all_passed": all_passed,
                "cases": [
                    {
                        "case": entry["case"],
                        "status": entry["resolution_status"],
                        "passed": entry["passed"],
                    }
                    for entry in results
                ],
                "output_path": str(output_path),
            },
            ensure_ascii=False,
        )
    )
    return 0 if all_passed else 1


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    return asyncio.run(run_smoke(args.output))


if __name__ == "__main__":
    raise SystemExit(main())
