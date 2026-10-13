"use client";

import React, { Suspense, useEffect, useRef } from "react";
import { useSearchParams } from "next/navigation";
import { Plus, ArrowUpRight } from "lucide-react";
import Link from "next/link";
import { useWorkspace } from "@/hooks/useWorkspace";
import { ConversationPanel } from "@/components/workspace/ConversationPanel";
import { ResultCanvas } from "@/components/workspace/ResultCanvas";
import { ConversationDrawer } from "@/components/workspace/ConversationDrawer";
import { useLanguage } from "@/context/LanguageContext";

function WorkspaceInner() {
  const searchParams = useSearchParams();
  const initialQuery = searchParams?.get("q") || null;
  const triggeredRef = useRef(false);
  const { t } = useLanguage();

  const {
    messages,
    activeTab,
    setActiveTab,
    isLoading,
    isApproving,
    currentResponse,
    conversations,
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
    resetConversation,
  } = useWorkspace();

  useEffect(() => {
    if (initialQuery && !triggeredRef.current) {
      triggeredRef.current = true;
      submitQuery(initialQuery);
    }
  }, [initialQuery, submitQuery]);

  return (
    <div className="space-y-5">
      {/* Page Heading & Header Actions */}
      <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-3">
        <div>
          <div className="text-primary text-[10px] font-extrabold uppercase tracking-widest mb-1">
            {t("workspace.eyebrow")}
          </div>
          <h1 className="text-2xl md:text-3xl font-extrabold tracking-tight text-foreground">
            {t("workspace.title")}
          </h1>
          <p className="text-muted text-xs md:text-sm mt-0.5 max-w-2xl leading-relaxed">
            {t("workspace.description")}
          </p>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <button
            type="button"
            onClick={() => createConversation()}
            className="inline-flex items-center gap-2 bg-surface hover:bg-surface-2 text-foreground border border-line-strong px-3.5 py-2 rounded-lg text-xs font-bold transition shadow-sm"
          >
            <Plus className="w-4 h-4 text-primary" />
            {t("workspace.newConversation")}
          </button>
        </div>
      </div>

      {/* Main Workspace Layout with Drawer */}
      <div className="flex gap-4 items-stretch min-h-[620px]">
        {/* Left Side: Collapsible Conversation Drawer */}
        <ConversationDrawer
          isOpen={isDrawerOpen}
          onToggle={toggleDrawer}
          conversations={conversations}
          activeConversationId={activeConversationId}
          onSelectConversation={loadConversation}
          onNewConversation={() => createConversation()}
          onRenameConversation={renameConversation}
          onDeleteConversation={deleteConversation}
        />

        {/* Center & Right: 2-Column Workspace Grid */}
        <div className="flex-1 grid grid-cols-1 lg:grid-cols-12 gap-5 items-stretch min-h-[620px]">
          {/* Left Column: Conversation Thread & Composer (5 cols) */}
          <div className="lg:col-span-5 h-[620px]">
            <ConversationPanel
              messages={messages}
              isLoading={isLoading}
              isApproving={isApproving}
              onSubmitQuery={submitQuery}
              onApproveHitl={approveHitl}
              onSelectOption={selectClarificationOption}
              onResetConversation={resetConversation}
            />
          </div>

          {/* Right Column: Result Canvas (7 cols) */}
          <div className="lg:col-span-7 h-[620px] flex flex-col">
            <ResultCanvas
              response={currentResponse}
              activeTab={activeTab}
              onTabChange={setActiveTab}
              isLoading={isLoading}
            />
          </div>
        </div>
      </div>

      {/* Footer Navigation Link */}
      <div className="flex items-center justify-between text-xs text-muted pt-2 border-t border-line">
        <span>{t("workspace.footerStatus")}</span>
        <Link
          href="/data-sources"
          className="text-primary font-bold hover:underline inline-flex items-center gap-1"
        >
          {t("workspace.footerExplore")} <ArrowUpRight className="w-3.5 h-3.5" />
        </Link>
      </div>
    </div>
  );
}

export default function WorkspacePage() {
  return (
    <Suspense fallback={<div className="p-8 text-xs text-muted">Loading workspace...</div>}>
      <WorkspaceInner />
    </Suspense>
  );
}
