"use client";

import React, { useCallback, useEffect, useId, useRef, useState } from "react";
import { flushSync } from "react-dom";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import {
  ArrowLeft,
  BookmarkCheck,
  ChevronDown,
  Download,
  Loader2,
  Lock,
  Pencil,
  Pin,
  PinOff,
  Printer,
  RefreshCw,
  RotateCcw,
  Trash2,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { useLanguage } from "@/context/LanguageContext";
import {
  ApiError,
  deleteSavedAnalysis,
  downloadSavedAnalysisExport,
  fetchSavedAnalysis,
  updateSavedAnalysis,
} from "@/lib/api-client";
import { SavedAnalysis } from "@/types/api";
import { AnalysisSnapshotView } from "@/components/analyses/AnalysisSnapshotView";
import { ModalDialog } from "@/components/analyses/ModalDialog";
import { formatIsoDateTime } from "@/components/analyses/analysis-contract";
import { usePrintMode } from "@/components/analyses/usePrintMode";
import { cn } from "@/lib/utils";

interface ExportAttempt {
  format: "csv" | "html";
  artifactKey?: string;
  label?: string;
}

export default function AnalysisDetailPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const { user, isAuthenticated } = useAuth();
  const { t, locale } = useLanguage();
  const { isPrintMode, setPrintMode } = usePrintMode();

  const analysisId = typeof params?.id === "string" ? decodeURIComponent(params.id) : "";

  const [analysis, setAnalysis] = useState<SavedAnalysis | null>(null);
  const [loading, setLoading] = useState(true);
  const [notFound, setNotFound] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [pinBusy, setPinBusy] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  const [renameOpen, setRenameOpen] = useState(false);
  const [renameTitle, setRenameTitle] = useState("");
  const [renameValidationError, setRenameValidationError] = useState<string | null>(null);
  const [renameSubmitError, setRenameSubmitError] = useState<string | null>(null);
  const [renaming, setRenaming] = useState(false);

  const [deleteOpen, setDeleteOpen] = useState(false);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [deleting, setDeleting] = useState(false);

  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState<string | null>(null);
  const [lastExportAttempt, setLastExportAttempt] = useState<ExportAttempt | null>(null);
  const [csvMenuOpen, setCsvMenuOpen] = useState(false);
  const [printError, setPrintError] = useState<string | null>(null);

  const renameTitleId = useId();
  const renameInputId = useId();
  const renameErrorId = useId();
  const deleteTitleId = useId();
  const deleteDescId = useId();
  const csvMenuId = useId();
  const csvDisabledReasonId = useId();

  const requestIdRef = useRef(0);
  const activeControllerRef = useRef<AbortController | null>(null);
  const activeExportControllerRef = useRef<AbortController | null>(null);
  const csvMenuContainerRef = useRef<HTMLDivElement | null>(null);
  const csvTriggerRef = useRef<HTMLButtonElement | null>(null);
  const activeViewKeyRef = useRef("");
  const viewGenerationRef = useRef(0);
  activeViewKeyRef.current = JSON.stringify([user.id, user.role, analysisId]);

  const captureActionGuard = () => {
    const generation = viewGenerationRef.current;
    const viewKey = activeViewKeyRef.current;
    return () => generation === viewGenerationRef.current && viewKey === activeViewKeyRef.current;
  };

  useEffect(() => {
    viewGenerationRef.current += 1;
    activeControllerRef.current?.abort();
    activeExportControllerRef.current?.abort();
    activeExportControllerRef.current = null;
    requestIdRef.current += 1;
    setAnalysis(null);
    setNotFound(false);
    setLoadError(null);
    setActionError(null);
    setPinBusy(false);
    setRenameOpen(false);
    setRenaming(false);
    setRenameSubmitError(null);
    setDeleteOpen(false);
    setDeleting(false);
    setDeleteError(null);
    setExporting(false);
    setExportError(null);
    setLastExportAttempt(null);
    setCsvMenuOpen(false);
    setPrintError(null);
    setPrintMode(false);
    return () => {
      viewGenerationRef.current += 1;
      activeExportControllerRef.current?.abort();
    };
  }, [user.id, user.role, analysisId, setPrintMode]);

  useEffect(() => {
    if (!csvMenuOpen) return;

    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        setCsvMenuOpen(false);
        csvTriggerRef.current?.focus();
      }
    };

    const handlePointerDown = (event: MouseEvent) => {
      if (
        csvMenuContainerRef.current &&
        !csvMenuContainerRef.current.contains(event.target as Node)
      ) {
        setCsvMenuOpen(false);
      }
    };

    document.addEventListener("keydown", handleKeyDown);
    document.addEventListener("mousedown", handlePointerDown);
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      document.removeEventListener("mousedown", handlePointerDown);
    };
  }, [csvMenuOpen]);

  const load = useCallback(async () => {
    if (!isAuthenticated || !analysisId) return;
    activeControllerRef.current?.abort();
    const controller = new AbortController();
    activeControllerRef.current = controller;
    const requestId = ++requestIdRef.current;

    setLoading(true);
    setNotFound(false);
    setLoadError(null);
    try {
      const result = await fetchSavedAnalysis(analysisId, controller.signal);
      if (controller.signal.aborted || requestId !== requestIdRef.current) return;
      setAnalysis(result);
    } catch (err) {
      if (controller.signal.aborted || requestId !== requestIdRef.current) return;
      if (err instanceof ApiError && err.status === 404) {
        setNotFound(true);
      } else {
        const message =
          err instanceof ApiError && err.message.trim()
            ? err.message
            : t("analyses.loadError");
        setLoadError(message);
      }
    } finally {
      if (!controller.signal.aborted && requestId === requestIdRef.current) {
        setLoading(false);
      }
    }
  }, [analysisId, isAuthenticated, t, user.id, user.role]);

  useEffect(() => {
    void load();
    return () => {
      activeControllerRef.current?.abort();
      requestIdRef.current += 1;
    };
  }, [load]);

  const handleTogglePin = async () => {
    if (!analysis) return;
    const isCurrentView = captureActionGuard();
    setPinBusy(true);
    setActionError(null);
    try {
      const updated = await updateSavedAnalysis(analysis.id, { pinned: !analysis.pinned });
      if (!isCurrentView()) return;
      setAnalysis(updated);
    } catch (err) {
      if (!isCurrentView()) return;
      const message =
        err instanceof ApiError && err.message.trim() ? err.message : t("analyses.pinError");
      setActionError(message);
    } finally {
      if (isCurrentView()) setPinBusy(false);
    }
  };

  const openRename = () => {
    if (!analysis || analysis.restricted) return;
    setRenameTitle(analysis.title);
    setRenameValidationError(null);
    setRenameSubmitError(null);
    setRenameOpen(true);
  };

  const handleRenameSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!analysis) return;
    const trimmed = renameTitle.trim();
    if (!trimmed) {
      setRenameValidationError(t("analyses.renameEmptyError"));
      return;
    }
    setRenameValidationError(null);
    setRenameSubmitError(null);
    const isCurrentView = captureActionGuard();
    setRenaming(true);
    try {
      const updated = await updateSavedAnalysis(analysis.id, { title: trimmed });
      if (!isCurrentView()) return;
      setAnalysis(updated);
      setRenameOpen(false);
    } catch (err) {
      if (!isCurrentView()) return;
      const message =
        err instanceof ApiError && err.message.trim()
          ? err.message
          : t("analyses.renameError");
      setRenameSubmitError(message);
    } finally {
      if (isCurrentView()) setRenaming(false);
    }
  };

  const handleDeleteConfirm = async () => {
    if (!analysis) return;
    const isCurrentView = captureActionGuard();
    setDeleteError(null);
    setDeleting(true);
    try {
      await deleteSavedAnalysis(analysis.id);
      if (!isCurrentView()) return;
      setDeleteOpen(false);
      router.push("/analyses");
    } catch (err) {
      if (!isCurrentView()) return;
      const message =
        err instanceof ApiError && err.message.trim()
          ? err.message
          : t("analyses.deleteError");
      setDeleteError(message);
    } finally {
      if (isCurrentView()) setDeleting(false);
    }
  };

  const handleRerun = () => {
    const question = analysis?.snapshot?.response.question?.trim();
    if (!analysis || analysis.restricted || !question) return;
    const params = new URLSearchParams({
      q: question,
      reference_analysis_id: analysis.id,
      turn_id: window.crypto.randomUUID(),
    });
    router.push(`/workspace?${params.toString()}`);
  };

  const handleExport = async (
    format: "csv" | "html",
    artifactKey?: string,
    label?: string
  ) => {
    if (!analysis || analysis.restricted || exporting) return;
    const isCurrentView = captureActionGuard();
    activeExportControllerRef.current?.abort();
    const controller = new AbortController();
    activeExportControllerRef.current = controller;
    setCsvMenuOpen(false);
    setExportError(null);
    setLastExportAttempt({ format, artifactKey, label });
    setExporting(true);
    try {
      await downloadSavedAnalysisExport(analysis.id, format, artifactKey, controller.signal, locale);
    } catch (err) {
      if (!isCurrentView() || controller.signal.aborted) return;
      setExportError(
        err instanceof ApiError && err.message.trim()
          ? err.message
          : t("analyses.exportError")
      );
    } finally {
      if (activeExportControllerRef.current === controller) {
        activeExportControllerRef.current = null;
      }
      if (isCurrentView()) setExporting(false);
    }
  };

  const handlePrint = () => {
    if (!analysis || analysis.restricted || !analysis.snapshot) return;
    setPrintError(null);
    setCsvMenuOpen(false);
    flushSync(() => {
      setPrintMode(true);
    });
    try {
      window.print();
    } catch {
      setPrintMode(false);
      setPrintError(t("analyses.printError"));
    }
  };

  if (loading && !analysis) {
    return (
      <div
        role="status"
        aria-atomic="true"
        className="flex flex-col items-center justify-center gap-2 rounded-xl border border-line bg-surface p-12 text-center text-xs text-muted shadow-card"
      >
        <Loader2
          className="size-6 animate-spin text-primary motion-reduce:animate-none"
          aria-hidden="true"
        />
        <span>{t("analyses.loading")}</span>
      </div>
    );
  }

  if (notFound) {
    return (
      <div className="rounded-xl border border-line bg-surface p-8 shadow-card space-y-3">
        <h1 className="text-lg font-bold text-foreground">{t("analyses.notFoundTitle")}</h1>
        <p className="max-w-[72ch] text-xs leading-relaxed text-muted">
          {t("analyses.notFoundDesc")}
        </p>
        <Link
          href="/analyses"
          className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-line bg-surface px-3.5 py-2 text-xs font-bold text-primary hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
        >
          <ArrowLeft className="size-3.5" aria-hidden="true" />
          <span>{t("analyses.backToList")}</span>
        </Link>
      </div>
    );
  }

  if (loadError && !analysis) {
    return (
      <div className="space-y-4">
        <Link
          href="/analyses"
          className="inline-flex items-center gap-1.5 text-xs font-semibold text-primary hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
        >
          <ArrowLeft className="size-3.5" aria-hidden="true" />
          <span>{t("analyses.backToList")}</span>
        </Link>
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose/30 bg-rose-soft p-4 text-xs text-rose"
        >
          <span className="font-medium">{loadError}</span>
          <button
            type="button"
            onClick={() => void load()}
            className="inline-flex min-h-[32px] items-center gap-1.5 rounded-lg border border-rose/30 bg-surface px-3 py-1 font-bold text-rose hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
          >
            <RefreshCw className="size-3.5" aria-hidden="true" />
            <span>{t("analyses.retry")}</span>
          </button>
        </div>
      </div>
    );
  }

  if (!analysis) return null;

  const createdAtText = formatIsoDateTime(analysis.created_at, locale);
  const updatedAtText = formatIsoDateTime(analysis.updated_at, locale);
  const exportArtifacts = analysis.export_artifacts ?? [];
  const hasExportArtifacts = exportArtifacts.length > 0;
  const canPrintBriefing = !analysis.restricted && Boolean(analysis.snapshot);

  return (
    <div className="space-y-5">
      {/* Header & Actions */}
      <div className="flex flex-col gap-4 border-b border-line pb-4 lg:flex-row lg:items-start lg:justify-between">
        <div className="min-w-0 space-y-2">
          <Link
            href="/analyses"
            data-print-hide="true"
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-primary hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2"
          >
            <ArrowLeft className="size-3.5" aria-hidden="true" />
            <span>{t("analyses.backToList")}</span>
          </Link>

          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="min-w-0 break-words text-xl font-extrabold tracking-tight text-foreground sm:text-2xl">
              {analysis.title}
            </h1>
            {analysis.pinned && (
              <span className="inline-flex items-center gap-1 whitespace-nowrap rounded-full border border-primary/25 bg-primary-soft px-2.5 py-0.5 text-[11px] font-bold text-primary">
                <BookmarkCheck className="size-3 shrink-0" aria-hidden="true" />
                <span>{t("analyses.pinnedBadge")}</span>
              </span>
            )}
            {analysis.restricted && (
              <span className="inline-flex items-center gap-1 whitespace-nowrap rounded-full border border-line-strong bg-surface-2 px-2.5 py-0.5 text-[11px] font-bold text-foreground">
                <Lock className="size-3 shrink-0" aria-hidden="true" />
                <span>{t("analyses.restrictedBadge")}</span>
              </span>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted tabular-nums">
            {createdAtText && (
              <span>
                {t("analyses.createdAt")}: {createdAtText}
              </span>
            )}
            {updatedAtText && (
              <span>
                {t("analyses.updatedAt")}: {updatedAtText}
              </span>
            )}
          </div>
        </div>

        <div data-print-hide="true" className="flex flex-wrap items-center gap-2 shrink-0">
          <button
            type="button"
            disabled={pinBusy}
            onClick={() => void handleTogglePin()}
            className={cn(
              "inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border px-3 py-1.5 text-xs font-semibold transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 disabled:opacity-50 motion-reduce:transition-none",
              analysis.pinned
                ? "border-primary/30 bg-primary-soft text-primary hover:bg-primary-soft/80"
                : "border-line bg-surface text-foreground hover:bg-surface-2"
            )}
          >
            {pinBusy ? (
              <Loader2
                className="size-3.5 animate-spin motion-reduce:animate-none"
                aria-hidden="true"
              />
            ) : analysis.pinned ? (
              <PinOff className="size-3.5 shrink-0" aria-hidden="true" />
            ) : (
              <Pin className="size-3.5 shrink-0" aria-hidden="true" />
            )}
            <span>{analysis.pinned ? t("analyses.unpin") : t("analyses.pin")}</span>
          </button>

          <button
            type="button"
            disabled={analysis.restricted}
            title={analysis.restricted ? t("analyses.restrictedBadge") : t("analyses.rename")}
            onClick={openRename}
            className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-line bg-surface px-3 py-1.5 text-xs font-semibold text-foreground transition hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 disabled:cursor-not-allowed disabled:opacity-45 motion-reduce:transition-none"
          >
            <Pencil className="size-3.5 shrink-0" aria-hidden="true" />
            <span>{t("analyses.rename")}</span>
          </button>

          <button
            type="button"
            disabled={analysis.restricted || !analysis.snapshot?.response.question}
            title={analysis.restricted ? t("analyses.restrictedBadge") : undefined}
            onClick={handleRerun}
            className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-line bg-surface px-3 py-1.5 text-xs font-semibold text-foreground transition hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 disabled:cursor-not-allowed disabled:opacity-45 motion-reduce:transition-none"
          >
            <RotateCcw className="size-3.5 shrink-0" aria-hidden="true" />
            <span>{t("workspace.retryAction")}</span>
          </button>

          <button
            type="button"
            disabled={!canPrintBriefing}
            title={
              analysis.restricted
                ? t("analyses.restrictedBadge")
                : !analysis.snapshot
                  ? t("analyses.snapshotUnavailableTitle")
                  : t("analyses.printBriefing")
            }
            onClick={handlePrint}
            className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-line bg-surface px-3 py-1.5 text-xs font-semibold text-foreground transition hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 disabled:cursor-not-allowed disabled:opacity-45 motion-reduce:transition-none"
          >
            <Printer className="size-3.5 shrink-0" aria-hidden="true" />
            <span>{t("analyses.printBriefing")}</span>
          </button>

          <button
            type="button"
            disabled={analysis.restricted || exporting}
            onClick={() => void handleExport("html")}
            title={analysis.restricted ? t("analyses.restrictedBadge") : t("analyses.exportHtml")}
            className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-line bg-surface px-3 py-1.5 text-xs font-semibold text-foreground transition hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 disabled:cursor-not-allowed disabled:opacity-45 motion-reduce:transition-none"
          >
            {exporting ? (
              <Loader2
                className="size-3.5 animate-spin motion-reduce:animate-none"
                aria-hidden="true"
              />
            ) : (
              <Download className="size-3.5 shrink-0" aria-hidden="true" />
            )}
            <span>{exporting ? t("analyses.exporting") : t("analyses.exportHtml")}</span>
          </button>

          <div ref={csvMenuContainerRef} className="relative">
            <button
              ref={csvTriggerRef}
              type="button"
              disabled={analysis.restricted || exporting || !hasExportArtifacts}
              aria-expanded={hasExportArtifacts ? csvMenuOpen : false}
              aria-controls={hasExportArtifacts ? csvMenuId : undefined}
              aria-describedby={
                analysis.restricted || !hasExportArtifacts ? csvDisabledReasonId : undefined
              }
              title={
                analysis.restricted
                  ? t("analyses.restrictedBadge")
                  : !hasExportArtifacts
                    ? t("analyses.exportCsvUnavailable")
                    : t("analyses.exportCsv")
              }
              onClick={() => setCsvMenuOpen((open) => !open)}
              className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-line bg-surface px-3 py-1.5 text-xs font-semibold text-foreground transition hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 disabled:cursor-not-allowed disabled:opacity-45 motion-reduce:transition-none"
            >
              <Download className="size-3.5 shrink-0" aria-hidden="true" />
              <span>{t("analyses.exportCsv")}</span>
              <ChevronDown className="size-3.5 shrink-0 text-muted" aria-hidden="true" />
            </button>
            {(analysis.restricted || !hasExportArtifacts) && (
              <span id={csvDisabledReasonId} className="sr-only">
                {analysis.restricted
                  ? t("analyses.restrictedBadge")
                  : t("analyses.exportCsvUnavailable")}
              </span>
            )}

            {csvMenuOpen && hasExportArtifacts && (
              <div
                id={csvMenuId}
                role="region"
                aria-label={t("analyses.exportCsv")}
                className="absolute left-0 z-20 mt-1 max-h-72 min-w-[13rem] max-w-[calc(100vw-5.5rem)] overflow-y-auto rounded-lg border border-line bg-surface p-1.5 shadow-card sm:left-auto sm:right-0 sm:min-w-60 sm:max-w-sm"
              >
                {exportArtifacts.map((artifact) => (
                  <button
                    key={artifact.artifact_key}
                    type="button"
                    disabled={analysis.restricted || exporting}
                    onClick={() =>
                      void handleExport("csv", artifact.artifact_key, artifact.title)
                    }
                    className="block w-full rounded-md px-2.5 py-2 text-left text-xs text-foreground hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-50"
                  >
                    <span className="break-words font-medium">
                      {t("analyses.exportCsvArtifact").replace("{title}", artifact.title)}
                    </span>
                    <span className="ml-1 font-mono text-[11px] tabular-nums text-muted">
                      ({artifact.row_count}/{artifact.total_row_count}
                      {artifact.truncated ? ` · ${t("analyses.truncatedShort")}` : ""})
                    </span>
                  </button>
                ))}
              </div>
            )}
          </div>

          <button
            type="button"
            onClick={() => {
              setDeleteError(null);
              setDeleteOpen(true);
            }}
            className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-line bg-surface px-3 py-1.5 text-xs font-semibold text-rose transition hover:bg-rose-soft focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 motion-reduce:transition-none"
          >
            <Trash2 className="size-3.5 shrink-0" aria-hidden="true" />
            <span>{t("analyses.delete")}</span>
          </button>
        </div>
      </div>

      {actionError && (
        <div
          role="alert"
          data-print-hide="true"
          className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose/30 bg-rose-soft p-3.5 text-xs text-rose"
        >
          <span className="font-medium">{actionError}</span>
          <button
            type="button"
            onClick={() => void handleTogglePin()}
            className="inline-flex min-h-[32px] items-center gap-1.5 rounded-lg border border-rose/30 bg-surface px-3 py-1 font-bold text-rose hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
          >
            <RefreshCw className="size-3.5" aria-hidden="true" />
            <span>{t("analyses.retry")}</span>
          </button>
        </div>
      )}

      {printError && (
        <div
          role="alert"
          data-print-hide="true"
          className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose/30 bg-rose-soft p-3.5 text-xs text-rose"
        >
          <span className="font-medium">{printError}</span>
          <button
            type="button"
            onClick={handlePrint}
            className="inline-flex min-h-[32px] items-center gap-1.5 rounded-lg border border-rose/30 bg-surface px-3 py-1 font-bold text-rose hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
          >
            <Printer className="size-3.5" aria-hidden="true" />
            <span>{t("analyses.printBriefing")}</span>
          </button>
        </div>
      )}

      {exportError && (
        <div
          role="alert"
          data-print-hide="true"
          className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose/30 bg-rose-soft p-3.5 text-xs text-rose"
        >
          <span className="min-w-0 break-words font-medium">
            {exportError}
            {lastExportAttempt?.label ? ` (${lastExportAttempt.label})` : ""}
          </span>
          {lastExportAttempt && (
            <button
              type="button"
              disabled={exporting}
              onClick={() =>
                void handleExport(
                  lastExportAttempt.format,
                  lastExportAttempt.artifactKey,
                  lastExportAttempt.label
                )
              }
              className="inline-flex min-h-[32px] shrink-0 items-center gap-1.5 rounded-lg border border-rose/30 bg-surface px-3 py-1 font-bold text-rose hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-50"
            >
              <RefreshCw className="size-3.5" aria-hidden="true" />
              <span>{t("analyses.retryExport")}</span>
            </button>
          )}
        </div>
      )}

      <AnalysisSnapshotView
        analysis={analysis}
        evidenceDisabledReason={t("analysis.evidenceUnavailable")}
        forcePrintMode={isPrintMode}
      />

      {/* Rename Modal */}
      <ModalDialog
        open={renameOpen}
        title={t("analyses.renameTitle")}
        titleId={renameTitleId}
        closeLabel={t("common.cancel")}
        onClose={() => setRenameOpen(false)}
        preventClose={renaming}
      >
        <form onSubmit={handleRenameSubmit} className="space-y-4" noValidate>
          {renameSubmitError && (
            <div
              role="alert"
              className="rounded-lg border border-rose/30 bg-rose-soft p-3 text-xs font-medium text-rose"
            >
              {renameSubmitError}
            </div>
          )}

          <div className="space-y-1.5">
            <label htmlFor={renameInputId} className="block text-xs font-semibold text-foreground">
              {t("analyses.renameLabel")}
            </label>
            <input
              id={renameInputId}
              type="text"
              value={renameTitle}
              disabled={renaming}
              maxLength={220}
              placeholder={t("analyses.renamePlaceholder")}
              aria-invalid={Boolean(renameValidationError)}
              aria-describedby={renameValidationError ? renameErrorId : undefined}
              onChange={(event) => {
                setRenameTitle(event.target.value);
                if (renameValidationError) setRenameValidationError(null);
              }}
              className="w-full rounded-lg border border-line-strong bg-surface px-3 py-2 text-sm text-foreground placeholder:text-muted focus:border-primary focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-60"
            />
            {renameValidationError && (
              <p id={renameErrorId} role="alert" className="text-xs font-medium text-rose">
                {renameValidationError}
              </p>
            )}
          </div>

          <div className="flex flex-wrap items-center justify-end gap-2">
            <button
              type="button"
              disabled={renaming}
              onClick={() => setRenameOpen(false)}
              className="min-h-[36px] rounded-lg border border-line bg-surface px-3.5 py-2 text-xs font-semibold text-foreground hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-50"
            >
              {t("common.cancel")}
            </button>
            <button
              type="submit"
              disabled={renaming}
              className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg bg-primary px-4 py-2 text-xs font-bold text-white hover:bg-primary-strong focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-60"
            >
              {renaming && (
                <Loader2
                  className="size-3.5 animate-spin motion-reduce:animate-none"
                  aria-hidden="true"
                />
              )}
              <span>{t("analyses.renameSave")}</span>
            </button>
          </div>
        </form>
      </ModalDialog>

      {/* Delete Confirmation Modal */}
      <ModalDialog
        open={deleteOpen}
        title={t("analyses.deleteTitle")}
        titleId={deleteTitleId}
        description={t("analyses.deleteConfirm")}
        descriptionId={deleteDescId}
        closeLabel={t("common.cancel")}
        onClose={() => setDeleteOpen(false)}
        preventClose={deleting}
      >
        <div className="space-y-4">
          <p className="break-words rounded-lg border border-line bg-surface-2 p-3 text-xs font-semibold text-foreground">
            {analysis.title}
          </p>
          <p className="text-xs leading-relaxed text-muted">
            {t("analyses.deleteNoteSourceKept")}
          </p>

          {deleteError && (
            <div
              role="alert"
              className="rounded-lg border border-rose/30 bg-rose-soft p-3 text-xs font-medium text-rose"
            >
              {deleteError}
            </div>
          )}

          <div className="flex flex-wrap items-center justify-end gap-2">
            <button
              type="button"
              disabled={deleting}
              onClick={() => setDeleteOpen(false)}
              className="min-h-[36px] rounded-lg border border-line bg-surface px-3.5 py-2 text-xs font-semibold text-foreground hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-50"
            >
              {t("common.cancel")}
            </button>
            <button
              type="button"
              disabled={deleting}
              onClick={() => void handleDeleteConfirm()}
              className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg bg-rose px-4 py-2 text-xs font-bold text-white hover:opacity-90 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-60"
            >
              {deleting && (
                <Loader2
                  className="size-3.5 animate-spin motion-reduce:animate-none"
                  aria-hidden="true"
                />
              )}
              <span>{t("analyses.deleteAction")}</span>
            </button>
          </div>
        </div>
      </ModalDialog>
    </div>
  );
}
