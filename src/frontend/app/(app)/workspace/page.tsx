"use client";

import React, { Suspense, useEffect, useRef, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Menu } from "lucide-react";
import { AppHeader } from "@/components/layout/AppHeader";
import { useWorkspace } from "@/hooks/useWorkspace";
import { ConversationPanel } from "@/components/workspace/ConversationPanel";
import { ConversationDrawer } from "@/components/workspace/ConversationDrawer";
import { useLanguage } from "@/context/LanguageContext";

function WorkspaceInner() {
  const searchParams = useSearchParams();
  const initialQuery = searchParams?.get("q") || null;
  const triggeredRef = useRef(false);
  const { t } = useLanguage();
  const [drafts, setDrafts] = useState<Record<string, string>>({});

  const {
    messages,
    isLoading,
    activeTurn,
    error,
    operationError,
    loadingDetail,
    retryQuestion,
    isApproving,
    conversations,
    listError,
    listLoading,
    hasMore,
    loadMore,
    retryList,
    activeConversationId,
    isDrawerOpen,
    toggleDrawer,
    loadConversation,
    createConversation,
    renameConversation,
    deleteConversation,
    submitQuery,
    approveHitl,
    selectClarificationOption,
  } = useWorkspace();

  const restoredRef = useRef(false);
  useEffect(() => {
    if (restoredRef.current) return;
    restoredRef.current = true;
    const id = new URL(window.location.href).searchParams.get("conversation");
    if (id) {
      triggeredRef.current = true;
      void loadConversation(id);
    }
  }, [loadConversation]);

  useEffect(() => {
    if (initialQuery && !triggeredRef.current) {
      triggeredRef.current = true;
      setDrafts((previous) => ({ ...previous, "": initialQuery }));
      void submitQuery(initialQuery).then((sent) => {
        if (sent) setDrafts((previous) => previous[""] === initialQuery ? { ...previous, "": "" } : previous);
      });
    }
  }, [initialQuery, submitQuery]);

  const mobileDrawer = useRef<HTMLDialogElement>(null);
  const drawerTrigger = useRef<HTMLButtonElement>(null);
  const drawer = (mobile = false) => (
        <ConversationDrawer
          isOpen={mobile || isDrawerOpen}
          onToggle={mobile ? () => mobileDrawer.current?.close() : toggleDrawer}
          conversations={conversations}
          activeConversationId={activeConversationId}
          onSelectConversation={(id) => { mobileDrawer.current?.close(); void loadConversation(id); }}
          onNewConversation={async () => { if (await createConversation()) mobileDrawer.current?.close(); }}
          onRenameConversation={renameConversation}
          onDeleteConversation={deleteConversation}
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
    : errorStatus === 403 ? "workspace.requestForbidden"
    : errorStatus === 404 ? "workspace.requestNotFound"
    : "workspace.requestFailed";

  return (
    <div className="flex h-dvh flex-col">
      <AppHeader chat leading={
        <button ref={drawerTrigger} type="button" className="grid size-10 place-items-center md:hidden"
          aria-label={t("workspace.openHistory")} onClick={() => mobileDrawer.current?.showModal()}>
          <Menu className="size-5" aria-hidden />
        </button>
      } />
      <dialog ref={mobileDrawer} aria-label={t("workspace.historyTitle")}
        onClose={() => drawerTrigger.current?.focus()}
        className="m-0 h-dvh max-h-none max-w-[90vw] bg-surface p-0 text-foreground backdrop:bg-black/40 md:hidden">
        {drawer(true)}
      </dialog>
      <div className="flex min-h-0 flex-1">
        <div className="hidden border-r border-line md:block">{drawer()}</div>
        <div className="mx-auto flex w-full min-w-0 max-w-4xl flex-col">
            {error && (
              <div className="flex items-center gap-2 px-3 py-2 text-xs">
                <p role="alert" className="text-rose">{t(errorLabel)}</p>
                {retryQuestion && !activeTurn && !isLoading && (
                  <button type="button" className="text-primary underline" onClick={() => submitQuery(retryQuestion)}>
                    {t("workspace.retrySend")}
                  </button>
                )}
              </div>
            )}
            {(activeTurn || error) && activeConversationId && (
              <div className="flex items-center justify-between gap-2 px-3 py-2 text-xs">
                {activeTurn && <span role="status">{t("workspace.turnBusy")}</span>}
                <button type="button" className="text-primary underline" onClick={() => loadConversation(activeConversationId)}>
                  {t("workspace.checkAgain")}
                </button>
              </div>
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
                conversationId={activeConversationId}
                onApproveHitl={approveHitl}
                onSelectOption={selectClarificationOption}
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
