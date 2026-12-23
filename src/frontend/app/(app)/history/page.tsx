"use client";

import React, { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import {
  AlertTriangle,
  Check,
  Clock,
  Code2,
  Copy,
  Loader2,
  MessageSquare,
  Plus,
  RefreshCw,
  Search,
  ShieldAlert,
  X,
} from "lucide-react";
import Link from "next/link";
import { useQueryHistory } from "@/hooks/useQueryHistory";
import { useAuth } from "@/context/AuthContext";
import { useLanguage } from "@/context/LanguageContext";
import { QueryHistoryItem, QueryHistoryStatus } from "@/types/api";

type StatusFilter = QueryHistoryStatus | "ALL";
type SourceFilter = "ALL" | "chat" | "sql";

interface HistoryFilters {
  search: string;
  status: StatusFilter;
  actor: string;
  source: SourceFilter;
  fromDate: string;
  toDate: string;
}

const defaultFilters: HistoryFilters = {
  search: "",
  status: "ALL",
  actor: "",
  source: "ALL",
  fromDate: "",
  toDate: "",
};

function localDateBoundary(value: string, exclusiveEnd = false): string | undefined {
  if (!value) return undefined;
  const [year, month, day] = value.split("-").map(Number);
  return new Date(year, month - 1, day + (exclusiveEnd ? 1 : 0)).toISOString();
}

export default function HistoryPage() {
  const router = useRouter();
  const { user, isAuthenticated } = useAuth();
  const { t, locale } = useLanguage();
  const isAdmin = isAuthenticated && user.role === "Admin";
  const [adminMode, setAdminMode] = useState<"system" | "mine">("system");
  const [personalFilters, setPersonalFilters] = useState<HistoryFilters>(defaultFilters);
  const [systemFilters, setSystemFilters] = useState<HistoryFilters>(defaultFilters);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [selectedItem, setSelectedItem] = useState<QueryHistoryItem | null>(null);
  const dialogRef = useRef<HTMLElement>(null);
  const systemMode = isAdmin && adminMode === "system";

  const personalHistory = useQueryHistory(personalFilters.search, personalFilters.status, {
    enabled: isAuthenticated && !systemMode,
    sessionKey: user.id,
  });
  const systemHistory = useQueryHistory(systemFilters.search, systemFilters.status, {
    enabled: isAuthenticated && systemMode,
    admin: true,
    sessionKey: user.id,
    actor: systemFilters.actor,
    source: systemFilters.source,
    from_ts: localDateBoundary(systemFilters.fromDate),
    to_ts: localDateBoundary(systemFilters.toDate, true),
  });
  const history = systemMode ? systemHistory : personalHistory;
  const filters = systemMode ? systemFilters : personalFilters;
  const setFilters = systemMode ? setSystemFilters : setPersonalFilters;
  const allCount = Object.values(history.counts).reduce((sum, count) => sum + count, 0);

  const statusTabs: { id: StatusFilter; label: string; count: number }[] = [
    { id: "ALL", label: t("history.allRuns"), count: allCount },
    { id: "SUCCESS", label: t("history.statusSuccess"), count: history.counts.SUCCESS },
    { id: "PARTIAL", label: t("history.partial"), count: history.counts.PARTIAL },
    { id: "BLOCKED", label: t("history.blocked"), count: history.counts.BLOCKED },
    { id: "ERROR", label: t("history.errors"), count: history.counts.ERROR },
    { id: "PENDING", label: t("history.pending"), count: history.counts.PENDING },
  ];

  useEffect(() => {
    if (!systemMode) setSelectedItem(null);
  }, [systemMode]);

  useEffect(() => {
    setAdminMode("system");
    setPersonalFilters(defaultFilters);
    setSystemFilters(defaultFilters);
    setSelectedItem(null);
  }, [user.id]);

  useEffect(() => {
    if (!selectedItem) return;
    const previouslyFocused = document.activeElement as HTMLElement | null;
    dialogRef.current?.focus();
    const closeOnEscape = (event: KeyboardEvent) => {
      if (event.key === "Escape") setSelectedItem(null);
      if (event.key !== "Tab") return;
      const focusable = dialogRef.current?.querySelectorAll<HTMLElement>(
        'button, a[href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
      );
      if (!focusable?.length) return;
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && (document.activeElement === first || document.activeElement === dialogRef.current)) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => {
      window.removeEventListener("keydown", closeOnEscape);
      previouslyFocused?.focus();
    };
  }, [selectedItem]);

  const openItem = (item: QueryHistoryItem) => {
    if (systemMode) {
      setSelectedItem(item);
      return;
    }
    if (item.source === "sql" && item.sql_run_id) {
      const parameter = item.status === "PENDING" ? "active" : "run";
      router.push(`/sql?${parameter}=${encodeURIComponent(item.sql_run_id)}`);
      return;
    }
    if (item.conversation_id) {
      const params = new URLSearchParams({ conversation: item.conversation_id });
      if (item.turn_id) params.set("turn", item.turn_id);
      router.push(`/workspace?${params.toString()}`);
    }
  };

  const copySQL = async (item: QueryHistoryItem) => {
    if (!item.sql) return;
    try {
      await navigator.clipboard.writeText(item.sql);
      setCopiedId(item.id);
      window.setTimeout(() => setCopiedId(null), 1800);
    } catch {
      setCopiedId(null);
    }
  };

  const statusLabel = (status: QueryHistoryStatus) => {
    if (status === "SUCCESS") return t("history.statusSuccess");
    if (status === "PARTIAL") return t("history.partial");
    if (status === "BLOCKED") return t("history.blocked");
    if (status === "ERROR") return t("history.errors");
    return t("history.pending");
  };

  const setMode = (mode: "system" | "mine") => {
    setSelectedItem(null);
    setAdminMode(mode);
  };
  const dateTime = new Intl.DateTimeFormat(locale, { dateStyle: "short", timeStyle: "short" });
  const actorName = selectedItem?.actor_name?.trim() || t("history.actorUnknown");

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
        <div>
          <div className="mb-1.5 text-[10px] font-extrabold uppercase tracking-widest text-primary">
            {t("history.eyebrow")}
          </div>
          <h1 className="text-2xl font-extrabold tracking-tight text-foreground md:text-3xl">
            {t("history.title")}
          </h1>
          <p className="mt-1 max-w-2xl text-xs leading-relaxed text-muted md:text-sm">
            {systemMode ? t("history.adminDescription") : t("history.description")}
          </p>
        </div>
        <Link href="/workspace" className="inline-flex items-center gap-2 rounded-lg bg-primary px-3.5 py-2 text-xs font-bold text-white shadow-sm transition hover:bg-primary-strong">
          <Plus className="size-4" aria-hidden />
          <span>{t("history.newQuery")}</span>
        </Link>
      </div>

      {isAdmin && (
        <div role="tablist" aria-label={t("history.title")} className="inline-flex items-center gap-1 rounded-xl border border-line bg-surface-2 p-1">
          {(["system", "mine"] as const).map((mode) => {
            const active = adminMode === mode;
            return (
              <button key={mode} type="button" role="tab" aria-selected={active} onClick={() => setMode(mode)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold transition ${active ? "bg-surface text-primary shadow-xs" : "text-muted hover:bg-surface/50 hover:text-foreground"}`}>
                {mode === "system" ? t("history.adminModeAll") : t("history.adminModeMine")}
              </button>
            );
          })}
        </div>
      )}

      <div className="space-y-3">
        <div className="flex flex-col items-stretch justify-between gap-3 xl:flex-row xl:items-center">
          <div role="tablist" aria-label={t("history.statusAll")} className="flex items-center gap-1 overflow-x-auto rounded-xl border border-line bg-surface-2 p-1">
            {statusTabs.map((tab) => {
              const active = filters.status === tab.id;
              return (
                <button key={tab.id} role="tab" aria-selected={active} type="button" onClick={() => setFilters((current) => ({ ...current, status: tab.id }))}
                  className={`flex items-center gap-1.5 whitespace-nowrap rounded-lg px-3 py-1.5 text-xs font-semibold transition ${active ? "bg-surface text-primary shadow-xs" : "text-muted hover:bg-surface/50 hover:text-foreground"}`}>
                  <span>{tab.label}</span>
                  <span className={`rounded-full px-1.5 py-0.5 font-mono text-[10px] tabular-nums ${active ? "bg-primary-soft text-primary" : "bg-surface text-muted"}`}>
                    {tab.count}
                  </span>
                </button>
              );
            })}
          </div>
          <div className="flex h-9 w-full items-center gap-2 rounded-lg border border-line bg-surface px-2.5 text-xs text-muted xl:w-80">
            <Search className="size-3.5 shrink-0" aria-hidden />
            <input aria-label={t("history.searchPlaceholder")} type="search" placeholder={t("history.searchPlaceholder")} value={filters.search}
              onChange={(event) => setFilters((current) => ({ ...current, search: event.target.value }))} className="w-full border-0 bg-transparent text-xs text-foreground outline-none placeholder:text-muted" />
          </div>
        </div>

        {systemMode && (
          <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
            <input type="search" aria-label={t("history.actorPlaceholder")} placeholder={t("history.actorPlaceholder")} value={systemFilters.actor}
              onChange={(event) => setSystemFilters((current) => ({ ...current, actor: event.target.value }))}
              className="h-9 rounded-lg border border-line bg-surface px-3 text-xs text-foreground outline-none placeholder:text-muted focus:border-primary" />
            <select aria-label={t("history.colSource")} value={systemFilters.source}
              onChange={(event) => setSystemFilters((current) => ({ ...current, source: event.target.value as SourceFilter }))}
              className="h-9 rounded-lg border border-line bg-surface px-3 text-xs text-foreground outline-none focus:border-primary">
              <option value="ALL">{t("history.sourceAll")}</option>
              <option value="chat">{t("history.sourceChat")}</option>
              <option value="sql">{t("history.sourceSql")}</option>
            </select>
            <label className="flex h-9 items-center gap-2 rounded-lg border border-line bg-surface px-3 text-xs text-muted">
              <span className="shrink-0">{t("history.dateFrom")}</span>
              <input type="date" aria-label={t("history.dateFrom")} value={systemFilters.fromDate}
                onChange={(event) => setSystemFilters((current) => ({ ...current, fromDate: event.target.value }))}
                className="min-w-0 flex-1 bg-transparent text-xs text-foreground outline-none" />
            </label>
            <label className="flex h-9 items-center gap-2 rounded-lg border border-line bg-surface px-3 text-xs text-muted">
              <span className="shrink-0">{t("history.dateTo")}</span>
              <input type="date" aria-label={t("history.dateTo")} value={systemFilters.toDate}
                onChange={(event) => setSystemFilters((current) => ({ ...current, toDate: event.target.value }))}
                className="min-w-0 flex-1 bg-transparent text-xs text-foreground outline-none" />
            </label>
          </div>
        )}
      </div>

      {history.error && (
        <div role="alert" className="flex items-center justify-between rounded-lg border border-rose/30 bg-rose-soft/40 p-3 text-xs text-rose">
          <span>{t("history.loadError")}</span>
          <button type="button" onClick={history.refresh} className="inline-flex items-center gap-1.5 font-semibold underline">
            <RefreshCw className="size-3.5" aria-hidden />{t("history.retry")}
          </button>
        </div>
      )}

      <div className="overflow-hidden rounded-xl border border-line bg-surface shadow-card">
        <div className="overflow-x-auto">
          <table className="w-full whitespace-nowrap text-left text-xs">
            <thead className="border-b border-line bg-surface-2 text-[10px] font-bold uppercase text-muted">
              <tr>
                {systemMode && <th className="p-3">{t("history.colActor")}</th>}
                <th className="p-3">{t("history.colQuestion")}</th>
                {systemMode && <th className="p-3">{t("history.colSource")}</th>}
                <th className="p-3">{t("history.colStatus")}</th>
                <th className="p-3 text-right">{t("history.colRows")}</th>
                <th className="p-3 text-right">{t("history.colTime")}</th>
                <th className="p-3">{t("history.colTimestamp")}</th>
                <th className="p-3 text-right">{t("history.colActions")}</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {history.loading ? (
                <tr><td colSpan={systemMode ? 8 : 6} className="p-10 text-center text-muted"><Loader2 className="mx-auto mb-2 size-5 animate-spin text-primary" aria-hidden />{t("common.loading")}</td></tr>
              ) : history.historyItems.length === 0 && !history.error ? (
                <tr><td colSpan={systemMode ? 8 : 6} className="p-10 text-center text-xs text-muted">{t("history.empty")}</td></tr>
              ) : history.historyItems.map((item) => (
                <tr key={item.id} className="transition hover:bg-surface-2/60">
                  {systemMode && (
                    <td className="max-w-48 p-3">
                      <strong className="block truncate text-xs text-foreground">{item.actor_name?.trim() || t("history.actorUnknown")}</strong>
                      <span className="block truncate text-[10px] text-muted">{item.actor_email || "—"}</span>
                      <span className="block truncate font-mono text-[9px] text-muted">{item.actor_id || "—"}</span>
                    </td>
                  )}
                  <td className="max-w-sm p-3">
                    {!systemMode && <div className="mb-1 inline-flex items-center gap-1 rounded bg-surface-2 px-1.5 py-0.5 text-[9px] font-semibold text-muted">
                      {item.source === "sql" ? <Code2 className="size-3" aria-hidden /> : <MessageSquare className="size-3" aria-hidden />}
                      {t(item.source === "sql" ? "history.sourceSql" : "history.sourceChat")}
                    </div>}
                    <strong className="block truncate text-xs text-foreground">
                      {item.source === "sql" ? t("history.manualSql") : item.question}
                    </strong>
                    {item.sql && <div className="mt-0.5 flex items-center gap-1.5">
                      <code className="block max-w-xs truncate font-mono text-[10px] text-muted">{item.sql}</code>
                      <button type="button" onClick={() => void copySQL(item)} title={t("workspace.copySql")} aria-label={t("workspace.copySql")}
                        className="shrink-0 rounded p-1 text-muted hover:text-foreground">
                        {copiedId === item.id ? <Check className="size-3 text-emerald" aria-hidden /> : <Copy className="size-3" aria-hidden />}
                      </button>
                    </div>}
                  </td>
                  {systemMode && <td className="p-3 text-muted">{t(item.source === "sql" ? "history.sourceSql" : "history.sourceChat")}</td>}
                  <td className="p-3">
                    <span className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 text-[10px] font-bold ${item.status === "SUCCESS" ? "border-emerald/20 bg-emerald-soft text-emerald" : item.status === "PENDING" || item.status === "PARTIAL" ? "border-amber/20 bg-amber-soft text-amber" : item.status === "BLOCKED" ? "border-line bg-surface-2 text-muted" : "border-rose/20 bg-rose-soft text-rose"}`}>
                      {item.status === "SUCCESS" ? <Check className="size-3" aria-hidden /> : item.status === "BLOCKED" ? <ShieldAlert className="size-3" aria-hidden /> : item.status === "PENDING" ? <Clock className="size-3" aria-hidden /> : <AlertTriangle className="size-3" aria-hidden />}
                      {statusLabel(item.status)}
                    </span>
                  </td>
                  <td className="p-3 text-right font-mono tabular-nums text-muted">{item.row_count ?? "—"}</td>
                  <td className="p-3 text-right font-mono tabular-nums text-muted">{item.execution_time_ms == null ? "—" : `${Math.round(item.execution_time_ms)}ms`}</td>
                  <td className="p-3 text-[11px] text-muted">{dateTime.format(new Date(item.timestamp))}</td>
                  <td className="p-3 text-right">
                    <button type="button" onClick={() => openItem(item)} className="rounded-lg border border-line bg-surface px-2.5 py-1.5 text-xs font-bold text-primary shadow-xs transition hover:bg-surface-2">
                      {systemMode ? t("history.details") : t("history.open")}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {history.hasMore && !history.loading && (
          <div className="border-t border-line p-3 text-center">
            <button type="button" onClick={() => void history.loadMore()} disabled={history.loadingMore} className="inline-flex items-center gap-2 text-xs font-semibold text-primary disabled:opacity-50">
              {history.loadingMore && <Loader2 className="size-3.5 animate-spin" aria-hidden />}{t("history.loadMore")}
            </button>
          </div>
        )}
      </div>

      {systemMode && selectedItem && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/40 p-4" onMouseDown={(event) => {
          if (event.target === event.currentTarget) setSelectedItem(null);
        }}>
          <section ref={dialogRef} role="dialog" aria-modal="true" aria-labelledby="query-history-detail-title" tabIndex={-1}
            className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-line bg-surface p-5 shadow-2xl">
            <div className="mb-4 flex items-start justify-between gap-4">
              <div>
                <h2 id="query-history-detail-title" className="text-lg font-bold text-foreground">{t("history.details")}</h2>
                <p className="mt-1 text-xs text-muted">{actorName}{selectedItem.actor_email ? ` · ${selectedItem.actor_email}` : ""}</p>
              </div>
              <button type="button" aria-label={t("history.closeDetails")} onClick={() => setSelectedItem(null)}
                className="rounded-lg p-2 text-muted transition hover:bg-surface-2 hover:text-foreground">
                <X className="size-4" aria-hidden />
              </button>
            </div>
            <dl className="mb-5 grid grid-cols-2 gap-3 rounded-xl bg-surface-2 p-4 text-xs sm:grid-cols-3">
              <div><dt className="text-muted">{t("history.detailActor")}</dt><dd className="mt-1 font-semibold text-foreground">{actorName}</dd></div>
              <div><dt className="text-muted">{t("history.detailActorId")}</dt><dd className="mt-1 break-all font-mono text-foreground">{selectedItem.actor_id || "—"}</dd></div>
              <div><dt className="text-muted">{t("history.detailSource")}</dt><dd className="mt-1 font-semibold text-foreground">{t(selectedItem.source === "sql" ? "history.sourceSql" : "history.sourceChat")}</dd></div>
              <div><dt className="text-muted">{t("history.detailStatus")}</dt><dd className="mt-1 font-semibold text-foreground">{statusLabel(selectedItem.status)}</dd></div>
              <div><dt className="text-muted">{t("history.detailRows")}</dt><dd className="mt-1 font-mono text-foreground">{selectedItem.row_count ?? "—"}</dd></div>
              <div><dt className="text-muted">{t("history.detailDuration")}</dt><dd className="mt-1 font-mono text-foreground">{selectedItem.execution_time_ms == null ? "—" : `${Math.round(selectedItem.execution_time_ms)}ms`}</dd></div>
              <div><dt className="text-muted">{t("history.detailTimestamp")}</dt><dd className="mt-1 text-foreground">{dateTime.format(new Date(selectedItem.timestamp))}</dd></div>
            </dl>
            {selectedItem.source === "chat" && <div className="mb-4">
              <h3 className="mb-2 text-xs font-semibold text-muted">{t("history.colQuestion")}</h3>
              <p className="whitespace-pre-wrap text-sm text-foreground">{selectedItem.question}</p>
            </div>}
            {selectedItem.sql && <div>
              <h3 className="mb-2 text-xs font-semibold text-muted">SQL</h3>
              <pre className="overflow-x-auto rounded-xl border border-line bg-surface-2 p-4 text-xs leading-relaxed text-foreground"><code>{selectedItem.sql}</code></pre>
            </div>}
          </section>
        </div>
      )}
    </div>
  );
}
