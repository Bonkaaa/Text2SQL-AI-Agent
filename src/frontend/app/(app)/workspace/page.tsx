"use client";

import React, { Suspense, useCallback, useEffect, useRef, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Menu } from "lucide-react";
import { useWorkspace } from "@/hooks/useWorkspace";
import { ConversationPanel } from "@/components/workspace/ConversationPanel";
import { ConversationDrawer } from "@/components/workspace/ConversationDrawer";
import { WorkspaceNotifications } from "@/components/workspace/WorkspaceNotifications";
import { useLanguage } from "@/context/LanguageContext";
import { useAuth } from "@/context/AuthContext";
import { WorkspaceNotification } from "@/hooks/useWorkspace";

function WorkspaceInner() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const initialQuery = searchParams?.get("q") || null;
  const initialDraft = searchParams?.get("draft") || null;
  const requestedConversationId = searchParams?.get("conversation") || null;
  const requestedTurnId = searchParams?.get("turn") || null;
  const requestedAnalysisId = searchParams?.get("reference_analysis_id") || null;
  const requestedRequestTurnId = searchParams?.get("turn_id") || null;
  const triggeredRef = useRef(false);
  const { t } = useLanguage();
  const { user } = useAuth();
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [navigationTarget, setNavigationTarget] = useState<WorkspaceNotification | null>(null);
  const [missingTurnConversationId, setMissingTurnConversationId] = useState<string | null>(null);
  const navigationAttempt = useRef(0);
  const handledUrlNavigation = useRef<string | null>(null);

  const {
    messages,
    isLoading,
    activeTurn,
    error,
    operationError,
    loadingDetail,
    retryQuestion,
    retryReferenceTurnId,
    retryReferenceAnalysisId,
    isApproving,
    conversations,
    listError,
    listLoading,
    hasMore,
    loadMore,
    retryList,
    activeConversationId,
    notifications,
    unreadConversationIds,
    dismissNotification,
    isDrawerOpen,
    toggleDrawer,
    loadConversation,
    createConversation,
    renameConversation,
    deleteConversation,
    submitQuery,
    approveHitl,
    selectClarificationOption,
  } = useWorkspace(user.id || null);

  const clearNavigationTarget = useCallback((conversationId: string, turnId: string) => {
    setNavigationTarget((current) => current?.conversationId === conversationId && current.turnId === turnId ? null : current);
  }, []);
  const handleSelectConversation = async (id: string) => {
    navigationAttempt.current += 1;
    setNavigationTarget(null);
    setMissingTurnConversationId(null);
    handledUrlNavigation.current = `${id}|`;
    router.replace(`/workspace?conversation=${encodeURIComponent(id)}`, { scroll: false });
    await loadConversation(id);
  };
  const handleOpenNotification = async (notification: WorkspaceNotification) => {
    const attempt = ++navigationAttempt.current;
    setNavigationTarget(null);
    setMissingTurnConversationId(null);
    // loadConversation updates the selected conversation and URL before its read finishes.
    // Mark that interim URL handled so the URL effect does not issue a duplicate read.
    handledUrlNavigation.current = `${notification.conversationId}|`;
    const loaded = await loadConversation(notification.conversationId);
    if (navigationAttempt.current !== attempt) return;
    if (loaded) {
      setNavigationTarget(notification);
      handledUrlNavigation.current = `${notification.conversationId}|${notification.turnId}`;
      const params = new URLSearchParams({
        conversation: notification.conversationId,
        turn: notification.turnId,
      });
      router.replace(`/workspace?${params.toString()}`, { scroll: false });
    }
  };

  useEffect(() => {
    if (!navigationTarget || loadingDetail
      || activeConversationId !== navigationTarget.conversationId) return;
    const targetExists = messages.some((message) => message.role === "assistant" && message.turnId === navigationTarget.turnId);
    if (targetExists) return;
    setMissingTurnConversationId(navigationTarget.conversationId);
    setNavigationTarget(null);
  }, [activeConversationId, loadingDetail, messages, navigationTarget, t]);

  useEffect(() => {
    if (!requestedConversationId) return;
    const key = `${requestedConversationId}|${requestedTurnId || ""}`;
    if (handledUrlNavigation.current === key) return;
    handledUrlNavigation.current = key;
    triggeredRef.current = true;
    void loadConversation(requestedConversationId).then((loaded) => {
      if (loaded && requestedTurnId) {
        setNavigationTarget({
          id: `history-${requestedTurnId}`,
          conversationId: requestedConversationId,
          turnId: requestedTurnId,
          kind: "result",
        });
      }
    });
  }, [loadConversation, requestedConversationId, requestedTurnId]);

  useEffect(() => {
    if (!activeConversationId) return;
    const currentId = new URL(window.location.href).searchParams.get("conversation");
    if (
      initialQuery && requestedAnalysisId && requestedRequestTurnId
      && currentId !== activeConversationId
    ) {
      const params = new URLSearchParams({
        conversation: activeConversationId,
        q: initialQuery,
        reference_analysis_id: requestedAnalysisId,
        turn_id: requestedRequestTurnId,
      });
      router.replace(`/workspace?${params.toString()}`, { scroll: false });
      return;
    }
    if (currentId === activeConversationId) return;
    handledUrlNavigation.current = `${activeConversationId}|`;
    router.replace(`/workspace?conversation=${encodeURIComponent(activeConversationId)}`, { scroll: false });
  }, [activeConversationId, initialQuery, requestedAnalysisId, requestedRequestTurnId, router]);

  useEffect(() => {
    if (!initialDraft) return;
    const conversationId = searchParams?.get("conversation") || activeConversationId || "";
    setDrafts((previous) => ({ ...previous, [conversationId]: initialDraft }));
    const url = new URL(window.location.href);
    url.searchParams.delete("draft");
    window.history.replaceState(window.history.state, "", url);
  }, [activeConversationId, initialDraft, searchParams]);

  useEffect(() => {
    if (initialQuery && !triggeredRef.current) {
      triggeredRef.current = true;
      setDrafts((previous) => ({ ...previous, "": initialQuery }));
      void submitQuery(initialQuery, {
        referenceAnalysisId: requestedAnalysisId,
        turnId: requestedRequestTurnId,
      }).then((sent) => {
        if (sent) {
          setDrafts((previous) => previous[""] === initialQuery ? { ...previous, "": "" } : previous);
          const conversationId = new URL(window.location.href).searchParams.get("conversation");
          if (conversationId && requestedAnalysisId && requestedRequestTurnId) {
            router.replace(`/workspace?conversation=${encodeURIComponent(conversationId)}`, { scroll: false });
          }
        }
      });
    }
  }, [initialQuery, requestedAnalysisId, requestedRequestTurnId, router, submitQuery]);

  const mobileDrawer = useRef<HTMLDialogElement>(null);
  const drawerTrigger = useRef<HTMLButtonElement>(null);
  const drawer = (mobile = false) => (
        <ConversationDrawer
          isOpen={mobile || isDrawerOpen}
          onToggle={mobile ? () => mobileDrawer.current?.close() : toggleDrawer}
          conversations={conversations}
          activeConversationId={activeConversationId}
          unreadConversationIds={unreadConversationIds}
          onSelectConversation={(id) => { mobileDrawer.current?.close(); void handleSelectConversation(id); }}
          onNewConversation={async () => {
            navigationAttempt.current += 1;
            setNavigationTarget(null);
            setMissingTurnConversationId(null);
            if (await createConversation()) {
              mobileDrawer.current?.close();
            }
          }}
          onRenameConversation={renameConversation}
          onDeleteConversation={async (id) => {
            await deleteConversation(id);
            if (activeConversationId === id) {
              handledUrlNavigation.current = null;
              router.replace("/workspace", { scroll: false });
            }
          }}
          listError={listError}
          listLoading={listLoading}
          hasMore={hasMore}
          onLoadMore={loadMore}
          onRetryList={retryList}
        />

  );
  const errorKey = operationError && typeof operationError === "object" && "code" in operationError
    ? operationError.code : null;

  const errorStatus = operationError && typeof operationError === "object" && "status" in operationError
    ? operationError.status : null;
  const errorLabel = errorKey === "TURN_ACTIVE" ? "workspace.turnBusy"
    : errorKey === "TURN_PERSISTENCE_FAILED" ? "workspace.turnPersistence"
    : errorKey === "TURN_ID_CONFLICT" ? "workspace.turnConflict"
    : errorKey === "INVALID_REFERENCE_TURN" ? "workspace.invalidReference"
    : errorKey === "ANALYSIS_SOURCE_STALE" ? "workspace.analysisSourceStale"
    : errorKey === "APPROVAL_INVALIDATED" ? "workspace.approvalInvalidated"
    : errorStatus === 403 ? "workspace.requestForbidden"
    : errorStatus === 404 ? "workspace.requestNotFound"
    : "workspace.requestFailed";

  return (
    <div className="flex min-h-0 min-w-0 flex-1 flex-col">
      <div className="flex min-h-12 items-center gap-3 border-b border-line bg-surface px-3 md:hidden">
        <button ref={drawerTrigger} type="button" className="relative grid size-9 place-items-center rounded-lg text-muted hover:bg-surface-2 hover:text-foreground"
          aria-label={`${t("workspace.openHistory")}${unreadConversationIds.size ? `, ${unreadConversationIds.size} ${t("workspace.unreadConversations")}` : ""}`}
          onClick={() => mobileDrawer.current?.showModal()}>
          <Menu className="size-5" aria-hidden />
          {unreadConversationIds.size > 0 && <span aria-hidden className="absolute right-1.5 top-1.5 size-2 rounded-full bg-primary ring-2 ring-surface" />}
        </button>
        <span className="text-xs font-semibold text-foreground">{t("workspace.historyTitle")}</span>
      </div>
      <WorkspaceNotifications
        notifications={notifications}
        onDismiss={dismissNotification}
        onOpen={handleOpenNotification}
      />
      <dialog ref={mobileDrawer} aria-label={t("workspace.historyTitle")}
        onClose={() => drawerTrigger.current?.focus()}
        className="m-0 h-dvh max-h-none max-w-[90vw] bg-surface p-0 text-foreground backdrop:bg-black/40 md:hidden">
        {drawer(true)}
      </dialog>
      <div className="flex min-h-0 flex-1">
        <div className="hidden h-full min-h-0 shrink-0 py-3 pl-3 md:block">{drawer()}</div>
        <div className="mx-auto flex min-h-0 w-full min-w-0 max-w-5xl flex-col px-3 py-3 sm:px-4 md:px-5">
            {error && (
              <div className="flex items-center gap-2 px-3 py-2 text-xs">
                <p role="alert" className="text-rose">{t(errorLabel)}</p>
                {retryQuestion && !activeTurn && !isLoading && (
                  <button type="button" className="text-primary underline" onClick={() => submitQuery(retryQuestion, { referenceTurnId: retryReferenceTurnId, referenceAnalysisId: retryReferenceAnalysisId })}>
                    {t("workspace.retrySend")}
                  </button>
                )}
              </div>
            )}
            {(activeTurn || error) && activeConversationId && (
              <div className="flex items-center justify-between gap-2 px-3 py-2 text-xs">
                {activeTurn && <span role="status">{t("workspace.turnBusy")}</span>}
                <button type="button" className="text-primary underline" onClick={() => { navigationAttempt.current += 1; setNavigationTarget(null); setMissingTurnConversationId(null); void loadConversation(activeConversationId); }}>
                  {t("workspace.checkAgain")}
                </button>
              </div>
            )}
            {missingTurnConversationId && missingTurnConversationId === activeConversationId && (
              <p role="status" className="px-3 py-2 text-xs text-muted">{t("workspace.notificationTurnMissing")}</p>
            )}
            <div className="flex min-h-0 flex-1 flex-col">
              {loadingDetail && <p role="status" className="px-4 py-2 text-sm">{t("workspace.loadingChat")}</p>}
              <ConversationPanel
                key={activeConversationId || "new"}
                draft={drafts[activeConversationId || ""] ?? retryQuestion ?? ""}
                onDraftChange={(value) => setDrafts((previous) => ({ ...previous, [activeConversationId || ""]: value }))}
                messages={messages}
                isLoading={isLoading}
                activeTurn={activeTurn}
                isApproving={isApproving}
                onSubmitQuery={submitQuery}
                onFollowUp={(question, referenceTurnId) => submitQuery(question, { referenceTurnId })}
                conversationId={activeConversationId}
                onApproveHitl={approveHitl}
                onSelectOption={selectClarificationOption}
                scrollToTurnId={navigationTarget?.conversationId === activeConversationId ? navigationTarget.turnId : undefined}
                onTargetReached={clearNavigationTarget}
              />
            </div>
          </div>

      </div>
    </div>
  );
}

export default function WorkspacePage() {
  return (
    <Suspense fallback={<div className="p-8 text-xs text-muted">…</div>}>
      <WorkspaceInner />
    </Suspense>
  );
}
