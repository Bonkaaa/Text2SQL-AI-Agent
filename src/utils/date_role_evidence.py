"""Validate user excerpts supporting an explicit period date role."""

from __future__ import annotations

import re
import unicodedata

from src.utils.schema_context import TPCH_DATE_ROLES


def _normalized(value: str) -> str:
    return " ".join(unicodedata.normalize("NFC", value).casefold().split())


def _clause_prefix(text: str, start: int) -> str:
    # A dot inside a qualified SQL identifier is not a sentence boundary.
    boundaries = (
        match.end()
        for match in re.finditer(r"[,;:!?\n]|\.(?!\w)", text)
        if match.end() <= start
    )
    return text[max(boundaries, default=0):start]


def is_negated_at(text: str, start: int) -> bool:
    """Treat a negation in the same short clause as unsafe evidence."""
    prefix = re.split(r"(?<!\w)(?:mà|but)(?!\w)", _clause_prefix(text, start))[-1]
    return bool(
        re.search(
            r"(?<!\w)(?:không|chẳng|đừng|not|without|excluding|exclude|rather than|instead of)"
            r"(?!\w).{0,60}$",
            prefix,
        )
    )


def _in_predicate(text: str, start: int) -> bool:
    """Exclude event names introduced as conditions on the measured rows."""
    prefix = _clause_prefix(text, start)
    return bool(
        re.search(
            r"(?:với điều kiện|điều kiện là|where|provided that|on condition that)"
            r".{0,80}$",
            prefix,
        )
    )


def _followed_by_comparison(text: str, end: int) -> bool:
    operator = re.match(
        r"\s*(?:(?:kho|hàng)\s*)?(?:sau\b|trước\b|muộn hơn\b|trễ hơn\b|"
        r"after\b|before\b|later than\b|[<>]=?|=)",
        text[end:],
    )
    if not operator:
        return False
    right = text[end + operator.end():].lstrip()
    qualified = re.match(r"[a-z_][a-z_0-9]*\s*\.\s*([a-z_][a-z_0-9]*)(?!\w)", right)
    if qualified and qualified.group(1) in {spec.column.casefold() for spec in TPCH_DATE_ROLES.values()}:
        return True
    return any(
        re.match(r"(?:ngày\s+|the\s+)?" + re.escape(phrase) + r"(?!\w)", right)
        for spec in TPCH_DATE_ROLES.values()
        for phrase in (spec.column, spec.role_id, spec.vietnamese_name.casefold(), *spec.aliases)
    )


def explicit_period_cues(question: str, *, negated: bool = False) -> dict[str, str]:
    """Find catalog phrases that explicitly name a period's event."""
    text = _normalized(question)
    found: dict[str, str] = {}
    for role_id, spec in TPCH_DATE_ROLES.items():
        identifiers = (f"{spec.table}.{spec.column}", spec.column, role_id) if negated else ()
        for cue in sorted((*spec.period_cues, *identifiers), key=len, reverse=True):
            matches = re.finditer(r"(?<!\w)" + re.escape(cue) + r"(?!\w)", text)
            if any(
                is_negated_at(text, match.start()) == negated
                and not _in_predicate(text, match.start())
                and not _followed_by_comparison(text, match.end())
                for match in matches
            ):
                found[role_id] = cue
                break
    return found


def has_grounded_date_role(
    question: str, role: str | None, evidence: str | None
) -> bool:
    """Require an excerpt in this message and reject conflicting schema identifiers."""

    normalize = _normalized
    excerpt = normalize(evidence or "")
    text = normalize(question)
    if not role or not excerpt:
        return False

    def supported(spans: list[tuple[int, int]]) -> bool:
        return bool(spans) and any(
            all(
                not is_negated_at(text, occurrence.start() + start)
                and not _in_predicate(text, occurrence.start() + start)
                and not _followed_by_comparison(text, occurrence.start() + _end)
                for start, _end in spans
            )
            for occurrence in re.finditer(re.escape(excerpt), text)
        )
    identifiers = {
        token: role_id
        for role_id, spec in TPCH_DATE_ROLES.items()
        for token in (role_id, spec.column.casefold())
    }
    cited_matches = [
        (match.start(), match.end(), identifiers[match.group()])
        for match in re.finditer(r"\b[a-z_]+\b", excerpt)
        if match.group() in identifiers
    ]
    cited = {role_id for _start, _end, role_id in cited_matches}
    if cited:
        return cited == {role.strip().casefold()} and supported(
            [(start, end) for start, end, _role in cited_matches]
        )
    matches = [
        (match.start(), match.end(), role_id)
        for role_id, spec in TPCH_DATE_ROLES.items()
        for phrase in (spec.vietnamese_name, *spec.aliases)
        for match in re.finditer(
            r"(?<!\w)" + re.escape(normalize(phrase)) + r"(?!\w)", excerpt
        )
    ]
    # A more specific catalog phrase owns its nested generic event wording.
    # Separate events in the same excerpt remain ambiguous.
    effective = [
        (start, end, role_id)
        for start, end, role_id in matches
        if not any(
            other_start <= start
            and end <= other_end
            and (other_start, other_end) != (start, end)
            for other_start, other_end, other_role in matches
            if other_role != role_id
        )
    ]
    roles = {role_id for _start, _end, role_id in effective}
    if role.strip().casefold() == "snapshot":
        # The resolver separately requires a catalog metric with snapshot semantics.
        snapshot_spans = [
            (match.start(), match.end())
            for phrase in ("hiện tại", "hiện có", "current state", "currently", "snapshot")
            for match in re.finditer(r"(?<!\w)" + re.escape(phrase) + r"(?!\w)", excerpt)
        ]
        return not roles and supported(snapshot_spans)
    return roles == {role.strip().casefold()} and supported(
        [(start, end) for start, end, _role in effective]
    )
