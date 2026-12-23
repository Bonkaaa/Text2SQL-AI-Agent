"use client";

import React, { useRef, useEffect } from "react";
import { Sparkles, MessageSquare, ArrowRight } from "lucide-react";
import { WorkspaceMessage } from "@/hooks/useWorkspace";
import { useLanguage } from "@/context/LanguageContext";
import { MessageItem } from "./MessageItem";
import { QueryComposer } from "./QueryComposer";
import { ClarificationChips } from "./ClarificationChips";
import type { ApprovalPreview } from "@/types/api";

interface ConversationPanelProps {
  messages: WorkspaceMessage[];
  isLoading: boolean;
  isApproving: boolean;
  onSubmitQuery: (question: string) => void | Promise<boolean>;
  onFollowUp?: (question: string, referenceTurnId: string) => void;
  activeTurn?: boolean;
  conversationId?: string | null;
  onApproveHitl: (preview: ApprovalPreview, approved: boolean) => void;
  onSelectOption: (option: string) => void;
  onResetConversation?: () => void;
  draft?: string;
  onDraftChange?: (value: string) => void;
  scrollToTurnId?: string;
  onTargetReached?: (conversationId: string, turnId: string) => void;
}

const samplePromptsEn = [
  "Which 10 parts generated the most net revenue in 1995?",
  "How did monthly net revenue change in 1996?",
  "Which regions had the most orders in 1995?",
];

const samplePromptsVi = [
  "10 mặt hàng nào mang lại doanh thu thuần cao nhất năm 1995?",
  "Doanh thu thuần theo tháng thay đổi thế nào trong năm 1996?",
  "Khu vực nào có nhiều đơn hàng nhất năm 1995?",
];

export function ConversationPanel({
  messages,
  isLoading,
  isApproving,
  onSubmitQuery,
  onFollowUp,
  activeTurn = false,
  onApproveHitl,
  conversationId,
  onSelectOption,
  draft,
  onDraftChange,
  scrollToTurnId,
  onTargetReached,
}: ConversationPanelProps) {
  const { t, locale } = useLanguage();
  const scrollRef = useRef<HTMLDivElement>(null);
  const samplePrompts = locale === "vi" ? samplePromptsVi : samplePromptsEn;

  useEffect(() => {
    if (scrollToTurnId) return;
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, isLoading, isApproving]);

  useEffect(() => {
    if (!scrollToTurnId || !scrollRef.current) return;
    const target = Array.from(scrollRef.current.querySelectorAll<HTMLElement>("[data-turn-id]"))
      .find((element) => element.dataset.turnId === scrollToTurnId);
    if (!target) return;
    const reducedMotion = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    target.scrollIntoView({ behavior: reducedMotion ? "auto" : "smooth", block: "center" });
    target.focus({ preventScroll: true });
    if (conversationId) onTargetReached?.(conversationId, scrollToTurnId);
  }, [conversationId, messages, onTargetReached, scrollToTurnId]);

  const lastAssistantMsg = [...messages].reverse().find((m) => m.role === "assistant");
  const isClarificationNeeded =
    lastAssistantMsg?.status === "CLARIFICATION_REQUIRED" &&
    lastAssistantMsg.queryResponse?.suggested_options &&
    lastAssistantMsg.queryResponse.suggested_options.length > 0;

  return (
    <section className="bg-surface border border-line flex min-h-0 flex-1 flex-col">
      {/* Message Feed Scroll Area */}
      <div ref={scrollRef} className="min-h-0 flex-1 overflow-y-auto p-4 pb-8 scroll-pb-8 md:p-6 space-y-6">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col justify-center py-6 space-y-4">
            <div className="text-center space-y-2">
              <div className="w-10 h-10 rounded-xl bg-primary-soft text-primary grid place-items-center mx-auto shadow-sm">
                <MessageSquare className="w-5 h-5" />
              </div>
              <h2 className="text-sm font-bold text-foreground">
                {t("workspace.emptyPromptTitle")}
              </h2>
              <p className="text-xs text-muted max-w-sm mx-auto leading-relaxed">
                {t("workspace.emptyPromptDesc")}
              </p>
            </div>

            <div className="space-y-2 pt-2">
              <span className="text-[10px] uppercase font-bold tracking-wider text-faint block">
                {t("workspace.suggestedPrompts")}
              </span>
              {samplePrompts.map((prompt, idx) => (
                <button
                  key={idx}
                  type="button"
                  onClick={() => onSubmitQuery(prompt)}
                  className="w-full text-left p-2.5 rounded-lg border border-line hover:border-primary/40 bg-surface-2 hover:bg-surface text-xs text-foreground transition flex items-center justify-between gap-2 shadow-sm group"
                >
                  <span className="truncate">{prompt}</span>
                  <ArrowRight className="w-3.5 h-3.5 text-faint group-hover:text-primary shrink-0" />
                </button>
              ))}
            </div>
          </div>
        ) : (
          <>
            {messages.map((msg) => (
              <MessageItem key={msg.id} message={msg} conversationId={conversationId}
                onApprove={onApproveHitl} onFollowUp={onFollowUp} isApproving={isApproving || isLoading} />
            ))}

            {isClarificationNeeded && (
              <ClarificationChips
                question={
                  lastAssistantMsg.queryResponse?.clarification_question ||
                  t("workspace.clarificationTitle")
                }
                options={lastAssistantMsg.queryResponse!.suggested_options!}
                onSelectOption={onSelectOption}
              />
            )}
          </>
        )}
      </div>

      {/* Query Composer Form */}
      <QueryComposer draft={draft} onDraftChange={onDraftChange} onSubmit={onSubmitQuery} isLoading={isLoading} disabled={activeTurn} />
    </section>
  );
}
