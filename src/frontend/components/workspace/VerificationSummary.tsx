"use client";

import React, { useId } from "react";
import {
  AlertOctagon,
  AlertTriangle,
  CheckCircle2,
  FileSearch,
  HelpCircle,
  Info,
  Lock,
  ShieldAlert,
  ShieldCheck,
  XCircle,
} from "lucide-react";
import { useLanguage } from "@/context/LanguageContext";
import { cn } from "@/lib/utils";
import {
  EvidenceRefPayload,
  NormalizedVerification,
  NormalizedVerificationState,
  normalizeVerification,
} from "@/components/analyses/analysis-contract";

export interface VerificationSummaryProps {
  verification?: Record<string, unknown> | null;
  responseStatus?: string | null;
  responseType?: string | null;
  isPartial?: boolean | null;
  restricted?: boolean;
  metadata?: Record<string, unknown> | null;
  fallbackError?: string | null;
  executedQueries?: { task_id: string; sql: string }[];
  onInspectEvidence?: (ref: EvidenceRefPayload) => void;
  evidenceDisabledReason?: string;
  compact?: boolean;
  className?: string;
}

function getBadgeVisual(state: NormalizedVerificationState): {
  classes: string;
  Icon: React.ComponentType<{ className?: string; "aria-hidden"?: boolean | "true" | "false" }>;
} {
  switch (state) {
    case "verified":
      return {
        classes: "border-emerald/30 bg-emerald-soft text-emerald",
        Icon: ShieldCheck,
      };
    case "partial":
    case "insufficient_data":
    case "unverifiable":
    case "no_data":
    case "clarify":
      return {
        classes: "border-amber/30 bg-amber-soft text-amber",
        Icon: AlertTriangle,
      };
    case "contradicted":
    case "error":
      return {
        classes: "border-rose/30 bg-rose-soft text-rose",
        Icon: AlertOctagon,
      };
    case "blocked":
      return {
        classes: "border-rose/30 bg-surface-2 text-rose",
        Icon: ShieldAlert,
      };
    case "restricted":
      return {
        classes: "border-line-strong bg-surface-2 text-foreground",
        Icon: Lock,
      };
    case "legacy":
    default:
      return {
        classes: "border-line-strong bg-surface-2 text-muted",
        Icon: HelpCircle,
      };
  }
}

