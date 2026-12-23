"use client";

import React, { useRef, useState } from "react";
import {
  MessageSquare,
  Plus,
  Trash2,
  Edit2,
  Check,
  X,
  ChevronLeft,
  ChevronRight,
  Clock,
} from "lucide-react";
import { ConversationItem } from "@/lib/api-client";
import { useLanguage } from "@/context/LanguageContext";

interface ConversationDrawerProps {
  isOpen: boolean;
  onToggle: () => void;
  conversations: ConversationItem[];
  activeConversationId: string | null;
  unreadConversationIds?: ReadonlySet<string>;
  onSelectConversation: (id: string) => void;
  onNewConversation: () => void;
  onRenameConversation: (id: string, newTitle: string) => void | Promise<void>;
  onDeleteConversation: (id: string) => void | Promise<void>;
  listError?: string | null;
  listLoading?: boolean;
  hasMore?: boolean;
  onLoadMore?: () => void;
  onRetryList?: () => void;
}

export function ConversationDrawer({
  isOpen,
  onToggle,
  conversations,
  activeConversationId,
  unreadConversationIds = new Set<string>(),
  onSelectConversation,
  onNewConversation,
  onRenameConversation,
  onDeleteConversation,
  listError,
  listLoading,
  hasMore,
  onLoadMore,
  onRetryList,
}: ConversationDrawerProps) {
  const { t } = useLanguage();
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState("");
  const [actionError, setActionError] = useState<{ id: string; message: string } | null>(null);
  const confirmation = useRef<HTMLDialogElement>(null);
  const deleteTrigger = useRef<HTMLButtonElement | null>(null);
  const newChat = useRef<HTMLButtonElement>(null);
  const [deleteTarget, setDeleteTarget] = useState<ConversationItem | null>(null);
  const [deleting, setDeleting] = useState(false);
  const [saving, setSaving] = useState(false);
  const unreadCount = unreadConversationIds.size;

  const startEdit = (e: React.MouseEvent, conv: ConversationItem) => {
    e.stopPropagation();
    setEditingId(conv.id);
    setEditTitle(conv.title);
    setActionError(null);
  };

  const saveEdit = async (e: React.SyntheticEvent, id: string) => {
    e.stopPropagation();
    if (!editTitle.trim() || saving) return;
    setSaving(true);
    setActionError(null);
    try {
      await onRenameConversation(id, editTitle.trim());
      setEditingId((current) => current === id ? null : current);
    } catch (error) {
      setActionError({ id, message: t("workspace.requestFailed") });
    } finally {
      setSaving(false);
    }
  };

  const cancelEdit = (e: React.SyntheticEvent) => {
    e.stopPropagation();
    setEditingId(null);
    setActionError(null);
  };

  const handleDelete = async () => {
    if (!deleteTarget || deleting) return;
    const id = deleteTarget.id;
    setDeleting(true);
    setActionError(null);
    try {
      await onDeleteConversation(id);
      deleteTrigger.current = null;
      confirmation.current?.close();
    } catch (error) {
      setActionError({ id, message: t("workspace.requestFailed") });
    } finally {
      setDeleting(false);
    }
  };

  return (
    <aside
      aria-label={t("workspace.historyTitle")}
      className={`relative h-full transition-all duration-300 flex flex-col bg-surface border border-line rounded-xl shadow-panel overflow-hidden shrink-0 min-h-0 ${
        isOpen ? "w-64 md:w-72" : "w-12"
      }`}
    >
      {/* Drawer Header */}
      <div className="p-3 border-b border-line flex items-center justify-between bg-surface-2/60 shrink-0">
        {isOpen ? (
          <>
            <div className="flex items-center gap-2 min-w-0">
              <MessageSquare className="w-4 h-4 text-primary shrink-0" />
              <strong className="text-xs font-bold text-foreground truncate">
                {t("workspace.historyTitle")}
              </strong>
            </div>
            <button
              type="button"
              onClick={onToggle}
              aria-label={t("workspace.collapseHistory")} aria-expanded={true}
              className="p-1 rounded-md text-muted hover:text-foreground hover:bg-surface transition"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
          </>
        ) : (
          <button
            type="button"
            onClick={onToggle}
            aria-label={`${t("workspace.openHistory")}${unreadCount ? `, ${unreadCount} ${t("workspace.unreadConversations")}` : ""}`} aria-expanded={false}
            className="relative w-full flex justify-center text-muted hover:text-foreground transition"
          >
            <ChevronRight className="w-4 h-4" />
            {unreadCount > 0 && <span aria-hidden className="absolute right-2 top-0.5 size-2 rounded-full bg-primary ring-2 ring-surface" />}
          </button>
        )}
      </div>

      {isOpen && (
        <>
          {/* New Conversation Button */}
          <div className="p-2.5 border-b border-line bg-surface shrink-0">
            <button
              type="button"
              ref={newChat} onClick={onNewConversation}
              className="w-full py-2 px-3 rounded-lg bg-primary hover:bg-primary-strong text-white font-bold text-xs flex items-center justify-center gap-2 transition shadow-xs"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>{t("workspace.newConversation") || "Đoạn chat mới"}</span>
            </button>
          </div>

          {/* Conversations List */}
          <div className="flex-1 overflow-y-auto p-2 space-y-1">
            {listError && (
              <p role="alert" className="p-2 text-xs text-rose">
                {t("workspace.requestFailed")} <button type="button" className="underline" onClick={onRetryList}>{t("workspace.retryAction")}</button>
              </p>
            )}
            {listLoading && <p role="status" className="px-2 text-xs text-muted">{t("workspace.loadingList")}</p>}
            {conversations.length === 0 && !listError && !listLoading ? (
              <div className="text-center py-8 px-3 text-muted text-xs space-y-2">
                <Clock className="w-6 h-6 mx-auto text-muted/60" />
                <p>{t("workspace.noChats")}</p>
                <p className="text-[10px]">{t("workspace.startChat")}</p>
              </div>
            ) : (
              conversations.map((conv) => {
                const isActive = conv.id === activeConversationId;
                const isEditing = editingId === conv.id;

                return (
                  <div
                    key={conv.id}
                    className={`group relative p-2.5 rounded-lg cursor-pointer text-xs transition border flex flex-col gap-1 ${
                      isActive
                        ? "bg-primary-soft/60 border-primary/40 text-foreground font-bold shadow-xs"
                        : "bg-surface hover:bg-surface-2 border-transparent text-muted hover:text-foreground"
                    }`}
                  >
                    {isEditing ? (
                      <div className="flex items-center gap-1.5" onClick={(e) => e.stopPropagation()}>
                        <input
                          type="text"
                          aria-label={t("workspace.chatTitle")}
                          value={editTitle}
                          onChange={(e) => setEditTitle(e.target.value)}
                          onKeyDown={(e) => {
                            if (e.key === "Enter") {
                              e.preventDefault();
                              void saveEdit(e, conv.id);
                            } else if (e.key === "Escape") {
                              e.preventDefault();
                              cancelEdit(e);
                            }
                          }}
                          className="flex-1 text-xs px-2 py-1 rounded border border-primary bg-surface text-foreground focus:outline-none"
                          autoFocus
                        />
                        <button
                          type="button"
                          aria-label={t("workspace.saveTitle")}
                          disabled={saving}
                          onClick={(e) => saveEdit(e, conv.id)}
                          className="p-1 text-emerald hover:bg-emerald-soft rounded"
                        >
                          <Check className="w-3.5 h-3.5" />
                        </button>
                        <button
                          type="button"
                          aria-label={t("workspace.cancelAction")}
                          onClick={cancelEdit}
                          className="p-1 text-rose hover:bg-rose-soft rounded"
                        >
                          <X className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    ) : (
                      <div className="flex items-center justify-between gap-1.5">
                        <button type="button" className="truncate flex-1 text-left" title={conv.title}
                          aria-label={`${conv.title}${unreadConversationIds.has(conv.id) ? `, ${t("workspace.unreadConversation")}` : ""}`}
                          aria-current={isActive ? "true" : undefined}
                          onClick={() => onSelectConversation(conv.id)}>
                          <span className="inline-flex min-w-0 max-w-full items-center gap-2">
                            <span className="truncate">{conv.title}</span>
                            {unreadConversationIds.has(conv.id) && <span aria-hidden className="size-2 shrink-0 rounded-full bg-primary" />}
                          </span>
                        </button>

                        {/* Inline Actions on Hover */}
                        <div className="flex items-center gap-0.5 shrink-0 transition-opacity">
                          <button
                            type="button"
                            onClick={(e) => startEdit(e, conv)}
                            aria-label={t("workspace.renameChat")}
                            className="p-1 text-muted hover:text-foreground rounded hover:bg-surface"
                          >
                            <Edit2 className="w-3 h-3" />
                          </button>
                          <button
                            type="button"
                            onClick={(e) => { deleteTrigger.current = e.currentTarget; setActionError(null); setDeleteTarget(conv); confirmation.current?.showModal(); }}
                            aria-label={t("workspace.deleteChat")}
                            className="p-1 text-muted hover:text-rose rounded hover:bg-surface"
                          >
                            <Trash2 className="w-3 h-3" />
                          </button>
                        </div>
                      </div>
                    )}

                    <div className="flex items-center justify-between text-[10px] text-muted font-normal">
                      <span>{conv.message_count}</span>
                      <span className="truncate max-w-[80px]">
                        {conv.updated_at ? conv.updated_at.split("T")[0] : ""}
                      </span>
                    </div>
                    {actionError?.id === conv.id && <p role="alert" className="text-rose">{actionError.message}</p>}
                  </div>
                );
              })
            )}
            {hasMore && (
              <button type="button" className="p-2 text-xs text-primary" disabled={listLoading} onClick={onLoadMore}>
                {t("workspace.moreChats")}
              </button>
            )}
          </div>
        </>
      )}
      <dialog ref={confirmation} aria-label={t("workspace.deleteChat")}
        onCancel={(event) => { if (deleting) event.preventDefault(); }}
        onClose={() => (deleteTrigger.current || newChat.current)?.focus()}
        className="m-auto w-[min(90vw,26rem)] rounded-xl border border-line bg-surface p-5 text-foreground backdrop:bg-black/40">
        <h2 className="font-semibold">{t("workspace.deleteConfirm")}</h2>
        <p className="my-3 break-words text-sm">{deleteTarget?.title}</p>
        {actionError?.id === deleteTarget?.id && actionError && <p role="alert">{actionError.message}</p>}
        <div className="mt-4 flex justify-end gap-3">
          <button type="button" autoFocus disabled={deleting} onClick={() => confirmation.current?.close()}>{t("workspace.cancelAction")}</button>
          <button type="button" disabled={deleting} onClick={() => void handleDelete()} className="rounded bg-rose-soft px-3 py-2 text-rose">{t("workspace.deleteChat")}</button>
        </div>
      </dialog>
    </aside>
  );
}
