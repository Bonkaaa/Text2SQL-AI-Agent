"use client";

import React, { useState } from "react";
import { Sparkles, Clock, Loader2, BookmarkCheck } from "lucide-react";
import { WorkspaceMessage } from "@/hooks/useWorkspace";
import type { ApprovalPreview } from "@/types/api";
import { HITLApprovalBanner } from "./HITLApprovalBanner";
import { TurnResult } from "./TurnResult";
import { InlineAnswer } from "./InlineAnswer";
import { TraceView } from "./views/TraceView";
import { formatDuration } from "@/lib/formatters";
import { useLanguage } from "@/context/LanguageContext";
import { SaveAnalysisDialog } from "@/components/analyses/SaveAnalysisDialog";

interface MessageItemProps {
  message: WorkspaceMessage;
  conversationId?: string | null;
  onApprove?: (preview: ApprovalPreview, approved: boolean) => void;
  onFollowUp?: (question: string, referenceTurnId: string) => void;
  isApproving?: boolean;
}

export function MessageItem({ message, conversationId, onApprove, onFollowUp, isApproving = false }: MessageItemProps) {
  const { t } = useLanguage();
  const [saveOpen, setSaveOpen] = useState(false);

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
  const serverTurnId = queryResponse?.turn_id;
  const hasSaveableRows = Boolean(
    queryResponse?.data?.some((row) => Object.values(row).some((value) => value !== null))
    || queryResponse?.artifacts?.some((artifact) => artifact.status === "SUCCESS" && artifact.data?.length)
    || queryResponse?.response_package?.artifacts.some((artifact) =>
      (artifact.type === "table" && artifact.rows.length > 0)
      || (artifact.type === "kpi" && artifact.value !== null && artifact.value !== undefined)
    )
  );
  const canSaveAnalysis = Boolean(
    conversationId
    && queryResponse?.session_id === conversationId
    && serverTurnId
    && /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(serverTurnId)
    && ["COMPLETED", "SUCCESS", "PARTIAL"].includes(status || "")
    && (queryResponse?.response_type == null
      || ["answer", "partial", "insufficient_data"].includes(queryResponse.response_type))
    && hasSaveableRows
  );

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
          <div className="text-foreground break-words leading-relaxed">
            {statusKey && !actionable && <strong className="block" role="status">{t(statusKey)}</strong>}
            {!actionable && content !== status && <InlineAnswer text={content || ""} />}
          </div>
        )}
        {(complete || status === "PARTIAL") && Boolean(queryResponse?.response_package?.detailed_insight?.length) && (
          <ul className="list-disc pl-5 space-y-1 text-foreground">
            {queryResponse?.response_package?.detailed_insight?.map((insight, index) => (
              <li key={index}><InlineAnswer text={insight} /></li>
            ))}
          </ul>
        )}

        {waiting && partial && <p>{t("workspace.hitlPartialWaiting")}</p>}
        {(queryResponse?.artifacts?.some((artifact) => artifact.status === "BLOCKED_COST")
          || queryResponse?.tasks?.some((task) => task.execution_status === "BLOCKED_COST")) && (
          <p>{t("workspace.hitlNarrowQuestion")}</p>
        )}
        {status === "EXPIRED" && <p>{t("workspace.hitlAskAgain")}</p>}
        {canSaveAnalysis && conversationId && serverTurnId && (
          <div className="flex justify-end border-t border-line pt-2">
            <button type="button" onClick={() => setSaveOpen(true)}
              className="inline-flex min-h-[34px] items-center gap-1.5 rounded-lg border border-line bg-surface px-3 py-1.5 text-xs font-semibold text-primary hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary">
              <BookmarkCheck className="size-3.5" aria-hidden="true" />
              <span>{t("analysis.saveSnapshotAction")}</span>
            </button>
          </div>
        )}
        {queryResponse && (complete || partial || Boolean(queryResponse.tasks?.length) || Boolean(queryResponse.trace_events?.length)) && (
          <TurnResult response={queryResponse} onFollowUp={onFollowUp} />
        )}
      </div>}
      {actionable && preview && (
        <HITLApprovalBanner preview={preview} onApprove={actionable} isApproving={isApproving} />
      )}
      {canSaveAnalysis && conversationId && serverTurnId && (
        <SaveAnalysisDialog
          open={saveOpen}
          conversationId={conversationId}
          turnId={serverTurnId}
          defaultTitle={queryResponse?.question}
          onClose={() => setSaveOpen(false)}
        />
      )}
    </div>
  );
}
