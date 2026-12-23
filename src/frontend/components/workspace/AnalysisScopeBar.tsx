"use client";

import React, { useId } from "react";
import {
  AlertTriangle,
  Calendar,
  Clock,
  Database,
  FileSearch,
  Filter,
  Layers,
  Lock,
  SlidersHorizontal,
} from "lucide-react";
import { useLanguage } from "@/context/LanguageContext";
import { cn } from "@/lib/utils";
import {
  EvidenceRefPayload,
  formatIsoDateTime,
  normalizeAnalysisScope,
  normalizeVerification,
} from "@/components/analyses/analysis-contract";

export interface AnalysisScopeBarProps {
  analysisContext?: Record<string, unknown> | null;
  verification?: Record<string, unknown> | null;
  responseMetadata?: Record<string, unknown> | null;
  sourceCreatedAt?: string | null;
  sourceTitle?: string | null;
  restricted?: boolean;
  compact?: boolean;
  evidenceRef?: EvidenceRefPayload | null;
  onInspectEvidence?: (ref: EvidenceRefPayload) => void;
  evidenceDisabledReason?: string;
  className?: string;
}

function formatPeriodRange(
  start: string | null,
  endExclusive: string | null,
  grain: string | null,
  t: (key: string, fallback?: string) => string
): string {
  if (!start && !endExclusive) return "";
  let range = "";
  if (start && endExclusive) {
    range = t("analysis.periodRangeExclusive")
      .replace("{start}", start)
      .replace("{end}", endExclusive);
  } else if (endExclusive) {
    range = t("analysis.periodBeforeExclusive").replace("{end}", endExclusive);
  } else if (start) {
    range = t("analysis.periodFromStart").replace("{start}", start);
  }
  return grain ? `${range} (${grain})` : range;
}

function formatSampleFloorOperator(operator: string): string {
  if (operator === "gte") return ">=";
  if (operator === "gt") return ">";
  return operator;
}

