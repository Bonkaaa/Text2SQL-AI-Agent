"""Standalone G1-T3 intent draft, normalized context, and requirement contracts.

Provider-facing draft models stay small, flat, and free of backend authority fields
(owner, role, source hash, SQL, approvals, budgets, or verification verdicts).
Backend-constructed models carry provenance, assumptions, and requirement placeholders
without awarding ``satisfied`` or ``verified`` states prior to G4 evidence checks.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

ClearableScopeField = Literal[
    "metrics",
    "period",
    "baseline",
    "date_role",
    "dimensions",
    "filters",
    "sort",
    "top_n",
    "sample_floor",
    "time_grain",
]
FilterOperator = Literal["eq", "neq", "in", "not_in", "gt", "gte", "lt", "lte"]
FieldProvenanceSource = Literal[
    "explicit", "inherited", "catalog_default", "derived"
]


# ==============================================================================
# 1. PROVIDER-FACING DRAFT MODELS (SMALL, FLAT, NO BACKEND AUTHORITY FIELDS)
# ==============================================================================


class MetricDraft(BaseModel):
    """Proposed catalog metric reference or ad-hoc user expression."""

    model_config = ConfigDict(extra="forbid")

    metric_ref: str | None = Field(
        default=None,
        description="Catalog metric ID or business alias proposed by the draft.",
    )
    expression: str | None = Field(
        default=None,
        description="Safe SQL arithmetic/aggregation expression when user defines an ad-hoc metric.",
    )
    label: str | None = Field(
        default=None,
        description="Optional display label for an ad-hoc expression.",
    )


class PeriodDraft(BaseModel):
    """Proposed time window for the analysis."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["range", "relative", "all_available"] = "range"
    start: str | None = Field(
        default=None,
        description="Inclusive ISO start date (YYYY-MM-DD) when kind='range'.",
    )
    end_exclusive: str | None = Field(
        default=None,
        description="Exclusive ISO end date (YYYY-MM-DD) when kind='range'.",
    )
    grain: Literal["month", "quarter", "year"] | None = None
    relative_unit: Literal["month", "quarter", "year"] | None = None
    relative_offset: int | None = Field(
        default=None,
        description="Zero or negative offset from business reference period (0 = current unit, -1 = previous complete unit).",
    )


class BaselineDraft(BaseModel):
    """Proposed comparison baseline period."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["explicit", "previous_period", "none"]
    start: str | None = None
    end_exclusive: str | None = None
    grain: Literal["month", "quarter", "year"] | None = None


class FilterDraft(BaseModel):
    """Proposed scope filter on a schema column or dimension alias."""

    model_config = ConfigDict(extra="forbid")

    column: str = Field(min_length=1)
    operator: FilterOperator = "eq"
    value: str | None = None
    values: list[str] = Field(default_factory=list)


class SortDraft(BaseModel):
    """Proposed ranking / ordering criterion."""

    model_config = ConfigDict(extra="forbid")

    by: str = Field(min_length=1)
    direction: Literal["asc", "desc"] = "desc"
    tie_breaker: str | None = None


class SampleFloorDraft(BaseModel):
    """Proposed minimum sample threshold (e.g. HAVING COUNT(*) >= 100)."""

    model_config = ConfigDict(extra="forbid")

    metric_or_column: str = Field(default="line_count", min_length=1)
    operator: Literal["gte", "gt"] = "gte"
    min_count: int


class ObjectiveDraft(BaseModel):
    """Single user objective to track as an AnalysisRequirement."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal[
        "metric_value",
        "time_series",
        "comparison",
        "contribution",
        "ranking",
        "numerator_denominator",
        "limitation",
        "next_checks",
        "custom",
    ]
    description: str = Field(min_length=1)
    metric_refs: list[str] = Field(default_factory=list)


class AnalysisIntentDraft(BaseModel):
    """Small structured intent draft emitted by an LLM (never authoritative)."""

    model_config = ConfigDict(extra="forbid")

    interaction_kind: Literal[
        "data_analysis", "metadata_question", "greeting", "out_of_domain"
    ] = "data_analysis"
    metrics: list[MetricDraft] | None = None
    period: PeriodDraft | None = None
    time_grain: Literal["month", "quarter", "year"] | None = Field(
        default=None, description="Grouping grain explicitly requested by the user, independent of the filter period."
    )
    baseline: BaselineDraft | None = None
    date_role: str | None = None
    date_role_evidence: str | None = Field(
        default=None,
        description="Exact excerpt from the current user message that selects the date used to filter the period. Omit for catalog defaults or inherited roles.",
    )
    dimensions: list[str] | None = None
    filters: list[FilterDraft] | None = None
    sort: SortDraft | None = None
    top_n: int | None = None
    sample_floor: SampleFloorDraft | None = None
    objectives: list[ObjectiveDraft] = Field(default_factory=list)
    scope_action: Literal["auto", "inherit", "reset"] = "auto"
    clear_fields: list[ClearableScopeField] = Field(default_factory=list)
    clear_filter_columns: list[str] = Field(default_factory=list)
    missing_user_inputs: list[str] = Field(default_factory=list)


