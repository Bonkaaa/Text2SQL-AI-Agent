"use client";

import React from "react";
import { Sparkles, Clock, Loader2 } from "lucide-react";
import { WorkspaceMessage } from "@/hooks/useWorkspace";
import type { ApprovalPreview } from "@/types/api";
import { HITLApprovalBanner } from "./HITLApprovalBanner";
import { TurnResult } from "./TurnResult";
import { TraceView } from "./views/TraceView";
import { formatDuration } from "@/lib/formatters";
import { useLanguage } from "@/context/LanguageContext";

interface MessageItemProps {
  message: WorkspaceMessage;
  conversationId?: string | null;
  onApprove?: (preview: ApprovalPreview, approved: boolean) => void;
  isApproving?: boolean;
}

export function MessageItem({ message, conversationId, onApprove, isApproving = false }: MessageItemProps) {
  const { t } = useLanguage();

  if (message.role === "user") {
    return (
      <div className="flex justify-end">
        <div className="max-w-[85%] bg-primary-soft text-foreground p-3 rounded-2xl rounded-tr-sm text-sm leading-relaxed border border-primary/20 shadow-sm font-medium">
          {message.content}
        </div>
      </div>
    );
  }

  const queryResponse = message.queryResponse;
  const status = message.status || queryResponse?.status;
  const complete = status === "COMPLETED" || status === "SUCCESS" || !status;
  const hasExecuted = queryResponse?.artifacts?.some((artifact) => artifact.status === "SUCCESS");
  const partial = queryResponse?.is_partial || status === "PARTIAL" || (!complete && hasExecuted);
  const waiting = status === "PENDING_APPROVAL" || status === "PROCESSING_APPROVAL";
  const preview = queryResponse?.approval;
  const actionable = status === "PENDING_APPROVAL" && conversationId && message.turnId && preview?.approval_id
    && preview.session_id === conversationId && preview.turn_id === message.turnId && onApprove;
  const statusKeys: Partial<Record<NonNullable<typeof status>, string>> = {
    ERROR: "workspace.askError",
    SECURITY_BLOCKED: "workspace.blocked",
    PENDING_APPROVAL: "workspace.pending",
    PROCESSING_APPROVAL: "workspace.hitlProcessing",
    CANCELLED: "workspace.hitlCancelled",
    EXPIRED: "workspace.hitlExpired",
  };
  const statusKey = status && statusKeys[status];
  const content = status === "CLARIFICATION_REQUIRED" ? queryResponse?.clarification_question || message.content
    : status === "SECURITY_BLOCKED" ? queryResponse?.refusal_reason || message.content
    : complete || status === "PARTIAL" ? queryResponse?.response_package?.direct_answer || message.content : message.content;

  return (
    <div data-turn-id={message.turnId || undefined} tabIndex={message.turnId ? -1 : undefined} className="space-y-2">
      {/* Header Meta */}
      <div className="flex items-center gap-1.5 text-[10px] text-muted">
        <div className="w-5 h-5 rounded bg-primary-soft text-primary grid place-items-center shrink-0">
          <Sparkles className="w-3 h-3" />
        </div>
        <strong className="text-foreground">QueryPilot Agent</strong>
        <span>·</span>
        <span>{message.timestamp}</span>
        {queryResponse?.execution_time_ms ? (
          <>
            <span>·</span>
            <span className="inline-flex items-center gap-1 font-mono text-faint">
              <Clock className="w-2.5 h-2.5" />
              {formatDuration(queryResponse.execution_time_ms)} {t("workspace.totalTime")}
            </span>
          </>
        ) : null}
      </div>

      {partial && !waiting && (
        <span className="inline-flex rounded border border-amber-500/30 bg-amber-500/10 px-2 py-1 text-xs text-foreground" role="status">
          {t("workspace.partialResult")}
        </span>
      )}

      {/* Message Body */}
      {(!actionable || partial || Boolean(queryResponse?.tasks?.length) || Boolean(queryResponse?.trace_events?.length)) && <div className="bg-surface-2 border border-line rounded-xl p-3.5 space-y-3 text-sm leading-relaxed">
        {message.isLoading ? (
          <div className="space-y-2 py-2">
            <div className="flex items-center gap-2 text-muted">
              <Loader2 className="w-4 h-4 animate-spin text-primary" />
              <span>{t("workspace.analyzingLoading")}</span>
            </div>
            {Boolean(message.traceEvents?.length) && (
              <details className="rounded-lg border border-line bg-surface p-2">
                <summary className="cursor-pointer text-xs font-semibold text-primary">
                  {t("workspace.viewLiveTrace")}
                </summary>
                <div className="pt-3">
                  <TraceView
                    response={queryResponse}
                    events={message.traceEvents}
                    isLive
                  />
                </div>
              </details>
            )}
          </div>
        ) : (
          <p className="text-foreground whitespace-pre-wrap break-words leading-relaxed m-0">
            {statusKey && !actionable && <strong className="block" role="status">{t(statusKey)}</strong>}
            {!actionable && content !== status && content}
          </p>
        )}

        {waiting && partial && <p>{t("workspace.hitlPartialWaiting")}</p>}
        {(queryResponse?.artifacts?.some((artifact) => artifact.status === "BLOCKED_COST")
          || queryResponse?.tasks?.some((task) => task.execution_status === "BLOCKED_COST")) && (
          <p>{t("workspace.hitlNarrowQuestion")}</p>
        )}
        {status === "EXPIRED" && <p>{t("workspace.hitlAskAgain")}</p>}
        {queryResponse && (complete || partial || Boolean(queryResponse.tasks?.length) || Boolean(queryResponse.trace_events?.length)) && <TurnResult response={queryResponse} />}
      </div>}
      {actionable && preview && (
        <HITLApprovalBanner preview={preview} onApprove={actionable} isApproving={isApproving} />
      )}
    </div>
  );
}
