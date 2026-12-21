import {
  AnalysisTask,
  CalloutArtifact,
  ChartArtifact,
  ColumnTypeMeta,
  KpiArtifact,
  QueryArtifact,
  QueryResponse,
  SavedAnalysisTurnResponse,
  TableArtifact,
  TraceEvent,
} from "@/types/api";

export interface EvidenceRefPayload {
  taskId?: string | null;
  factId?: string | null;
  artifactKey?: string | null;
  attemptId?: string | null;
  requirementId?: string | null;
  sqlHash?: string | null;
  evidenceRefs?: string[];
}

export interface NormalizedMetricRef {
  metricId: string;
  label: string;
  version: string | null;
  definitionSource: string | null;
  displayUnit: string | null;
  verificationStatus: "catalog_defined" | "unverified_expression" | null;
}

export interface NormalizedPeriod {
  kind: "range" | "all_available";
  start: string | null;
  endExclusive: string | null;
  grain: string | null;
}

export interface NormalizedBaseline {
  kind: string | null;
  source: string | null;
  start: string | null;
  endExclusive: string | null;
  grain: string | null;
}

export interface NormalizedFilter {
  column: string;
  operator: string;
  value: string | null;
  values: string[];
}

export interface NormalizedAssumption {
  field: string;
  source: string | null;
  message: string;
}

export interface NormalizedScope {
  isLegacy: boolean;
  contextHash: string | null;
  scopeKey: string;
  metrics: NormalizedMetricRef[];
  period: NormalizedPeriod | null;
  baseline: NormalizedBaseline | null;
  dateRole: string | null;
  dimensions: string[];
  filters: NormalizedFilter[];
  sort: { by: string; direction: string; tieBreaker: string | null } | null;
  topN: number | null;
  sampleFloor: { metricOrColumn: string; operator: string; minCount: number } | null;
  assumptions: NormalizedAssumption[];
  sourceId: string | null;
  sourceSnapshot: string | null;
  sourceTrusted: boolean | null;
  sourceUntrustedReason: string | null;
  businessReferenceDate: string | null;
  analyticsTimezone: string | null;
  droppedReferenceNotice: string | null;
  missingSources: string[];
  metricCatalogVersions: Record<string, string>;
}

export type NormalizedVerificationState =
  | "verified"
  | "partial"
  | "insufficient_data"
  | "unverifiable"
  | "contradicted"
  | "no_data"
  | "clarify"
  | "blocked"
  | "restricted"
  | "error"
  | "legacy";

export interface NormalizedRequirementVerdict {
  requirementId: string;
  kind: string;
  summary: string;
  required: boolean;
  verdict: "satisfied" | "missing" | "unverifiable" | "contradicted";
  reason: string;
  evidenceRefs: string[];
  factRefs: string[];
}

export interface NormalizedFinding {
  code: string;
  stage: string;
  severity: string;
  proofLevel: string;
  message: string;
  taskId: string | null;
  attemptId: string | null;
  requirementRefs: string[];
}

export interface NormalizedArtifactLineage {
  artifactKey: string;
  taskId: string;
  attemptId: string | null;
  sqlHash: string;
  status: string;
  lineageValid: boolean;
  lineageReason: string | null;
  returnedRowCount: number;
  uiProjectedRowCount: number;
  isSqlLimited: boolean;
  sqlLimitValue: number | null;
  isTruncatedAtCap: boolean;
}

export interface NormalizedPremiseCheck {
  hasUserPremise: boolean;
  premiseClaim: string | null;
  expectedDirection: string | null;
  observedDirection: string | null;
  premiseConfirmed: boolean | null;
  explanation: string | null;
  baselineFactId: string | null;
  focalFactId: string | null;
  deltaFactId: string | null;
}

export interface ScopedKpiEntityEntry {
  dimension: string;
  value: string;
}

export interface ScopedKpiItem {
  id: string;
  sourceKind: "verified_fact" | "kpi_artifact";
  title: string;
  entityEntries: ScopedKpiEntityEntry[];
  entityLabel: string | null;
  displayValue: string;
  canonicalValue: string | null;
  unit: string | null;
  currency: string | null;
  periodLabel: string | null;
  rank: number | null;
  isTiedRank: boolean;
  isUndefined: boolean;
  undefinedReason: string | null;
  numerator: string | null;
  denominator: string | null;
  deltaText: string | null;
  deltaDirection: "increase" | "decrease" | "neutral" | null;
  taskId: string | null;
  factId: string | null;
  artifactKey: string | null;
  sqlHash: string | null;
  attemptId: string | null;
}

export interface NormalizedVerification {
  state: NormalizedVerificationState;
  hasProof: boolean;
  isLegacy: boolean;
  isRestricted: boolean;
  projectionReason: string | null;
  satisfiedRequirements: NormalizedRequirementVerdict[];
  missingRequirements: NormalizedRequirementVerdict[];
  limitations: string[];
  missingSources: string[];
  nextChecks: string[];
  findings: NormalizedFinding[];
  artifactLineage: NormalizedArtifactLineage[];
  premiseCheck: NormalizedPremiseCheck | null;
  hasTruncation: boolean;
  primaryEvidenceRef: EvidenceRefPayload | null;
}