# ==============================================================================
# 2. BACKEND-OWNED NORMALIZED CONTEXT, REQUIREMENTS, AND RESOLUTION RESULT
# ==============================================================================


class ResolvedMetricRef(BaseModel):
    """Validated metric reference bound to catalog version or ad-hoc user expression."""

    model_config = ConfigDict(extra="forbid")

    metric_id: str = Field(min_length=1)
    version: str | None = None
    definition_source: Literal["catalog", "user", "derived"]
    expression: str | None = None
    label: str | None = None
    unit_kind: str | None = None
    display_unit: str | None = None
    verification_status: Literal["catalog_defined", "unverified_expression"] = (
        "catalog_defined"
    )


class ResolvedPeriod(BaseModel):
    """Normalized half-open period range [start, end_exclusive) or all_available."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["range", "all_available"]
    start: date | None = None
    end_exclusive: date | None = None
    grain: Literal["month", "quarter", "year"] | None = None


class ResolvedBaseline(BaseModel):
    """Normalized comparison baseline with provenance."""

    model_config = ConfigDict(extra="forbid")

    kind: Literal["explicit", "previous_period"]
    source: Literal["explicit", "inherited", "derived"]
    start: date
    end_exclusive: date
    grain: Literal["month", "quarter", "year"] | None = None


class ResolvedFilter(BaseModel):
    """Normalized filter targeting a validated table.column identifier."""

    model_config = ConfigDict(extra="forbid")

    column: str = Field(min_length=1)
    operator: FilterOperator
    value: str | None = None
    values: list[str] = Field(default_factory=list)


class ResolvedSort(BaseModel):
    """Normalized sort directive."""

    model_config = ConfigDict(extra="forbid")

    by: str = Field(min_length=1)
    direction: Literal["asc", "desc"]
    tie_breaker: str | None = None


class ResolvedSampleFloor(BaseModel):
    """Normalized minimum sample floor."""

    model_config = ConfigDict(extra="forbid")

    metric_or_column: str = Field(min_length=1)
    operator: Literal["gte", "gt"]
    min_count: int = Field(gt=0)


class ScopeAssumption(BaseModel):
    """Explicitly disclosed default or derived assumption."""

    model_config = ConfigDict(extra="forbid")

    field: str = Field(min_length=1)
    source: Literal["catalog_default", "derived"]
    message: str = Field(min_length=1)


class PlanTaskDraft(BaseModel):
    """Provider-facing task proposal without backend runtime/authority fields."""

    model_config = ConfigDict(extra="forbid")

    description: str = Field(
        min_length=1,
        description="Concrete analytical subtask question or SQL objective.",
    )
    expected_output: str = Field(
        default="",
        description="Expected columns, metrics, and structure returned by this task.",
    )
    requirement_refs: list[str] = Field(
        default_factory=list,
        description="Requirement IDs from the bound scope addressed by this task.",
    )
    depends_on_indices: list[int] = Field(
        default_factory=list,
        description="0-based indices of prerequisite tasks in PlanDraft.tasks.",
    )


class PlanDraft(BaseModel):
    """Small provider-facing plan draft (goal, hypotheses, task proposals, requirement refs)."""

    model_config = ConfigDict(extra="forbid")

    goal: str = Field(min_length=1, description="Overall analytical goal.")
    hypotheses: list[str] = Field(
        default_factory=list,
        description="Testable analytical hypotheses grounded in the scope.",
    )
    tasks: list[PlanTaskDraft] = Field(
        default_factory=list,
        description="Ordered task proposals (bounded later by backend max_tasks).",
    )


class AnalysisRequirement(BaseModel):
    """Backend-managed objective contract tracked across plan, execution, and completion."""

    model_config = ConfigDict(extra="forbid")

    requirement_id: str = Field(min_length=1)
    objective_kind: str = Field(min_length=1)
    description: str = Field(min_length=1)
    metric_refs: list[str] = Field(default_factory=list)
    scope_refs: list[str] = Field(default_factory=list)
    evidence_status: Literal["missing", "unverifiable"] = "missing"
    notes: str | None = None


class SourceIdentity(BaseModel):
    """Backend-issued logical source identity and snapshot fingerprint (no physical paths or connection strings)."""

    model_config = ConfigDict(extra="forbid")

    source_id: str = Field(
        min_length=1,
        description="Opaque backend-issued logical source identifier (never contains physical paths or connection strings).",
    )
    source_kind: str = Field(
        min_length=1,
        description="Logical warehouse engine kind (e.g., 'duckdb', 'bigquery').",
    )
    connector_generation: int = Field(
        ge=1,
        description="Monotonic connector generation incremented on connector creation or reconnect.",
    )
    snapshot_fingerprint: str | None = Field(
        default=None,
        description="Consistent content+WAL fingerprint when source is stable; None when untrusted/unstable.",
    )
    is_trusted: bool = Field(
        description="True only when a consistent, stable snapshot fingerprint was obtained.",
    )
    untrusted_reason: str | None = Field(
        default=None,
        description="Explicit reason when source snapshot is untrusted or unstable.",
    )
    wal_present: bool = Field(
        default=False,
        description="Whether a DuckDB WAL sidecar file was observed alongside the database file.",
    )
    metric_catalog_versions: dict[str, str] = Field(
        default_factory=dict,
        description="Backend semantic metric catalog versions by metric_id.",
    )
    claims_transaction_isolation: bool = Field(
        default=False,
        description="Always False: source fingerprint does not claim cross-turn transaction isolation.",
    )
    claims_period_completeness: bool = Field(
        default=False,
        description="Always False: source fingerprint does not claim full-period completeness.",
    )


class AnalysisContext(BaseModel):
    """Backend-normalized scope contract for one analytical turn."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1] = 1
    context_id: str = Field(min_length=1)
    context_hash: str = Field(min_length=1)
    original_question: str = Field(min_length=1)
    metrics: list[ResolvedMetricRef] = Field(default_factory=list)
    period: ResolvedPeriod | None = None
    time_grain: Literal["month", "quarter", "year"] | None = None
    baseline: ResolvedBaseline | None = None
    date_role: str | None = None
    dimensions: list[str] = Field(default_factory=list)
    filters: list[ResolvedFilter] = Field(default_factory=list)
    sort: ResolvedSort | None = None
    top_n: int | None = None
    sample_floor: ResolvedSampleFloor | None = None
    requirements: list[AnalysisRequirement] = Field(default_factory=list)
    assumptions: list[ScopeAssumption] = Field(default_factory=list)
    field_provenance: dict[str, FieldProvenanceSource] = Field(default_factory=dict)
    reference_turn_id: str | None = None
    source_id: str | None = None
    source_snapshot: str | None = None
    source_generation: int | None = None
    source_trusted: bool | None = None
    source_untrusted_reason: str | None = None
    metric_catalog_versions: dict[str, str] = Field(default_factory=dict)
    dropped_reference_notice: str | None = None
    business_reference_date: date | None = None
    analytics_timezone: str = "UTC"
    provenance_sources: dict[str, str] = Field(default_factory=dict)
    baseline_policy_version: str | None = None
    baseline_calendar: str | None = None
    baseline_reason: str | None = None
    missing_sources: list[str] = Field(default_factory=list)
    response_type: Literal[
        "answer", "partial", "clarify", "insufficient_data"
    ] | None = None


