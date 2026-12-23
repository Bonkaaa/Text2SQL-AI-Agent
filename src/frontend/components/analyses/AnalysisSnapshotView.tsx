"use client";

import React, { useEffect, useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  BarChart3,
  Clock,
  Code2,
  Database,
  Info,
  Layers,
  Lock,
  Minus,
  Sparkles,
  Table as TableIcon,
  TrendingDown,
  TrendingUp,
} from "lucide-react";
import { useLanguage } from "@/context/LanguageContext";
import { formatVerifiedDisplay } from "@/lib/formatters";
import { SavedAnalysis, SavedAnalysisExportArtifact, TableArtifact } from "@/types/api";
import { AnalysisScopeBar } from "@/components/workspace/AnalysisScopeBar";
import { VerificationSummary } from "@/components/workspace/VerificationSummary";
import { DataTableView } from "@/components/workspace/views/DataTableView";
import { ChartKind, ChartView, resolveLegacyRechartsConfig } from "@/components/workspace/views/ChartView";
import { SQLViewer } from "@/components/workspace/views/SQLViewer";
import { TraceView } from "@/components/workspace/views/TraceView";
import { cn } from "@/lib/utils";
import {
  NormalizedArtifactLineage,
  EvidenceRefPayload,
  ScopedKpiItem,
  buildSnapshotRenderModel,
  findQueryArtifactForEvidence,
  formatIsoDateTime,
  normalizeVerification,
} from "./analysis-contract";
import { usePrintMode } from "./usePrintMode";

interface FallbackChartTableModel {
  xKey: string;
  yKeys: string[];
  seriesLabels: Record<string, string>;
  rows: Record<string, unknown>[];
}

interface ArtifactCoverageState {
  isTruncated: boolean;
  isSqlLimited: boolean;
  sqlLimitValue: number | null;
}

function resolveTableCoverageState(
  activeTable: TableArtifact | null,
  exportArtifacts: SavedAnalysisExportArtifact[],
  artifactLineage: NormalizedArtifactLineage[]
): ArtifactCoverageState {
  if (!activeTable) {
    return { isTruncated: false, isSqlLimited: false, sqlLimitValue: null };
  }
  const totalRows = activeTable.total_row_count ?? activeTable.rows.length;
  const isRowCountTruncated = totalRows > activeTable.rows.length;
  if (!activeTable.task_id) {
    return { isTruncated: isRowCountTruncated, isSqlLimited: false, sqlLimitValue: null };
  }

  const taskExportMatches = exportArtifacts.filter(
    (item) => item.task_id === activeTable.task_id
  );
  const narrowedExports =
    taskExportMatches.length > 1
      ? taskExportMatches.filter((item) => item.title === activeTable.title)
      : taskExportMatches;
  const matchedExport = narrowedExports.length === 1 ? narrowedExports[0] : null;

  const validLineages = artifactLineage.filter(
    (item) => item.status === "SUCCESS" && item.lineageValid !== false
  );
  let matchedLineage: NormalizedArtifactLineage | null = null;
  if (matchedExport?.artifact_key) {
    matchedLineage =
      validLineages.find((item) => item.artifactKey === matchedExport.artifact_key) ?? null;
  } else {
    const taskLineageMatches = validLineages.filter(
      (item) => item.taskId === activeTable.task_id
    );
    if (taskLineageMatches.length === 1) {
      matchedLineage = taskLineageMatches[0];
    }
  }

  return {
    isTruncated:
      isRowCountTruncated ||
      Boolean(matchedExport?.truncated) ||
      Boolean(matchedLineage?.isTruncatedAtCap),
    isSqlLimited: Boolean(matchedLineage?.isSqlLimited),
    sqlLimitValue: matchedLineage?.sqlLimitValue ?? null,
  };
}

function formatCoverageSuffix(
  coverage: ArtifactCoverageState,
  t: (key: string, fallback?: string) => string
): string {
  const tags: string[] = [];
  if (coverage.isSqlLimited) {
    tags.push(
      coverage.sqlLimitValue !== null && coverage.sqlLimitValue > 0
        ? t("analyses.sqlLimitedWithValue").replace("{limit}", String(coverage.sqlLimitValue))
        : t("analyses.sqlLimitedShort")
    );
  }
  if (coverage.isTruncated) {
    tags.push(t("analyses.truncatedShort"));
  }
  return tags.length > 0 ? ` · ${tags.join(" · ")}` : "";
}

