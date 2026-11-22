"use client";

import { useState } from "react";
import { useLanguage } from "@/context/LanguageContext";
import { ChartArtifact, QueryResponse, TableArtifact } from "@/types/api";
import { ChartView } from "./views/ChartView";
import { DataTableView } from "./views/DataTableView";
import { SQLViewer } from "./views/SQLViewer";
import { TraceView } from "./views/TraceView";

export function TurnResult({ response }: { response: QueryResponse }) {
  const { t } = useLanguage();
  const [expanded, setExpanded] = useState(false);
  const [tableIndex, setTableIndex] = useState(0);
  const [chartIndex, setChartIndex] = useState(0);
  const [detailTab, setDetailTab] = useState("table");
  const [selectedStep, setSelectedStep] = useState("");
  const completed = (response.artifacts || []).filter((item) => item.status === "SUCCESS");
  const tasks = response.tasks || [];
  const artifacts = response.artifacts || [];
  const executed = (response.response_package?.executed_queries || []).filter(({ task_id, sql }) => {
    const evidence = artifacts.filter((item) => item.task_id === task_id);
    if (evidence.length) return evidence.some((item) => item.status === "SUCCESS" && item.sql === sql);
    const task = tasks.find((item) => item.task_id === task_id);
    return task?.status === "COMPLETED" || (!task && response.status === "COMPLETED");
  });
  const executedIds = new Set([...completed, ...executed].map((item) => item.task_id));
  const complete = response.status === "COMPLETED" || response.status === "SUCCESS" || !response.status;
  const legacyResult = complete || response.status === "PARTIAL";
  const showSteps = tasks.length > 0 && (!complete || tasks.length > 1);
  const step = showSteps && executedIds.has(selectedStep) ? selectedStep : "";
  const include = (item: { task_id?: string | null }) =>
    (!step || item.task_id === step) && (!item.task_id || executedIds.has(item.task_id));
  const packaged = response.response_package?.artifacts || [];
  const outputs = response.output_artifacts || [];
  const tables = packaged.filter((item): item is TableArtifact => item.type === "table" && include(item));
  if (!tables.length) tables.push(...outputs.filter((item): item is TableArtifact => item.type === "table" && include(item)));
  for (const artifact of completed.filter(include)) {
    if (tables.some((table) => table.task_id === artifact.task_id)) continue;
    if (!artifact.data || !artifact.columns) continue;
    tables.push({
      type: "table", task_id: artifact.task_id, rows: artifact.data, columns: artifact.columns,
      title: response.tasks?.find((task) => task.task_id === artifact.task_id)?.description || artifact.task_id,
      total_row_count: artifact.row_count,
    });
  }
  if (!tables.length && !step && legacyResult && response.data && response.columns) {
    tables.push({ type: "table", title: t("workspace.turnResult"), rows: response.data, columns: response.columns });
  }
  const charts = packaged.filter((item): item is ChartArtifact => item.type === "chart" && include(item));
  if (!charts.length) charts.push(...outputs.filter((item): item is ChartArtifact => item.type === "chart" && include(item)));
  const table = tables[tableIndex] || tables[0];
  const chart = charts[chartIndex] || charts[0];
  const hasChart = Boolean(chart || (!step && legacyResult && response.recharts_config));
  const queries = completed.filter((item) => item.sql && include(item));
  const sqlArtifacts = [...queries, ...executed.filter((item) => include(item)
    && !queries.some((query) => query.task_id === item.task_id && query.sql === item.sql))
    .map((item, index) => ({ ...item, artifact_id: `executed-${index}`, dialect: "", status: "SUCCESS" }))];
  const legacySql = !step && legacyResult && !response.approval && !response.approval_id
    && !artifacts.length && !tasks.length ? response.sql : undefined;
  const noRows = (!step && [...packaged, ...outputs].some((item) => item.type === "callout" && item.variant === "no_data"))
    || (tables.length > 0 && tables.every((item) => !item.rows.length) && !charts.some((item) => item.data.length));
  const hasTurnLevelResults = !step && (tables.some((item) => !item.task_id)
    || charts.some((item) => !item.task_id) || Boolean(legacySql && !sqlArtifacts.length)
    || Boolean(hasChart && !chart));
  const hasTrace = Boolean(response.trace_events?.length || tasks.length || artifacts.length);
  const hasDetails = table || hasChart || legacySql || sqlArtifacts.length || hasTrace;
  const activeDetailTab = [
    table && "table",
    hasChart && "chart",
    (legacySql || sqlArtifacts.length > 0) && "sql",
    hasTrace && "trace",
  ].filter(Boolean).includes(detailTab) ? detailTab : table ? "table" : hasChart ? "chart" : (legacySql || sqlArtifacts.length > 0) ? "sql" : "trace";
  return (
    <>
      {showSteps && (
        <section aria-label={t("workspace.hitlSteps")} className="space-y-2">
          <h3 className="font-semibold">{t("workspace.hitlSteps")}</h3>
          <ol className="list-decimal space-y-2 pl-5">
            {tasks.map((task) => {
              const failed = (response.artifacts || []).find((item) => item.task_id === task.task_id && item.status !== "SUCCESS");
              const reason = task.skip_reason || task.query_artifact?.error_message || failed?.error_message;
              const state = executedIds.has(task.task_id) ? "executed"
                : task.status === "FAILED" ? "failed"
                : task.status === "BLOCKED_HITL" && response.status === "PENDING_APPROVAL" ? "waiting"
                : (task.status === "BLOCKED_HITL" && response.status === "PROCESSING_APPROVAL")
                  || ["RETRIEVING_CONTEXT", "GENERATING_QUERY", "VALIDATING", "EXECUTING"].includes(task.status) ? "running"
                : "notRun";
              return (
                <li key={task.task_id} className="break-words">
                  {task.description} <strong className="text-muted">({t("workspace.stepState." + state)})</strong>
                  {reason && <p className="text-muted">{reason}</p>}
                </li>
              );
            })}
          </ol>
        </section>
      )}
      {noRows && <p>{t("workspace.noRows")}</p>}
      {!noRows && table && table.rows.length > 0 && (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead><tr>{table.columns.map((column) => <th key={column} scope="col" className="border-b border-line p-2">{column}</th>)}</tr></thead>
            <tbody>{table.rows.slice(0, 3).map((row, index) => (
              <tr key={index}>{table.columns.map((column) => <td key={column} className="border-b border-line p-2">{String(row[column] ?? "")}</td>)}</tr>
            ))}</tbody>
          </table>
        </div>
      )}
      {!noRows && !table && hasChart && <ChartView response={response} artifact={chart} />}
      {Boolean(hasDetails) && (
        <details className="min-w-0 border-t border-line pt-2" onToggle={(event) => setExpanded(event.currentTarget.open)}>
          <summary className="w-fit cursor-pointer py-1 font-semibold text-primary">{t("workspace.details")}</summary>
          {expanded && <div className="space-y-4 py-2">
            {showSteps && tasks.some((task) => executedIds.has(task.task_id)) && (
              <label className="flex flex-wrap items-center gap-2">
                {t("workspace.hitlSteps")}
                <select value={step} className="max-w-full bg-surface" onChange={(event) => {
                  setSelectedStep(event.target.value);
                  setTableIndex(0);
                  setChartIndex(0);
                }}>
                  <option value="">{t("workspace.hitlAllResults")}</option>
                  {tasks.filter((task) => executedIds.has(task.task_id)).map((task) =>
                    <option key={task.task_id} value={task.task_id}>{task.description}</option>)}
                </select>
              </label>
            )}
            {hasTurnLevelResults && <p className="text-muted">{t("workspace.turnResult")}</p>}
            <div role="tablist" aria-label={t("workspace.resultDetails")} className="flex flex-wrap gap-1 border-b border-line">
              {[
                table && ["table", t("workspace.tabTable")],
                hasChart && ["chart", t("workspace.tabChart")],
                (legacySql || sqlArtifacts.length > 0) && ["sql", t("workspace.tabSql")],
                hasTrace && ["trace", t("workspace.tabTrace")],
              ].filter((item): item is [string, string] => Boolean(item)).map(([id, label]) => (
                <button
                  key={id}
                  type="button"
                  role="tab"
                  aria-selected={activeDetailTab === id}
                  onClick={() => setDetailTab(id)}
                  className={`rounded-t-md px-3 py-2 text-xs font-semibold ${activeDetailTab === id ? "border-b-2 border-primary text-primary" : "text-muted hover:text-foreground"}`}
                >
                  {label}
                </button>
              ))}
            </div>
            <div role="tabpanel" className="pt-3">
              {activeDetailTab === "table" && table && <section aria-label={t("workspace.tabTable")} className="overflow-x-auto">
                {tables.length > 1 && <label className="flex flex-wrap items-center gap-2">
                  {t("workspace.tabTable")}
                  <select value={tableIndex} onChange={(event) => setTableIndex(Number(event.target.value))} className="max-w-full bg-surface">
                    {tables.map((item, index) => <option key={index} value={index}>{item.title}</option>)}
                  </select>
                </label>}
                <DataTableView key={step + ":" + tableIndex} data={table.rows} columns={table.columns} totalRowCount={table.total_row_count ?? table.rows.length} />
              </section>}
              {activeDetailTab === "chart" && hasChart && <section aria-label={t("workspace.tabChart")}>
                {charts.length > 1 && <label className="flex flex-wrap items-center gap-2">
                  {t("workspace.tabChart")}
                  <select value={chartIndex} onChange={(event) => setChartIndex(Number(event.target.value))} className="max-w-full bg-surface">
                    {charts.map((item, index) => <option key={index} value={index}>{item.title}</option>)}
                  </select>
                </label>}
                <ChartView key={step + ":" + chartIndex} response={response} artifact={chart} />
              </section>}
              {activeDetailTab === "sql" && (legacySql || sqlArtifacts.length > 0) && (
                <SQLViewer sql={legacySql || ""} artifacts={sqlArtifacts} tasks={response.tasks} />
              )}
              {activeDetailTab === "trace" && hasTrace && <TraceView response={response} />}
            </div>
          </div>}
        </details>
      )}
    </>
  );
}