class ContextResolution(BaseModel):
    """Deterministic backend outcome of resolving an AnalysisIntentDraft."""

    model_config = ConfigDict(extra="forbid")

    status: Literal[
        "resolved", "clarification_required", "unavailable", "invalid_draft"
    ]
    context: AnalysisContext | None = None
    missing_fields: list[str] = Field(default_factory=list)
    conflicting_fields: list[str] = Field(default_factory=list)
    validation_errors: list[str] = Field(default_factory=list)
    reuse_rejected_reason: str | None = None
    source_notice: str | None = None
    clarification_question: str | None = None
    unavailable_reason: Literal[
        "missing_source", "access_denied", "invalid_draft", "out_of_domain"
    ] | None = None
    missing_sources: list[str] = Field(default_factory=list)


# ==============================================================================
# 3. LIGHTWEIGHT INJECTED CATALOG CONTRACT (DECOUPLED FROM T1/T2 MODULES)
# ==============================================================================


@dataclass(frozen=True)
class CatalogMetricInfo:
    """Minimal metric metadata required by the pure T3 resolver."""

    metric_id: str
    version: str
    aliases: tuple[str, ...] = ()
    default_for_terms: tuple[str, ...] = ()
    default_source: str | None = None
    default_date_role: str = "not_applicable"
    allowed_date_roles: tuple[str, ...] = ("not_applicable",)
    unit_kind: str | None = None
    display_unit: str | None = None
    is_snapshot: bool = False
    required_tables: tuple[str, ...] = ()
    required_columns: tuple[str, ...] = ()


