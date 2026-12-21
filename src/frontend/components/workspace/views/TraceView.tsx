"use client";

import React from "react";
import { CheckCircle2, Clock, Database, Layers, Loader2, Timer, XCircle } from "lucide-react";
import { QueryResponse, TraceEvent } from "@/types/api";
import { formatDuration } from "@/lib/formatters";
import { taskDisplayDescription } from "@/lib/task-display";
import { useLanguage } from "@/context/LanguageContext";

interface TraceViewProps {
  response?: QueryResponse;
  events?: TraceEvent[];
  isLive?: boolean;
}

const statusTone: Record<TraceEvent["status"], string> = {
  running: "bg-primary",
  completed: "bg-emerald",
  retrying: "bg-amber",
  waiting: "bg-amber",
  blocked: "bg-rose",
  failed: "bg-rose",
  skipped: "bg-muted",
};

export function TraceView({ response, events, isLive = false }: TraceViewProps) {
  const { t } = useLanguage();
  const tasks = response?.tasks || [];
  const artifacts = response?.artifacts || [];
  const traceEvents = events || response?.trace_events || [];
  const taskIds = Array.from(new Set(
    traceEvents.map((event) => event.task_id).filter((id): id is string => Boolean(id)),
  ));
  const taskGroups = taskIds.map((taskId) => ({
    taskId,
    task: tasks.find((item) => item.task_id === taskId),
    events: traceEvents.filter((event) => event.task_id === taskId),
  }));
  const turnEvents = traceEvents.filter((event) => !event.task_id);
  const totalDuration = response?.execution_time_ms
    ? formatDuration(response.execution_time_ms)
    : "—";

  const renderEvents = (items: TraceEvent[], showAttempts = true) => (
    <ol className="space-y-2 border-l border-line pl-4">
      {items.map((event) => (
        <li key={event.event_id} className="relative rounded-lg border border-line bg-surface p-3 text-xs">
          <span aria-hidden className={`absolute -left-[21px] top-4 size-2.5 rounded-full ring-2 ring-surface ${statusTone[event.status]}`} />
          <div className="flex flex-wrap items-center justify-between gap-2">
            <strong className="text-foreground">{t(`workspace.traceStage.${event.stage}`)}</strong>
            <span className="text-muted">{t(`workspace.traceStatus.${event.status}`)}</span>
          </div>
          <p className="mt-1 text-muted">{event.message}</p>
          <div className="mt-1 flex flex-wrap gap-x-3 text-[11px] text-faint">
            {showAttempts && event.attempt && event.max_attempts && (
              <span>{t("workspace.traceAttempt")} {event.attempt}/{event.max_attempts}</span>
            )}
            {event.duration_ms !== null && event.duration_ms !== undefined && (
              <span>{formatDuration(event.duration_ms)}</span>
            )}
          </div>
        </li>
      ))}
    </ol>
  );

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-line bg-surface-2 p-3">
        <div className="flex items-center gap-2 text-xs font-semibold text-foreground">
          <Layers className="size-4 text-primary" />
          <span>{t(isLive ? "workspace.liveTraceTitle" : "workspace.provenanceTitle")}</span>
        </div>
        <div className="flex items-center gap-3 text-xs text-muted">
          <span className="inline-flex items-center gap-1">
            <Timer className="size-3.5 text-primary" />
            <span className="font-mono font-bold tabular-nums text-foreground">{totalDuration}</span>
          </span>
          <span>•</span>
          <span>{tasks.length || taskGroups.length} {t("workspace.subTasks")}</span>
          {response?.session_id && <><span>•</span><span className="font-mono text-[11px]">{response.session_id}</span></>}
        </div>
      </div>

      {turnEvents.length > 0 && (
        <div aria-label={t("workspace.traceTimeline")} className="space-y-2">
          {renderEvents(turnEvents)}
        </div>
      )}

      {taskGroups.map(({ taskId, task, events: taskEvents }, index) => {
        const latest = taskEvents[taskEvents.length - 1];
        const attemptNumbers = Array.from(new Set(
          taskEvents.map((event) => event.attempt).filter((attempt): attempt is number => Boolean(attempt)),
        )).sort((left, right) => left - right);
        const attemptGroups = attemptNumbers.map((attempt) => ({
          attempt,
          events: taskEvents.filter((event) => event.attempt === attempt),
        }));
        const taskLevelEvents = taskEvents.filter((event) => !event.attempt);
        const liveApproval = isLive && latest?.stage === "approval_execution" ? latest.status : undefined;
        const taskStatus = liveApproval
          || (task?.status === "COMPLETED" || task?.status === "SUCCESS" ? "completed"
          : task?.status === "BLOCKED_HITL" ? "waiting"
          : task?.status === "FAILED" ? "failed"
          : task?.status === "SKIPPED" ? "skipped"
          : task?.status && ["RETRIEVING_CONTEXT", "GENERATING_QUERY", "VALIDATING", "EXECUTING"].includes(task.status) ? "running"
          : latest?.status || "running");
        const taskSucceeded = taskStatus === "completed";
        const retryCount = taskSucceeded ? Math.max(0, attemptNumbers.length - 1) : 0;
        const title = taskDisplayDescription(task?.description
          || taskEvents.find((event) => event.task_description)?.task_description)
          || taskId;
        const expanded = !taskSucceeded && (
          taskStatus === "failed"
          || taskStatus === "blocked"
          || latest?.status === "running"
          || latest?.status === "retrying"
        );
        return (
          <details key={taskId} open={expanded} className="rounded-xl border border-line bg-surface shadow-card">
            <summary className="flex cursor-pointer list-none items-start justify-between gap-3 p-3.5">
              <span className="flex items-start gap-2.5">
                <span className="mt-0.5 rounded-full bg-primary-soft p-1 text-primary">
                  {taskStatus === "running" ? <Loader2 className="size-3.5 animate-spin" /> : <Layers className="size-3.5" />}
                </span>
                <span>
                  <span className="block text-[10px] font-mono uppercase text-muted">{t("workspace.step")} {index + 1}</span>
                  <span className="mt-0.5 block text-xs font-semibold text-foreground">
                    {title}
                    {retryCount > 0 && (
                      <span className="ml-2 text-[10px] font-medium text-muted">
                        {t("workspace.traceAutoCorrected")} ×{retryCount}
                      </span>
                    )}
                  </span>
                </span>
              </span>
              <span className="shrink-0 rounded border border-line bg-surface-2 px-1.5 py-0.5 text-[10px] font-bold text-muted">
                {t(`workspace.traceStatus.${taskStatus}`)}
              </span>
            </summary>
            <div className="space-y-3 px-3.5 pb-3.5">
              {taskLevelEvents.length > 0 && renderEvents(taskLevelEvents)}
              {attemptGroups.map(({ attempt, events: attemptEvents }) => {
                const outcomes = attemptEvents.filter((event) =>
                  event.stage === "sql_attempt" || event.stage === "approval_execution",
                );
                const outcome = outcomes[outcomes.length - 1];
                const latestAttemptEvent = attemptEvents[attemptEvents.length - 1];
                const attemptStatus = outcome?.status || latestAttemptEvent.status;
                const maxAttempts = attemptEvents.find((event) => event.max_attempts)?.max_attempts || attempt;
                const stageEvents = attemptEvents.filter((event) => event.stage !== "sql_attempt");
                const isLatestAttempt = attempt === attemptNumbers[attemptNumbers.length - 1];
                return (
                  <details
                    key={`${taskId}-${attempt}`}
                    open={!taskSucceeded && (
                      ((taskStatus === "failed" || taskStatus === "blocked") && isLatestAttempt && outcome?.status === "failed")
                      || outcome?.status === "running"
                      || (!outcome && latestAttemptEvent.status === "running")
                    )}
                    className="rounded-lg border border-line bg-surface-2 p-2.5"
                  >
                    <summary className="flex cursor-pointer list-none items-center justify-between gap-2 text-xs">
                      <strong className="text-foreground">{t("workspace.traceStage.sql_attempt")}</strong>
                      <span className="flex shrink-0 items-center gap-2 text-[11px] text-muted">
                        <span>{attempt}/{maxAttempts}</span>
                        <span className="sr-only">{t(`workspace.traceStatus.${attemptStatus}`)}</span>
                        <span aria-hidden className={`size-2 rounded-full ${statusTone[attemptStatus]}`} />
                      </span>
                    </summary>
                    {outcome && <p className="mt-2 text-xs text-muted">{outcome.message}</p>}
                    {stageEvents.length > 0 && (
                      <div className="mt-2 pl-1">{renderEvents(stageEvents, false)}</div>
                    )}
                  </details>
                );
              })}
            </div>
          </details>
        );
      })}

      {taskGroups.length === 0 && tasks.length > 0 && (
        <div className="space-y-3">
          {tasks.map((task, index) => {
            const linkedArtifact = artifacts.find((item) => item.task_id === task.task_id) || artifacts[index];
            const status = task.status === "COMPLETED" || task.status === "SUCCESS" ? "completed"
              : task.status === "BLOCKED_HITL" ? "waiting"
              : task.status === "FAILED" ? "failed"
              : task.status === "SKIPPED" ? "skipped"
              : ["RETRIEVING_CONTEXT", "GENERATING_QUERY", "VALIDATING", "EXECUTING"].includes(task.status) ? "running"
              : "skipped";
            const icon = status === "completed" ? <CheckCircle2 className="size-3.5" />
              : status === "running" ? <Loader2 className="size-3.5 animate-spin" />
              : status === "failed" || status === "waiting" ? <XCircle className="size-3.5" />
              : <CheckCircle2 className="size-3.5" />;
            const color = status === "completed" ? "bg-emerald-soft text-emerald"
              : status === "running" ? "bg-primary-soft text-primary"
              : status === "waiting" ? "bg-amber-soft text-amber"
              : status === "failed" ? "bg-rose-soft text-rose"
              : "bg-surface-2 text-muted";
            return (
              <div key={task.task_id || index} className="space-y-2.5 rounded-xl border border-line bg-surface p-3.5 shadow-card">
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-start gap-2.5">
                    <span className={`mt-0.5 rounded-full p-1 ${color}`}>{icon}</span>
                    <div>
                      <span className="text-[10px] font-bold text-muted">{t(`workspace.traceStatus.${status}`)}</span>
                      <p className="mt-0.5 text-xs font-semibold leading-snug text-foreground">{taskDisplayDescription(task.description) || task.task_id}</p>
                    </div>
                  </div>
                  {linkedArtifact?.execution_time_ms !== undefined && (
                    <span className="inline-flex items-center gap-1 whitespace-nowrap rounded border border-line bg-surface-2 px-2 py-0.5 text-[11px] font-mono font-semibold tabular-nums text-muted">
                      <Clock className="size-3 text-muted" />{linkedArtifact.execution_time_ms}ms
                    </span>
                  )}
                </div>
                {linkedArtifact && (
                  <div className="flex flex-wrap items-center gap-2 border-t border-line/60 pt-1 text-[11px] text-muted">
                    {linkedArtifact.tables_used?.length ? <span className="inline-flex items-center gap-1"><Database className="size-3 text-primary" /><span className="font-mono text-foreground">{linkedArtifact.tables_used.join(", ")}</span></span> : null}
                    {linkedArtifact.row_count !== undefined && <span>• {linkedArtifact.row_count} {t("workspace.rowsReturned")}</span>}
                    {linkedArtifact.dialect && <span className="uppercase text-[10px] font-bold">{linkedArtifact.dialect}</span>}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {tasks.length === 0 && artifacts.length > 0 && taskGroups.length === 0 && (
        <div className="space-y-3">
          {artifacts.map((artifact, index) => (
            <div key={artifact.artifact_id || index} className="rounded-xl border border-line bg-surface p-3.5 shadow-card">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-foreground">{t("workspace.queryExecution")}</span>
                {artifact.execution_time_ms !== undefined && <span className="text-xs font-mono tabular-nums text-muted">{artifact.execution_time_ms}ms</span>}
              </div>
              {artifact.tables_used && <div className="mt-2 text-xs text-muted">{t("workspace.tables")}: <span className="font-mono text-foreground">{artifact.tables_used.join(", ")}</span></div>}
            </div>
          ))}
        </div>
      )}

      {tasks.length === 0 && artifacts.length === 0 && traceEvents.length === 0 && (
        <div className="rounded-xl border border-line bg-surface p-6 text-center text-xs text-muted">{t("workspace.noTrace")}</div>
      )}
    </div>
  );
}