export function VerificationSummary({
  verification,
  responseStatus,
  responseType,
  isPartial,
  restricted = false,
  metadata,
  fallbackError,
  executedQueries,
  onInspectEvidence,
  evidenceDisabledReason,
  compact = false,
  className,
}: VerificationSummaryProps) {
  const { t } = useLanguage();
  const evidenceReasonId = useId();

  const normalized: NormalizedVerification = normalizeVerification({
    verification,
    responseStatus,
    responseType,
    isPartial,
    restricted,
    metadata,
    fallbackError,
    executedQueries,
  });

  const { classes, Icon } = getBadgeVisual(normalized.state);
  const verdictLabel = t(`analysis.verdict.${normalized.state}`);

  if (compact) {
    return (
      <div className={cn("flex flex-wrap items-center gap-2 text-xs", className)}>
        <span
          className={cn(
            "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-bold",
            classes
          )}
        >
          <Icon className="size-3.5 shrink-0" aria-hidden="true" />
          <span>{verdictLabel}</span>
        </span>
        {!normalized.isRestricted && normalized.missingRequirements.length > 0 && (
          <span className="text-[11px] font-medium text-amber tabular-nums">
            {t("analysis.missingRequirements")}: {normalized.missingRequirements.length}
          </span>
        )}
        {!normalized.isRestricted && normalized.limitations.length > 0 && (
          <span className="text-[11px] text-muted tabular-nums">
            {t("analysis.limitations")}: {normalized.limitations.length}
          </span>
        )}
      </div>
    );
  }

  const renderEvidenceButton = (ref: EvidenceRefPayload | null, label?: string) => {
    if (normalized.isRestricted) return null;
    if (onInspectEvidence) {
      return (
        <button
          type="button"
          onClick={() => onInspectEvidence(ref ?? {})}
          className="inline-flex items-center gap-1.5 rounded-lg border border-line bg-surface px-2.5 py-1 text-[11px] font-semibold text-primary transition hover:bg-surface-2"
        >
          <FileSearch className="size-3.5 shrink-0" aria-hidden="true" />
          <span>{label || t("analysis.inspectEvidence")}</span>
        </button>
      );
    }
    if (evidenceDisabledReason) {
      return (
        <button
          type="button"
          disabled
          aria-describedby={evidenceReasonId}
          title={evidenceDisabledReason}
          className="inline-flex cursor-not-allowed items-center gap-1.5 rounded-lg border border-line bg-surface-2 px-2.5 py-1 text-[11px] font-semibold text-muted opacity-70"
        >
          <FileSearch className="size-3.5 shrink-0" aria-hidden="true" />
          <span>{label || t("analysis.inspectEvidence")}</span>
        </button>
      );
    }
    return null;
  };

  const hasLimitationsOrMissing =
    normalized.limitations.length > 0 ||
    normalized.missingSources.length > 0 ||
    normalized.hasTruncation;

  return (
    <section
      aria-label={t("analysis.verificationTitle")}
      className={cn("rounded-xl border border-line bg-surface p-4 shadow-card space-y-4", className)}
    >
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line pb-3">
        <div className="flex flex-wrap items-center gap-2.5">
          <h2 className="text-xs font-bold text-foreground">
            {t("analysis.verificationTitle")}
          </h2>
          <span
            className={cn(
              "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-bold",
              classes
            )}
          >
            <Icon className="size-3.5 shrink-0" aria-hidden="true" />
            <span>{verdictLabel}</span>
          </span>
        </div>
        {renderEvidenceButton(normalized.primaryEvidenceRef)}
      </div>

      {!onInspectEvidence && evidenceDisabledReason && !normalized.isRestricted && (
        <p id={evidenceReasonId} className="sr-only">
          {evidenceDisabledReason}
        </p>
      )}

      {normalized.isRestricted && (
        <div className="flex items-start gap-2.5 rounded-lg border border-line-strong bg-surface-2 p-3 text-xs text-foreground">
          <Lock className="mt-0.5 size-4 shrink-0 text-muted" aria-hidden="true" />
          <div className="space-y-1">
            <p className="max-w-[75ch] leading-relaxed">{t("analysis.restrictedDetail")}</p>
            {normalized.projectionReason && (
              <p className="font-mono text-[11px] text-muted">{normalized.projectionReason}</p>
            )}
          </div>
        </div>
      )}

      {normalized.isLegacy && (
        <div className="flex items-start gap-2.5 rounded-lg border border-line-strong bg-surface-2 p-3 text-xs text-muted">
          <Info className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
          <p className="max-w-[75ch] leading-relaxed">{t("analysis.legacyVerificationNote")}</p>
        </div>
      )}

      {!normalized.isRestricted && normalized.premiseCheck && (
        <div
          className={cn(
            "rounded-lg border p-3 text-xs",
            normalized.premiseCheck.premiseConfirmed === false
              ? "border-rose/30 bg-rose-soft text-rose"
              : normalized.premiseCheck.premiseConfirmed === true
                ? "border-emerald/30 bg-emerald-soft text-emerald"
                : "border-amber/30 bg-amber-soft text-amber"
          )}
        >
          <div className="font-bold">
            {t("analysis.premiseCheck")}:{" "}
            {normalized.premiseCheck.premiseConfirmed === true
              ? t("analysis.premiseConfirmed")
              : normalized.premiseCheck.premiseConfirmed === false
                ? t("analysis.premiseNotConfirmed")
                : t("analysis.premiseInconclusive")}
          </div>
          {normalized.premiseCheck.premiseClaim && (
            <p className="mt-1 max-w-[75ch] break-words text-foreground">
              {normalized.premiseCheck.premiseClaim}
            </p>
          )}
          {normalized.premiseCheck.explanation && (
            <p className="mt-1 max-w-[75ch] break-words text-foreground">
              {normalized.premiseCheck.explanation}
            </p>
          )}
        </div>
      )}

      {!normalized.isRestricted &&
        (normalized.satisfiedRequirements.length > 0 ||
          normalized.missingRequirements.length > 0) && (
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
            <div className="rounded-lg border border-line bg-surface-2/70 p-3">
              <h3 className="flex items-center gap-1.5 text-xs font-bold text-foreground">
                <CheckCircle2 className="size-3.5 shrink-0 text-emerald" aria-hidden="true" />
                <span>
                  {t("analysis.answeredRequirements")} ({normalized.satisfiedRequirements.length})
                </span>
              </h3>
              {normalized.satisfiedRequirements.length === 0 ? (
                <p className="mt-2 text-xs text-muted">
                  {t("analysis.noAnsweredRequirements")}
                </p>
              ) : (
                <ul className="mt-2 space-y-2 text-xs">
                  {normalized.satisfiedRequirements.map((req) => (
                    <li
                      key={req.requirementId}
                      className="rounded-lg border border-line bg-surface p-2.5"
                    >
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <span className="font-medium text-foreground break-words">
                          {req.summary}
                        </span>
                        <span className="shrink-0 rounded-full border border-emerald/25 bg-emerald-soft px-2 py-0.5 text-[10px] font-bold text-emerald">
                          {t("analysis.requirementStatus.satisfied")}
                        </span>
                      </div>
                      {req.reason && (
                        <p className="mt-1 text-[11px] leading-relaxed text-muted break-words">
                          {req.reason}
                        </p>
                      )}
                      {onInspectEvidence &&
                        (req.evidenceRefs.length > 0 || req.factRefs.length > 0) && (
                          <div className="mt-2">
                            <button
                              type="button"
                              onClick={() =>
                                onInspectEvidence({
                                  requirementId: req.requirementId,
                                  factId: req.factRefs[0] ?? null,
                                  evidenceRefs: req.evidenceRefs,
                                })
                              }
                              className="inline-flex items-center gap-1 text-[11px] font-semibold text-primary hover:underline"
                            >
                              <FileSearch className="size-3 shrink-0" aria-hidden="true" />
                              <span>{t("analysis.inspectEvidence")}</span>
                            </button>
                          </div>
                        )}
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div className="rounded-lg border border-line bg-surface-2/70 p-3">
              <h3 className="flex items-center gap-1.5 text-xs font-bold text-foreground">
                <XCircle className="size-3.5 shrink-0 text-amber" aria-hidden="true" />
                <span>
                  {t("analysis.missingRequirements")} ({normalized.missingRequirements.length})
                </span>
              </h3>
              {normalized.missingRequirements.length === 0 ? (
                <p className="mt-2 text-xs text-muted">
                  {t("analysis.noMissingRequirements")}
                </p>
              ) : (
                <ul className="mt-2 space-y-2 text-xs">
                  {normalized.missingRequirements.map((req) => (
                    <li
                      key={req.requirementId}
                      className="rounded-lg border border-amber/25 bg-surface p-2.5"
                    >
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <span className="font-medium text-foreground break-words">
                          {req.summary}
                        </span>
                        <span
                          className={cn(
                            "shrink-0 rounded-full border px-2 py-0.5 text-[10px] font-bold",
                            req.verdict === "contradicted"
                              ? "border-rose/30 bg-rose-soft text-rose"
                              : "border-amber/30 bg-amber-soft text-amber"
                          )}
                        >
                          {t(`analysis.requirementStatus.${req.verdict}`)}
                        </span>
                      </div>
                      {req.reason && (
                        <p className="mt-1 text-[11px] leading-relaxed text-muted break-words">
                          {req.reason}
                        </p>
                      )}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        )}

      {!normalized.isRestricted && hasLimitationsOrMissing && (
        <div className="rounded-lg border border-amber/25 bg-amber-soft/60 p-3 text-xs">
          <h3 className="flex items-center gap-1.5 font-bold text-amber">
            <AlertTriangle className="size-3.5 shrink-0" aria-hidden="true" />
            <span>{t("analysis.limitations")}</span>
          </h3>
          <ul className="mt-1.5 list-disc space-y-1 pl-4 text-foreground">
            {normalized.hasTruncation && (
              <li className="max-w-[75ch] break-words leading-relaxed">
                {t("analysis.truncationNotice")}
              </li>
            )}
            {normalized.limitations.map((limitation, idx) => (
              <li key={idx} className="max-w-[75ch] break-words leading-relaxed">
                {limitation}
              </li>
            ))}
            {normalized.missingSources.map((src, idx) => (
              <li key={`src-${idx}`} className="max-w-[75ch] break-words leading-relaxed">
                <span className="font-semibold">{t("analysis.missingSources")}: </span>
                {t(`analysis.source.${src}`, src)}
              </li>
            ))}
          </ul>
        </div>
      )}

      {!normalized.isRestricted && normalized.nextChecks.length > 0 && (
        <div className="rounded-lg border border-line bg-surface-2/60 p-3 text-xs">
          <h3 className="font-bold text-foreground">{t("analysis.nextChecks")}</h3>
          <ul className="mt-1.5 list-disc space-y-1 pl-4 text-muted">
            {normalized.nextChecks.map((check, idx) => (
              <li key={idx} className="max-w-[75ch] break-words leading-relaxed text-foreground">
                {check}
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