export interface SnapshotRenderModel {
  queryResponse: QueryResponse;
  directAnswer: string | null;
  detailedInsights: string[];
  kpis: ScopedKpiItem[];
  tables: TableArtifact[];
  charts: ChartArtifact[];
  callouts: CalloutArtifact[];
  queryArtifacts: QueryArtifact[];
  tasks: AnalysisTask[];
  traceEvents: TraceEvent[];
  legacySql: string | null;
  executedQueries: { task_id: string; sql: string }[];
  verificationRecord: Record<string, unknown> | null;
  analysisContextRecord: Record<string, unknown> | null;
  metadataRecord: Record<string, unknown> | null;
}

export function findQueryArtifactForEvidence(
  ref: EvidenceRefPayload,
  artifacts: QueryArtifact[]
): QueryArtifact | null {
  if (!ref.taskId || !ref.attemptId || !ref.sqlHash) return null;
  const matches = artifacts.filter((artifact) => {
    if (artifact.status !== "SUCCESS" || artifact.task_id !== ref.taskId) return false;
    if (artifact.attempt_id !== ref.attemptId || artifact.sql_hash !== ref.sqlHash) return false;
    if (ref.artifactKey) {
      const attemptKey = artifact.attempt_id
        ? `${artifact.task_id}:${artifact.attempt_id}`
        : null;
      if (artifact.artifact_id !== ref.artifactKey && attemptKey !== ref.artifactKey) return false;
    }
    return true;
  });
  return matches.length === 1 ? matches[0] : null;
}

const VALID_VERDICTS = new Set<NormalizedVerificationState>([
  "verified",
  "partial",
  "insufficient_data",
  "unverifiable",
  "contradicted",
  "no_data",
  "clarify",
  "blocked",
  "error",
]);

export function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function readString(value: unknown): string | null {
  if (typeof value !== "string") return null;
  const trimmed = value.trim();
  return trimmed.length > 0 ? trimmed : null;
}

function readRawString(value: unknown): string | null {
  return typeof value === "string" && value.length > 0 ? value : null;
}

function readBoolean(value: unknown): boolean | null {
  return typeof value === "boolean" ? value : null;
}

