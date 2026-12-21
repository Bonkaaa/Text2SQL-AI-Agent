"use client";

import React, { useCallback, useEffect, useId, useMemo, useRef, useState } from "react";
import Link from "next/link";
import {
  Bookmark,
  ExternalLink,
  Info,
  Loader2,
  Lock,
  Minus,
  PinOff,
  RefreshCw,
  RotateCcw,
  TrendingDown,
  TrendingUp,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { useLanguage } from "@/context/LanguageContext";
import {
  ApiError,
  fetchSavedAnalyses,
  fetchSavedAnalysis,
  updateSavedAnalysis,
} from "@/lib/api-client";
import { SavedAnalysis } from "@/types/api";
import { AnalysisScopeBar } from "@/components/workspace/AnalysisScopeBar";
import { VerificationSummary } from "@/components/workspace/VerificationSummary";
import {
  extractScopedKpis,
  formatIsoDateTime,
  isRecord,
  normalizeAnalysisScope,
} from "@/components/analyses/analysis-contract";
import { cn } from "@/lib/utils";

const PAGE_SIZE = 24;

interface PinnedOverviewEntry {
  summary: SavedAnalysis;
  detail: SavedAnalysis | null;
  detailError: boolean;
}

export default function OverviewPage() {
  const { user, isAuthenticated } = useAuth();
  const { t, locale } = useLanguage();

  const [entries, setEntries] = useState<PinnedOverviewEntry[]>([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [loadMoreError, setLoadMoreError] = useState<string | null>(null);
  const [unpinningKeys, setUnpinningKeys] = useState<Set<string>>(() => new Set());
  const [unpinError, setUnpinError] = useState<{ id: string; message: string } | null>(null);
  const [retryingCardKeys, setRetryingCardKeys] = useState<Set<string>>(() => new Set());
  const rerunReasonId = useId();

  const requestIdRef = useRef(0);
  const activeControllerRef = useRef<AbortController | null>(null);
  const userIdRef = useRef(user.id);
  userIdRef.current = user.id;
  const retrySequenceRef = useRef(0);
  const retryRequestsRef = useRef(new Map<string, number>());
  const unpinRequestsRef = useRef(new Set<string>());

  const cancelListRequest = useCallback(() => {
    activeControllerRef.current?.abort();
    activeControllerRef.current = null;
    requestIdRef.current += 1;
    setLoading(false);
    setLoadingMore(false);
  }, []);

  useEffect(() => {
    activeControllerRef.current?.abort();
    requestIdRef.current += 1;
    setEntries([]);
    setTotal(0);
    setLoadingMore(false);
    setLoadError(null);
    setLoadMoreError(null);
    setUnpinError(null);
    setUnpinningKeys(new Set());
    setRetryingCardKeys(new Set());
    retryRequestsRef.current.clear();
    unpinRequestsRef.current.clear();
  }, [user.id]);

  const hydrateEntries = useCallback(
    async (items: SavedAnalysis[], signal: AbortSignal): Promise<PinnedOverviewEntry[]> => {
      const settled = await Promise.allSettled(
        items.map(async (item) => {
          if (item.restricted) {
            return { summary: item, detail: item, detailError: false };
          }
          const detail = await fetchSavedAnalysis(item.id, signal);
          return { summary: item, detail, detailError: false };
        })
      );
      return settled.map((result, idx) => {
        if (result.status === "fulfilled") {
          return result.value;
        }
        return {
          summary: items[idx],
          detail: null,
          detailError: true,
        };
      });
    },
    []
  );

  const load = useCallback(async () => {
    if (!isAuthenticated) return;
    activeControllerRef.current?.abort();
    const controller = new AbortController();
    activeControllerRef.current = controller;
    const requestId = ++requestIdRef.current;

    setLoading(true);
    setLoadingMore(false);
    setLoadError(null);
    setLoadMoreError(null);
    try {
      const listRes = await fetchSavedAnalyses(
        { pinned: true, offset: 0, limit: PAGE_SIZE },
        controller.signal
      );
      if (controller.signal.aborted || requestId !== requestIdRef.current) return;

      const nextEntries = await hydrateEntries(listRes.items, controller.signal);
      if (controller.signal.aborted || requestId !== requestIdRef.current) return;

      setEntries(nextEntries);
      setTotal(listRes.total);
    } catch (err) {
      if (controller.signal.aborted || requestId !== requestIdRef.current) return;
      const message =
        err instanceof ApiError && err.message.trim()
          ? err.message
          : t("overview.loadError");
      setLoadError(message);
    } finally {
      if (!controller.signal.aborted && requestId === requestIdRef.current) {
        setLoading(false);
      }
    }
  }, [hydrateEntries, isAuthenticated, t, user.id]);

  useEffect(() => {
    void load();
    return () => {
      activeControllerRef.current?.abort();
      requestIdRef.current += 1;
    };
  }, [load]);

  const handleLoadMore = async () => {
    if (!isAuthenticated || loading || loadingMore || entries.length >= total) return;
    activeControllerRef.current?.abort();
    const controller = new AbortController();
    activeControllerRef.current = controller;
    const requestId = ++requestIdRef.current;

    setLoadingMore(true);
    setLoadMoreError(null);
    try {
      const listRes = await fetchSavedAnalyses(
        { pinned: true, offset: entries.length, limit: PAGE_SIZE },
        controller.signal
      );
      if (controller.signal.aborted || requestId !== requestIdRef.current) return;

      const nextEntries = await hydrateEntries(listRes.items, controller.signal);
      if (controller.signal.aborted || requestId !== requestIdRef.current) return;

      setEntries((prev) => {
        const existingIds = new Set(prev.map((entry) => entry.summary.id));
        const appended = nextEntries.filter((entry) => !existingIds.has(entry.summary.id));
        return [...prev, ...appended];
      });
      setTotal(listRes.total);
    } catch (err) {
      if (controller.signal.aborted || requestId !== requestIdRef.current) return;
      const message =
        err instanceof ApiError && err.message.trim()
          ? err.message
          : t("overview.loadMoreError");
      setLoadMoreError(message);
    } finally {
      if (!controller.signal.aborted && requestId === requestIdRef.current) {
        setLoadingMore(false);
      }
    }
  };

  const handleRetryCard = async (id: string) => {
    const ownerId = user.id;
    const requestKey = `${ownerId}:${id}`;
    const requestId = ++retrySequenceRef.current;
    retryRequestsRef.current.set(requestKey, requestId);
    setRetryingCardKeys((previous) => new Set(previous).add(requestKey));
    try {
      const detail = await fetchSavedAnalysis(id);
      if (userIdRef.current !== ownerId || retryRequestsRef.current.get(requestKey) !== requestId) return;
      setEntries((prev) =>
        userIdRef.current === ownerId
          ? prev.map((entry) =>
              entry.summary.id === id ? { ...entry, detail, detailError: false } : entry
            )
          : prev
      );
    } catch {
      if (userIdRef.current !== ownerId || retryRequestsRef.current.get(requestKey) !== requestId) return;
      setEntries((prev) =>
        userIdRef.current === ownerId
          ? prev.map((entry) =>
              entry.summary.id === id ? { ...entry, detailError: true } : entry
            )
          : prev
      );
    } finally {
      if (retryRequestsRef.current.get(requestKey) === requestId) {
        retryRequestsRef.current.delete(requestKey);
        if (userIdRef.current === ownerId) {
          setRetryingCardKeys((previous) => {
            const next = new Set(previous);
            next.delete(requestKey);
            return next;
          });
        }
      }
    }
  };

  const handleUnpin = async (id: string) => {
    const ownerId = user.id;
    const requestKey = `${ownerId}:${id}`;
    if (unpinRequestsRef.current.has(requestKey)) return;
    unpinRequestsRef.current.add(requestKey);
    cancelListRequest();
    setLoadMoreError(null);
    setUnpinningKeys((previous) => new Set(previous).add(requestKey));
    setUnpinError(null);
    try {
      await updateSavedAnalysis(id, { pinned: false });
      if (userIdRef.current !== ownerId || !unpinRequestsRef.current.has(requestKey)) return;
      cancelListRequest();
      setEntries((prev) =>
        userIdRef.current === ownerId ? prev.filter((entry) => entry.summary.id !== id) : prev
      );
      setTotal((prev) => userIdRef.current === ownerId ? Math.max(0, prev - 1) : prev);
    } catch (err) {
      if (userIdRef.current !== ownerId) return;
      const message =
        err instanceof ApiError && err.message.trim()
          ? err.message
          : t("overview.unpinError");
      setUnpinError({ id, message });
    } finally {
      unpinRequestsRef.current.delete(requestKey);
      if (userIdRef.current === ownerId) {
        setUnpinningKeys((previous) => {
          const next = new Set(previous);
          next.delete(requestKey);
          return next;
        });
      }
    }
  };

  const distinctScopeCount = useMemo(() => {
    const keys = new Set<string>();
    for (const entry of entries) {
      const record = entry.detail ?? entry.summary;
      if (record.restricted || !record.snapshot?.response) continue;
      const resp = record.snapshot.response;
      const ctx = isRecord(resp.analysis_context) ? resp.analysis_context : null;
      const meta = isRecord(resp.metadata) ? resp.metadata : null;
      keys.add(normalizeAnalysisScope(ctx, meta).scopeKey);
    }
    return keys.size;
  }, [entries]);

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
        <div className="min-w-0 space-y-1.5">
          <h1 className="text-2xl font-extrabold tracking-tight text-foreground md:text-3xl">
            {t("overview.title")}
          </h1>
          <p className="max-w-[72ch] text-xs leading-relaxed text-muted md:text-sm">
            {t("overview.description")}
          </p>
          <p className="text-[11px] font-semibold text-muted">{t("overview.readOnlyNote")}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2 shrink-0">
          <button
            type="button"
            onClick={() => void load()}
            disabled={loading}
            className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-line bg-surface px-3 py-2 text-xs font-semibold text-foreground transition hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 disabled:opacity-50 motion-reduce:transition-none"
          >
            <RefreshCw
              className={cn("size-3.5", loading && "animate-spin motion-reduce:animate-none")}
              aria-hidden="true"
            />
            <span>{t("analyses.refresh")}</span>
          </button>
          <Link
            href="/analyses"
            className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-line bg-surface px-3 py-2 text-xs font-semibold text-primary transition hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 motion-reduce:transition-none"
          >
            <span>{t("overview.manageAnalyses")}</span>
            <ExternalLink className="size-3.5" aria-hidden="true" />
          </Link>
        </div>
      </div>

      <span id={rerunReasonId} className="sr-only">
        {t("analyses.rerunDisabled")}
      </span>

      <div role="status" aria-atomic="true" className="text-xs text-muted tabular-nums">
        {loading
          ? t("overview.loading")
          : loadingMore
            ? t("overview.loadingMore")
            : total > entries.length
              ? t("overview.loadedOfTotal")
                  .replace("{loaded}", String(entries.length))
                  .replace("{total}", String(total))
              : `${t("overview.pinnedCount")}: ${total > 0 ? total : entries.length}`}
      </div>

      {loadError && (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose/30 bg-rose-soft p-3.5 text-xs text-rose"
        >
          <span className="font-medium">{loadError}</span>
          <button
            type="button"
            onClick={() => void load()}
            className="inline-flex min-h-[32px] items-center gap-1.5 rounded-lg border border-rose/30 bg-surface px-3 py-1 font-bold text-rose hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
          >
            <RefreshCw className="size-3.5" aria-hidden="true" />
            <span>{t("overview.retry")}</span>
          </button>
        </div>
      )}

      {unpinError && (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose/30 bg-rose-soft p-3.5 text-xs text-rose"
        >
          <span className="font-medium">{unpinError.message}</span>
          <button
            type="button"
            onClick={() => void handleUnpin(unpinError.id)}
            className="inline-flex min-h-[32px] items-center gap-1.5 rounded-lg border border-rose/30 bg-surface px-3 py-1 font-bold text-rose hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
          >
            <RefreshCw className="size-3.5" aria-hidden="true" />
            <span>{t("overview.retry")}</span>
          </button>
        </div>
      )}

      {distinctScopeCount > 1 && (
        <div
          role="note"
          className="flex items-start gap-2.5 rounded-xl border border-line-strong bg-surface-2 p-3.5 text-xs text-foreground"
        >
          <Info className="mt-0.5 size-4 shrink-0 text-primary" aria-hidden="true" />
          <p className="max-w-[75ch] leading-relaxed">{t("overview.distinctScopesNotice")}</p>
        </div>
      )}

      {loading && entries.length === 0 ? (
        <div className="flex flex-col items-center justify-center gap-2 rounded-xl border border-line bg-surface p-12 text-center text-xs text-muted shadow-card">
          <Loader2
            className="size-6 animate-spin text-primary motion-reduce:animate-none"
            aria-hidden="true"
          />
          <span>{t("overview.loading")}</span>
        </div>
      ) : entries.length === 0 && !loadError ? (
        <div className="flex flex-col items-center justify-center gap-3 rounded-xl border border-line bg-surface p-12 text-center shadow-card">
          <div className="grid size-10 place-items-center rounded-xl border border-line bg-surface-2 text-muted">
            <Bookmark className="size-5" aria-hidden="true" />
          </div>
          <div className="max-w-md space-y-1">
            <h2 className="text-sm font-bold text-foreground">{t("overview.emptyTitle")}</h2>
            <p className="text-xs leading-relaxed text-muted">{t("overview.emptyDesc")}</p>
          </div>
          <div className="flex flex-wrap items-center justify-center gap-2 pt-1">
            <Link
              href="/analyses"
              className="inline-flex min-h-[36px] items-center rounded-lg bg-primary px-3.5 py-2 text-xs font-bold text-white hover:bg-primary-strong focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
            >
              {t("overview.browseAnalyses")}
            </Link>
            <Link
              href="/workspace"
              className="inline-flex min-h-[36px] items-center rounded-lg border border-line bg-surface px-3.5 py-2 text-xs font-semibold text-foreground hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
            >
              {t("analyses.goToWorkspace")}
            </Link>
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
          {entries.map(({ summary, detail, detailError }) => {
            const record = detail ?? summary;
            const snapshot = record.snapshot ?? null;
            const response = snapshot?.response ?? null;
            const verification = isRecord(response?.verification)
              ? response.verification
              : isRecord(response?.response_package) && isRecord(response.response_package.verification)
                ? response.response_package.verification
                : null;
            const analysisContext = isRecord(response?.analysis_context)
              ? response.analysis_context
              : null;
            const metadata = isRecord(response?.metadata) ? response.metadata : null;
            const kpis = response && !record.restricted ? extractScopedKpis(response) : [];
            const directAnswer =
              typeof response?.final_answer === "string" && response.final_answer.trim()
                ? response.final_answer.trim()
                : isRecord(response?.response_package) &&
                    typeof response.response_package.direct_answer === "string" &&
                    response.response_package.direct_answer.trim()
                  ? response.response_package.direct_answer.trim()
                  : null;
            const sourceTime = formatIsoDateTime(
              snapshot?.source_created_at ?? record.created_at,
              locale
            );

            return (
              <article
                key={summary.id}
                className="flex min-w-0 flex-col justify-between gap-4 rounded-xl border border-line bg-surface p-4 shadow-card sm:p-5"
              >
                <div className="space-y-4">
                  {/* Card Header */}
                  <div className="flex flex-wrap items-start justify-between gap-3 border-b border-line pb-3">
                    <div className="min-w-0 flex-1 space-y-1.5">
                      <Link
                        href={`/analyses/${encodeURIComponent(summary.id)}`}
                        className="block min-w-0 break-words text-base font-bold text-foreground hover:text-primary hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2"
                      >
                        {record.title}
                      </Link>
                      <div className="flex flex-wrap items-center gap-2">
                        <VerificationSummary
                          compact
                          verification={verification}
                          responseStatus={response?.status ?? null}
                          responseType={
                            typeof response?.response_type === "string"
                              ? response.response_type
                              : null
                          }
                          isPartial={response?.is_partial ?? null}
                          restricted={record.restricted}
                          metadata={metadata}
                        />
                        {sourceTime && (
                          <span className="text-[11px] text-muted tabular-nums">
                            {t("overview.sourceTimestamp")}: {sourceTime}
                          </span>
                        )}
                      </div>
                    </div>

                    <div className="flex flex-wrap items-center gap-1.5 shrink-0">
                      <button
                        type="button"
                        disabled
                        aria-describedby={rerunReasonId}
                        title={t("analyses.rerunDisabled")}
                        aria-label={`${t("workspace.retryAction")}: ${record.title}`}
                        className="inline-flex min-h-[36px] min-w-[36px] cursor-not-allowed items-center justify-center rounded-lg border border-line bg-surface-2 px-2 text-xs font-semibold text-muted opacity-65"
                      >
                        <RotateCcw className="size-3.5 shrink-0" aria-hidden="true" />
                      </button>

                      <button
                        type="button"
                        disabled={unpinningKeys.has(`${user.id}:${summary.id}`)}
                        aria-label={`${t("overview.unpin")}: ${record.title}`}
                        title={t("overview.unpin")}
                        onClick={() => void handleUnpin(summary.id)}
                        className="inline-flex min-h-[36px] min-w-[36px] items-center justify-center gap-1.5 rounded-lg border border-line bg-surface px-2.5 py-1.5 text-xs font-semibold text-foreground transition hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 disabled:opacity-50 motion-reduce:transition-none"
                      >
                        {unpinningKeys.has(`${user.id}:${summary.id}`) ? (
                          <Loader2
                            className="size-3.5 animate-spin motion-reduce:animate-none"
                            aria-hidden="true"
                          />
                        ) : (
                          <PinOff className="size-3.5 shrink-0" aria-hidden="true" />
                        )}
                        <span className="hidden sm:inline">{t("overview.unpin")}</span>
                      </button>
                    </div>
                  </div>

                  {/* Card Body */}
                  {record.restricted ? (
                    <div className="flex items-start gap-2.5 rounded-lg border border-line-strong bg-surface-2 p-3 text-xs text-muted">
                      <Lock className="mt-0.5 size-4 shrink-0" aria-hidden="true" />
                      <p className="leading-relaxed text-foreground">
                        {t("overview.restrictedCardDesc")}
                      </p>
                    </div>
                  ) : detailError ? (
                    <div
                      role="alert"
                      className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-rose/30 bg-rose-soft p-3 text-xs text-rose"
                    >
                      <span>{t("overview.cardLoadError")}</span>
                      <button
                        type="button"
                        disabled={retryingCardKeys.has(`${user.id}:${summary.id}`)}
                        onClick={() => void handleRetryCard(summary.id)}
                        className="inline-flex min-h-[32px] items-center gap-1.5 rounded-lg border border-rose/30 bg-surface px-2.5 py-1 font-bold text-rose hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
                      >
                        <RefreshCw
                          className={cn(
                            "size-3.5",
                            retryingCardKeys.has(`${user.id}:${summary.id}`) && "animate-spin motion-reduce:animate-none"
                          )}
                          aria-hidden="true"
                        />
                        <span>{t("overview.retry")}</span>
                      </button>
                    </div>
                  ) : kpis.length > 0 ? (
                    <div
                      className={cn(
                        "grid grid-cols-1 gap-2.5",
                        kpis.length > 1 && "sm:grid-cols-2"
                      )}
                    >
                      {kpis.map((kpi) => {
                        const unitLabel =
                          kpi.currency ||
                          (kpi.unit && kpi.unit !== "unknown" ? kpi.unit : null);
                        return (
                          <div
                            key={kpi.id}
                            className="min-w-0 rounded-lg border border-line bg-surface-2/70 p-3"
                          >
                            <div className="flex flex-wrap items-start justify-between gap-1.5">
                              <div className="min-w-0 space-y-1">
                                <span className="block min-w-0 break-words text-[11px] font-semibold text-muted">
                                  {kpi.title}
                                </span>
                                {kpi.entityEntries.length > 0 && (
                                  <div className="flex flex-wrap items-center gap-1">
                                    {kpi.entityEntries.map((entry) => (
                                      <span
                                        key={`${entry.dimension}:${entry.value}`}
                                        title={`${entry.dimension}: ${entry.value}`}
                                        className="inline-flex max-w-full items-center rounded border border-primary/25 bg-primary-soft px-1.5 py-0.5 text-[10px] font-bold text-primary break-words"
                                      >
                                        {kpi.entityEntries.length === 1
                                          ? entry.value
                                          : `${entry.dimension}: ${entry.value}`}
                                      </span>
                                    ))}
                                  </div>
                                )}
                              </div>
                              <div className="flex shrink-0 flex-wrap items-center gap-1">
                                {kpi.periodLabel && (
                                  <span className="whitespace-nowrap rounded border border-line bg-surface px-1.5 py-0.5 text-[10px] font-medium text-muted">
                                    {kpi.periodLabel}
                                  </span>
                                )}
                                {kpi.rank !== null && (
                                  <span className="whitespace-nowrap rounded border border-line bg-surface px-1.5 py-0.5 font-mono text-[10px] font-semibold tabular-nums text-foreground">
                                    {t("analyses.rankLabel")} #{kpi.rank}
                                    {kpi.isTiedRank ? ` (${t("analyses.tiedRank")})` : ""}
                                  </span>
                                )}
                              </div>
                            </div>
                            <div className="mt-1.5 flex flex-wrap items-baseline gap-2">
                              <strong className="max-w-full overflow-x-auto whitespace-nowrap font-mono text-base font-extrabold tabular-nums text-foreground sm:text-lg">
                                {kpi.isUndefined
                                  ? t("analyses.undefinedMetric")
                                  : kpi.displayValue}
                              </strong>
                              {unitLabel && !kpi.isUndefined && (
                                <span className="whitespace-nowrap text-[11px] font-semibold text-muted">
                                  {unitLabel}
                                </span>
                              )}
                              {kpi.deltaText && (
                                <span className="inline-flex items-center gap-1 whitespace-nowrap rounded-full border border-line bg-surface px-2 py-0.5 font-mono text-[10px] font-semibold tabular-nums text-foreground">
                                  {kpi.deltaDirection === "increase" ? (
                                    <TrendingUp className="size-3 text-muted" aria-hidden="true" />
                                  ) : kpi.deltaDirection === "decrease" ? (
                                    <TrendingDown className="size-3 text-muted" aria-hidden="true" />
                                  ) : (
                                    <Minus className="size-3 text-muted" aria-hidden="true" />
                                  )}
                                  <span>{kpi.deltaText}</span>
                                </span>
                              )}
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  ) : (
                    <div className="space-y-1.5 rounded-lg border border-line bg-surface-2/60 p-3 text-xs">
                      {directAnswer && (
                        <p className="max-w-[72ch] break-words leading-relaxed text-foreground">
                          {directAnswer}
                        </p>
                      )}
                      <p className="text-[11px] leading-relaxed text-muted">
                        {t("overview.noExplicitKpi")}
                      </p>
                    </div>
                  )}

                  {/* Scoped context footer */}
                  {!detailError && (
                    <AnalysisScopeBar
                      compact
                      analysisContext={analysisContext}
                      verification={verification}
                      responseMetadata={metadata}
                      sourceCreatedAt={snapshot?.source_created_at ?? record.created_at}
                      sourceTitle={snapshot?.source_title}
                      restricted={record.restricted}
                    />
                  )}
                </div>

                <div className="flex items-center justify-end border-t border-line pt-3">
                  <Link
                    href={`/analyses/${encodeURIComponent(summary.id)}`}
                    className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-line bg-surface px-3 py-1.5 text-xs font-bold text-primary transition hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 motion-reduce:transition-none"
                  >
                    <span>{t("overview.openAnalysis")}</span>
                    <ExternalLink className="size-3.5 shrink-0" aria-hidden="true" />
                  </Link>
                </div>
              </article>
            );
          })}
        </div>
      )}
      {!loading && entries.length < total && (
        <div className="space-y-3">
          {loadMoreError && (
            <div
              role="alert"
              className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose/30 bg-rose-soft p-3.5 text-xs text-rose"
            >
              <span className="font-medium">{loadMoreError}</span>
              <button
                type="button"
                onClick={() => void handleLoadMore()}
                className="inline-flex min-h-[32px] items-center gap-1.5 rounded-lg border border-rose/30 bg-surface px-3 py-1 font-bold text-rose hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
              >
                <RefreshCw className="size-3.5" aria-hidden="true" />
                <span>{t("overview.retry")}</span>
              </button>
            </div>
          )}
          <div className="flex justify-center">
            <button
              type="button"
              disabled={loadingMore}
              onClick={() => void handleLoadMore()}
              className="inline-flex min-h-[38px] items-center gap-2 rounded-lg border border-line bg-surface px-4 py-2 text-xs font-bold text-primary shadow-card transition hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 disabled:opacity-55 motion-reduce:transition-none"
            >
              {loadingMore && (
                <Loader2
                  className="size-3.5 animate-spin motion-reduce:animate-none"
                  aria-hidden="true"
                />
              )}
              <span>
                {loadingMore
                  ? t("overview.loadingMore")
                  : t("overview.loadMore").replace(
                      "{remaining}",
                      String(Math.max(0, total - entries.length))
                    )}
              </span>
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
