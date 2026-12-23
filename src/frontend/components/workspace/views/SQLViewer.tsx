"use client";

import React, { useState, useMemo } from "react";
import { Check, Copy, ShieldCheck, Database, Clock, Table } from "lucide-react";
import { useLanguage } from "@/context/LanguageContext";
import { QueryArtifact, AnalysisTask } from "@/types/api";
import { formatSql, tokenizeSqlLine } from "@/lib/sql-formatter";
import { taskDisplayDescription } from "@/lib/task-display";
import clsx from "clsx";

export interface SQLViewerProps {
  sql?: string;
  artifacts?: QueryArtifact[];
  tasks?: AnalysisTask[];
  dialect?: string;
  isAstVerified?: boolean;
  initialArtifactId?: string;
}

interface QueryItem {
  id: string;
  label: string;
  sql: string;
  dialect: string;
  tables?: string[];
  rowCount?: number;
  timeMs?: number;
  status?: string;
}

export function SQLViewer({
  sql,
  artifacts,
  tasks,
  dialect = "duckdb",
  isAstVerified,
  initialArtifactId,
}: SQLViewerProps) {
  const { t } = useLanguage();
  const [copied, setCopied] = useState(false);

  // Extract all available queries from artifacts or fallback to single sql prop
  const queries: QueryItem[] = useMemo(() => {
    const list: QueryItem[] = [];

    if (artifacts && artifacts.length > 0) {
      artifacts.forEach((art, idx) => {
        if (!art.sql) return;
        const matchedTask = tasks?.find((task) => task.task_id === art.task_id);
        const description = taskDisplayDescription(matchedTask?.description);
        const label = description || `Query ${idx + 1}`;
        list.push({
          id: art.artifact_id || art.task_id || `q_${idx}`,
          label,
          sql: art.sql,
          dialect: art.dialect || dialect,
          tables: art.tables_used,
          rowCount: art.row_count,
          timeMs: art.execution_time_ms,
          status: art.status,
        });
      });
    }

    if (list.length === 0 && sql) {
      list.push({
        id: "primary",
        label: "Primary Query",
        sql,
        dialect,
      });
    }

    return list;
  }, [artifacts, tasks, sql, dialect]);

  const [activeQueryId, setActiveQueryId] = useState<string>(
    () => initialArtifactId || queries[0]?.id || "primary"
  );

  // Keep activeQuery pointing to valid item
  const activeQuery = queries.find((q) => q.id === activeQueryId) || queries[0];
  const queryNumber = Math.max(0, queries.findIndex((q) => q.id === activeQuery?.id)) + 1;
  const astVerified = isAstVerified ?? activeQuery?.status === "SUCCESS";
  const activeRawSql = activeQuery?.sql || sql || "";

  // Format SQL with indentations & keywords uppercase
  const formattedSql = useMemo(() => formatSql(activeRawSql), [activeRawSql]);
  const lines = useMemo(() => formattedSql.split("\n"), [formattedSql]);

  const handleCopy = async () => {
    if (!activeRawSql) return;
    try {
      await navigator.clipboard.writeText(activeRawSql);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Fallback
    }
  };

  return (
    <div className="space-y-3">
      {/* Multi-Query Selector Tabs if > 1 queries exist */}
      {queries.length > 1 && (
        <div
          role="tablist"
          aria-label="Query list"
          className="flex flex-wrap items-center gap-1.5 p-1.5 bg-surface-2 rounded-xl border border-line"
        >
          {queries.map((q, idx) => {
            const isActive = q.id === activeQuery?.id;
            return (
              <button
                key={q.id}
                role="tab"
                aria-selected={isActive}
                type="button"
                onClick={() => setActiveQueryId(q.id)}
                className={clsx(
                  "px-3 py-1.5 rounded-lg text-xs font-semibold transition-all flex items-center gap-2",
                  isActive
                    ? "bg-surface text-foreground shadow-card border border-line"
                    : "text-muted hover:text-foreground hover:bg-surface/50"
                )}
              >
                <span className="font-mono text-[10px] text-muted">#{idx + 1}</span>
                <span className="truncate max-w-[220px]">{q.label}</span>
                {q.timeMs !== undefined && (
                  <span className="font-mono text-[10px] text-muted px-1 py-0.5 rounded bg-surface-2 border border-line/60">
                    {q.timeMs}ms
                  </span>
                )}
              </button>
            );
          })}
        </div>
      )}

      {/* Header Badges & Actions */}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          {/* AST Verified Badge */}
          {astVerified && (
            <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-bold bg-emerald-soft text-emerald border border-emerald/20">
              <ShieldCheck className="w-3.5 h-3.5" />
              <span>{t("workspace.astVerified")}</span>
            </span>
          )}

          {/* Dialect */}
          <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-surface-2 text-muted border border-line">
            <Database className="w-3 h-3 text-primary" />
            <span>{(activeQuery?.dialect || dialect).toUpperCase()}</span>
          </span>

          {/* Execution Stats Pills if available */}
          {activeQuery?.timeMs !== undefined && (
            <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-surface-2 text-muted border border-line">
              <Clock className="w-3 h-3 text-primary" />
              <span className="font-mono">{activeQuery.timeMs}ms</span>
            </span>
          )}

          {activeQuery?.rowCount !== undefined && (
            <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-semibold bg-surface-2 text-muted border border-line">
              <Table className="w-3 h-3 text-primary" />
              <span className="font-mono">{activeQuery.rowCount} rows</span>
            </span>
          )}
        </div>

        {/* Copy SQL Button */}
        <button
          type="button"
          data-print-hide="true"
          onClick={handleCopy}
          className="inline-flex items-center gap-1.5 text-xs font-semibold px-3 py-1.5 rounded-lg border border-line bg-surface hover:bg-surface-2 text-foreground transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
        >
          {copied ? (
            <>
              <Check className="w-3.5 h-3.5 text-emerald" />
              <span className="text-emerald">{t("workspace.copied")}</span>
            </>
          ) : (
            <>
              <Copy className="w-3.5 h-3.5 text-muted" />
              <span>{t("workspace.copySql")}</span>
            </>
          )}
        </button>
      </div>

      {/* Code Display Canvas */}
      <div
        data-sql-canvas="true"
        className="border border-line rounded-xl bg-slate-900 text-slate-100 overflow-hidden shadow-card font-mono text-xs print:overflow-visible"
      >
        <div className="flex items-center justify-between px-3.5 py-2 border-b border-slate-800 bg-slate-950/60 text-[10px] text-slate-300 print:bg-white print:text-black print:border-slate-400">
          <span className="font-medium text-slate-200 print:text-black">
            {`query_${queryNumber}.sql`}
          </span>
          <span>
            {lines.length} {t("workspace.lines")}
          </span>
        </div>
        <div className="p-4 overflow-x-auto">
          <pre className="grid grid-cols-[auto,1fr] gap-x-4 font-mono leading-relaxed select-text">
            {lines.map((line, idx) => {
              const tokens = tokenizeSqlLine(line);
              return (
                <React.Fragment key={idx}>
                  <span className="text-slate-400 text-right select-none tabular-nums text-[11px] pr-1">
                    {idx + 1}
                  </span>
                  <span className="whitespace-pre print:whitespace-pre-wrap print:break-words">
                    {tokens.length === 0 ? (
                      <span className="text-slate-200">{line}</span>
                    ) : (
                      tokens.map((tok, tIdx) => {
                        let color = "text-slate-200";
                        if (tok.type === "keyword") color = "text-sky-400 font-bold";
                        else if (tok.type === "function") color = "text-amber-300 font-semibold";
                        else if (tok.type === "string") color = "text-emerald-400";
                        else if (tok.type === "number") color = "text-purple-400";
                        else if (tok.type === "comment") color = "text-slate-400 italic";
                        else if (tok.type === "operator") color = "text-cyan-300";
                        return (
                          <span key={tIdx} className={color}>
                            {tok.value}
                          </span>
                        );
                      })
                    )}
                  </span>
                </React.Fragment>
              );
            })}
          </pre>
        </div>
      </div>
    </div>
  );
}
