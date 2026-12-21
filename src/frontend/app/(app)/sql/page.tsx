"use client";

import React, { Suspense, useEffect, useRef, useState } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { AlertTriangle, Check, Code2, Loader2, Play, Shield, X } from "lucide-react";
import { useLanguage } from "@/context/LanguageContext";
import { ApiError, createSQLRun, decideSQLRun, fetchSQLRun } from "@/lib/api-client";
import { SQLRunResponse } from "@/types/api";

function sqlErrorKey(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 403) return "sql.permissionError";
    if (error.status === 404) return "sql.runNotFound";
    if (error.status === 409) return "sql.conflictError";
    if (error.status === 422) return "sql.validationError";
    if (error.status >= 500) return "sql.serverError";
  }
  return "sql.requestError";
}

function SQLPageContent() {
  const searchParams = useSearchParams();
  const runFromHistory = searchParams?.get("run") || null;
  const activeRunId = searchParams?.get("active") || null;
  const pathname = usePathname();
  const router = useRouter();
  const { t } = useLanguage();
  const [sql, setSQL] = useState("");
  const [run, setRun] = useState<SQLRunResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [loadError, setLoadError] = useState<string | null>(null);
  const requestGeneration = useRef(0);
  const loadedRunId = useRef<string | null>(null);
  const loadedActiveRunId = useRef<string | null>(null);
  const pendingRequest = useRef<{ id: string; sql: string } | null>(null);

  const updateActiveRun = (runId: string | null) => {
    const params = new URLSearchParams(searchParams?.toString() || "");
    params.delete("run");
    if (runId) params.set("active", runId);
    else params.delete("active");
    const query = params.toString();
    router.replace(query ? `${pathname}?${query}` : pathname, { scroll: false });
  };

  useEffect(() => {
    if (!runFromHistory || activeRunId || loadedRunId.current === runFromHistory) return;
    loadedRunId.current = runFromHistory;
    const controller = new AbortController();
    setLoadError(null);
    void fetchSQLRun(runFromHistory, controller.signal)
      .then((previousRun) => {
        if (controller.signal.aborted) return;
        setSQL(previousRun.sql);
        setRun(null);
      })
      .catch((error: unknown) => {
        if (!controller.signal.aborted) setLoadError(sqlErrorKey(error));
      });
    return () => {
      controller.abort();
      if (loadedRunId.current === runFromHistory) loadedRunId.current = null;
    };
  }, [activeRunId, runFromHistory]);

  useEffect(() => {
    if (!activeRunId) {
      loadedActiveRunId.current = null;
      return;
    }
    if (busy || run?.id === activeRunId || loadedActiveRunId.current === activeRunId) return;
    loadedActiveRunId.current = activeRunId;
    const controller = new AbortController();
    setLoadError(null);
    let timer: ReturnType<typeof setTimeout> | undefined;
    let attempts = 0;
    const restore = async () => {
      try {
        const activeRun = await fetchSQLRun(activeRunId, controller.signal);
        if (controller.signal.aborted) return;
        setSQL(activeRun.sql);
        setRun(activeRun);
      } catch (error) {
        if (controller.signal.aborted) return;
        attempts += 1;
        if (attempts < 6) timer = setTimeout(() => void restore(), 1000);
        else setLoadError(sqlErrorKey(error));
      }
    };
    void restore();
    return () => {
      controller.abort();
      if (timer) clearTimeout(timer);
      if (loadedActiveRunId.current === activeRunId) loadedActiveRunId.current = null;
    };
  }, [activeRunId, busy, run?.id]);

  useEffect(() => {
    if (!run || run.status !== "RUNNING") return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout> | undefined;
    const poll = async () => {
      try {
        const current = await fetchSQLRun(run.id, controller.signal);
        if (controller.signal.aborted) return;
        setRun(current);
        if (current.status === "RUNNING") timer = setTimeout(() => void poll(), 1000);
      } catch (error) {
        if (!controller.signal.aborted) setLoadError(sqlErrorKey(error));
      }
    };
    timer = setTimeout(() => void poll(), 1000);
    return () => {
      controller.abort();
      if (timer) clearTimeout(timer);
    };
  }, [run?.id, run?.status]);

  const execute = async () => {
    if (busy || !sql.trim()) return;
    setBusy(true);
    setRun(null);
    setLoadError(null);
    if (!pendingRequest.current || pendingRequest.current.sql !== sql) {
      pendingRequest.current = { id: globalThis.crypto.randomUUID(), sql };
    }
    const requestId = pendingRequest.current.id;
    updateActiveRun(`sql_${requestId.replaceAll("-", "")}`);
    const generation = ++requestGeneration.current;
    try {
      const result = await createSQLRun(sql, requestId);
      if (generation === requestGeneration.current) {
        pendingRequest.current = null;
        setRun(result);
        updateActiveRun(result.id);
        setLoadError(null);
      }
    } catch (error) {
      if (generation === requestGeneration.current) setLoadError(sqlErrorKey(error));
    } finally {
      if (generation === requestGeneration.current) setBusy(false);
    }
  };

  const decide = async (approved: boolean) => {
    if (!run || busy) return;
    setBusy(true);
    setLoadError(null);
    try {
      setRun(await decideSQLRun(run.id, approved));
    } catch (error) {
      setLoadError(sqlErrorKey(error));
    } finally {
      setBusy(false);
    }
  };

  const handleSQLChange = (value: string) => {
    setSQL(value);
    pendingRequest.current = null;
    setRun(null);
    if (activeRunId) updateActiveRun(null);
    setLoadError(null);
  };

  const isPending = run?.status === "PENDING_APPROVAL";
  const failed = run && run.status !== "SUCCESS" && run.status !== "PENDING_APPROVAL" && run.status !== "RUNNING";
  const successSummary = run
    ? t("sql.success").replace("{rows}", String(run.row_count))
    : "";

  return (
    <div className="mx-auto flex w-full max-w-6xl flex-col gap-5">
      <div>
        <p className="mb-1.5 text-[10px] font-extrabold uppercase tracking-widest text-primary">{t("sql.eyebrow")}</p>
        <h1 className="text-2xl font-extrabold tracking-tight text-foreground md:text-3xl">{t("sql.title")}</h1>
        <p className="mt-1 max-w-3xl text-xs leading-relaxed text-muted md:text-sm">{t("sql.description")}</p>
      </div>

      <section className="overflow-hidden rounded-xl border border-line bg-surface shadow-card">
        <div className="flex items-center justify-between gap-3 border-b border-line bg-surface-2/50 px-4 py-3">
          <div className="flex items-center gap-2 text-sm font-bold text-foreground">
            <Code2 className="size-4 text-primary" aria-hidden />
            <h2>{t("sql.editorTitle")}</h2>
          </div>
          <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald/20 bg-emerald-soft px-2 py-1 text-[10px] font-semibold text-emerald">
            <Shield className="size-3" aria-hidden />{t("sql.readOnly")}
          </span>
        </div>
        <label htmlFor="sql-editor" className="sr-only">{t("sql.editorLabel")}</label>
        <textarea
          id="sql-editor"
          spellCheck={false}
          autoCapitalize="off"
          autoCorrect="off"
          disabled={busy}
          value={sql}
          onChange={(event) => handleSQLChange(event.target.value)}
          placeholder={t("sql.placeholder")}
          className="min-h-40 sm:min-h-72 w-full resize-y bg-[#101522] p-4 font-mono text-[13px] leading-6 text-slate-100 outline-none placeholder:text-slate-500 focus:ring-2 focus:ring-inset focus:ring-primary/60"
        />
        <div className="flex flex-col justify-between gap-3 border-t border-line px-4 py-3 sm:flex-row sm:items-center">
          <p className="max-w-2xl text-[11px] leading-relaxed text-muted">{t("sql.safetyHint")}</p>
          <button type="button" onClick={() => void execute()} disabled={busy || !sql.trim()}
            className="inline-flex shrink-0 items-center justify-center gap-2 rounded-lg bg-primary px-4 py-2 text-xs font-bold text-white shadow-sm transition hover:bg-primary-strong disabled:cursor-not-allowed disabled:opacity-50">
            {busy ? <Loader2 className="size-4 animate-spin" aria-hidden /> : <Play className="size-4" aria-hidden />}
            {busy ? t("sql.running") : t("sql.run")}
          </button>
        </div>
      </section>

      {loadError && (
        <div role="alert" className="flex items-center gap-2 rounded-lg border border-rose/30 bg-rose-soft/40 p-3 text-xs text-rose">
          <AlertTriangle className="size-4 shrink-0" aria-hidden />{t(loadError)}
        </div>
      )}

      {run && (
        <section aria-live="polite" className="overflow-hidden rounded-xl border border-line bg-surface shadow-card">
          <div className="flex flex-col gap-2 border-b border-line bg-surface-2/40 px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="text-sm font-bold text-foreground">{t("sql.resultTitle")}</h2>
              <p className={`mt-1 text-xs ${failed ? "text-rose" : isPending ? "text-amber" : "text-muted"}`}>
                {isPending ? t("sql.awaitingConfirmation") : failed ? t("sql.failed") : run.status === "RUNNING" ? t("sql.running") : successSummary}
                {run.status === "SUCCESS" && ` · ${run.execution_time_ms} ms`}
              </p>
            </div>
            {run.status === "SUCCESS" && <span className="inline-flex items-center gap-1 rounded-full bg-emerald-soft px-2 py-1 text-[10px] font-bold text-emerald"><Check className="size-3" aria-hidden />{t("sql.statusSuccess")}</span>}
          </div>

          {isPending && (
            <div className="space-y-3 border-b border-line bg-amber-soft/30 p-4">
              <p className="text-xs leading-relaxed text-foreground">{run.error_message || t("sql.approvalReason")}</p>
              <div className="flex flex-wrap gap-x-5 gap-y-1 text-[11px] text-muted">
                <span>{t("sql.estimatedBytes").replace("{value}", run.estimated_bytes.toLocaleString())}</span>
                {run.estimated_rows != null && <span>{t("sql.estimatedRows").replace("{value}", run.estimated_rows.toLocaleString())}</span>}
                {run.expires_at && <span>{t("sql.expiresAt").replace("{value}", new Date(run.expires_at).toLocaleTimeString())}</span>}
              </div>
              <pre className="overflow-x-auto rounded-lg border border-line bg-surface p-3 font-mono text-xs text-foreground">{run.sql}</pre>
              <div className="flex flex-wrap gap-2">
                <button type="button" onClick={() => void decide(true)} disabled={busy} className="inline-flex items-center gap-2 rounded-lg bg-primary px-3 py-2 text-xs font-bold text-white disabled:opacity-50">
                  {busy && <Loader2 className="size-3.5 animate-spin" aria-hidden />}{t("sql.continue")}
                </button>
                <button type="button" onClick={() => void decide(false)} disabled={busy} className="inline-flex items-center gap-2 rounded-lg border border-line px-3 py-2 text-xs font-semibold text-muted hover:bg-surface disabled:opacity-50">
                  <X className="size-3.5" aria-hidden />{t("sql.cancel")}
                </button>
              </div>
            </div>
          )}

          {failed && <div role="alert" className="border-b border-line bg-rose-soft/30 p-4 text-xs text-rose">
            <strong>{run.error_code || run.status}</strong>
            {run.error_message && <p className="mt-1 whitespace-pre-wrap">{run.error_message}</p>}
          </div>}

          {run.status === "SUCCESS" && run.data.length > 0 && (
            <div className="max-h-[32rem] overflow-auto">
              <table className="w-full border-collapse text-left text-xs">
                <thead className="sticky top-0 bg-surface-2 text-[10px] font-bold uppercase text-muted">
                  <tr>{run.columns.map((column) => <th key={column} className="border-b border-line px-3 py-2">{column}</th>)}</tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {run.data.map((row, index) => <tr key={index} className="hover:bg-surface-2/50">
                    {run.columns.map((column) => <td key={column} className="max-w-sm px-3 py-2 text-foreground">
                      {row[column] == null ? <span className="text-muted">—</span> : <span className="break-words">{String(row[column])}</span>}
                    </td>)}
                  </tr>)}
                </tbody>
              </table>
            </div>
          )}
          {run.status === "SUCCESS" && run.data.length === 0 && <p className="p-8 text-center text-xs text-muted">{t("sql.noRows")}</p>}
        </section>
      )}
    </div>
  );
}

export default function SQLPage() {
  return <Suspense fallback={<div className="p-8 text-xs text-muted">…</div>}><SQLPageContent /></Suspense>;
}