function resolveFallbackChartData(
  activeChart: {
    x_key: string;
    y_keys: string[];
    series_labels?: Record<string, string>;
    data: Record<string, unknown>[];
  } | null,
  legacyConfig: unknown,
  rawResponseData: unknown
): FallbackChartTableModel | null {
  if (activeChart) {
    if (!Array.isArray(activeChart.data) || activeChart.data.length === 0) return null;
    if (!activeChart.x_key || !Array.isArray(activeChart.y_keys) || activeChart.y_keys.length === 0) {
      return null;
    }
    return {
      xKey: activeChart.x_key,
      yKeys: activeChart.y_keys,
      seriesLabels: activeChart.series_labels ?? {},
      rows: activeChart.data,
    };
  }

  const resolvedLegacy = resolveLegacyRechartsConfig(legacyConfig, rawResponseData);
  if (!resolvedLegacy) return null;
  return {
    xKey: resolvedLegacy.xKey,
    yKeys: resolvedLegacy.yKeys,
    seriesLabels: resolvedLegacy.seriesLabels,
    rows: resolvedLegacy.rows,
  };
}

export interface AnalysisSnapshotViewProps {
  analysis: SavedAnalysis;
  onInspectEvidence?: (ref: EvidenceRefPayload) => void;
  evidenceDisabledReason?: string;
  forcePrintMode?: boolean;
}

type DataTab = "table" | "chart";
type EvidenceTab = "sql" | "trace";

function isNumericDisplayValue(value: unknown): boolean {
  if (typeof value === "number" && Number.isFinite(value)) return true;
  if (typeof value === "string") {
    return /^-?\d+(\.\d+)?$/.test(value.trim());
  }
  return false;
}

function ScopedKpiCard({ kpi }: { kpi: ScopedKpiItem }) {
  const { t, locale } = useLanguage();

  const unitBadge = kpi.currency || (kpi.unit && !["unknown", "currency"].includes(kpi.unit) ? kpi.unit : null);
  const showUnitBadge =
    Boolean(unitBadge) &&
    !kpi.isUndefined &&
    !(unitBadge === "percent" && kpi.displayValue.trim().endsWith("%"));

  return (
    <article
      data-print-avoid-break="true"
      className="min-w-0 rounded-xl border border-line bg-surface-2/60 p-3.5"
    >
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="min-w-0 space-y-1">
          <h3 className="min-w-0 break-words text-xs font-semibold text-muted">{kpi.title}</h3>
          {kpi.entityEntries.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5">
              {kpi.entityEntries.map((entry) => (
                <span
                  key={`${entry.dimension}:${entry.value}`}
                  title={`${entry.dimension}: ${entry.value}`}
                  className="inline-flex max-w-full items-center rounded-md border border-primary/25 bg-primary-soft px-2 py-0.5 text-[11px] font-bold text-primary break-words"
                >
                  {kpi.entityEntries.length === 1
                    ? entry.value
                    : `${entry.dimension}: ${entry.value}`}
                </span>
              ))}
            </div>
          )}
        </div>
        <div className="flex shrink-0 flex-wrap items-center gap-1.5">
          {kpi.periodLabel && (
            <span className="whitespace-nowrap rounded-md border border-line bg-surface px-1.5 py-0.5 text-[10px] font-medium text-muted">
              {kpi.periodLabel}
            </span>
          )}
          {kpi.rank !== null && (
            <span className="whitespace-nowrap rounded-md border border-line bg-surface px-1.5 py-0.5 font-mono text-[10px] font-semibold tabular-nums text-foreground">
              {t("analyses.rankLabel")} #{kpi.rank}
              {kpi.isTiedRank ? ` (${t("analyses.tiedRank")})` : ""}
            </span>
          )}
        </div>
      </div>

      <div className="mt-2 flex flex-wrap items-baseline gap-2">
        <strong
          data-kpi-value="true"
          className="max-w-full overflow-x-auto whitespace-nowrap font-mono text-lg font-extrabold tabular-nums text-foreground sm:text-xl"
        >
          {kpi.isUndefined ? t("analyses.undefinedMetric") : formatVerifiedDisplay(kpi.displayValue, locale)}
        </strong>
        {showUnitBadge && (
          <span className="whitespace-nowrap text-xs font-semibold text-muted">{unitBadge}</span>
        )}
        {kpi.deltaText && (
          <span
            aria-label={`${t("analyses.deltaChange")}: ${kpi.deltaText}`}
            className="inline-flex items-center gap-1 whitespace-nowrap rounded-full border border-line bg-surface px-2 py-0.5 font-mono text-[11px] font-semibold tabular-nums text-foreground"
          >
            {kpi.deltaDirection === "increase" ? (
              <TrendingUp className="size-3 shrink-0 text-muted" aria-hidden="true" />
            ) : kpi.deltaDirection === "decrease" ? (
              <TrendingDown className="size-3 shrink-0 text-muted" aria-hidden="true" />
            ) : (
              <Minus className="size-3 shrink-0 text-muted" aria-hidden="true" />
            )}
            <span>{formatVerifiedDisplay(kpi.deltaText, locale)}</span>
          </span>
        )}
      </div>

      {kpi.canonicalValue !== null && formatVerifiedDisplay(kpi.displayValue, locale) !== kpi.canonicalValue && (
        <details className="mt-1 text-xs text-muted">
          <summary>{locale === "vi" ? "Giá trị gốc" : "Canonical value"}</summary>
          <span className="font-mono">{kpi.canonicalValue}</span>
        </details>
      )}

      {kpi.numerator !== null && kpi.denominator !== null && (
        <p className="mt-1.5 break-all font-mono text-[11px] tabular-nums text-muted">
          <span>{t("analyses.ratioBasis")}: </span>
          <span className="text-foreground">
            {kpi.numerator} / {kpi.denominator}
          </span>
        </p>
      )}

      {kpi.isUndefined && kpi.undefinedReason && (
        <p className="mt-1.5 break-words text-[11px] text-muted">{kpi.undefinedReason}</p>
      )}
    </article>
  );
}

