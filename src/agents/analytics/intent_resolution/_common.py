"""Shared errors and resolver constants."""

from __future__ import annotations

from typing import Literal

from sqlglot import exp

NON_TEMPORAL_DATE_ROLES: frozenset[str] = frozenset({"snapshot", "not_applicable"})

SAFE_EXPRESSION_NODES: tuple[type[exp.Expression], ...] = (
    exp.Add,
    exp.Sub,
    exp.Mul,
    exp.Div,
    exp.Neg,
    exp.Paren,
    exp.Literal,
    exp.Column,
    exp.Identifier,
    exp.Table,
    exp.Null,
    exp.Boolean,
    exp.Sum,
    exp.Count,
    exp.Avg,
    exp.Min,
    exp.Max,
    exp.Nullif,
    exp.Coalesce,
    exp.Abs,
    exp.Round,
    exp.Case,
    exp.If,
    exp.Cast,
    exp.DataType,
    exp.Distinct,
    exp.EQ,
    exp.NEQ,
    exp.GT,
    exp.GTE,
    exp.LT,
    exp.LTE,
    exp.And,
    exp.Or,
    exp.Not,
    exp.Is,
    exp.In,
    exp.Between,
)

BUILTIN_SAMPLE_COUNTERS: frozenset[str] = frozenset(
    {"line_count", "row_count", "record_count"}
)

LINE_COUNTER_ALIASES: dict[str, str] = {
    "lineitem": "line_count",
    "lineitems": "line_count",
    "delivery_lines": "line_count",
}


class _ResolutionError(Exception):
    def __init__(
        self,
        status: Literal["clarification_required", "unavailable", "invalid_draft"],
        message: str,
        *,
        missing_fields: list[str] | None = None,
        conflicting_fields: list[str] | None = None,
        reuse_rejected_reason: str | None = None,
        is_access_denied: bool = False,
        unavailable_reason: Literal[
            "missing_source", "access_denied", "invalid_draft", "out_of_domain"
        ]
        | None = None,
        missing_sources: list[str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status = status
        self.message = message
        self.missing_fields = missing_fields or []
        self.conflicting_fields = conflicting_fields or []
        self.reuse_rejected_reason = reuse_rejected_reason
        self.is_access_denied = is_access_denied
        self.unavailable_reason = unavailable_reason or (
            "access_denied"
            if is_access_denied
            else ("invalid_draft" if status == "invalid_draft" else None)
        )
        self.missing_sources = missing_sources or []
