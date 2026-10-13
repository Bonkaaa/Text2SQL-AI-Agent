"use client";

import React, { useState } from "react";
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
  onSelectConversation: (id: string) => void;
  onNewConversation: () => void;
  onRenameConversation: (id: string, newTitle: string) => void;
  onDeleteConversation: (id: string) => void;
}

export function ConversationDrawer({
  isOpen,
  onToggle,
  conversations,
  activeConversationId,
  onSelectConversation,
  onNewConversation,
  onRenameConversation,
  onDeleteConversation,
}: ConversationDrawerProps) {
  const { t } = useLanguage();
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState("");

  const startEdit = (e: React.MouseEvent, conv: ConversationItem) => {
    e.stopPropagation();
    setEditingId(conv.id);
    setEditTitle(conv.title);
  };

  const saveEdit = (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    if (editTitle.trim()) {
      onRenameConversation(id, editTitle.trim());
    }
    setEditingId(null);
  };

  const cancelEdit = (e: React.MouseEvent) => {
    e.stopPropagation();
    setEditingId(null);
  };

  const handleDelete = (e: React.MouseEvent, id: string) => {
    e.stopPropagation();
    onDeleteConversation(id);
  };

  return (
    <aside
      aria-label="Conversation History"
      className={`relative transition-all duration-300 flex flex-col bg-surface border border-line rounded-xl shadow-panel overflow-hidden shrink-0 h-[620px] ${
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
                Lịch sử hội thoại
              </strong>
            </div>
            <button
              type="button"
              onClick={onToggle}
              title="Thu nhỏ danh sách"
              className="p-1 rounded-md text-muted hover:text-foreground hover:bg-surface transition"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
          </>
        ) : (
          <button
            type="button"
            onClick={onToggle}
            title="Mở rộng danh sách hội thoại"
            className="w-full flex justify-center text-muted hover:text-foreground transition"
          >
            <ChevronRight className="w-4 h-4" />
          </button>
        )}
      </div>

      {isOpen && (
        <>
          {/* New Conversation Button */}
          <div className="p-2.5 border-b border-line bg-surface shrink-0">
            <button
              type="button"
              onClick={onNewConversation}
              className="w-full py-2 px-3 rounded-lg bg-primary hover:bg-primary-strong text-white font-bold text-xs flex items-center justify-center gap-2 transition shadow-xs"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>{t("workspace.newConversation") || "Đoạn chat mới"}</span>
            </button>
          </div>

          {/* Conversations List */}
          <div className="flex-1 overflow-y-auto p-2 space-y-1">
            {conversations.length === 0 ? (
              <div className="text-center py-8 px-3 text-muted text-xs space-y-2">
                <Clock className="w-6 h-6 mx-auto text-muted/60" />
                <p>Chưa có cuộc trò chuyện nào.</p>
                <p className="text-[10px]">Đặt câu hỏi phân tích để bắt đầu phiên mới.</p>
              </div>
            ) : (
              conversations.map((conv) => {
                const isActive = conv.id === activeConversationId;
                const isEditing = editingId === conv.id;

                return (
                  <div
                    key={conv.id}
                    onClick={() => onSelectConversation(conv.id)}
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
                          value={editTitle}
                          onChange={(e) => setEditTitle(e.target.value)}
                          onKeyDown={(e) => {
                            if (e.key === "Enter") {
                              e.preventDefault();
                              saveEdit(e as any, conv.id);
                            } else if (e.key === "Escape") {
                              e.preventDefault();
                              cancelEdit(e as any);
                            }
                          }}
                          className="flex-1 text-xs px-2 py-1 rounded border border-primary bg-surface text-foreground focus:outline-none"
                          autoFocus
                        />
                        <button
                          type="button"
                          onClick={(e) => saveEdit(e, conv.id)}
                          className="p-1 text-emerald hover:bg-emerald-soft rounded"
                        >
                          <Check className="w-3.5 h-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={cancelEdit}
                          className="p-1 text-rose hover:bg-rose-soft rounded"
                        >
                          <X className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    ) : (
                      <div className="flex items-center justify-between gap-1.5">
                        <span className="truncate flex-1" title={conv.title}>
                          {conv.title}
                        </span>

                        {/* Inline Actions on Hover */}
                        <div className="opacity-0 group-hover:opacity-100 flex items-center gap-0.5 shrink-0 transition-opacity">
                          <button
                            type="button"
                            onClick={(e) => startEdit(e, conv)}
                            title="Đổi tên"
                            className="p-1 text-muted hover:text-foreground rounded hover:bg-surface"
                          >
                            <Edit2 className="w-3 h-3" />
                          </button>
                          <button
                            type="button"
                            onClick={(e) => handleDelete(e, conv.id)}
                            title="Xóa"
                            className="p-1 text-muted hover:text-rose rounded hover:bg-surface"
                          >
                            <Trash2 className="w-3 h-3" />
                          </button>
                        </div>
                      </div>
                    )}

                    <div className="flex items-center justify-between text-[10px] text-muted font-normal">
                      <span>{conv.message_count} tin nhắn</span>
                      <span className="truncate max-w-[80px]">
                        {conv.updated_at ? conv.updated_at.split("T")[0] : ""}
                      </span>
                    </div>
                  </div>
                );
              })
            )}
          </div>
        </>
      )}
    </aside>
  );
}