@dataclass(frozen=True)
class CatalogDimensionInfo:
    """Canonical dimension specification preserving entity role and join path."""

    dimension_id: str
    table: str
    column: str
    entity_role: str = ""
    join_path: tuple[str, ...] = ()
    aliases: tuple[str, ...] = ()
    filter_cues: tuple[str, ...] = ()


@dataclass(frozen=True)
class CatalogJoinEdge:
    """Canonical join relationship between two tables with required join key pairs."""

    from_table: str
    to_table: str
    join_keys: tuple[tuple[str, str], ...] = ()
    role: str = ""
    cardinality: str = ""


@dataclass(frozen=True)
class ResolverCatalog:
    """Pure schema & semantic lookup surface injected into resolve_analysis_intent."""

    tables: dict[str, frozenset[str]] = field(default_factory=dict)
    metrics: dict[str, CatalogMetricInfo] = field(default_factory=dict)
    date_roles: frozenset[str] = field(default_factory=frozenset)
    dimensions: dict[str, str] = field(default_factory=dict)
    dimension_specs: dict[str, CatalogDimensionInfo] = field(default_factory=dict)
    date_role_columns: dict[str, str] = field(default_factory=dict)
    join_edges: tuple[CatalogJoinEdge, ...] = ()
    categorical_values: dict[str, frozenset[str]] = field(default_factory=dict)
    categorical_aliases: dict[str, frozenset[str]] = field(default_factory=dict)


# ==============================================================================
# 4. G3 EXECUTION BUDGET & ATTEMPT LIFECYCLE CONTRACTS (BACKEND-OWNED)
# ==============================================================================

BudgetTerminalReason = Literal[
    "sql_budget_exhausted",
    "task_budget_exhausted",
    "active_time_exhausted",
    "retry_budget_exhausted",
    "cancelled",
    "cleanup_incomplete",
    "recovery_budget_unavailable",
    "binding_invalidated",
    "safety_policy_blocked",
    "technical_failure",
]
SQLAttemptKind = Literal["primary", "retry", "verification", "probe", "manual"]
SQLAttemptStatus = Literal[
    "reserved",
    "waiting_approval",
    "dispatched",
    "completed",
    "failed",
    "timed_out",
    "released",
    "rejected_before_dispatch",
]


class ExplainProbeRecord(BaseModel):
    """Telemetry record for an EXPLAIN / dry-run cost probe (separate from data SQL cap)."""

    model_config = ConfigDict(extra="forbid")

    probe_id: str = Field(min_length=1)
    task_id: str | None = None
    attempt_id: str | None = None
    sql_hash: str = Field(min_length=1)
    status: Literal["completed", "failed", "timed_out", "blocked_budget"]
    estimated_bytes: int | None = None
    estimated_rows: int | None = None
    estimate_source: str | None = None
    duration_ms: float = 0.0
    created_at_utc: str = Field(min_length=1)
    error_reason: str | None = None


class AnalysisSQLAttempt(BaseModel):
    """Single data-query reservation/dispatch lifecycle record inside AnalysisQueryBudget."""

    model_config = ConfigDict(extra="forbid")

    attempt_id: str = Field(min_length=1)
    plan_id: str | None = None
    task_id: str = Field(min_length=1)
    kind: SQLAttemptKind
    sql_hash: str = Field(min_length=1)
    status: SQLAttemptStatus = "reserved"
    approval_id: str | None = None
    dispatch_id: str | None = None
    reserved_at_utc: str = Field(min_length=1)
    dispatched_at_utc: str | None = None
    finished_at_utc: str | None = None
    duration_ms: float | None = None
    rejection_reason: str | None = None
    worker_state: Literal[
        "not_started", "running", "stopped", "cleanup_incomplete", "unknown"
    ] = "not_started"


