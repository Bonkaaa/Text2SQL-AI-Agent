"""Dataset schemas, input validation, and selection contracts for self-service evals."""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Literal

import sqlglot
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
from sqlglot import exp

EXPECTED_ROW_COUNTS = {
    "region": 5,
    "nation": 25,
    "supplier": 1000,
    "customer": 15000,
    "part": 20000,
    "partsupp": 80000,
    "orders": 150000,
    "lineitem": 600572,
}

REVIEW_DIMENSIONS = (
    "scope/assumptions",
    "numeric correctness",
    "objective completeness",
    "analysis quality",
    "limitations/recommendations",
)


class ColumnAlias(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    unit: Literal["ratio", "percent"] | None = None
    scale: int | None = Field(default=None, ge=0, le=12)


class OracleColumn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    type: Literal["decimal", "integer", "string", "date", "float", "boolean", "any"]
    scale: int | None = Field(default=None, ge=0, le=12)
    unit: Literal["ratio", "percent"] | None = None
    display_unit: Literal["ratio", "percent"] | None = None
    display_scale: int | None = Field(default=None, ge=0, le=12)
    aliases: list[str | ColumnAlias] = Field(default_factory=list)


class DerivedRatio(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    numerator: str = Field(min_length=1)
    denominator: str = Field(min_length=1)
    scale: int = Field(default=6, ge=0, le=12)
    unit: Literal["ratio", "percent"] = "ratio"


class OracleQuery(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    sql: str = Field(min_length=1)
    columns: list[OracleColumn] = Field(min_length=1)
    comparison: Literal["ordered", "unordered"] = "ordered"
    key_columns: list[str] = Field(default_factory=list)
    rank_by: str | None = None
    rank_direction: Literal["asc", "desc"] = "desc"
    rank_limit: int | None = Field(default=None, ge=1)
    max_rows: int | None = Field(default=None, ge=1)
    max_result_rows: int = Field(default=5000, ge=1, le=50000)
    date_role: str | None = None
    assumption: str | None = None
    derived_ratios: list[DerivedRatio] = Field(default_factory=list)


class EvalCase(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    question: str = Field(min_length=1)
    persona: Literal["Analyst", "Stakeholder"]
    chain_id: str = Field(min_length=1)
    sequence: int = Field(ge=1)
    depends_on: list[str] = Field(default_factory=list)
    reference_turn_case_id: str | None = None
    expected_behavior: str = Field(min_length=1)
    oracle_queries: list[OracleQuery] = Field(default_factory=list)
    review_rubric: list[str] = Field(default_factory=lambda: list(REVIEW_DIMENSIONS))

    @field_validator("question")
    @classmethod
    def question_not_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("question must not be blank")
        return value.strip()


class EvalDataset(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1, 2]
    name: str = Field(min_length=1)
    split: Literal["development", "holdout"]
    reference_date: date
    dialect: Literal["duckdb"]
    expected_source_sha256: str = Field(pattern=r"^[a-f0-9]{64}$")
    row_counts: dict[str, int]
    cases: list[EvalCase] = Field(min_length=1)


class EvalInputError(ValueError):
    """Invalid dataset, selection, or command-line contract."""


def validate_select(sql: str) -> exp.Expression:
    try:
        statements = sqlglot.parse(sql, read="duckdb")
    except sqlglot.errors.ParseError as exc:
        raise EvalInputError(f"Oracle SQL cannot be parsed: {exc}") from exc
    if len(statements) != 1 or statements[0] is None:
        raise EvalInputError("Oracle SQL must contain exactly one statement")
    expression = statements[0]
    if not isinstance(expression, exp.Query) or expression.args.get("into"):
        raise EvalInputError("Oracle SQL must be a read-only SELECT query")
    forbidden = (exp.DML, exp.DDL, exp.Command)
    if any(isinstance(node, forbidden) for node in expression.walk()):
        raise EvalInputError("Oracle SQL cannot contain DML, DDL, or commands")
    return expression


def load_dataset(path: Path) -> EvalDataset:
    try:
        dataset = EvalDataset.model_validate_json(path.read_text(encoding="utf-8"))
    except (OSError, ValidationError, json.JSONDecodeError) as exc:
        raise EvalInputError(f"Invalid eval dataset {path.name}: {exc}") from exc
    validate_dataset(dataset)
    return dataset


def validate_dataset(dataset: EvalDataset) -> None:
    if dataset.row_counts != EXPECTED_ROW_COUNTS:
        raise EvalInputError("Dataset must declare the eight golden TPC-H row counts")
    cases = {case.id: case for case in dataset.cases}
    if len(cases) != len(dataset.cases):
        raise EvalInputError("Dataset case IDs must be unique")
    grouped: dict[str, list[EvalCase]] = defaultdict(list)
    oracle_ids: set[tuple[str, str]] = set()
    for case in dataset.cases:
        grouped[case.chain_id].append(case)
        if case.review_rubric != list(REVIEW_DIMENSIONS):
            raise EvalInputError(f"{case.id} must use the shared five-dimension rubric")
        if len({oracle.id for oracle in case.oracle_queries}) != len(
            case.oracle_queries
        ):
            raise EvalInputError(f"{case.id} has duplicate oracle query IDs")
        for oracle in case.oracle_queries:
            key = (case.id, oracle.id)
            if key in oracle_ids:
                raise EvalInputError(f"Duplicate oracle ID: {oracle.id}")
            oracle_ids.add(key)
            validate_select(oracle.sql)
            names = {column.name for column in oracle.columns}
            if len(names) != len(oracle.columns):
                raise EvalInputError(f"{case.id}/{oracle.id} has duplicate columns")
            _validate_oracle_column_metadata(f"{case.id}/{oracle.id}", oracle)
            if any(key_column not in names for key_column in oracle.key_columns):
                raise EvalInputError(f"{case.id}/{oracle.id} has an unknown key column")
            if oracle.rank_by and oracle.rank_by not in names:
                raise EvalInputError(
                    f"{case.id}/{oracle.id} has an unknown rank column"
                )
            if oracle.rank_by and not oracle.key_columns:
                raise EvalInputError(f"{case.id}/{oracle.id} needs keys for ranking")
            if oracle.rank_limit and not oracle.rank_by:
                raise EvalInputError(
                    f"{case.id}/{oracle.id} needs a rank column for rank_limit"
                )
            columns_by_name = {column.name: column for column in oracle.columns}
            for ratio in oracle.derived_ratios:
                if (
                    ratio.name not in names
                    or ratio.numerator not in names
                    or ratio.denominator not in names
                ):
                    raise EvalInputError(
                        f"{case.id}/{oracle.id} has an invalid derived ratio"
                    )
                target_column = columns_by_name[ratio.name]
                if target_column.unit is not None and target_column.unit != ratio.unit:
                    raise EvalInputError(
                        f"{case.id}/{oracle.id} derived ratio {ratio.name} unit conflicts with column unit"
                    )
    for case in dataset.cases:
        if any(dependency not in cases for dependency in case.depends_on):
            raise EvalInputError(f"{case.id} depends on an unknown case")
        for dependency in case.depends_on:
            predecessor = cases[dependency]
            if predecessor.chain_id != case.chain_id:
                raise EvalInputError(f"{case.id} dependency must be in the same chain")
            if predecessor.sequence >= case.sequence:
                raise EvalInputError(f"{case.id} dependency must precede it")
        if case.reference_turn_case_id is not None:
            ref_target = cases.get(case.reference_turn_case_id)
            if (
                ref_target is None
                or ref_target.chain_id != case.chain_id
                or ref_target.sequence >= case.sequence
            ):
                raise EvalInputError(
                    f"{case.id} reference_turn_case_id must precede it in the same chain"
                )
    visiting: set[str] = set()
    visited: set[str] = set()

    def visit(case_id: str) -> None:
        if case_id in visiting:
            raise EvalInputError("Dataset dependency graph contains a cycle")
        if case_id in visited:
            return
        visiting.add(case_id)
        for dependency in cases[case_id].depends_on:
            visit(dependency)
        visiting.remove(case_id)
        visited.add(case_id)

    for case_id in cases:
        visit(case_id)
    for chain_id, chain in grouped.items():
        ordered = sorted(chain, key=lambda case: case.sequence)
        if [case.sequence for case in ordered] != list(range(1, len(chain) + 1)):
            raise EvalInputError(f"Chain {chain_id} sequence must be contiguous")
        if len(chain) > 1 and any(
            case.sequence > 1 and not case.depends_on for case in ordered
        ):
            raise EvalInputError(f"Chain {chain_id} follow-ups need prerequisites")
    if dataset.split == "holdout":
        independent = sum(
            1 for case in dataset.cases if len(grouped[case.chain_id]) == 1
        )
        chains = [chain for chain in grouped.values() if len(chain) > 1]
        if independent < 20 or len(chains) < 6:
            raise EvalInputError(
                "Holdout needs 20 independent cases and six multi-turn chains"
            )
        if any(not 2 <= len(chain) <= 3 for chain in chains):
            raise EvalInputError("Holdout chains must contain two or three turns")


def selected_cases(dataset: EvalDataset, requested: list[str] | None) -> list[EvalCase]:
    by_id = {case.id: case for case in dataset.cases}
    chain_order: dict[str, int] = {}
    for case in dataset.cases:
        chain_order.setdefault(case.chain_id, len(chain_order))
    chosen: set[str] = set()
    for case_id in requested or list(by_id):
        if case_id not in by_id:
            raise EvalInputError(f"Unknown case ID: {case_id}")

        def include(case: EvalCase) -> None:
            if case.id in chosen:
                return
            for dependency in case.depends_on:
                include(by_id[dependency])
            chosen.add(case.id)

        include(by_id[case_id])
    return sorted(
        (by_id[case_id] for case_id in chosen),
        key=lambda case: (chain_order[case.chain_id], case.sequence),
    )


def _column_alias_entries(
    column: OracleColumn,
) -> list[tuple[str, ColumnAlias | None]]:
    entries: list[tuple[str, ColumnAlias | None]] = [(column.name.lower(), None)]
    for alias in column.aliases:
        if isinstance(alias, str):
            entries.append((alias.lower(), None))
        else:
            entries.append((alias.name.lower(), alias))
    return entries


def _oracle_alias_index(
    oracle: OracleQuery,
) -> tuple[dict[str, tuple[OracleColumn, ColumnAlias | None]], list[str]]:
    index: dict[str, tuple[OracleColumn, ColumnAlias | None]] = {}
    ambiguous: set[str] = set()
    for column in oracle.columns:
        seen_in_column: set[str] = set()
        for lowered_name, spec in _column_alias_entries(column):
            if lowered_name in seen_in_column or lowered_name in index:
                ambiguous.add(lowered_name)
                continue
            seen_in_column.add(lowered_name)
            index[lowered_name] = (column, spec)
    return index, sorted(ambiguous)


def _validate_oracle_column_metadata(label: str, oracle: OracleQuery) -> None:
    _, ambiguous = _oracle_alias_index(oracle)
    if ambiguous:
        raise EvalInputError(
            f"{label} has ambiguous or duplicate column aliases: {', '.join(ambiguous)}"
        )
    for column in oracle.columns:
        if (
            column.unit is not None
            or column.display_unit is not None
            or column.display_scale is not None
        ) and column.type != "decimal":
            raise EvalInputError(
                f"{label} column {column.name} unit/display metadata requires type 'decimal'"
            )
        if column.display_scale is not None and column.display_unit is None:
            raise EvalInputError(
                f"{label} column {column.name} declares display_scale without display_unit"
            )
        if column.display_unit is not None:
            if column.unit is None:
                raise EvalInputError(
                    f"{label} column {column.name} declares display_unit without canonical unit"
                )
            if column.display_scale is None:
                raise EvalInputError(
                    f"{label} column {column.name} declares display_unit without display_scale"
                )
        for alias in column.aliases:
            if not isinstance(alias, ColumnAlias):
                continue
            if (
                alias.unit is not None or alias.scale is not None
            ) and column.type != "decimal":
                raise EvalInputError(
                    f"{label} alias {alias.name} unit/scale metadata requires type 'decimal'"
                )
            if alias.unit is not None and alias.unit != column.unit:
                if column.unit is None:
                    raise EvalInputError(
                        f"{label} alias {alias.name} declares unit {alias.unit} without canonical column unit"
                    )
                effective_scale = (
                    alias.scale
                    if alias.scale is not None
                    else (
                        column.display_scale
                        if column.display_unit == alias.unit
                        else None
                    )
                )
                if effective_scale is None:
                    raise EvalInputError(
                        f"{label} alias {alias.name} requires explicit scale for unit {alias.unit}"
                    )
