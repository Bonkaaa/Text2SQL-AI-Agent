"use client";

import React, { useCallback, useEffect, useId, useRef, useState } from "react";
import Link from "next/link";
import {
  Bookmark,
  BookmarkCheck,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  Loader2,
  Lock,
  Pencil,
  Pin,
  PinOff,
  RefreshCw,
  Trash2,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { useLanguage } from "@/context/LanguageContext";
import {
  ApiError,
  deleteSavedAnalysis,
  fetchSavedAnalyses,
  updateSavedAnalysis,
} from "@/lib/api-client";
import { SavedAnalysis } from "@/types/api";
import { ModalDialog } from "@/components/analyses/ModalDialog";
import { formatIsoDateTime } from "@/components/analyses/analysis-contract";
import { cn } from "@/lib/utils";

const PAGE_SIZE = 12;

type FilterMode = "all" | "pinned";

export default function AnalysesListPage() {
  const { user, isAuthenticated } = useAuth();
  const { t, locale } = useLanguage();

  const [filter, setFilter] = useState<FilterMode>("all");
  const [offset, setOffset] = useState(0);
  const [listState, setListState] = useState<{ items: SavedAnalysis[]; total: number }>({
    items: [],
    total: 0,
  });
  const { items, total } = listState;
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);

  const [pinningIds, setPinningIds] = useState<Record<string, boolean>>({});
  const [pinError, setPinError] = useState<{ item: SavedAnalysis; message: string } | null>(null);

  const [renamingItem, setRenamingItem] = useState<SavedAnalysis | null>(null);
  const [renameTitle, setRenameTitle] = useState("");
  const [renameValidationError, setRenameValidationError] = useState<string | null>(null);
  const [renameSubmitError, setRenameSubmitError] = useState<string | null>(null);
  const [renaming, setRenaming] = useState(false);

  const [deletingItem, setDeletingItem] = useState<SavedAnalysis | null>(null);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [deleting, setDeleting] = useState(false);

  const renameTitleId = useId();
  const renameInputId = useId();
  const renameErrorId = useId();
  const deleteTitleId = useId();
  const deleteDescId = useId();

  const requestIdRef = useRef(0);
  const activeControllerRef = useRef<AbortController | null>(null);
  const viewStateRef = useRef({ filter, offset, userId: user.id });
  viewStateRef.current = { filter, offset, userId: user.id };

  useEffect(() => {
    activeControllerRef.current?.abort();
    requestIdRef.current += 1;
    setFilter("all");
    setOffset(0);
    setListState({ items: [], total: 0 });
    setPinningIds({});
    setLoadError(null);
    setPinError(null);
    setRenamingItem(null);
    setDeletingItem(null);
  }, [user.id]);

  const load = useCallback(async () => {
    if (!isAuthenticated) return;
    activeControllerRef.current?.abort();
    const controller = new AbortController();
    activeControllerRef.current = controller;
    const requestId = ++requestIdRef.current;

    setLoading(true);
    setLoadError(null);
    try {
      const res = await fetchSavedAnalyses(
        {
          offset,
          limit: PAGE_SIZE,
          pinned: filter === "pinned" ? true : undefined,
        },
        controller.signal
      );
      if (controller.signal.aborted || requestId !== requestIdRef.current) return;
      setListState({ items: res.items, total: res.total });
    } catch (err) {
      if (controller.signal.aborted || requestId !== requestIdRef.current) return;
      const message =
        err instanceof ApiError && err.message.trim()
          ? err.message
          : t("analyses.loadError");
      setLoadError(message);
    } finally {
      if (!controller.signal.aborted && requestId === requestIdRef.current) {
        setLoading(false);
      }
    }
  }, [filter, isAuthenticated, offset, t, user.id]);

  const loadRef = useRef(load);
  loadRef.current = load;

  useEffect(() => {
    void load();
    return () => {
      activeControllerRef.current?.abort();
      requestIdRef.current += 1;
    };
  }, [load]);

  useEffect(() => {
    if (!loading && offset > 0 && items.length === 0 && total > 0) {
      setOffset(Math.max(0, offset - PAGE_SIZE));
    }
  }, [items.length, loading, offset, total]);

  const handleFilterChange = (nextFilter: FilterMode) => {
    if (nextFilter === filter) return;
    setFilter(nextFilter);
    setOffset(0);
    setPinError(null);
  };

  const handleTogglePin = async (item: SavedAnalysis) => {
    const startedUserId = user.id;
    setPinningIds((prev) => ({ ...prev, [item.id]: true }));
    setPinError(null);
    try {
      const updated = await updateSavedAnalysis(item.id, { pinned: !item.pinned });
      if (viewStateRef.current.userId !== startedUserId) return;

      const { filter: currentFilter } = viewStateRef.current;
      if (currentFilter === "pinned" && !updated.pinned) {
        setListState((prev) => {
          if (!prev.items.some((entry) => entry.id === updated.id)) return prev;
          return {
            items: prev.items.filter((entry) => entry.id !== updated.id),
            total: Math.max(0, prev.total - 1),
          };
        });
      } else {
        setListState((prev) => ({
          ...prev,
          items: prev.items.map((entry) => (entry.id === updated.id ? updated : entry)),
        }));
      }
    } catch (err) {
      if (viewStateRef.current.userId !== startedUserId) return;
      const message =
        err instanceof ApiError && err.message.trim() ? err.message : t("analyses.pinError");
      setPinError({ item, message });
    } finally {
      setPinningIds((prev) => {
        if (!prev[item.id]) return prev;
        const next = { ...prev };
        delete next[item.id];
        return next;
      });
    }
  };

  const openRenameDialog = (item: SavedAnalysis) => {
    setRenamingItem(item);
    setRenameTitle(item.title);
    setRenameValidationError(null);
    setRenameSubmitError(null);
  };

  const handleRenameSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!renamingItem) return;
    const trimmed = renameTitle.trim();
    if (!trimmed) {
      setRenameValidationError(t("analyses.renameEmptyError"));
      return;
    }
    const startedUserId = user.id;
    const targetId = renamingItem.id;
    setRenameValidationError(null);
    setRenameSubmitError(null);
    setRenaming(true);
    try {
      const updated = await updateSavedAnalysis(targetId, { title: trimmed });
      if (viewStateRef.current.userId !== startedUserId) return;
      setListState((prev) => ({
        ...prev,
        items: prev.items.map((entry) => (entry.id === updated.id ? updated : entry)),
      }));
      setRenamingItem(null);
    } catch (err) {
      if (viewStateRef.current.userId !== startedUserId) return;
      const message =
        err instanceof ApiError && err.message.trim()
          ? err.message
          : t("analyses.renameError");
      setRenameSubmitError(message);
    } finally {
      setRenaming(false);
    }
  };

  const openDeleteDialog = (item: SavedAnalysis) => {
    setDeletingItem(item);
    setDeleteError(null);
  };

  const handleDeleteConfirm = async () => {
    if (!deletingItem) return;
    const startedUserId = user.id;
    const removedId = deletingItem.id;
    setDeleteError(null);
    setDeleting(true);
    try {
      await deleteSavedAnalysis(removedId);
      if (viewStateRef.current.userId !== startedUserId) return;
      setDeletingItem(null);
      let willStepBack = false;
      setListState((prev) => {
        const remaining = prev.items.filter((entry) => entry.id !== removedId);
        const nextTotal = Math.max(0, prev.total - 1);
        if (remaining.length === 0 && viewStateRef.current.offset > 0 && nextTotal > 0) {
          willStepBack = true;
        }
        return {
          items: remaining,
          total: nextTotal,
        };
      });
      if (!willStepBack) {
        void loadRef.current();
      }
    } catch (err) {
      if (viewStateRef.current.userId !== startedUserId) return;
      const message =
        err instanceof ApiError && err.message.trim()
          ? err.message
          : t("analyses.deleteError");
      setDeleteError(message);
    } finally {
      setDeleting(false);
    }
  };

  const startIndex = total === 0 ? 0 : offset + 1;
  const endIndex = Math.min(total, offset + items.length);
  const hasPrevious = offset > 0;
  const hasNext = offset + PAGE_SIZE < total;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
        <div className="min-w-0">
          <h1 className="text-2xl font-extrabold tracking-tight text-foreground md:text-3xl">
            {t("analyses.title")}
          </h1>
          <p className="mt-1.5 max-w-[72ch] text-xs leading-relaxed text-muted md:text-sm">
            {t("analyses.description")}
          </p>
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
            href="/overview"
            className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-line bg-surface px-3 py-2 text-xs font-semibold text-primary transition hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 motion-reduce:transition-none"
          >
            <Pin className="size-3.5" aria-hidden="true" />
            <span>{t("nav.overview")}</span>
          </Link>
        </div>
      </div>

      {/* Filter Bar & Live Count */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div
          role="tablist"
          aria-label={t("analyses.title")}
          className="inline-flex items-center gap-1 rounded-xl border border-line bg-surface-2 p-1"
        >
          {(["all", "pinned"] as const).map((mode) => {
            const active = filter === mode;
            return (
              <button
                key={mode}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => handleFilterChange(mode)}
                className={cn(
                  "min-h-[32px] whitespace-nowrap rounded-lg px-3 py-1.5 text-xs font-semibold transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 motion-reduce:transition-none",
                  active
                    ? "bg-surface text-primary shadow-xs"
                    : "text-muted hover:bg-surface/60 hover:text-foreground"
                )}
              >
                {mode === "all" ? t("analyses.filterAll") : t("analyses.filterPinned")}
              </button>
            );
          })}
        </div>

        <div role="status" aria-atomic="true" className="text-xs text-muted tabular-nums">
          {loading
            ? t("analyses.loading")
            : total > 0
              ? t("analyses.paginationSummary")
                  .replace("{start}", String(startIndex))
                  .replace("{end}", String(endIndex))
                  .replace("{total}", String(total))
              : null}
        </div>
      </div>

      {/* Load or Pin Error Banner */}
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
            <span>{t("analyses.retry")}</span>
          </button>
        </div>
      )}

      {pinError && (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose/30 bg-rose-soft p-3.5 text-xs text-rose"
        >
          <span className="font-medium">{pinError.message}</span>
          <button
            type="button"
            onClick={() => void handleTogglePin(pinError.item)}
            className="inline-flex min-h-[32px] items-center gap-1.5 rounded-lg border border-rose/30 bg-surface px-3 py-1 font-bold text-rose hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
          >
            <RefreshCw className="size-3.5" aria-hidden="true" />
            <span>{t("analyses.retry")}</span>
          </button>
        </div>
      )}

      {/* Main Ledger Surface */}
      <section
        aria-label={t("analyses.title")}
        className="overflow-hidden rounded-xl border border-line bg-surface shadow-card"
      >
        {loading && items.length === 0 ? (
          <div className="flex flex-col items-center justify-center gap-2 p-10 text-center text-xs text-muted">
            <Loader2
              className="size-5 animate-spin text-primary motion-reduce:animate-none"
              aria-hidden="true"
            />
            <span>{t("analyses.loading")}</span>
          </div>
        ) : items.length === 0 && !loadError ? (
          <div className="flex flex-col items-center justify-center gap-3 p-10 text-center">
            <div className="grid size-10 place-items-center rounded-xl border border-line bg-surface-2 text-muted">
              <Bookmark className="size-5" aria-hidden="true" />
            </div>
            <div className="max-w-md space-y-1">
              <h2 className="text-sm font-bold text-foreground">
                {filter === "pinned"
                  ? t("analyses.emptyPinnedTitle")
                  : t("analyses.emptyAllTitle")}
              </h2>
              <p className="text-xs leading-relaxed text-muted">
                {filter === "pinned"
                  ? t("analyses.emptyPinnedDesc")
                  : t("analyses.emptyAllDesc")}
              </p>
            </div>
            <div className="flex flex-wrap items-center justify-center gap-2 pt-1">
              {filter === "pinned" ? (
                <button
                  type="button"
                  onClick={() => handleFilterChange("all")}
                  className="min-h-[36px] rounded-lg border border-line bg-surface px-3.5 py-2 text-xs font-semibold text-foreground hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
                >
                  {t("analyses.showAll")}
                </button>
              ) : (
                <Link
                  href="/workspace"
                  className="inline-flex min-h-[36px] items-center rounded-lg bg-primary px-3.5 py-2 text-xs font-bold text-white hover:bg-primary-strong focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
                >
                  {t("analyses.goToWorkspace")}
                </Link>
              )}
            </div>
          </div>
        ) : (
          <ul className="divide-y divide-line">
            {items.map((item) => {
              const updatedText = formatIsoDateTime(item.updated_at, locale);
              const createdText = formatIsoDateTime(item.created_at, locale);
              const isPinBusy = Boolean(pinningIds[item.id]);

              return (
                <li
                  key={item.id}
                  className="flex flex-col gap-3 p-4 transition-colors hover:bg-surface-2/50 lg:flex-row lg:items-center lg:justify-between motion-reduce:transition-none"
                >
                  <div className="min-w-0 flex-1 space-y-1.5">
                    <div className="flex flex-wrap items-center gap-2">
                      <Link
                        href={`/analyses/${encodeURIComponent(item.id)}`}
                        className="min-w-0 break-words text-sm font-bold text-foreground hover:text-primary hover:underline focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2"
                      >
                        {item.title}
                      </Link>
                      {item.pinned && (
                        <span className="inline-flex items-center gap-1 whitespace-nowrap rounded-full border border-primary/25 bg-primary-soft px-2 py-0.5 text-[11px] font-bold text-primary">
                          <BookmarkCheck className="size-3 shrink-0" aria-hidden="true" />
                          <span>{t("analyses.pinnedBadge")}</span>
                        </span>
                      )}
                      {item.restricted && (
                        <span className="inline-flex items-center gap-1 whitespace-nowrap rounded-full border border-line-strong bg-surface-2 px-2 py-0.5 text-[11px] font-bold text-foreground">
                          <Lock className="size-3 shrink-0" aria-hidden="true" />
                          <span>{t("analyses.restrictedBadge")}</span>
                        </span>
                      )}
                    </div>

                    <div className="flex flex-wrap items-center gap-x-4 gap-y-1 text-[11px] text-muted tabular-nums">
                      {createdText && (
                        <span>
                          {t("analyses.createdAt")}: {createdText}
                        </span>
                      )}
                      {updatedText && (
                        <span>
                          {t("analyses.updatedAt")}: {updatedText}
                        </span>
                      )}
                    </div>
                  </div>

                  <div className="flex flex-wrap items-center gap-2 shrink-0">
                    <Link
                      href={`/analyses/${encodeURIComponent(item.id)}`}
                      className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-line bg-surface px-3 py-1.5 text-xs font-bold text-primary transition hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 motion-reduce:transition-none"
                    >
                      <span>{t("analyses.open")}</span>
                      <ExternalLink className="size-3.5 shrink-0" aria-hidden="true" />
                    </Link>

                    <button
                      type="button"
                      disabled={isPinBusy}
                      aria-label={`${item.pinned ? t("analyses.unpin") : t("analyses.pin")}: ${item.title}`}
                      title={item.pinned ? t("analyses.unpin") : t("analyses.pin")}
                      onClick={() => void handleTogglePin(item)}
                      className={cn(
                        "inline-flex min-h-[36px] min-w-[36px] items-center justify-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-semibold transition focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 disabled:opacity-50 motion-reduce:transition-none",
                        item.pinned
                          ? "border-primary/30 bg-primary-soft text-primary hover:bg-primary-soft/80"
                          : "border-line bg-surface text-foreground hover:bg-surface-2"
                      )}
                    >
                      {isPinBusy ? (
                        <Loader2
                          className="size-3.5 animate-spin motion-reduce:animate-none"
                          aria-hidden="true"
                        />
                      ) : item.pinned ? (
                        <PinOff className="size-3.5 shrink-0" aria-hidden="true" />
                      ) : (
                        <Pin className="size-3.5 shrink-0" aria-hidden="true" />
                      )}
                      <span className="hidden sm:inline">
                        {item.pinned ? t("analyses.unpin") : t("analyses.pin")}
                      </span>
                    </button>

                    <button
                      type="button"
                      disabled={item.restricted}
                      aria-label={`${t("analyses.rename")}: ${item.title}`}
                      title={item.restricted ? t("analyses.restrictedBadge") : t("analyses.rename")}
                      onClick={() => openRenameDialog(item)}
                      className="inline-flex min-h-[36px] min-w-[36px] items-center justify-center gap-1.5 rounded-lg border border-line bg-surface px-2.5 py-1.5 text-xs font-semibold text-foreground transition hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 disabled:cursor-not-allowed disabled:opacity-45 motion-reduce:transition-none"
                    >
                      <Pencil className="size-3.5 shrink-0" aria-hidden="true" />
                      <span className="hidden lg:inline">{t("analyses.rename")}</span>
                    </button>

                    <button
                      type="button"
                      aria-label={`${t("analyses.delete")}: ${item.title}`}
                      title={t("analyses.delete")}
                      onClick={() => openDeleteDialog(item)}
                      className="inline-flex min-h-[36px] min-w-[36px] items-center justify-center gap-1.5 rounded-lg border border-line bg-surface px-2.5 py-1.5 text-xs font-semibold text-rose transition hover:bg-rose-soft focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 motion-reduce:transition-none"
                    >
                      <Trash2 className="size-3.5 shrink-0" aria-hidden="true" />
                      <span className="hidden lg:inline">{t("analyses.delete")}</span>
                    </button>
                  </div>
                </li>
              );
            })}
          </ul>
        )}

        {/* Pagination */}
        {(hasPrevious || hasNext) && (
          <div className="flex items-center justify-between gap-3 border-t border-line bg-surface-2/60 px-4 py-3 text-xs">
            <button
              type="button"
              disabled={!hasPrevious || loading}
              onClick={() => setOffset(Math.max(0, offset - PAGE_SIZE))}
              className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-line bg-surface px-3 py-1.5 font-semibold text-foreground transition hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-45 motion-reduce:transition-none"
            >
              <ChevronLeft className="size-4" aria-hidden="true" />
              <span>{t("analyses.previousPage")}</span>
            </button>
            <button
              type="button"
              disabled={!hasNext || loading}
              onClick={() => setOffset(offset + PAGE_SIZE)}
              className="inline-flex min-h-[36px] items-center gap-1.5 rounded-lg border border-line bg-surface px-3 py-1.5 font-semibold text-foreground transition hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary disabled:opacity-45 motion-reduce:transition-none"
            >
              <span>{t("analyses.nextPage")}</span>
              <ChevronRight className="size-4" aria-hidden="true" />
            </button>
          </div>
        )}
      </section>

      {/* Rename Modal */}
      <ModalDialog
        open={Boolean(renamingItem)}
        title={t("analyses.renameTitle")}
        titleId={renameTitleId}
        closeLabel={t("common.cancel")}
        onClose={() => setRenamingItem(null)}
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
              onClick={() => setRenamingItem(null)}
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
        open={Boolean(deletingItem)}
        title={t("analyses.deleteTitle")}
        titleId={deleteTitleId}
        description={t("analyses.deleteConfirm")}
        descriptionId={deleteDescId}
        closeLabel={t("common.cancel")}
        onClose={() => setDeletingItem(null)}
        preventClose={deleting}
      >
        <div className="space-y-4">
          {deletingItem && (
            <p className="break-words rounded-lg border border-line bg-surface-2 p-3 text-xs font-semibold text-foreground">
              {deletingItem.title}
            </p>
          )}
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
              onClick={() => setDeletingItem(null)}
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