export function AnalysisScopeBar({
  analysisContext,
  verification,
  responseMetadata,
  sourceCreatedAt,
  sourceTitle,
  restricted = false,
  compact = false,
  evidenceRef,
  onInspectEvidence,
  evidenceDisabledReason,
  className,
}: AnalysisScopeBarProps) {
  const { t, locale } = useLanguage();
  const reasonId = useId();

  const scope = normalizeAnalysisScope(analysisContext, responseMetadata);
  const normalizedVerification = normalizeVerification({
    verification,
    restricted,
    metadata: responseMetadata,
  });

  const isRestricted = restricted || normalizedVerification.isRestricted;
  const resolvedEvidenceRef = evidenceRef ?? normalizedVerification.primaryEvidenceRef ?? {};
  const formattedCreatedAt = formatIsoDateTime(sourceCreatedAt, locale);

  if (isRestricted) {
    return (
      <section
        aria-label={t("analysis.scopeTitle")}
        className={cn(
          "rounded-xl border border-line-strong bg-surface-2/70 p-3.5 text-xs text-muted",
          className
        )}
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2 font-semibold text-foreground">
            <Lock className="size-4 shrink-0 text-muted" aria-hidden="true" />
            <span>{t("analysis.scopeRestricted")}</span>
          </div>
          {formattedCreatedAt && (
            <span className="inline-flex items-center gap-1.5 font-mono text-[11px] tabular-nums text-muted">
              <Clock className="size-3.5 shrink-0" aria-hidden="true" />
              <span>
                {t("analysis.snapshotTakenAt")}: {formattedCreatedAt}
              </span>
            </span>
          )}
        </div>
      </section>
    );
  }

  const hasStaleOrUntrustedNotice =
    scope.sourceTrusted === false ||
    Boolean(scope.sourceUntrustedReason) ||
    Boolean(scope.droppedReferenceNotice);

  const renderEvidenceControl = () => {
    if (onInspectEvidence) {
      return (
        <button
          type="button"
          onClick={() => onInspectEvidence(resolvedEvidenceRef)}
          className="inline-flex items-center gap-1.5 rounded-lg border border-line bg-surface px-2.5 py-1.5 text-xs font-semibold text-primary transition hover:bg-surface-2"
        >
          <FileSearch className="size-3.5 shrink-0" aria-hidden="true" />
          <span>{t("analysis.inspectEvidence")}</span>
        </button>
      );
    }
    if (evidenceDisabledReason) {
      return (
        <div className="flex flex-col items-start gap-1 sm:items-end">
          <button
            type="button"
            disabled
            aria-describedby={reasonId}
            title={evidenceDisabledReason}
            className="inline-flex cursor-not-allowed items-center gap-1.5 rounded-lg border border-line bg-surface-2 px-2.5 py-1.5 text-xs font-semibold text-muted opacity-70"
          >
            <FileSearch className="size-3.5 shrink-0" aria-hidden="true" />
            <span>{t("analysis.inspectEvidence")}</span>
          </button>
          <span id={reasonId} className="sr-only">
            {evidenceDisabledReason}
          </span>
        </div>
      );
    }
    return null;
  };

  if (scope.isLegacy) {
    return (
      <section
        aria-label={t("analysis.scopeTitle")}
        className={cn(
          "rounded-xl border border-line bg-surface p-3.5 text-xs shadow-card",
          className
        )}
      >
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex min-w-0 items-center gap-2 text-muted">
            <SlidersHorizontal className="size-4 shrink-0 text-muted" aria-hidden="true" />
            <span className="break-words">{t("analysis.scopeLegacyEmpty")}</span>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            {formattedCreatedAt && (
              <span className="inline-flex items-center gap-1.5 font-mono text-[11px] tabular-nums text-muted">
                <Clock className="size-3.5 shrink-0" aria-hidden="true" />
                <span>{formattedCreatedAt}</span>
              </span>
            )}
            {!compact && renderEvidenceControl()}
          </div>
        </div>
      </section>
    );
  }

  const periodText = scope.period
    ? scope.period.kind === "all_available"
      ? t("analysis.allAvailablePeriod")
      : formatPeriodRange(scope.period.start, scope.period.endExclusive, scope.period.grain, t)
    : null;

  const baselineText = scope.baseline
    ? formatPeriodRange(scope.baseline.start, scope.baseline.endExclusive, scope.baseline.grain, t)
    : null;

  const sampleFloorIsOnlyConstraint = Boolean(
    scope.sampleFloor &&
      scope.dimensions.length === 0 &&
      scope.filters.length === 0 &&
      !scope.sort &&
      scope.topN === null
  );
  const sourceVersionEntries = Object.entries(scope.metricCatalogVersions);

  return (
    <section
      aria-label={t("analysis.scopeTitle")}
      className={cn(
        "rounded-xl border border-line bg-surface shadow-card",
        compact ? "p-3" : "p-4",
        className
      )}
    >
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-line pb-2.5">
        <div className="flex min-w-0 items-center gap-2">
          <SlidersHorizontal className="size-4 shrink-0 text-primary" aria-hidden="true" />
          <h2 className="text-xs font-bold text-foreground">{t("analysis.scopeTitle")}</h2>
        </div>
        {!compact && renderEvidenceControl()}
      </div>

      {hasStaleOrUntrustedNotice && (
        <div
          role="note"
          className="mt-3 flex items-start gap-2 rounded-lg border border-amber/30 bg-amber-soft px-3 py-2 text-xs text-amber"
        >
          <AlertTriangle className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
          <div className="min-w-0 space-y-0.5 break-words">
            {scope.sourceTrusted === false && (
              <p className="font-semibold">
                {t("analysis.untrustedSource")}:{" "}
                <span className="font-normal">
                  {scope.sourceUntrustedReason || t("analysis.staleSourceNotice")}
                </span>
              </p>
            )}
            {scope.sourceTrusted !== false && scope.sourceUntrustedReason && (
              <p>{scope.sourceUntrustedReason}</p>
            )}
            {scope.droppedReferenceNotice && (
              <p>
                {t("analysis.droppedReferenceNotice")}: {scope.droppedReferenceNotice}
              </p>
            )}
          </div>
        </div>
      )}

      <dl
        className={cn(
          "mt-3 grid gap-2.5 text-xs",
          compact ? "grid-cols-1 sm:grid-cols-2" : "grid-cols-1 sm:grid-cols-2 xl:grid-cols-4"
        )}
      >
        {scope.metrics.length > 0 && (
          <div className="min-w-0 rounded-lg bg-surface-2 p-2.5">
            <dt className="flex items-center gap-1.5 text-[11px] font-semibold text-muted">
              <Layers className="size-3.5 shrink-0" aria-hidden="true" />
              <span>{t("analysis.metrics")}</span>
            </dt>
            <dd className="mt-1.5 flex flex-wrap gap-1.5">
              {scope.metrics.map((metric) => {
                const version = metric.version || scope.metricCatalogVersions[metric.metricId];
                return (
                  <span
                    key={metric.metricId}
                    className={cn(
                      "inline-flex max-w-full flex-wrap items-center gap-1 rounded-md border px-2 py-0.5 text-[11px] font-medium break-words",
                      metric.verificationStatus === "unverified_expression"
                        ? "border-amber/30 bg-amber-soft text-amber"
                        : "border-line bg-surface text-foreground"
                    )}
                  >
                    <span className="break-words">{metric.label}</span>
                    {version && (
                      <span className="font-mono text-[10px] text-muted">({version})</span>
                    )}
                    {metric.displayUnit && !["currency", "unknown"].includes(metric.displayUnit.toLowerCase()) && (
                      <span className="text-[10px] text-muted">· {metric.displayUnit}</span>
                    )}
                    {metric.verificationStatus === "unverified_expression" && (
                      <span className="text-[10px] font-semibold">
                        · {t("analysis.unverifiedExpression")}
                      </span>
                    )}
                  </span>
                );
              })}
            </dd>
          </div>
        )}

        {(periodText || baselineText || scope.dateRole) && (
          <div className="min-w-0 rounded-lg bg-surface-2 p-2.5">
            <dt className="flex items-center gap-1.5 text-[11px] font-semibold text-muted">
              <Calendar className="size-3.5 shrink-0" aria-hidden="true" />
              <span>{t("analysis.period")}</span>
            </dt>
            <dd className="mt-1.5 space-y-1 break-words text-foreground">
              {periodText && (
                <div className="font-medium tabular-nums">{periodText}</div>
              )}
              {baselineText && (
                <div className="text-[11px] text-muted tabular-nums">
                  {t("analysis.baseline")}: {baselineText}
                  {scope.baseline?.source ? ` · ${scope.baseline.source}` : ""}
                </div>
              )}
              {scope.dateRole && (
                <div className="text-[11px] text-muted">
                  {t("analysis.dateRole")}:{" "}
                  <span className="font-mono text-foreground">{scope.dateRole}</span>
                </div>
              )}
            </dd>
          </div>
        )}

        {(scope.dimensions.length > 0 ||
          scope.filters.length > 0 ||
          scope.sort ||
          scope.topN !== null ||
          scope.sampleFloor !== null) && (
          <div className="min-w-0 rounded-lg bg-surface-2 p-2.5">
            <dt className="flex items-center gap-1.5 text-[11px] font-semibold text-muted">
              <Filter className="size-3.5 shrink-0" aria-hidden="true" />
              <span>
                {scope.dimensions.length > 0
                  ? t("analysis.dimensions")
                  : scope.filters.length > 0 || scope.sort || scope.topN !== null
                    ? t("analysis.filters")
                    : t("analysis.sampleFloor")}
              </span>
            </dt>
            <dd className="mt-1.5 space-y-1.5 break-words">
              {scope.dimensions.length > 0 && (
                <div className="flex flex-wrap gap-1">
                  {scope.dimensions.map((dim) => (
                    <span
                      key={dim}
                      className="rounded border border-line bg-surface px-1.5 py-0.5 font-mono text-[11px] text-foreground break-all"
                    >
                      {dim}
                    </span>
                  ))}
                </div>
              )}
              {scope.filters.length > 0 && (
                <ul className="space-y-0.5 text-[11px] text-foreground">
                  {scope.filters.map((filter, idx) => {
                    const rhs =
                      filter.values.length > 0
                        ? filter.values.join(", ")
                        : filter.value ?? "";
                    return (
                      <li key={`${filter.column}-${idx}`} className="break-words font-mono">
                        {filter.column} {filter.operator} {rhs}
                      </li>
                    );
                  })}
                </ul>
              )}
              {(scope.sort || scope.topN !== null) && (
                <div className="text-[11px] text-muted">
                  {scope.sort && (
                    <span>
                      {t("analysis.sort")}:{" "}
                      <span className="font-mono text-foreground">
                        {scope.sort.by} ({scope.sort.direction})
                      </span>
                    </span>
                  )}
                  {scope.sort && scope.topN !== null && " · "}
                  {scope.topN !== null && (
                    <span className="tabular-nums">
                      {t("analysis.topN")}: {scope.topN}
                    </span>
                  )}
                </div>
              )}
              {scope.sampleFloor && (
                <div className="text-[11px] text-muted">
                  {!sampleFloorIsOnlyConstraint && (
                    <span>{t("analysis.sampleFloor")}: </span>
                  )}
                  <span className="font-mono tabular-nums text-foreground">
                    {scope.sampleFloor.metricOrColumn}{" "}
                    {formatSampleFloorOperator(scope.sampleFloor.operator)}{" "}
                    {scope.sampleFloor.minCount}
                  </span>
                </div>
              )}
            </dd>
          </div>
        )}

        <div className="min-w-0 rounded-lg bg-surface-2 p-2.5">
          <dt className="flex items-center gap-1.5 text-[11px] font-semibold text-muted">
            <Database className="size-3.5 shrink-0" aria-hidden="true" />
            <span>{t("analysis.sourceAndTime")}</span>
          </dt>
          <dd className="mt-1.5 space-y-1 break-words text-[11px] text-foreground">
            {formattedCreatedAt && (
              <div className="tabular-nums">
                <span className="text-muted">{t("analysis.snapshotTakenAt")}: </span>
                <span>{formattedCreatedAt}</span>
              </div>
            )}
            {scope.businessReferenceDate && (
              <div className="tabular-nums">
                <span className="text-muted">{t("analysis.asOf")}: </span>
                <span>
                  {scope.businessReferenceDate}
                  {scope.analyticsTimezone ? ` (${scope.analyticsTimezone})` : ""}
                </span>
              </div>
            )}
            {scope.sourceId && (
              <div>
                <span className="text-muted">ID: </span>
                <span className="font-mono break-all">{scope.sourceId}</span>
              </div>
            )}
            {sourceTitle && !compact && (
              <div>
                <span className="text-muted">{t("analysis.sourceChat")}: </span>
                <span className="break-words">{sourceTitle}</span>
              </div>
            )}
            {!compact && sourceVersionEntries.length > 0 && scope.metrics.length === 0 && (
              <div className="font-mono text-[10px] text-muted">
                {sourceVersionEntries.map(([id, ver]) => `${id}:${ver}`).join(", ")}
              </div>
            )}
          </dd>
        </div>
      </dl>

      {scope.assumptions.length > 0 && (
        <div className="mt-3 rounded-lg border border-line bg-surface-2/60 p-2.5 text-xs">
          {compact ? (
            <details>
              <summary className="cursor-pointer font-semibold text-muted hover:text-foreground">
                {t("analysis.assumptions")} ({scope.assumptions.length})
              </summary>
              <ul className="mt-2 space-y-1 pl-4 text-[11px] text-foreground list-disc">
                {scope.assumptions.map((assumption, idx) => (
                  <li key={`${assumption.field}-${idx}`} className="break-words leading-relaxed">
                    <span>{assumption.message}</span>
                    {assumption.source && (
                      <span className="ml-1.5 text-muted">
                        (
                        {assumption.source === "catalog_default"
                          ? t("analysis.catalogDefault")
                          : t("analysis.derivedAssumption")}
                        )
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            </details>
          ) : (
            <div>
              <h3 className="text-[11px] font-semibold text-muted">
                {t("analysis.assumptions")}
              </h3>
              <ul className="mt-1.5 space-y-1 pl-4 text-xs text-foreground list-disc">
                {scope.assumptions.map((assumption, idx) => (
                  <li key={`${assumption.field}-${idx}`} className="max-w-[75ch] break-words leading-relaxed">
                    <span>{assumption.message}</span>
                    {assumption.source && (
                      <span className="ml-1.5 text-[11px] text-muted">
                        (
                        {assumption.source === "catalog_default"
                          ? t("analysis.catalogDefault")
                          : t("analysis.derivedAssumption")}
                        )
                      </span>
                    )}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      )}
    </section>
  );
}