class CancellationDiagnostic(BaseModel):
    """Explicit distinction between client stop-waiting, local worker stop, and remote unknown."""

    model_config = ConfigDict(extra="forbid")

    stage: str = Field(min_length=1)
    target: Literal["llm_provider", "sync_worker", "warehouse"]
    client_state: Literal["stopped_waiting", "completed"] = "stopped_waiting"
    local_worker_state: Literal[
        "stopped", "still_running_detached", "cleanup_incomplete", "not_applicable"
    ]
    remote_compute_state: Literal["remote_cancellation_unknown", "not_applicable"] = (
        "not_applicable"
    )
    connector_quarantined: bool = False
    detail: str | None = None
    recorded_at_utc: str = Field(min_length=1)


class BudgetBinding(BaseModel):
    """Bound context, source, role, policy, and approval invariants for a turn budget."""

    model_config = ConfigDict(extra="forbid")

    context_hash: str | None = None
    source_id: str | None = None
    source_snapshot: str | None = None
    source_generation: int | None = None
    role: str | None = None
    policy_max_bytes: int | None = None
    approved_sql_hash: str | None = None
    approval_id: str | None = None
    reserved_attempt_id: str | None = None
    checkpoint_version: int = Field(default=1, ge=1)


class AnalysisQueryBudget(BaseModel):
    """Backend-issued shared execution budget for one turn or manual SQL run."""

    model_config = ConfigDict(extra="forbid")

    budget_version: Literal[1] = 1
    execution_id: str = Field(min_length=1)
    execution_scope: Literal["chat_turn", "cli_turn", "standalone", "sql_run"] = (
        "chat_turn"
    )
    owner_user_id: str | None = None
    session_id: str = Field(min_length=1)
    turn_id: str | None = None
    sql_run_id: str | None = None

    max_tasks: int = Field(default=3, ge=1, le=3)
    max_sql_dispatches: int = Field(default=5, ge=1, le=5)
    max_active_seconds: float = Field(default=120.0, gt=0.0, le=120.0)
    max_retries_per_task: int = Field(default=3, ge=0, le=3)
    max_explain_probes: int = Field(default=16, ge=1, le=64)

    task_ids: list[str] = Field(default_factory=list)
    task_generation_counts: dict[str, int] = Field(default_factory=dict)
    task_retry_counts: dict[str, int] = Field(default_factory=dict)
    sql_dispatched_count: int = Field(default=0, ge=0)
    late_results_discarded: int = Field(default=0, ge=0)

    attempts: list[AnalysisSQLAttempt] = Field(default_factory=list)
    explain_probes: list[ExplainProbeRecord] = Field(default_factory=list)
    cancellation_events: list[CancellationDiagnostic] = Field(default_factory=list)

    elapsed_active_seconds: float = Field(default=0.0, ge=0.0)
    waiting_approval_seconds: float = Field(default=0.0, ge=0.0)
    is_paused_waiting_approval: bool = False
    paused_at_wall_epoch: float | None = None
    active_segment_process_id: str | None = None
    active_segment_started_mono: float | None = None

    binding: BudgetBinding = Field(default_factory=BudgetBinding)
    is_terminal: bool = False
    terminal_reason: BudgetTerminalReason | None = None
    terminal_detail: str | None = None
    stopped_reason: BudgetTerminalReason | None = None


# ==============================================================================
# 5. G4 VERIFICATION, VERIFIED FACT & COMPLETION CONTRACTS (BACKEND-OWNED)
# ==============================================================================

VerificationSeverity = Literal["info", "warning", "error"]
ProofLevel = Literal[
    "proven_match", "equivalent_match", "proven_contradiction", "unverifiable"
]
VerificationStage = Literal[
    "pre_execution", "post_execution", "reconciliation", "narrative", "completion"
]
ResponseType = Literal[
    "answer", "partial", "insufficient_data", "clarify", "blocked", "error"
]
RequirementVerdictStatus = Literal[
    "satisfied", "missing", "unverifiable", "contradicted"
]


class VerificationFinding(BaseModel):
    """Structured deterministic finding emitted during G4 pre/post verification."""

    model_config = ConfigDict(extra="forbid")

    code: str = Field(min_length=1)
    stage: VerificationStage
    severity: VerificationSeverity
    proof_level: ProofLevel
    message: str = Field(min_length=1)
    task_id: str | None = None
    attempt_id: str | None = None
    requirement_refs: list[str] = Field(default_factory=list)
    repair_hint: str | None = None
    details: dict[str, Any] = Field(default_factory=dict)


