"use client";

import { useState, useCallback, useRef, useEffect } from "react";
import { ApprovalPreview, QueryResponse } from "@/types/api";
import {
  ApiError, askQuery, approveQuery, fetchConversations,
  createConversation as apiCreateConversation, fetchConversationDetail,
  updateConversationTitle, deleteConversation as apiDeleteConversation,
  ConversationItem, ConversationDetail,
} from "@/lib/api-client";

export interface WorkspaceMessage {
  id: string;
  turnId?: string;
  role: "user" | "assistant";
  content: string;
  timestamp: string;
  status?: QueryResponse["status"];
  queryResponse?: QueryResponse;
  isLoading?: boolean;
}

export type ResultTabType = "answer" | "table" | "chart" | "sql" | "trace";

const pageSize = 50;
const isWaiting = (status: QueryResponse["status"]) =>
  status === "PENDING_APPROVAL" || status === "PROCESSING_APPROVAL";
const responseContent = (response: QueryResponse) =>
  response.final_answer || response.clarification_question || response.refusal_reason || response.error || "";

const timestamp = (date = new Date()) => date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
const errorMessage = (error: unknown, fallback: string) => error instanceof Error ? error.message : fallback;

export function useWorkspace() {
  type Chat = {
    messages: WorkspaceMessage[];
    activeTurn: boolean;
    loading: boolean;
    sending: boolean;
    approving: boolean;
    error: unknown;
  };
  const empty: Chat = { messages: [], activeTurn: false, loading: false, sending: false, approving: false, error: null };
  const [chats, setChats] = useState<Record<string, Chat>>({});
  const retiredApprovals = useRef(new Map<string, Set<string>>());
  const deleted = useRef(new Set<string>());
  const reads = useRef(new Map<string, number>());
  const revisions = useRef(new Map<string, number>());
  const update = (id: string, change: (chat: Chat) => Chat) =>
    setChats((previous) => deleted.current.has(id) ? previous : {
      ...previous, [id]: change(previous[id] || empty),
    });
  const advance = (id: string) => revisions.current.set(id, (revisions.current.get(id) || 0) + 1);
  const approvalId = (response?: QueryResponse) => response?.approval?.approval_id || response?.approval_id;
  const staleApproval = (id: string, existing: WorkspaceMessage, incoming: WorkspaceMessage) => {
    if (incoming.isLoading) return Boolean(existing.status && !existing.isLoading);
    if (!incoming.status || !isWaiting(incoming.status)) return false;
    const previousId = approvalId(existing.queryResponse);
    const nextId = approvalId(incoming.queryResponse);
    return Boolean((existing.status && !isWaiting(existing.status) && !existing.isLoading)
      || (nextId && retiredApprovals.current.get(id)?.has(nextId))
      || (existing.status === "PROCESSING_APPROVAL" && incoming.status === "PENDING_APPROVAL" && previousId === nextId));
  };
  const [error, setError] = useState<string | null>(null);
  const [listError, setListError] = useState<string | null>(null);
  const [conversations, setConversations] = useState<ConversationItem[]>([]);
  const [hasMore, setHasMore] = useState(false);
  const [listLoading, setListLoading] = useState(true);
  const [activeConversationId, setActiveConversationId] = useState<string | null>(null);
  const [isDrawerOpen, setIsDrawerOpen] = useState(true);
  const selected = useRef<string | null>(null);
  const view = useRef(0);
  const listVersion = useRef(0);
  const failedOffset = useRef(0);
  const pageOffset = useRef(0);
  const [creating, setCreating] = useState(false);
  const createRequest = useRef<Promise<ConversationItem> | null>(null);
  const deciding = useRef(new Set<string>());
  const sending = useRef(new Set<string>());
  const retries = useRef(new Map<string, { question: string; turnId: string }>());

  const refreshConversations = useCallback(async (offset = 0) => {
    const version = ++listVersion.current;
    setListError(null);
    setListLoading(true);
    try {
      const items = await fetchConversations(pageSize, offset);
      if (version !== listVersion.current) return;
      setConversations((previous) => offset
        ? Array.from(new Map([...previous, ...items].map((item) => [item.id, item])).values())
        : items);
      pageOffset.current = offset + items.length;
      setHasMore(items.length === pageSize);
    } catch (err) {
      if (version === listVersion.current) {
        failedOffset.current = offset;
        setListError(errorMessage(err, "Không thể tải danh sách hội thoại."));
      }
    } finally {
      if (version === listVersion.current) setListLoading(false);
    }
  }, []);

  useEffect(() => { void refreshConversations(); }, [refreshConversations]);

  const readConversation = async (id: string) => {
    const request = (reads.current.get(id) || 0) + 1;
    const revision = revisions.current.get(id);
    reads.current.set(id, request);
    update(id, (chat) => ({ ...chat, loading: true, error: null }));
    try {
      const detail: ConversationDetail = await fetchConversationDetail(id);
      if (reads.current.get(id) !== request || revisions.current.get(id) !== revision) return;
      const restored = (detail.messages || []).map((message): WorkspaceMessage => ({
        id: message.turn_id ? (message.sender === "user" ? message.turn_id : `assistant-${message.turn_id}`) : message.id,
        turnId: message.turn_id || undefined,
        role: message.sender,
        content: message.content,
        timestamp: message.created_at ? timestamp(new Date(message.created_at)) : "",
        status: message.status as WorkspaceMessage["status"],
        queryResponse: message.metadata_json || undefined,
        isLoading: message.status === "RUNNING",
      }));
      update(id, (chat) => {
        const messages = restored.map((incoming) => {
          const existing = chat.messages.find((message) => message.id === incoming.id);
          return existing && staleApproval(id, existing, incoming) ? existing : incoming;
        });
        const active = messages.find((message) => message.role === "assistant" && message.turnId === detail.active_turn_id);
        return {
          ...chat,
          activeTurn: Boolean(detail.active_turn_id && (!active?.status || active.isLoading || isWaiting(active.status)))
            || messages.some((message, index) => message !== restored[index] && message.status && isWaiting(message.status)),
          messages: chat.sending
            ? [...messages, ...chat.messages.filter((message) =>
                chat.messages.some((entry) => entry.turnId === message.turnId && entry.isLoading)
                && !messages.some((entry) => entry.id === message.id))]
            : messages,
        };
      });
    } catch (err) {
      if (reads.current.get(id) === request && revisions.current.get(id) === revision) {
        update(id, (chat) => ({ ...chat, error: err }));
      }
    } finally {
      if (reads.current.get(id) === request) update(id, (chat) => ({ ...chat, loading: false }));
    }
  };

  const select = (id: string | null) => {
    const version = ++view.current;
    selected.current = id;
    const url = new URL(window.location.href);
    if (id) {
      url.searchParams.set("conversation", id);
      url.searchParams.delete("q");
    }
    else url.searchParams.delete("conversation");
    window.history.replaceState(window.history.state, "", url);
    setActiveConversationId(id);
    setError(null);
    return version;
  };

  const loadConversation = async (id: string) => {
    select(id);
    await readConversation(id);
  };

  const obtainConversation = useCallback((title?: string) => {
    if (!createRequest.current) {
      setCreating(true);
      createRequest.current = apiCreateConversation(title).finally(() => {
        createRequest.current = null;
        setCreating(false);
      });
    }
    return createRequest.current;
  }, []);

  const createConversation = async (title?: string) => {
    const version = view.current;
    setError(null);
    try {
      const conversation = await obtainConversation(title);
      if (view.current === version) select(conversation.id);
      void refreshConversations();
      return true;
    } catch (err) {
      if (view.current === version) setError(errorMessage(err, "Không thể tạo cuộc trò chuyện."));
    }
  };

  const renameConversation = useCallback(async (id: string, title: string) => {
    await updateConversationTitle(id, title);
    void refreshConversations();
  }, [refreshConversations]);

  const deleteConversation = async (id: string) => {
    await apiDeleteConversation(id);
    deleted.current.add(id);
    retiredApprovals.current.delete(id);
    setChats(({ [id]: removed, ...remaining }) => remaining);
    retries.current.delete(id);
    if (selected.current === id) select(null);
    void refreshConversations();
  };

  const submitQuery = async (value: string): Promise<boolean> => {
    const question = value.trim();
    if (!question) return false;
    let version = view.current;
    let id = selected.current;
    if (!id) {
      try {
        const conversation = await obtainConversation();
        if (view.current !== version && selected.current !== conversation.id) return false;
        id = conversation.id;
        if (selected.current !== id) version = select(id);
        else version = view.current;
      } catch (err) {
        if (view.current === version) setError(errorMessage(err, "Không thể tạo cuộc trò chuyện."));
        return false;
      }
    }
    if (sending.current.has(id) || chats[id]?.activeTurn || chats[id]?.loading || deleted.current.has(id)) return false;
    sending.current.add(id);
    const retry = retries.current.get(id);
    const turnId = retry?.question === question ? retry.turnId : crypto.randomUUID();
    const assistantId = `assistant-${turnId}`;
    const sentAt = timestamp();
    const conversationId = id;
    advance(id);
    update(id, (chat) => ({
      ...chat, sending: true, error: null,
      messages: [
        ...chat.messages.filter((message) => message.turnId !== turnId),
        { id: turnId, turnId, role: "user", content: question, timestamp: sentAt },
        { id: assistantId, turnId, role: "assistant", content: "", timestamp: sentAt, isLoading: true },
      ],
    }));
    try {
      const response = await askQuery({ question, session_id: id, turn_id: turnId });
      retries.current.delete(id);
      advance(id);
      update(id, (chat) => ({
        ...chat, activeTurn: isWaiting(response.status),
        messages: chat.messages.map((message) => message.id === assistantId ? {
          ...message, isLoading: false, status: response.status, queryResponse: response,
          content: responseContent(response),
        } : message),
      }));
      void refreshConversations();
      return true;
    } catch (err) {
      if (deleted.current.has(id)) return false;
      const busy = err instanceof ApiError && err.code === "TURN_ACTIVE";
      if (!(err instanceof ApiError) || err.status === 503 || busy) {
        retries.current.set(id, { question, turnId });
      }
      advance(id);
      update(id, (chat) => ({
        ...chat, error: err,
        messages: chat.messages.filter((message) => message.turnId !== turnId),
      }));
      if (busy) {
        await readConversation(id);
        update(id, (chat) => ({ ...chat, error: err }));
      }
      return false;
    } finally {
      sending.current.delete(conversationId);
      update(conversationId, (chat) => ({ ...chat, sending: false }));
    }
  };

  const chat = (activeConversationId && chats[activeConversationId]) || empty;
  const { messages, activeTurn, approving: isApproving } = chat;
  const currentResponse = [...messages].reverse().find((message) => message.queryResponse)?.queryResponse || null;
  const approveHitl = async (preview: ApprovalPreview, approved: boolean) => {
    const { session_id: id, turn_id: turnId, approval_id: requestedId, task_id: taskId } = preview;
    const target = chats[id]?.messages.find((message) => message.role === "assistant" && message.turnId === turnId);
    const current = target?.queryResponse?.approval;
    if (!id || !turnId || !requestedId || selected.current !== id || deleted.current.has(id) || deciding.current.has(id)
      || chats[id]?.loading || target?.status !== "PENDING_APPROVAL"
      || current?.approval_id !== requestedId || current.session_id !== id
      || current.turn_id !== turnId || current.task_id !== taskId) return;

    deciding.current.add(id);
    advance(id);
    update(id, (chat) => ({ ...chat, approving: true, error: null }));
    try {
      const decision = await approveQuery({
        session_id: id, turn_id: turnId, approval_id: requestedId, task_id: taskId, approved,
      });
      const turn = decision.turn?.session_id === id && decision.turn.turn_id === turnId
        ? decision.turn
        : decision.status === "PROCESSING" && target.queryResponse
          ? { ...target.queryResponse, status: "PROCESSING_APPROVAL" as const, approval: null, approval_id: requestedId }
          : undefined;
      if (turn && !deleted.current.has(id) && requestedId !== approvalId(turn)) {
        const retired = retiredApprovals.current.get(id) || new Set<string>();
        retired.add(requestedId);
        retiredApprovals.current.set(id, retired);
      }
      advance(id);
      if (turn) {
        update(id, (chat) => {
          const existing = chat.messages.find((message) => message.id === target.id);
          if (!existing || (existing.status && !isWaiting(existing.status))
            || (approvalId(existing.queryResponse) && approvalId(existing.queryResponse) !== requestedId)) return chat;
          const incoming = { ...existing, status: turn.status, queryResponse: turn, isLoading: false, content: responseContent(turn) };
          if (staleApproval(id, existing, incoming)) return chat;
          return { ...chat, activeTurn: isWaiting(turn.status),
            messages: chat.messages.map((message) => message.id === target.id ? incoming : message) };
        });
      }
      await readConversation(id);
    } catch (err) {
      advance(id);
      await readConversation(id);
      update(id, (chat) => ({ ...chat, error: err }));
    } finally {
      deciding.current.delete(id);
      update(id, (chat) => ({ ...chat, approving: false }));
    }
  };

  return {
    messages, isLoading: chat.loading || chat.sending || (!activeConversationId && creating), loadingDetail: chat.loading, activeTurn, isApproving, currentResponse,
    sessionId: activeConversationId, error: chat.error ? errorMessage(chat.error, "Request failed") : error, operationError: chat.error, conversations, activeConversationId,
    retryQuestion: activeConversationId ? retries.current.get(activeConversationId)?.question : undefined,
    listError, listLoading, hasMore,
    loadMore: () => refreshConversations(pageOffset.current),
    retryList: () => refreshConversations(failedOffset.current),
    refreshConversations,
    isDrawerOpen, toggleDrawer: () => setIsDrawerOpen((previous) => !previous),
    loadConversation, createConversation, renameConversation, deleteConversation,
    submitQuery, approveHitl, selectClarificationOption: submitQuery,
    resetConversation: () => select(null),
  };
}