export function AnalysisSnapshotView({
  analysis,
  onInspectEvidence,
  evidenceDisabledReason,
  forcePrintMode = false,
}: AnalysisSnapshotViewProps) {
  const { t, locale } = useLanguage();
  const { isPrintMode } = usePrintMode(Boolean(forcePrintMode));
  const effectivePrintMode = forcePrintMode || isPrintMode;

  const [activeDataTab, setActiveDataTab] = useState<DataTab>("table");
  const [activeEvidenceTab, setActiveEvidenceTab] = useState<EvidenceTab>("sql");
  const [tableIndex, setTableIndex] = useState(0);
  const [chartIndex, setChartIndex] = useState(0);
  const [chartTypeOverrides, setChartTypeOverrides] = useState<Record<number, ChartKind>>({});
  const [selectedEvidenceArtifactId, setSelectedEvidenceArtifactId] = useState<string | null>(null);
  const dataTabRefs = useRef<Record<string, HTMLButtonElement | null>>({});
  const evidenceTabRefs = useRef<Record<string, HTMLButtonElement | null>>({});
  const evidenceSectionRef = useRef<HTMLElement | null>(null);

  useEffect(() => {
    setChartTypeOverrides({});
  }, [analysis.id]);

  const snapshot = analysis.snapshot ?? null;
  const response = snapshot?.response ?? null;

  const model = useMemo(
    () => buildSnapshotRenderModel(response, analysis.title),
    [response, analysis.title]
  );

  const normalizedVerification = useMemo(
    () =>
      normalizeVerification({
        verification: model.verificationRecord,
        responseStatus: response?.status ?? null,
        responseType: typeof response?.response_type === "string" ? response.response_type : null,
        isPartial: response?.is_partial ?? null,
        restricted: analysis.restricted,
        metadata: model.metadataRecord,
        fallbackError: typeof response?.error === "string" ? response.error : null,
        executedQueries: model.executedQueries,
      }),
    [analysis.restricted, model, response]
  );

  const savedAt = formatIsoDateTime(analysis.created_at, locale);
  const sourceCreatedAt = formatIsoDateTime(snapshot?.source_created_at, locale);

  if (analysis.restricted || normalizedVerification.isRestricted) {
    return (
      <div className="space-y-4">
        <section
          aria-label={t("analyses.restrictedBadge")}
          className="rounded-xl border border-line-strong bg-surface p-5 shadow-card space-y-3"
        >
          <div className="flex items-start gap-3">
            <div className="grid size-9 shrink-0 place-items-center rounded-lg border border-line bg-surface-2 text-muted">
              <Lock className="size-4" aria-hidden="true" />
            </div>
            <div className="min-w-0 space-y-1">
              <h2 className="text-sm font-bold text-foreground">
                {t("analyses.restrictedBadge")}
              </h2>
              <p className="max-w-[75ch] text-xs leading-relaxed text-muted">
                {t("analysis.restrictedDetail")}
              </p>
              {normalizedVerification.projectionReason && (
                <p className="font-mono text-[11px] text-muted">
                  {normalizedVerification.projectionReason}
                </p>
              )}
            </div>
          </div>
          {savedAt && (
            <div className="border-t border-line pt-3 text-[11px] text-muted tabular-nums">
              {t("analyses.createdAt")}: {savedAt}
            </div>
          )}
        </section>
      </div>
    );
  }

  if (!snapshot || !response) {
    return (
      <section className="rounded-xl border border-line bg-surface p-6 shadow-card space-y-2">
        <h2 className="text-sm font-bold text-foreground">
          {t("analyses.snapshotUnavailableTitle")}
        </h2>
        <p className="max-w-[75ch] text-xs leading-relaxed text-muted">
          {t("analyses.snapshotUnavailableDesc")}
        </p>
        {savedAt && (
          <p className="pt-1 text-[11px] text-muted tabular-nums">
            {t("analyses.createdAt")}: {savedAt}
          </p>
        )}
      </section>
    );
  }

  const activeTable = model.tables[tableIndex] ?? model.tables[0] ?? null;
  const activeChart = model.charts[chartIndex] ?? model.charts[0] ?? null;
  const fallbackChartData = resolveFallbackChartData(
    activeChart,
    response.recharts_config,
    response.data
  );
  const hasChart = Boolean(fallbackChartData);
  const hasSql = Boolean(
    model.legacySql || model.queryArtifacts.length > 0 || model.executedQueries.length > 0
  );
  const hasTrace = Boolean(model.traceEvents.length > 0 || model.tasks.length > 0);
  const evidenceArtifact = normalizedVerification.primaryEvidenceRef
    ? findQueryArtifactForEvidence(
        normalizedVerification.primaryEvidenceRef,
        model.queryArtifacts
      )
    : null;

  const handleInspectEvidence = (ref: EvidenceRefPayload) => {
    const exactArtifact = findQueryArtifactForEvidence(ref, model.queryArtifacts);
    if (!exactArtifact) return;
    setSelectedEvidenceArtifactId(exactArtifact.artifact_id);
    setActiveEvidenceTab("sql");
    const reducedMotion =
      typeof window !== "undefined" &&
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    evidenceSectionRef.current?.scrollIntoView?.({
      behavior: reducedMotion ? "auto" : "smooth",
      block: "start",
    });
    onInspectEvidence?.(ref);
  };

  const selectedEvidenceArtifact = selectedEvidenceArtifactId
    ? model.queryArtifacts.find((item) => item.artifact_id === selectedEvidenceArtifactId)
    : null;

  const dataTabs: { id: DataTab; label: string; count?: number }[] = [
    { id: "table", label: t("analyses.tableTab"), count: activeTable?.rows.length },
    ...(hasChart ? [{ id: "chart" as const, label: t("analyses.chartTab") }] : []),
  ];
  const resolvedDataTab = dataTabs.some((tab) => tab.id === activeDataTab)
    ? activeDataTab
    : dataTabs[0]?.id ?? "table";

  const evidenceTabs: { id: EvidenceTab; label: string }[] = [
    ...(hasSql ? [{ id: "sql" as const, label: t("analyses.sqlTab") }] : []),
    ...(hasTrace ? [{ id: "trace" as const, label: t("analyses.traceTab") }] : []),
  ];
  const resolvedEvidenceTab = evidenceTabs.some((tab) => tab.id === activeEvidenceTab)
    ? activeEvidenceTab
    : evidenceTabs[0]?.id ?? "sql";

  const handleTabKeyDown = <T extends string>(
    event: React.KeyboardEvent,
    idx: number,
    tabs: { id: T }[],
    setTab: (id: T) => void,
    refs: React.MutableRefObject<Record<string, HTMLButtonElement | null>>
  ) => {
    if (tabs.length <= 1) return;
    let nextIdx: number | null = null;
    if (event.key === "ArrowRight") nextIdx = (idx + 1) % tabs.length;
    else if (event.key === "ArrowLeft") nextIdx = (idx - 1 + tabs.length) % tabs.length;
    else if (event.key === "Home") nextIdx = 0;
    else if (event.key === "End") nextIdx = tabs.length - 1;

    if (nextIdx !== null) {
      event.preventDefault();
      const target = tabs[nextIdx];
      setTab(target.id);
      refs.current[target.id]?.focus();
    }
  };

  const sqlViewerArtifacts =
    model.queryArtifacts.length > 0
      ? model.queryArtifacts
      : model.executedQueries.map((item, idx) => ({
          artifact_id: `exec-${idx}`,
          task_id: item.task_id,
          sql: item.sql,
          dialect: "duckdb",
          status: "SUCCESS",
        }));

  const questionText = typeof response.question === "string" ? response.question.trim() : "";
  const exportArtifacts = analysis.export_artifacts ?? [];
  const totalTableRows = activeTable?.total_row_count ?? activeTable?.rows.length ?? 0;
  const shownTableRows = activeTable?.rows.length ?? 0;
  const tableCoverage = resolveTableCoverageState(
    activeTable,
    exportArtifacts,
    normalizedVerification.artifactLineage
  );
  const tableCoverageSuffix = formatCoverageSuffix(tableCoverage, t);

  const renderChartFallbackTable = () => {
    if (!fallbackChartData) return null;
    return (
      <details open={effectivePrintMode} className="rounded-lg border border-line bg-surface-2/60 p-3 text-xs">
        <summary className="cursor-pointer font-semibold text-foreground hover:text-primary focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary">
          {t("analyses.chartDataFallback")}
        </summary>
        <div
          role="region"
          aria-label={t("analyses.chartDataFallback")}
          tabIndex={0}
          className="mt-3 overflow-x-auto"
        >
          <table className="w-full border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-line text-[11px] font-bold text-muted">
                <th scope="col" className="py-2 pr-4">
                  {fallbackChartData.xKey}
                </th>
                {fallbackChartData.yKeys.map((key) => (
                  <th key={key} scope="col" className="py-2 pl-4 text-right">
                    {fallbackChartData.seriesLabels[key] ?? key}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {fallbackChartData.rows.map((row, rIdx) => (
                <tr key={rIdx}>
                  <td className="py-2 pr-4 font-medium text-foreground">
                    {String(row[fallbackChartData.xKey] ?? "—")}
                  </td>
                  {fallbackChartData.yKeys.map((key) => {
                    const cellVal = row[key];
                    const numeric = isNumericDisplayValue(cellVal);
                    return (
                      <td
                        key={key}
                        className={cn(
                          "py-2 pl-4 font-mono tabular-nums text-foreground",
                          numeric ? "text-right" : "text-left"
                        )}
                      >
                        {cellVal === null || cellVal === undefined ? "—" : String(cellVal)}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    );
  };

  return (
    <div className="space-y-5">
      {/* Read-only provenance banner */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-line bg-surface-2/80 px-4 py-2.5 text-xs text-muted">
        <div className="flex min-w-0 items-center gap-2">
          <Clock className="size-3.5 shrink-0 text-primary" aria-hidden="true" />
          <span className="break-words">{t("analyses.snapshotImmutableBanner")}</span>
        </div>
        {sourceCreatedAt && (
          <div className="text-[11px] tabular-nums">
            {t("overview.sourceTimestamp")}: {sourceCreatedAt}
          </div>
        )}
      </div>

      {/* 1. Scope */}
      <AnalysisScopeBar
        analysisContext={model.analysisContextRecord}
        verification={model.verificationRecord}
        responseMetadata={model.metadataRecord}
        sourceCreatedAt={snapshot.source_created_at}
        sourceTitle={snapshot.source_title}
        restricted={analysis.restricted}
        evidenceRef={normalizedVerification.primaryEvidenceRef}
        onInspectEvidence={evidenceArtifact ? handleInspectEvidence : undefined}
        evidenceDisabledReason={
          evidenceArtifact ? undefined : evidenceDisabledReason ?? t("analysis.evidenceUnavailable")
        }
      />

      {/* 2. Conclusion & Scoped Metrics */}
      <section
        aria-label={t("analyses.directAnswer")}
        className="rounded-xl border border-line bg-surface p-4 shadow-card space-y-4 sm:p-5"
      >
        <div className="flex items-center gap-2 border-b border-line pb-2.5">
          <Sparkles className="size-4 shrink-0 text-primary" aria-hidden="true" />
          <h2 className="text-sm font-bold text-foreground">{t("analyses.directAnswer")}</h2>
        </div>

        {questionText && (
          <div className="rounded-lg border border-line bg-surface-2/60 px-3 py-2 text-xs">
            <span className="font-semibold text-muted">{t("analyses.askedQuestion")}: </span>
            <span className="break-words font-medium text-foreground">{questionText}</span>
          </div>
        )}

        {model.callouts.length > 0 && (
          <div className="space-y-2">
            {model.callouts.map((callout, idx) => (
              <div
                key={idx}
                className={cn(
                  "flex items-start gap-2 rounded-lg border p-3 text-xs",
                  callout.variant === "error"
                    ? "border-rose/30 bg-rose-soft text-rose"
                    : callout.variant === "warning" || callout.variant === "no_data"
                      ? "border-amber/30 bg-amber-soft text-amber"
                      : "border-line bg-surface-2 text-foreground"
                )}
              >
                {callout.variant === "info" ? (
                  <Info className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                ) : (
                  <AlertTriangle className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                )}
                <p className="max-w-[75ch] break-words leading-relaxed text-foreground">
                  {callout.message}
                </p>
              </div>
            ))}
          </div>
        )}

        {model.directAnswer ? (
          <p className="max-w-[75ch] whitespace-pre-wrap break-words text-sm leading-relaxed text-foreground">
            {model.directAnswer}
          </p>
        ) : (
          model.callouts.length === 0 && (
            <p className="max-w-[75ch] text-xs leading-relaxed text-muted">
              {t("analyses.noDirectAnswer")}
            </p>
          )
        )}

        {model.kpis.length > 0 && (
          <div className="space-y-2.5">
            <h3 className="text-xs font-bold text-muted">{t("analyses.keyMetrics")}</h3>
            <div
              className={cn(
                "grid grid-cols-1 gap-3",
                model.kpis.length === 2 && "sm:grid-cols-2",
                model.kpis.length >= 3 && "sm:grid-cols-2 lg:grid-cols-3"
              )}
            >
              {model.kpis.map((kpi) => (
                <ScopedKpiCard key={kpi.id} kpi={kpi} />
              ))}
            </div>
          </div>
        )}

        {model.detailedInsights.length > 0 && (
          <div className="rounded-lg border border-line bg-surface-2/60 p-3.5 space-y-2">
            <h3 className="text-xs font-bold text-foreground">{t("analyses.insights")}</h3>
            <ul className="list-disc space-y-1.5 pl-4 text-xs text-foreground">
              {model.detailedInsights.map((insight, idx) => (
                <li key={idx} className="max-w-[75ch] break-words leading-relaxed">
                  {insight}
                </li>
              ))}
            </ul>
          </div>
        )}

        {!effectivePrintMode && activeTable && resolvedDataTab !== "table" && (
          <div data-print-hide="true">
            <button
              type="button"
              onClick={() => setActiveDataTab("table")}
              className="inline-flex items-center gap-1.5 text-xs font-bold text-primary hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2"
            >
              <span>{t("workspace.inspectInTable")}</span>
              <ArrowRight className="size-3.5" aria-hidden="true" />
            </button>
          </div>
        )}
      </section>

      {/* 3. Data, Tables & Charts */}
      <section
        aria-label={t("analyses.dataSectionTitle")}
        className="overflow-hidden rounded-xl border border-line bg-surface shadow-card print:overflow-visible"
      >
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line bg-surface-2/60 px-4 py-2.5">
          <div className="flex items-center gap-2">
            <TableIcon className="size-4 shrink-0 text-primary" aria-hidden="true" />
            <h2 className="text-xs font-bold text-foreground">{t("analyses.dataSectionTitle")}</h2>
          </div>

          <div
            role="tablist"
            aria-label={t("analyses.dataSectionTitle")}
            data-print-hide="true"
            className="flex items-center gap-1 overflow-x-auto"
          >
            {dataTabs.map((tab, idx) => {
              const selected = resolvedDataTab === tab.id;
              const Icon = tab.id === "table" ? TableIcon : BarChart3;
              return (
                <button
                  key={tab.id}
                  ref={(el) => {
                    dataTabRefs.current[tab.id] = el;
                  }}
                  type="button"
                  role="tab"
                  id={`snapshot-data-tab-${tab.id}`}
                  aria-selected={selected}
                  aria-controls={`snapshot-data-panel-${tab.id}`}
                  tabIndex={selected ? 0 : -1}
                  onKeyDown={(event) =>
                    handleTabKeyDown(event, idx, dataTabs, setActiveDataTab, dataTabRefs)
                  }
                  onClick={() => setActiveDataTab(tab.id)}
                  className={cn(
                    "inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-1.5 text-xs font-semibold transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 motion-reduce:transition-none",
                    selected
                      ? "border border-line bg-surface text-primary shadow-xs"
                      : "text-muted hover:bg-surface/60 hover:text-foreground"
                  )}
                >
                  <Icon className="size-3.5 shrink-0" aria-hidden="true" />
                  <span>{tab.label}</span>
                  {tab.count !== undefined && (
                    <span
                      className={cn(
                        "rounded-full px-1.5 py-0.5 font-mono text-[10px] tabular-nums",
                        selected ? "bg-primary-soft text-primary" : "bg-surface text-muted"
                      )}
                    >
                      {tab.count}
                    </span>
                  )}
                </button>
              );
            })}
          </div>
        </div>

        <div className="p-4 space-y-5">
          <div
            role={!effectivePrintMode ? "tabpanel" : undefined}
            id="snapshot-data-panel-table"
            aria-labelledby={!effectivePrintMode ? "snapshot-data-tab-table" : undefined}
            hidden={!effectivePrintMode && resolvedDataTab !== "table"}
            className="space-y-3"
          >
            {!effectivePrintMode && model.tables.length > 1 && (
              <label data-print-hide="true" className="flex flex-wrap items-center gap-2 text-xs font-semibold text-foreground">
                <span>{t("analyses.selectTable")}</span>
                <select
                  value={tableIndex}
                  onChange={(event) => setTableIndex(Number(event.target.value))}
                  className="max-w-full rounded-lg border border-line bg-surface px-2.5 py-1.5 text-xs text-foreground focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
                >
                  {model.tables.map((tbl, idx) => (
                    <option key={`${tbl.task_id ?? "t"}-${idx}`} value={idx}>
                      {tbl.title}
                    </option>
                  ))}
                </select>
              </label>
            )}

            {activeTable && activeTable.columns.length > 0 ? (
              <>
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted">
                  <span className="font-semibold text-foreground">{activeTable.title}</span>
                  <span className="tabular-nums">
                    {t("analyses.rowsRecordedSummary")
                      .replace("{shown}", String(shownTableRows))
                      .replace("{total}", String(totalTableRows))}
                    {tableCoverageSuffix}
                  </span>
                </div>
                <DataTableView
                  key={`snapshot-table-${tableIndex}`}
                  data={activeTable.rows}
                  columns={activeTable.columns}
                  columnTypes={activeTable.column_types}
                  totalRowCount={totalTableRows}
                  printAllRows={effectivePrintMode}
                  showLoadedRowsNote={!effectivePrintMode}
                  regionLabel={t("analyses.tableRegionLabel")}
                />
              </>
            ) : (
              <p className="rounded-lg border border-line bg-surface-2 p-6 text-center text-xs text-muted">
                {t("analyses.noDataRows")}
              </p>
            )}
          </div>

          {hasChart && (effectivePrintMode || resolvedDataTab === "chart") && (
            <div
              role={!effectivePrintMode ? "tabpanel" : undefined}
              id="snapshot-data-panel-chart"
              aria-labelledby={!effectivePrintMode ? "snapshot-data-tab-chart" : undefined}
              className={cn(
                "space-y-4",
                effectivePrintMode && "border-t border-line pt-4"
              )}
            >
              {!effectivePrintMode && model.charts.length > 1 && (
                <label data-print-hide="true" className="flex flex-wrap items-center gap-2 text-xs font-semibold text-foreground">
                  <span>{t("analyses.chartTab")}</span>
                  <select
                    value={chartIndex}
                    onChange={(event) => setChartIndex(Number(event.target.value))}
                    className="max-w-full rounded-lg border border-line bg-surface px-2.5 py-1.5 text-xs text-foreground focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
                  >
                    {model.charts.map((chart, idx) => (
                      <option key={`${chart.task_id ?? "c"}-${idx}`} value={idx}>
                        {chart.title}
                      </option>
                    ))}
                  </select>
                </label>
              )}

              <ChartView
                key={`snapshot-chart-${chartIndex}`}
                response={model.queryResponse}
                artifact={activeChart ?? undefined}
                disableAnimation={effectivePrintMode}
                chartType={chartTypeOverrides[chartIndex] ?? null}
                onChartTypeChange={(nextType) =>
                  setChartTypeOverrides((prev) => ({ ...prev, [chartIndex]: nextType }))
                }
              />

              {renderChartFallbackTable()}
            </div>
          )}
        </div>
      </section>

      {/* 4. Verification, Missing Requirements & Limitations */}
      <VerificationSummary
        verification={model.verificationRecord}
        responseStatus={response.status ?? null}
        responseType={typeof response.response_type === "string" ? response.response_type : null}
        isPartial={response.is_partial ?? null}
        restricted={analysis.restricted}
        metadata={model.metadataRecord}
        fallbackError={typeof response.error === "string" ? response.error : null}
        executedQueries={model.executedQueries}
        onInspectEvidence={evidenceArtifact ? handleInspectEvidence : undefined}
        evidenceDisabledReason={
          evidenceArtifact ? undefined : evidenceDisabledReason ?? t("analysis.evidenceUnavailable")
        }
      />

      {/* 5. Evidence & Source */}
      <section
        ref={evidenceSectionRef}
        aria-label={t("analyses.evidenceSectionTitle")}
        className="overflow-hidden rounded-xl border border-line bg-surface shadow-card print:overflow-visible"
      >
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line bg-surface-2/60 px-4 py-2.5">
          <div className="flex items-center gap-2">
            <Database className="size-4 shrink-0 text-primary" aria-hidden="true" />
            <h2 className="text-xs font-bold text-foreground">
              {t("analyses.evidenceSectionTitle")}
            </h2>
          </div>

          {!effectivePrintMode && evidenceTabs.length > 0 && (
            <div
              role="tablist"
              aria-label={t("analyses.evidenceSectionTitle")}
              data-print-hide="true"
              className="flex items-center gap-1 overflow-x-auto"
            >
              {evidenceTabs.map((tab, idx) => {
                const selected = resolvedEvidenceTab === tab.id;
                const Icon = tab.id === "sql" ? Code2 : Layers;
                return (
                  <button
                    key={tab.id}
                    ref={(el) => {
                      evidenceTabRefs.current[tab.id] = el;
                    }}
                    type="button"
                    role="tab"
                    id={`snapshot-evidence-tab-${tab.id}`}
                    aria-selected={selected}
                    aria-controls={`snapshot-evidence-panel-${tab.id}`}
                    tabIndex={selected ? 0 : -1}
                    onKeyDown={(event) =>
                      handleTabKeyDown(
                        event,
                        idx,
                        evidenceTabs,
                        setActiveEvidenceTab,
                        evidenceTabRefs
                      )
                    }
                    onClick={() => setActiveEvidenceTab(tab.id)}
                    className={cn(
                      "inline-flex shrink-0 items-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-1.5 text-xs font-semibold transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 motion-reduce:transition-none",
                      selected
                        ? "border border-line bg-surface text-primary shadow-xs"
                        : "text-muted hover:bg-surface/60 hover:text-foreground"
                    )}
                  >
                    <Icon className="size-3.5 shrink-0" aria-hidden="true" />
                    <span>{tab.label}</span>
                  </button>
                );
              })}
            </div>
          )}
        </div>

        <div className="p-4 space-y-4">
          {/* Source & Lineage Summary */}
          <div className="rounded-lg border border-line bg-surface-2/60 p-3 text-xs space-y-2">
            <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-muted tabular-nums">
              <span>
                {t("analysis.sourceChat")}:{" "}
                <strong className="font-semibold text-foreground">
                  {snapshot.source_title?.trim() || t("analyses.sourceDeletedOrUnavailable")}
                </strong>
              </span>
              {sourceCreatedAt && (
                <span>
                  {t("overview.sourceTimestamp")}:{" "}
                  <strong className="font-semibold text-foreground">{sourceCreatedAt}</strong>
                </span>
              )}
              {savedAt && (
                <span>
                  {t("analyses.createdAt")}:{" "}
                  <strong className="font-semibold text-foreground">{savedAt}</strong>
                </span>
              )}
            </div>

            {(exportArtifacts.length > 0 || normalizedVerification.artifactLineage.length > 0) && (
              <div className="border-t border-line pt-2 space-y-1.5">
                <h3 className="text-[11px] font-bold text-muted">
                  {t("analyses.lineageSummaryTitle")}
                </h3>
                <ul className="space-y-1 text-[11px] text-foreground">
                  {exportArtifacts.length > 0
                    ? exportArtifacts.map((art) => {
                        const matchedLineage = normalizedVerification.artifactLineage.find(
                          (entry) =>
                            entry.artifactKey === art.artifact_key &&
                            entry.status === "SUCCESS" &&
                            entry.lineageValid !== false
                        );
                        const suffix = formatCoverageSuffix(
                          {
                            isTruncated:
                              Boolean(art.truncated) ||
                              Boolean(matchedLineage?.isTruncatedAtCap),
                            isSqlLimited: Boolean(matchedLineage?.isSqlLimited),
                            sqlLimitValue: matchedLineage?.sqlLimitValue ?? null,
                          },
                          t
                        );
                        return (
                          <li
                            key={art.artifact_key}
                            className="flex flex-wrap items-center justify-between gap-2 rounded border border-line bg-surface px-2.5 py-1.5"
                          >
                            <span className="font-medium break-words">
                              {art.title}{" "}
                              <span className="font-mono text-[10px] text-muted">
                                ({art.artifact_key})
                              </span>
                            </span>
                            <span className="font-mono tabular-nums text-muted">
                              {art.row_count}/{art.total_row_count} {t("common.rows")}
                              {suffix}
                            </span>
                          </li>
                        );
                      })
                    : normalizedVerification.artifactLineage.map((entry) => {
                        const suffix = formatCoverageSuffix(
                          {
                            isTruncated: Boolean(entry.isTruncatedAtCap),
                            isSqlLimited: Boolean(entry.isSqlLimited),
                            sqlLimitValue: entry.sqlLimitValue ?? null,
                          },
                          t
                        );
                        return (
                          <li
                            key={entry.artifactKey}
                            className="flex flex-wrap items-center justify-between gap-2 rounded border border-line bg-surface px-2.5 py-1.5"
                          >
                            <span className="font-mono text-[10px] text-foreground">
                              {entry.artifactKey}
                            </span>
                            <span className="font-mono tabular-nums text-muted">
                              {entry.uiProjectedRowCount}/{entry.returnedRowCount} {t("common.rows")}
                              {suffix}
                            </span>
                          </li>
                        );
                      })}
                </ul>
              </div>
            )}
          </div>

          {selectedEvidenceArtifact && (
            <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-primary/25 bg-primary-soft/60 px-3 py-2 text-xs text-foreground">
              <span>{t("analyses.evidenceFilteredNotice")}</span>
              <button
                type="button"
                data-print-hide="true"
                onClick={() => setSelectedEvidenceArtifactId(null)}
                className="font-bold text-primary hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
              >
                {t("analyses.showAllQueries")}
              </button>
            </div>
          )}

          {evidenceTabs.length > 0 ? (
            <>
              {hasSql && (
                <div
                  role={!effectivePrintMode ? "tabpanel" : undefined}
                  id="snapshot-evidence-panel-sql"
                  aria-labelledby={!effectivePrintMode ? "snapshot-evidence-tab-sql" : undefined}
                  hidden={!effectivePrintMode && resolvedEvidenceTab !== "sql"}
                >
                  <SQLViewer
                    key={selectedEvidenceArtifact?.artifact_id ?? "all-query-artifacts"}
                    sql={selectedEvidenceArtifact ? undefined : model.legacySql ?? ""}
                    artifacts={
                      selectedEvidenceArtifact ? [selectedEvidenceArtifact] : sqlViewerArtifacts
                    }
                    tasks={model.tasks}
                    initialArtifactId={selectedEvidenceArtifact?.artifact_id}
                  />
                </div>
              )}

              {hasTrace && (
                <div
                  role={!effectivePrintMode ? "tabpanel" : undefined}
                  id="snapshot-evidence-panel-trace"
                  aria-labelledby={!effectivePrintMode ? "snapshot-evidence-tab-trace" : undefined}
                  hidden={effectivePrintMode ? hasSql : resolvedEvidenceTab !== "trace"}
                >
                  <TraceView response={model.queryResponse} />
                </div>
              )}
            </>
          ) : (
            <p className="rounded-lg border border-line bg-surface-2 p-4 text-center text-xs text-muted">
              {t("analyses.noEvidenceRecorded")}
            </p>
          )}
        </div>
      </section>
    </div>
  );
}