class VerifiedFact(BaseModel):
    """Backend-certified quantitative fact extracted or mathematically derived from executed rows."""

    model_config = ConfigDict(extra="forbid")

    fact_id: str = Field(min_length=1)
    metric_or_measure: str = Field(min_length=1)
    metric_version: str = "tpch-semantic-v1"
    canonical_value: str | None = None
    display_value: str
    numeric_type: Literal[
        "decimal", "integer", "ratio_percent", "float_approx", "text", "undefined"
    ]
    scale: int | None = None
    display_scale: int | None = None
    unit: Literal["currency", "count", "percent", "ratio", "quantity", "unknown"] = (
        "unknown"
    )
    currency: str | None = None
    is_undefined: bool = False
    undefined_reason: str | None = None
    normalized_scope: dict[str, Any] = Field(default_factory=dict)
    period_label: str | None = None
    entity_key: dict[str, Any] = Field(default_factory=dict)
    rank: int | None = None
    is_tied_rank: bool = False
    numerator: str | None = None
    denominator: str | None = None
    task_id: str
    attempt_id: str | None = None
    artifact_key: str
    sql_hash: str
    context_hash: str | None = None
    source_fingerprint: str | None = None
    verdict: Literal["verified", "unverifiable", "contradicted"] = "verified"
    proof_method: str = "direct_artifact"
    derivation_inputs: list[str] = Field(default_factory=list)


class ArtifactCoverageLineage(BaseModel):
    """Tracks lineage, full returned row count, model preview slice, and UI projection."""

    model_config = ConfigDict(extra="forbid")

    artifact_key: str
    task_id: str
    attempt_id: str | None = None
    sql_hash: str
    status: str
    lineage_valid: bool
    lineage_reason: str | None = None
    is_legacy_untyped: bool = False
    returned_row_count: int = 0
    model_preview_row_count: int = 0
    ui_projected_row_count: int = 0
    is_sql_limited: bool = False
    sql_limit_value: int | None = None
    is_truncated_at_cap: bool = False
    can_derive_total: bool = False
    rollup_blocked_reason: str | None = None
    complete_ranking_coverage: bool = False


class RequirementVerdictRecord(BaseModel):
    """Per-requirement completion verdict backed by evidence and verified fact refs."""

    model_config = ConfigDict(extra="forbid")

    requirement_id: str = Field(min_length=1)
    kind: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    required: bool = True
    verdict: RequirementVerdictStatus
    reason: str
    evidence_refs: list[str] = Field(default_factory=list)
    fact_refs: list[str] = Field(default_factory=list)


class PremiseCheckResult(BaseModel):
    """Deterministic validation of user premise against observed baseline vs focal facts."""

    model_config = ConfigDict(extra="forbid")

    has_user_premise: bool = False
    premise_claim: str | None = None
    expected_direction: Literal["up", "down", "flat"] | None = None
    observed_direction: Literal["up", "down", "flat", "unknown"] | None = None
    premise_confirmed: bool | None = None
    explanation: str | None = None
    baseline_fact_id: str | None = None
    focal_fact_id: str | None = None
    delta_fact_id: str | None = None


class AnalysisVerification(BaseModel):
    """Versioned G4 verification, fact provenance, and requirement completion ledger."""

    model_config = ConfigDict(extra="forbid")

    schema_version: Literal[1] = 1
    overall_verdict: Literal[
        "verified",
        "partial",
        "insufficient_data",
        "unverifiable",
        "contradicted",
        "no_data",
        "clarify",
        "blocked",
        "error",
    ] = "unverifiable"
    response_type: ResponseType = "partial"
    context_hash: str | None = None
    source_fingerprint: str | None = None
    planner_status: str | None = None
    planner_error: str | None = None
    findings: list[VerificationFinding] = Field(default_factory=list)
    artifact_lineage: list[ArtifactCoverageLineage] = Field(default_factory=list)
    facts: list[VerifiedFact] = Field(default_factory=list)
    requirement_verdicts: list[RequirementVerdictRecord] = Field(default_factory=list)
    premise_check: PremiseCheckResult | None = None
    totals_reconciled: bool | None = None
    contributions_reconciled: bool | None = None
    narrative_checked: bool = False
    narrative_repairs: list[str] = Field(default_factory=list)
    missing_sources: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    next_checks: list[str] = Field(default_factory=list)
    no_data_valid: bool = False
