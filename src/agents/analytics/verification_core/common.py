"""Shared verification types, coercion, formatting, and question helpers."""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any

from src.models.analysis import (
    AnalysisContext,
    AnalysisRequirement,
    ProofLevel,
    VerificationFinding,
)
from src.utils.numeric_values import parse_duckdb_type, parse_typed_number

logger = logging.getLogger(__name__)
_FOUR_DEC = Decimal("0.0001")

@dataclass
class PreExecutionVerificationResult:
    """Structured outcome returned before SQL attempt dispatch."""

    is_accepted: bool
    proof_level: ProofLevel
    findings: list[VerificationFinding] = field(default_factory=list)
    feedback_message: str | None = None
    column_unit_overrides: dict[str, str] = field(default_factory=dict)
    is_equivalent_form: bool = False
    column_metric_bindings: dict[str, str] = field(default_factory=dict)


def _coerce_context(
    analysis_context: AnalysisContext | dict[str, Any] | None,
) -> AnalysisContext | None:
    if analysis_context is None:
        return None
    if isinstance(analysis_context, AnalysisContext):
        return analysis_context
    try:
        return AnalysisContext.model_validate(analysis_context)
    except Exception:  # noqa: BLE001
        return None


def _coerce_requirements(
    requirements: Sequence[Any] | None,
    ctx: AnalysisContext | None,
) -> list[AnalysisRequirement]:
    raw = requirements if requirements is not None else (ctx.requirements if ctx else [])
    out: list[AnalysisRequirement] = []
    for item in raw or []:
        if isinstance(item, AnalysisRequirement):
            out.append(item)
        elif isinstance(item, dict):
            try:
                out.append(AnalysisRequirement.model_validate(item))
            except Exception as exc:  # noqa: BLE001
                logger.debug("Skipping invalid requirement entry: %s", exc)
    return out


def _coerce_decimal_strict(
    value: Any,
    col_meta: Mapping[str, Any] | None = None,
    *,
    allow_double: bool = False,
) -> tuple[Decimal | None, bool]:
    """Return `(Decimal_value, is_legacy_float_violation)` without silent float->Decimal laundering."""
    if value is None or isinstance(value, bool):
        return None, False
    norm_meta: Mapping[str, Any] | None = col_meta
    raw_type = str((col_meta or {}).get("type") or "")
    canonical_types = {
        "decimal",
        "integer",
        "double",
        "string",
        "date",
        "timestamp",
        "time",
        "boolean",
        "unknown",
    }
    if col_meta is not None and raw_type and raw_type not in canonical_types:
        parsed_meta = parse_duckdb_type(raw_type)
        norm_meta = {**col_meta, "type": parsed_meta.get("type", raw_type.lower())}
    col_type = str((norm_meta or {}).get("type") or "").upper()
    is_float_declared = col_type in {"DOUBLE", "FLOAT", "REAL", "DOUBLE PRECISION"}
    if isinstance(value, Decimal):
        return value, False
    if isinstance(value, int):
        return Decimal(value), False
    if isinstance(value, float):
        if is_float_declared or allow_double:
            try:
                return Decimal(str(value)), False
            except InvalidOperation:
                return None, True
        return None, True
    if isinstance(value, str):
        parsed = parse_typed_number(value, norm_meta)
        if isinstance(parsed, Decimal):
            return parsed, False
        if isinstance(parsed, int):
            return Decimal(parsed), False
        if isinstance(parsed, float):
            if is_float_declared or allow_double:
                return Decimal(str(parsed)), False
            return None, True
    return None, False


def _fmt_money_display(value: Decimal, scale: int = 2) -> str:
    quant = Decimal(1) if scale <= 0 else Decimal(10) ** (-scale)
    q = value.quantize(quant, rounding=ROUND_HALF_UP)
    return f"{q:,.{scale}f}" if scale > 0 else f"{q:,}"


def _fmt_rate_display(value_0_to_100: Decimal, scale: int = 2) -> str:
    quant = Decimal(10) ** (-scale)
    q = value_0_to_100.quantize(quant, rounding=ROUND_HALF_UP)
    return f"{q:.{scale}f}%"


def _scale_of_decimal(value: Decimal) -> int:
    exp_val = value.as_tuple().exponent
    return max(0, -exp_val) if isinstance(exp_val, int) else 0


def _question_requests_next_checks(question: str) -> bool:
    ql = question.lower()
    return any(
        tok in ql
        for tok in (
            "next check",
            "next_check",
            "hướng kiểm tra",
            "huong kiem tra",
            "kiểm tra tiếp",
            "kiem tra tiep",
            "bước tiếp theo",
            "buoc tiep theo",
            "cần kiểm tra thêm",
        )
    )