function readNumber(value: unknown): number | null {
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function readStringArray(value: unknown): string[] {
  if (!Array.isArray(value)) return [];
  const result: string[] = [];
  for (const item of value) {
    if (typeof item === "string") {
      const trimmed = item.trim();
      if (trimmed.length > 0) result.push(trimmed);
    }
  }
  return result;
}

function readStringMap(value: unknown): Record<string, string> {
  if (!isRecord(value)) return {};
  const map: Record<string, string> = {};
  for (const [key, item] of Object.entries(value)) {
    if (typeof item === "string") {
      map[key] = item;
    }
  }
  return map;
}

export function formatIsoDateTime(value: string | null | undefined, locale: string): string | null {
  if (!value) return null;
  const parsed = new Date(value);
  if (Number.isNaN(parsed.getTime())) return value;
  try {
    return new Intl.DateTimeFormat(locale, {
      dateStyle: "medium",
      timeStyle: "short",
    }).format(parsed);
  } catch {
    return value;
  }
}

export function normalizeAnalysisScope(
  analysisContext: Record<string, unknown> | null | undefined,
  responseMetadata?: Record<string, unknown> | null
): NormalizedScope {
  const ctx = isRecord(analysisContext) && Object.keys(analysisContext).length > 0 ? analysisContext : null;

  const metaSource = isRecord(responseMetadata) ? responseMetadata : null;

  if (!ctx) {
    return {
      isLegacy: true,
      contextHash: null,
      scopeKey: "legacy:unscoped",
      metrics: [],
      period: null,
      baseline: null,
      dateRole: null,
      dimensions: [],
      filters: [],
      sort: null,
      topN: null,
      sampleFloor: null,
      assumptions: [],
      sourceId: readString(metaSource?.source_id),
      sourceSnapshot: readString(metaSource?.source_snapshot),
      sourceTrusted: readBoolean(metaSource?.source_trusted),
      sourceUntrustedReason: readString(metaSource?.source_untrusted_reason),
      businessReferenceDate: readString(metaSource?.business_reference_date),
      analyticsTimezone: readString(metaSource?.analytics_timezone),
      droppedReferenceNotice: null,
      missingSources: [],
      metricCatalogVersions: {},
    };
  }

  const metrics: NormalizedMetricRef[] = [];
  if (Array.isArray(ctx.metrics)) {
    for (const item of ctx.metrics) {
      if (!isRecord(item)) continue;
      const metricId = readString(item.metric_id);
      if (!metricId) continue;
      const rawStatus = readString(item.verification_status);
      const verificationStatus =
        rawStatus === "catalog_defined" || rawStatus === "unverified_expression" ? rawStatus : null;
      metrics.push({
        metricId,
        label: readString(item.label) ?? metricId,
        version: readString(item.version),
        definitionSource: readString(item.definition_source),
        displayUnit: readString(item.display_unit) ?? readString(item.unit_kind),
        verificationStatus,
      });
    }
  }

  let period: NormalizedPeriod | null = null;
  if (isRecord(ctx.period)) {
    const kind = ctx.period.kind === "all_available" ? "all_available" : "range";
    period = {
      kind,
      start: readString(ctx.period.start),
      endExclusive: readString(ctx.period.end_exclusive),
      grain: readString(ctx.period.grain),
    };
  }

  let baseline: NormalizedBaseline | null = null;
  if (isRecord(ctx.baseline)) {
    baseline = {
      kind: readString(ctx.baseline.kind),
      source: readString(ctx.baseline.source),
      start: readString(ctx.baseline.start),
      endExclusive: readString(ctx.baseline.end_exclusive),
      grain: readString(ctx.baseline.grain),
    };
  }

  const filters: NormalizedFilter[] = [];
  if (Array.isArray(ctx.filters)) {
    for (const item of ctx.filters) {
      if (!isRecord(item)) continue;
      const column = readString(item.column);
      const operator = readString(item.operator);
      if (!column || !operator) continue;
      filters.push({
        column,
        operator,
        value: readRawString(item.value),
        values: readStringArray(item.values),
      });
    }
  }

  let sort: NormalizedScope["sort"] = null;
  if (isRecord(ctx.sort)) {
    const by = readString(ctx.sort.by);
    const direction = readString(ctx.sort.direction);
    if (by && direction) {
      sort = { by, direction, tieBreaker: readString(ctx.sort.tie_breaker) };
    }
  }

  let sampleFloor: NormalizedScope["sampleFloor"] = null;
  if (isRecord(ctx.sample_floor)) {
    const metricOrColumn = readString(ctx.sample_floor.metric_or_column);
    const operator = readString(ctx.sample_floor.operator);
    const minCount = readNumber(ctx.sample_floor.min_count);
    if (metricOrColumn && operator && minCount !== null) {
      sampleFloor = { metricOrColumn, operator, minCount };
    }
  }

  const assumptions: NormalizedAssumption[] = [];
  if (Array.isArray(ctx.assumptions)) {
    for (const item of ctx.assumptions) {
      if (!isRecord(item)) continue;
      const message = readString(item.message);
      const field = readString(item.field);
      if (!message || !field) continue;
      assumptions.push({
        field,
        source: readString(item.source),
        message,
      });
    }
  }

  const dimensions = readStringArray(ctx.dimensions);
  const dateRole = readString(ctx.date_role);
  const sourceId = readString(ctx.source_id);
  const contextHash = readString(ctx.context_hash);

  const scopeKey =
    contextHash ??
    JSON.stringify({
      metrics: metrics.map((m) => `${m.metricId}:${m.version ?? ""}`),
      period,
      baseline,
      dateRole,
      dimensions,
      filters,
      sourceId,
    });

  return {
    isLegacy: false,
    contextHash,
    scopeKey,
    metrics,
    period,
    baseline,
    dateRole,
    dimensions,
    filters,
    sort,
    topN: readNumber(ctx.top_n),
    sampleFloor,
    assumptions,
    sourceId,
    sourceSnapshot: readString(ctx.source_snapshot),
    sourceTrusted: readBoolean(ctx.source_trusted),
    sourceUntrustedReason: readString(ctx.source_untrusted_reason),
    businessReferenceDate: readString(ctx.business_reference_date),
    analyticsTimezone: readString(ctx.analytics_timezone),
    droppedReferenceNotice: readString(ctx.dropped_reference_notice),
    missingSources: readStringArray(ctx.missing_sources),
    metricCatalogVersions: readStringMap(ctx.metric_catalog_versions),
  };
}

export function normalizeVerification(input: {
  verification?: Record<string, unknown> | null;
  responseStatus?: string | null;
  responseType?: string | null;
  isPartial?: boolean | null;
  restricted?: boolean;
  metadata?: Record<string, unknown> | null;
  fallbackError?: string | null;
  executedQueries?: { task_id: string; sql: string }[];
}): NormalizedVerification {
  const meta = isRecord(input.metadata) ? input.metadata : null;
  const projectionRestricted = Boolean(input.restricted) || meta?.projection_restricted === true;
  const projectionReason = readString(meta?.projection_reason);
  const rawStatus = readString(input.responseStatus)?.toUpperCase() ?? null;
  const rawType = readString(input.responseType)?.toLowerCase() ?? null;
  const ver = isRecord(input.verification) ? input.verification : null;

  let state: NormalizedVerificationState;
  if (projectionRestricted) {
    state = "restricted";
  } else if (rawType === "blocked" || rawStatus === "SECURITY_BLOCKED") {
    state = "blocked";
  } else {
    const rawOverall = readString(ver?.overall_verdict);
    if (rawOverall && VALID_VERDICTS.has(rawOverall as NormalizedVerificationState)) {
      state = rawOverall as NormalizedVerificationState;
    } else if (rawType === "insufficient_data") {
      state = "insufficient_data";
    } else if (rawType === "partial" || rawStatus === "PARTIAL" || input.isPartial === true) {
      state = "partial";
    } else if (rawType === "clarify" || rawStatus === "CLARIFICATION_REQUIRED") {
      state = "clarify";
    } else if (rawType === "error" || rawStatus === "ERROR" || Boolean(readString(input.fallbackError))) {
      state = "error";
    } else {
      state = "legacy";
    }
  }

  if (state === "restricted") {
    return {
      state: "restricted",
      hasProof: false,
      isLegacy: false,
      isRestricted: true,
      projectionReason,
      satisfiedRequirements: [],
      missingRequirements: [],
      limitations: [],
      missingSources: [],
      nextChecks: [],
      findings: [],
      artifactLineage: [],
      premiseCheck: null,
      hasTruncation: false,
      primaryEvidenceRef: null,
    };
  }

  const satisfiedRequirements: NormalizedRequirementVerdict[] = [];
  const missingRequirements: NormalizedRequirementVerdict[] = [];

  if (Array.isArray(ver?.requirement_verdicts)) {
    for (const item of ver.requirement_verdicts) {
      if (!isRecord(item)) continue;
      const requirementId = readString(item.requirement_id);
      const summary = readString(item.summary);
      const verdict = readString(item.verdict);
      if (!requirementId || !summary) continue;
      const normalizedVerdict: NormalizedRequirementVerdict["verdict"] =
        verdict === "satisfied" ||
        verdict === "missing" ||
        verdict === "unverifiable" ||
        verdict === "contradicted"
          ? verdict
          : "unverifiable";
      const record: NormalizedRequirementVerdict = {
        requirementId,
        kind: readString(item.kind) ?? "requirement",
        summary,
        required: item.required !== false,
        verdict: normalizedVerdict,
        reason: readString(item.reason) ?? "",
        evidenceRefs: readStringArray(item.evidence_refs),
        factRefs: readStringArray(item.fact_refs),
      };
      if (normalizedVerdict === "satisfied") {
        satisfiedRequirements.push(record);
      } else {
        missingRequirements.push(record);
      }
    }
  }

  const findings: NormalizedFinding[] = [];
  if (Array.isArray(ver?.findings)) {
    for (const item of ver.findings) {
      if (!isRecord(item)) continue;
      const code = readString(item.code);
      const message = readString(item.message);
      if (!code || !message) continue;
      findings.push({
        code,
        stage: readString(item.stage) ?? "unknown",
        severity: readString(item.severity) ?? "info",
        proofLevel: readString(item.proof_level) ?? "none",
        message,
        taskId: readString(item.task_id),
        attemptId: readString(item.attempt_id),
        requirementRefs: readStringArray(item.requirement_refs),
      });
    }
  }

  const artifactLineage: NormalizedArtifactLineage[] = [];
  if (Array.isArray(ver?.artifact_lineage)) {
    for (const item of ver.artifact_lineage) {
      if (!isRecord(item)) continue;
      const artifactKey = readString(item.artifact_key);
      const taskId = readString(item.task_id);
      const sqlHash = readString(item.sql_hash);
      if (!artifactKey || !taskId || !sqlHash) continue;
      artifactLineage.push({
        artifactKey,
        taskId,
        attemptId: readString(item.attempt_id),
        sqlHash,
        status: readString(item.status) ?? "UNKNOWN",
        lineageValid: item.lineage_valid === true,
        lineageReason: readString(item.lineage_reason),
        returnedRowCount: readNumber(item.returned_row_count) ?? 0,
        uiProjectedRowCount: readNumber(item.ui_projected_row_count) ?? readNumber(item.returned_row_count) ?? 0,
        isSqlLimited: item.is_sql_limited === true,
        sqlLimitValue: readNumber(item.sql_limit_value),
        isTruncatedAtCap: item.is_truncated_at_cap === true,
      });
    }
  }

  let premiseCheck: NormalizedPremiseCheck | null = null;
  if (isRecord(ver?.premise_check) && ver.premise_check.has_user_premise === true) {
    premiseCheck = {
      hasUserPremise: true,
      premiseClaim: readString(ver.premise_check.premise_claim),
      expectedDirection: readString(ver.premise_check.expected_direction),
      observedDirection: readString(ver.premise_check.observed_direction),
      premiseConfirmed: readBoolean(ver.premise_check.premise_confirmed),
      explanation: readString(ver.premise_check.explanation),
      baselineFactId: readString(ver.premise_check.baseline_fact_id),
      focalFactId: readString(ver.premise_check.focal_fact_id),
      deltaFactId: readString(ver.premise_check.delta_fact_id),
    };
  }

  const limitations = readStringArray(ver?.limitations);
  const missingSources = readStringArray(ver?.missing_sources);
  const nextChecks = readStringArray(ver?.next_checks);
  const hasTruncation = artifactLineage.some(
    (entry) => entry.isTruncatedAtCap || entry.uiProjectedRowCount < entry.returnedRowCount
  );

  let primaryEvidenceRef: EvidenceRefPayload | null = null;
  if (Array.isArray(ver?.facts)) {
    for (const fact of ver.facts) {
      if (!isRecord(fact)) continue;
      if (readString(fact.verdict)?.toLowerCase() !== "verified") continue;
      const taskId = readString(fact.task_id);
      const factId = readString(fact.fact_id);
      const factArtifactKey = readString(fact.artifact_key);
      const attemptId = readString(fact.attempt_id);
      const sqlHash = readString(fact.sql_hash);
      if (!taskId || !attemptId || !sqlHash) continue;

      const lineage = artifactLineage.find((item) =>
        item.taskId === taskId
        && item.attemptId === attemptId
        && item.sqlHash === sqlHash
        && (!factArtifactKey || item.artifactKey === factArtifactKey)
        && item.status.toUpperCase() === "SUCCESS"
        && item.lineageValid
      );
      if (!lineage) continue;

      primaryEvidenceRef = {
        taskId,
        factId,
        artifactKey: factArtifactKey ?? lineage.artifactKey,
        attemptId,
        sqlHash,
      };
      break;
    }
  }

  return {
    state,
    hasProof: state === "verified",
    isLegacy: state === "legacy",
    isRestricted: false,
    projectionReason,
    satisfiedRequirements,
    missingRequirements,
    limitations,
    missingSources,
    nextChecks,
    findings,
    artifactLineage,
    premiseCheck,
    hasTruncation,
    primaryEvidenceRef,
  };
}

function getVerificationRecord(
  response: SavedAnalysisTurnResponse | null | undefined
): Record<string, unknown> | null {
  if (!response) return null;
  if (isRecord(response.verification)) return response.verification;
  if (isRecord(response.response_package) && isRecord(response.response_package.verification)) {
    return response.response_package.verification;
  }
  return null;
}

function formatKpiArtifactValue(value: unknown): string | null {
  if (typeof value === "string") return value;
  if (typeof value === "number" && Number.isFinite(value)) return String(value);
  return null;
}

function formatDeltaText(delta: number | null, deltaType: string | null): string | null {
  if (delta === null) return null;
  if (delta > 0) return `+${delta}%`;
  if (delta < 0) return `${delta}%`;
  if (deltaType === "neutral") return "0%";
  return `${delta}%`;
}

function extractEntityEntries(rawEntityKey: unknown): ScopedKpiEntityEntry[] {
  if (!isRecord(rawEntityKey)) return [];
  const entries: ScopedKpiEntityEntry[] = [];
  for (const dimension of Object.keys(rawEntityKey).sort()) {
    const rawVal = rawEntityKey[dimension];
    let formatted: string | null = null;
    if (typeof rawVal === "string") {
      const trimmed = rawVal.trim();
      if (trimmed.length > 0) formatted = trimmed;
    } else if (typeof rawVal === "number" && Number.isFinite(rawVal)) {
      formatted = String(rawVal);
    } else if (typeof rawVal === "boolean") {
      formatted = String(rawVal);
    }
    if (formatted !== null) {
      entries.push({ dimension, value: formatted });
    }
  }
  return entries;
}

function formatEntityLabel(entries: ScopedKpiEntityEntry[]): string | null {
  if (entries.length === 0) return null;
  if (entries.length === 1) return entries[0].value;
  return entries.map((entry) => `${entry.dimension}: ${entry.value}`).join(" · ");
}

export function extractScopedKpis(
  response: SavedAnalysisTurnResponse | null | undefined
): ScopedKpiItem[] {
  if (!response) return [];
  const verification = getVerificationRecord(response);
  const items: ScopedKpiItem[] = [];
  const seenIds = new Set<string>();

  if (verification && Array.isArray(verification.facts)) {
    const facts: unknown[] = verification.facts;
    for (const rawFact of facts) {
      if (!isRecord(rawFact)) continue;
      if (rawFact.verdict !== "verified") continue;
      const isUndefined = rawFact.is_undefined === true;
      const displayValue = readRawString(rawFact.display_value);
      const canonicalValue = readRawString(rawFact.canonical_value);
      if (!isUndefined && displayValue === null && canonicalValue === null) continue;

      const metricOrMeasure = readString(rawFact.metric_or_measure) ?? "Metric";
      const rawFactId = readString(rawFact.fact_id);
      const rawTaskId = readString(rawFact.task_id);
      const baseId = rawFactId ?? `fact:${rawTaskId ?? "unknown"}:${items.length}`;
      const uniqueId = seenIds.has(baseId) ? `${baseId}:${items.length}` : baseId;
      seenIds.add(uniqueId);

      const entityEntries = extractEntityEntries(rawFact.entity_key);
      const provenanceKeys = ["task_id", "attempt_id", "artifact_key", "sql_hash", "context_hash", "source_fingerprint"];
      const hasProvenance = provenanceKeys.every(key => readString(rawFact[key]) !== null);
      const sameProvenance = (other: Record<string, unknown>) =>
        hasProvenance && provenanceKeys.every(key => other[key] === rawFact[key]);
      const lineage = Array.isArray(verification.artifact_lineage)
        ? verification.artifact_lineage.filter((item: unknown) =>
            isRecord(item) && item.lineage_valid === true && item.status === "SUCCESS" &&
            ["task_id", "attempt_id", "artifact_key", "sql_hash"].every(
              key => readString(rawFact[key]) !== null && item[key] === rawFact[key]
            ))
        : [];
      const linkedDelta = verification.facts.filter((candidate: unknown) => {
        if (!isRecord(candidate) || candidate.verdict !== "verified" ||
            candidate.metric_or_measure !== "total_delta" || !sameProvenance(candidate) ||
            rawFact.metric_or_measure !== "focal_total" || !rawFactId || lineage.length !== 1 ||
            !Array.isArray(candidate.derivation_inputs) || candidate.derivation_inputs.length !== 2 ||
            new Set(candidate.derivation_inputs).size !== 2 ||
            !candidate.derivation_inputs.includes(rawFactId)) return false;
        const inputs = candidate.derivation_inputs.map((id: unknown) =>
          facts.filter((fact: unknown) => isRecord(fact) && fact.fact_id === id));
        return inputs.every((matches: unknown[]) => matches.length === 1 && isRecord(matches[0]) &&
          matches[0].verdict === "verified" && sameProvenance(matches[0])) &&
          inputs.some((matches: unknown[]) => isRecord(matches[0]) && matches[0].metric_or_measure === "baseline_total") &&
          inputs.some((matches: unknown[]) => isRecord(matches[0]) && matches[0].metric_or_measure === "focal_total");
      });
      const delta = linkedDelta.length === 1 && isRecord(linkedDelta[0]) ? linkedDelta[0] : null;
      const deltaValue = delta ? readRawString(delta.canonical_value) : null;
      const deltaDisplay = delta ? readRawString(delta.display_value) : null;
      const deltaNumber = deltaValue === null ? null : Number(deltaValue);
      items.push({
        id: uniqueId,
        sourceKind: "verified_fact",
        title: metricOrMeasure,
        entityEntries,
        entityLabel: formatEntityLabel(entityEntries),
        displayValue: displayValue ?? canonicalValue ?? "—",
        canonicalValue,
        unit: readString(rawFact.unit),
        currency: readString(rawFact.currency),
        periodLabel: readString(rawFact.period_label),
        rank: readNumber(rawFact.rank),
        isTiedRank: rawFact.is_tied_rank === true,
        isUndefined,
        undefinedReason: readString(rawFact.undefined_reason),
        numerator: readRawString(rawFact.numerator),
        denominator: readRawString(rawFact.denominator),
        deltaText: deltaDisplay && deltaNumber !== null && Number.isFinite(deltaNumber)
          ? (deltaNumber > 0 && !deltaDisplay.startsWith("+") ? "+" : "") + deltaDisplay : null,
        deltaDirection: deltaNumber === null ? null : deltaNumber > 0 ? "increase" : deltaNumber < 0 ? "decrease" : "neutral",
        taskId: rawTaskId,
        factId: rawFactId,
        artifactKey: readString(rawFact.artifact_key),
        sqlHash: readString(rawFact.sql_hash),
        attemptId: readString(rawFact.attempt_id),
      });
    }
  }

  if (items.length > 0) {
    return items;
  }

  const packageArtifacts =
    isRecord(response.response_package) && Array.isArray(response.response_package.artifacts)
      ? response.response_package.artifacts
      : [];
  const legacyOutputArtifacts = Array.isArray(response.output_artifacts)
    ? response.output_artifacts
    : [];

  const appendKpiArtifacts = (artifacts: unknown[]) => {
    for (const rawArtifact of artifacts) {
      if (!isRecord(rawArtifact) || rawArtifact.type !== "kpi") continue;
      const rawVal = formatKpiArtifactValue(rawArtifact.value);
      if (rawVal === null) continue;
      const delta = readNumber(rawArtifact.delta);
      const rawDeltaType = readString(rawArtifact.delta_type);
      const deltaDirection: ScopedKpiItem["deltaDirection"] =
        rawDeltaType === "increase" || rawDeltaType === "decrease" || rawDeltaType === "neutral"
          ? rawDeltaType
          : delta !== null
            ? delta > 0
              ? "increase"
              : delta < 0
                ? "decrease"
                : "neutral"
            : null;

      const title = readString(rawArtifact.title) ?? "KPI";
      const rawFactId = readString(rawArtifact.fact_id);
      const rawTaskId = readString(rawArtifact.task_id);
      const uniqueId = `kpi:${rawFactId ?? rawTaskId ?? "unassigned"}:${title}:${items.length}`;

      items.push({
        id: uniqueId,
        sourceKind: "kpi_artifact",
        title,
        entityEntries: [],
        entityLabel: null,
        displayValue: rawVal,
        canonicalValue: typeof rawArtifact.value === "string" ? rawArtifact.value : null,
        unit: readString(rawArtifact.unit),
        currency: null,
        periodLabel: null,
        rank: null,
        isTiedRank: false,
        isUndefined: false,
        undefinedReason: null,
        numerator: null,
        denominator: null,
        deltaText: formatDeltaText(delta, rawDeltaType),
        deltaDirection,
        taskId: rawTaskId,
        factId: rawFactId,
        artifactKey: null,
        sqlHash: null,
        attemptId: null,
      });
    }
  };

  // Prefer response_package.artifacts; only fall back to output_artifacts if package yielded no KPIs
  // because response_assembler mirrors package artifacts into output_artifacts for legacy clients.
  appendKpiArtifacts(packageArtifacts);
  if (items.length === 0) {
    appendKpiArtifacts(legacyOutputArtifacts);
  }

  return items;
}

function parseColumnTypes(value: unknown): Record<string, ColumnTypeMeta> | null {
  if (!isRecord(value)) return null;
  const parsed: Record<string, ColumnTypeMeta> = {};
  for (const [col, meta] of Object.entries(value)) {
    if (!isRecord(meta)) continue;
    const type = readString(meta.type);
    if (!type) continue;
    parsed[col] = {
      type,
      precision: readNumber(meta.precision) ?? undefined,
      scale: readNumber(meta.scale) ?? undefined,
      raw_type: readString(meta.raw_type) ?? undefined,
    };
  }
  return Object.keys(parsed).length > 0 ? parsed : null;
}

function parseTableArtifact(raw: unknown, fallbackTitle: string): TableArtifact | null {
  if (!isRecord(raw) || raw.type !== "table") return null;
  const columns = readStringArray(raw.columns);
  const rawRows = Array.isArray(raw.rows) ? raw.rows.filter(isRecord) : [];
  if (columns.length === 0 && rawRows.length > 0) {
    columns.push(...Object.keys(rawRows[0]));
  }
  return {
    type: "table",
    task_id: readString(raw.task_id),
    title: readString(raw.title) ?? fallbackTitle,
    columns,
    rows: rawRows,
    total_row_count: readNumber(raw.total_row_count) ?? undefined,
    data_schema_version: readNumber(raw.data_schema_version),
    data_encoding: readString(raw.data_encoding),
    column_types: parseColumnTypes(raw.column_types),
  };
}

function parseChartArtifact(raw: unknown, fallbackTitle: string): ChartArtifact | null {
  if (!isRecord(raw) || raw.type !== "chart") return null;
  const chartTypeRaw = readString(raw.chart_type);
  const chartType: ChartArtifact["chart_type"] =
    chartTypeRaw === "bar" ||
    chartTypeRaw === "line" ||
    chartTypeRaw === "area" ||
    chartTypeRaw === "pie" ||
    chartTypeRaw === "composed"
      ? chartTypeRaw
      : "bar";
  const xKey = readString(raw.x_key);
  const yKeys = readStringArray(raw.y_keys);
  const data = Array.isArray(raw.data) ? raw.data.filter(isRecord) : [];
  if (!xKey || yKeys.length === 0) return null;
  return {
    type: "chart",
    task_id: readString(raw.task_id),
    chart_type: chartType,
    title: readString(raw.title) ?? fallbackTitle,
    x_key: xKey,
    y_keys: yKeys,
    series_labels: isRecord(raw.series_labels) ? readStringMap(raw.series_labels) : undefined,
    data,
  };
}

function parseCalloutArtifact(raw: unknown): CalloutArtifact | null {
  if (!isRecord(raw) || raw.type !== "callout") return null;
  const message = readString(raw.message);
  if (!message) return null;
  const variantRaw = readString(raw.variant);
  const variant: CalloutArtifact["variant"] =
    variantRaw === "info" ||
    variantRaw === "warning" ||
    variantRaw === "error" ||
    variantRaw === "no_data"
      ? variantRaw
      : "info";
  return {
    type: "callout",
    variant,
    message,
  };
}

function parseQueryArtifact(raw: unknown, idx: number): QueryArtifact | null {
  if (!isRecord(raw)) return null;
  const sql = readString(raw.sql);
  if (!sql) return null;
  const rows = Array.isArray(raw.data) ? raw.data.filter(isRecord) : undefined;
  return {
    artifact_id: readString(raw.artifact_id) ?? `artifact-${idx}`,
    task_id: readString(raw.task_id) ?? `task-${idx}`,
    sql,
    dialect: readString(raw.dialect) ?? "duckdb",
    explanation: readString(raw.explanation) ?? undefined,
    tables_used: readStringArray(raw.tables_used),
    columns_used: readStringArray(raw.columns_used),
    status: readString(raw.status) ?? "SUCCESS",
      attempt_id: readString(raw.attempt_id),
      sql_hash: readString(raw.sql_hash),
    data: rows,
    columns: Array.isArray(raw.columns) ? readStringArray(raw.columns) : undefined,
    data_schema_version: readNumber(raw.data_schema_version),
    data_encoding: readString(raw.data_encoding),
    column_types: parseColumnTypes(raw.column_types),
    row_count: readNumber(raw.row_count) ?? undefined,
    execution_time_ms: readNumber(raw.execution_time_ms) ?? undefined,
    error_message: readString(raw.error_message) ?? undefined,
  };
}

function parseAnalysisTask(raw: unknown, idx: number): AnalysisTask | null {
  if (!isRecord(raw)) return null;
  const taskId = readString(raw.task_id) ?? `task-${idx}`;
  const description = readString(raw.description) ?? taskId;
  return {
    task_id: taskId,
    description,
    status: readString(raw.status) ?? "COMPLETED",
    query_artifact: parseQueryArtifact(raw.query_artifact, idx) ?? undefined,
    retry_count: readNumber(raw.retry_count) ?? undefined,
    skip_reason: readString(raw.skip_reason),
    execution_status: readString(raw.execution_status),
  };
}

function parseTraceEvent(raw: unknown, idx: number): TraceEvent | null {
  if (!isRecord(raw)) return null;
  const message = readString(raw.message);
  if (!message) return null;
  const rawStatus = readString(raw.status);
  const status: TraceEvent["status"] =
    rawStatus === "running" ||
    rawStatus === "completed" ||
    rawStatus === "retrying" ||
    rawStatus === "waiting" ||
    rawStatus === "blocked" ||
    rawStatus === "failed" ||
    rawStatus === "skipped"
      ? rawStatus
      : "completed";
  return {
    event_id: readNumber(raw.event_id) ?? idx + 1,
    stage: readString(raw.stage) ?? "trace",
    status,
    message,
    task_id: readString(raw.task_id),
    task_description: readString(raw.task_description),
    attempt: readNumber(raw.attempt),
    max_attempts: readNumber(raw.max_attempts),
    duration_ms: readNumber(raw.duration_ms),
    created_at: readString(raw.created_at) ?? "",
    terminal: readBoolean(raw.terminal) ?? undefined,
  };
}

export function buildSnapshotRenderModel(
  response: SavedAnalysisTurnResponse | null | undefined,
  fallbackTitle: string
): SnapshotRenderModel {
  const pkg = isRecord(response?.response_package) ? response.response_package : null;
  const pkgArtifacts = Array.isArray(pkg?.artifacts) ? pkg.artifacts : [];
  const outArtifacts = Array.isArray(response?.output_artifacts) ? response.output_artifacts : [];

  const tables: TableArtifact[] = [];
  const charts: ChartArtifact[] = [];
  const callouts: CalloutArtifact[] = [];

  const packageHasCanonicalArtifacts = pkgArtifacts.some(
    (item) => isRecord(item) && ["table", "chart", "callout"].includes(String(item.type))
  );
  const presentationArtifacts = packageHasCanonicalArtifacts ? pkgArtifacts : outArtifacts;
  for (const item of presentationArtifacts) {
    const parsedTable = parseTableArtifact(item, fallbackTitle);
    if (parsedTable) {
      if (!tables.some((t) => t.task_id && t.task_id === parsedTable.task_id && t.title === parsedTable.title)) {
        tables.push(parsedTable);
      }
      continue;
    }
    const parsedChart = parseChartArtifact(item, fallbackTitle);
    if (parsedChart) {
      if (!charts.some((c) => c.task_id && c.task_id === parsedChart.task_id && c.title === parsedChart.title)) {
        charts.push(parsedChart);
      }
      continue;
    }
    const parsedCallout = parseCalloutArtifact(item);
    if (parsedCallout) {
      callouts.push(parsedCallout);
    }
  }

  const queryArtifacts: QueryArtifact[] = [];
  if (Array.isArray(response?.artifacts)) {
    response.artifacts.forEach((raw, idx) => {
      const parsed = parseQueryArtifact(raw, idx);
      if (parsed) queryArtifacts.push(parsed);
    });
  }

  const tasks: AnalysisTask[] = [];
  if (Array.isArray(response?.tasks)) {
    response.tasks.forEach((raw, idx) => {
      const parsed = parseAnalysisTask(raw, idx);
      if (parsed) tasks.push(parsed);
    });
  }

  for (const qa of queryArtifacts) {
    if (qa.status !== "SUCCESS" || !qa.data || !qa.columns) continue;
    if (tables.some((table) => table.task_id === qa.task_id)) continue;
    const taskTitle = tasks.find((task) => task.task_id === qa.task_id)?.description ?? fallbackTitle;
    tables.push({
      type: "table",
      task_id: qa.task_id,
      title: taskTitle,
      columns: qa.columns,
      rows: qa.data,
      total_row_count: qa.row_count,
      data_schema_version: qa.data_schema_version,
      data_encoding: qa.data_encoding,
      column_types: qa.column_types,
    });
  }

  const topRows = Array.isArray(response?.data) ? response.data.filter(isRecord) : [];
  const topCols = Array.isArray(response?.columns) ? readStringArray(response.columns) : [];
  if (tables.length === 0 && (topRows.length > 0 || topCols.length > 0)) {
    const resolvedCols = topCols.length > 0 ? topCols : Object.keys(topRows[0] ?? {});
    if (resolvedCols.length > 0) {
      tables.push({
        type: "table",
        title: fallbackTitle,
        columns: resolvedCols,
        rows: topRows,
        data_schema_version: response?.data_schema_version ?? undefined,
        data_encoding: response?.data_encoding ?? undefined,
        column_types: response?.column_types ?? undefined,
      });
    }
  }

  const executedQueries: { task_id: string; sql: string }[] = [];
  if (Array.isArray(pkg?.executed_queries)) {
    for (const item of pkg.executed_queries) {
      if (!isRecord(item)) continue;
      const taskId = readString(item.task_id);
      const sql = readString(item.sql);
      if (taskId && sql) {
        executedQueries.push({ task_id: taskId, sql });
      }
    }
  }

  const traceEvents: TraceEvent[] = [];
  if (Array.isArray(response?.trace_events)) {
    response.trace_events.forEach((raw, idx) => {
      const parsed = parseTraceEvent(raw, idx);
      if (parsed) traceEvents.push(parsed);
    });
  }

  const directAnswer =
    readString(response?.final_answer) ?? readString(pkg?.direct_answer);
  const detailedInsights = readStringArray(pkg?.detailed_insight);
  const legacySql = readString(response?.sql);
  const verificationRecord = getVerificationRecord(response);
  const analysisContextRecord = isRecord(response?.analysis_context)
    ? response.analysis_context
    : null;
  const metadataRecord = isRecord(response?.metadata) ? response.metadata : null;

  const queryResponse: QueryResponse = {
    session_id: readString(response?.session_id) ?? "",
    turn_id: readString(response?.turn_id) ?? undefined,
    status: response?.status ?? "COMPLETED",
    question: readString(response?.question) ?? fallbackTitle,
    final_answer: directAnswer ?? undefined,
    sql: legacySql ?? undefined,
    data: topRows.length > 0 ? topRows : tables[0]?.rows,
    columns: topCols.length > 0 ? topCols : tables[0]?.columns,
    column_types: response?.column_types ?? tables[0]?.column_types ?? undefined,
    recharts_config: response?.recharts_config,
    artifacts: queryArtifacts.length > 0 ? queryArtifacts : undefined,
    tasks: tasks.length > 0 ? tasks : undefined,
    trace_events: traceEvents.length > 0 ? traceEvents : undefined,
    is_partial: response?.is_partial ?? undefined,
    error: readString(response?.error) ?? undefined,
    analysis_context: analysisContextRecord,
    verification: verificationRecord,
    response_type:
      typeof response?.response_type === "string"
        ? (response.response_type as QueryResponse["response_type"])
        : undefined,
    metadata: metadataRecord ?? undefined,
    response_package: {
      artifacts: [...charts, ...tables, ...callouts],
      direct_answer: directAnswer ?? undefined,
      detailed_insight: detailedInsights,
      executed_queries: executedQueries.length > 0 ? executedQueries : undefined,
      verification: verificationRecord,
    },
  };

  return {
    queryResponse,
    directAnswer,
    detailedInsights,
    kpis: extractScopedKpis(response),
    tables,
    charts,
    callouts,
    queryArtifacts,
    tasks,
    traceEvents,
    legacySql,
    executedQueries,
    verificationRecord,
    analysisContextRecord,
    metadataRecord,
  };
}
