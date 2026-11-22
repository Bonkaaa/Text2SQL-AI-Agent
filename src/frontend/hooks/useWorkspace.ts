"use client";

import { useState, useCallback, useRef, useEffect } from "react";
import { ApprovalPreview, QueryResponse, TraceEvent } from "@/types/api";
import {
  ApiError, askQuery, approveQuery, fetchConversations, streamTurnTrace,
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
  status?: QueryResponse["status"] | "RUNNING";
  queryResponse?: QueryResponse;
  traceEvents?: TraceEvent[];
  isLoading?: boolean;
}

export type WorkspaceNotificationKind = "result" | "clarification" | "approval" | "error";

export interface WorkspaceNotification {
  id: string;
  conversationId: string;
  turnId: string;
  kind: WorkspaceNotificationKind;
  approvalId?: string;
}

export type ResultTabType = "answer" | "table" | "chart" | "sql" | "trace";

const pageSize = 50;
const isWaiting = (status: string | undefined) =>
  status === "PENDING_APPROVAL" || status === "PROCESSING_APPROVAL";
const responseContent = (response: QueryResponse) =>
  response.final_answer || response.clarification_question || response.refusal_reason || response.error || "";

const notificationKind = (response: QueryResponse): WorkspaceNotificationKind | null => {
  if (response.status === "CLARIFICATION_REQUIRED") return "clarification";
  if (response.status === "PENDING_APPROVAL") return response.approval?.approval_id ? "approval" : null;
  if (["ERROR", "SECURITY_BLOCKED", "EXPIRED"].includes(response.status)) return "error";
  if (["COMPLETED", "SUCCESS", "PARTIAL"].includes(response.status)) return "result";
  if (response.status === "CANCELLED" && (response.is_partial
    || response.artifacts?.some((artifact) => artifact.status === "SUCCESS"))) return "result";
  return null;
};

const timestamp = (date = new Date()) => date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
const errorMessage = (error: unknown, fallback: string) => error instanceof Error ? error.message : fallback;
const mergeTraceEvents = (...groups: Array<TraceEvent[] | undefined>) => {
  const events = new Map<number, TraceEvent>();
  groups.forEach((group) => group?.forEach((event) => events.set(event.event_id, event)));
  return Array.from(events.values()).sort((left, right) => left.event_id - right.event_id);
};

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
  const chatsRef = useRef(chats);
  const [notifications, setNotifications] = useState<WorkspaceNotification[]>([]);
  const [unreadConversationIds, setUnreadConversationIds] = useState<Set<string>>(() => new Set());
  const notified = useRef(new Map<string, Set<string>>());
  const retiredApprovals = useRef(new Map<string, Set<string>>());
  const deleted = useRef(new Set<string>());
  const pendingApprovalErrors = useRef(new Map<string, { turnId: string; approvalId: string; error: unknown }>());
  const mounted = useRef(true);
  const traceControllers = useRef(new Map<string, AbortController>());
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      traceControllers.current.forEach((controller) => controller.abort());
      traceControllers.current.clear();
    };
  }, []);
  const reads = useRef(new Map<string, number>());
  const revisions = useRef(new Map<string, number>());
  const update = (id: string, change: (chat: Chat) => Chat) => {
    if (!mounted.current || deleted.current.has(id)) return;
    const next = { ...chatsRef.current, [id]: change(chatsRef.current[id] || empty) };
    chatsRef.current = next;
    setChats(next);
  };
  const traceKey = (conversationId: string, turnId: string) => `${conversationId}:${turnId}`;
  const startTraceStream = (
    conversationId: string,
    turnId: string,
    afterEventId = 0,
    resume = false,
    reconcileOnError = false,
  ) => {
    const key = traceKey(conversationId, turnId);
    traceControllers.current.get(key)?.abort();
    const controller = new AbortController();
    traceControllers.current.set(key, controller);
    const waitBeforeReconnect = (delayMs: number) => new Promise<void>((resolve) => {
      let finished = false;
      const finish = () => {
        if (finished) return;
        finished = true;
        clearTimeout(timer);
        window.removeEventListener("online", finish);
        window.removeEventListener("focus", finish);
        controller.signal.removeEventListener("abort", finish);
        resolve();
      };
      const timer = setTimeout(finish, delayMs);
      window.addEventListener("online", finish, { once: true });
      window.addEventListener("focus", finish, { once: true });
      controller.signal.addEventListener("abort", finish, { once: true });
      if (controller.signal.aborted) finish();
    });
    const reconcileClosedStream = async (attempts = 1): Promise<"finished" | "active" | "aborted"> => {
      for (let attempt = 0; attempt < attempts; attempt += 1) {
        if (!mounted.current || controller.signal.aborted) return "aborted";
        const loaded = await readConversation(conversationId, false);
        if (controller.signal.aborted || !mounted.current) return "aborted";
        const active = chatsRef.current[conversationId]?.messages.some((message) =>
          message.role === "assistant" && message.turnId === turnId && message.isLoading,
        );
        if (loaded && !active) return "finished";
        if (attempt + 1 < attempts) await waitBeforeReconnect((attempt + 1) * 250);
      }
      return "active";
    };
    let lastEventId = afterEventId;
    const runTraceStream = async () => {
      let reconnects = 0;
      while (!controller.signal.aborted) {
        try {
          const result = await streamTurnTrace(conversationId, turnId, (event) => {
            lastEventId = Math.max(lastEventId, event.event_id);
            if (!mounted.current || deleted.current.has(conversationId)) return;
            update(conversationId, (chat) => ({
              ...chat,
              messages: chat.messages.map((message) => {
                if (message.role !== "assistant" || message.turnId !== turnId) return message;
                const previous = message.traceEvents || [];
                if (previous.some((item) => item.event_id === event.event_id)) return message;
                return { ...message, traceEvents: [...previous, event] };
              }),
            }));
          }, controller.signal, lastEventId, resume);

          if (result === "terminal") {
            if (!reconcileOnError) {
              void readConversation(conversationId, false);
              return;
            }
            const state = await reconcileClosedStream(3);
            if (state !== "active") return;
          } else if (result === "closed" || result === "unavailable") {
            if (!reconcileOnError) {
              if (result === "closed") void readConversation(conversationId, false);
              return;
            }
            if (await reconcileClosedStream() === "finished") return;
          }
        } catch {
          if (!reconcileOnError || controller.signal.aborted) return;
          if (await reconcileClosedStream() === "finished") return;
        }

        if (!reconcileOnError || controller.signal.aborted) return;
        reconnects += 1;
        await waitBeforeReconnect(Math.min(250 * (2 ** Math.min(reconnects - 1, 6)), 15_000));
      }
    };
    void runTraceStream().finally(() => {
      if (traceControllers.current.get(key) === controller) traceControllers.current.delete(key);
    });
    return controller;
  };
  const advance = (id: string) => revisions.current.set(id, (revisions.current.get(id) || 0) + 1);
  const approvalId = (response?: QueryResponse) => response?.approval?.approval_id || response?.approval_id;
  const approvalAdvanced = (message: WorkspaceMessage | undefined, requestedId: string) => Boolean(
    message?.queryResponse && (
      (message.status && !isWaiting(message.status))
      || (approvalId(message.queryResponse) && approvalId(message.queryResponse) !== requestedId)
    ),
  );
  const retireApproval = (conversationId: string, id?: string) => {
    if (!id) return;
    const retired = retiredApprovals.current.get(conversationId) || new Set<string>();
    retired.add(id);
    retiredApprovals.current.set(conversationId, retired);
  };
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

  const notifyTurn = (conversationId: string, turnId: string, response: QueryResponse) => {
    if (!mounted.current || deleted.current.has(conversationId)
      || response.session_id !== conversationId || response.turn_id !== turnId) return;
    const kind = notificationKind(response);
    if (kind === "approval" && (response.approval?.session_id !== conversationId || response.approval.turn_id !== turnId)) return;
    if (!kind || !selected.current || selected.current === conversationId) return;
    const approval = kind === "approval" ? response.approval?.approval_id : undefined;
    if (approval && retiredApprovals.current.get(conversationId)?.has(approval)) return;
    const key = JSON.stringify([turnId, kind, approval || ""]);
    const keys = notified.current.get(conversationId) || new Set<string>();
    if (keys.has(key)) return;
    keys.add(key);
    notified.current.set(conversationId, keys);
    const notification = { id: JSON.stringify([conversationId, turnId, kind, approval || ""]), conversationId, turnId, kind, approvalId: approval };
    setNotifications((previous) => [...previous, notification]);
    setUnreadConversationIds((previous) => new Set(previous).add(conversationId));
  };

  const dismissNotification = (notificationId: string) => {
    setNotifications((previous) => previous.filter((notification) => notification.id !== notificationId));
  };

  const clearConversationNotifications = (conversationId: string) => {
    setNotifications((previous) => previous.filter((notification) => notification.conversationId !== conversationId));
    setUnreadConversationIds((previous) => {
      const next = new Set(previous);
      next.delete(conversationId);
      return next;
    });
  };

  const refreshConversations = useCallback(async (offset = 0) => {
    const version = ++listVersion.current;
    setListError(null);
    setListLoading(true);
    try {
      const items = await fetchConversations(pageSize, offset);
      if (!mounted.current || version !== listVersion.current) return;
      setConversations((previous) => offset
        ? Array.from(new Map([...previous, ...items].map((item) => [item.id, item])).values())
        : items);
      pageOffset.current = offset + items.length;
      setHasMore(items.length === pageSize);
    } catch (err) {
      if (mounted.current && version === listVersion.current) {
        failedOffset.current = offset;
        setListError(errorMessage(err, "Không thể tải danh sách hội thoại."));
      }
    } finally {
      if (mounted.current && version === listVersion.current) setListLoading(false);
    }
  }, []);

  useEffect(() => { void refreshConversations(); }, [refreshConversations]);

  const readConversation = async (id: string, resumeActiveTrace = true): Promise<boolean> => {
    if (!mounted.current || deleted.current.has(id)) return false;
    const request = (reads.current.get(id) || 0) + 1;
    const revision = revisions.current.get(id);
    reads.current.set(id, request);
    update(id, (chat) => ({ ...chat, loading: true, error: null }));
    try {
      const detail: ConversationDetail = await fetchConversationDetail(id);
      if (!mounted.current || deleted.current.has(id) || reads.current.get(id) !== request || revisions.current.get(id) !== revision) return false;
      if (detail.id !== id) {
        const pendingError = pendingApprovalErrors.current.get(id);
        update(id, (chat) => ({ ...chat, error: pendingError?.error || new Error("Conversation response did not match request") }));
        return false;
      }
      const restored = (detail.messages || []).map((message): WorkspaceMessage => ({
        id: message.turn_id ? (message.sender === "user" ? message.turn_id : `assistant-${message.turn_id}`) : message.id,
        turnId: message.turn_id || (message.sender === "assistant" ? message.id : undefined),
        role: message.sender,
        content: message.content,
        timestamp: message.created_at ? timestamp(new Date(message.created_at)) : "",
        status: message.status as WorkspaceMessage["status"],
        traceEvents: message.metadata_json?.trace_events,
      queryResponse: message.metadata_json ? {
        ...message.metadata_json,
        session_id: message.metadata_json.session_id || id,
        turn_id: message.metadata_json.turn_id ?? message.turn_id ?? undefined,
      } : undefined,
        isLoading: message.status === "RUNNING" || message.status === "PROCESSING_APPROVAL",
      }));
      const transitions: Array<{ incoming: WorkspaceMessage; previous: WorkspaceMessage }> = [];
      update(id, (chat) => {
        const messages = restored.map((incoming) => {
          const existing = chat.messages.find((message) => message.id === incoming.id);
          if (existing && staleApproval(id, existing, incoming)) return existing;
          if (!existing) return incoming;
          transitions.push({ incoming, previous: existing });
          return { ...incoming, traceEvents: mergeTraceEvents(existing.traceEvents, incoming.traceEvents) };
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
      const activeMessage = restored.find((message) =>
        message.role === "assistant"
        && message.turnId === detail.active_turn_id
        && (message.status === "RUNNING" || message.status === "PROCESSING_APPROVAL"),
      );
      if (resumeActiveTrace && activeMessage?.turnId) {
        startTraceStream(id, activeMessage.turnId, 0, false, true);
      }
      for (const { incoming, previous } of transitions) {
        const response = incoming.queryResponse;
        if (incoming.role !== "assistant" || !incoming.turnId || !response
          || response.session_id !== id || response.turn_id !== incoming.turnId) continue;
        const previousApproval = approvalId(previous.queryResponse);
        const nextApproval = approvalId(response);
        if (previousApproval && previousApproval !== nextApproval) retireApproval(id, previousApproval);
        const changed = previous.isLoading || Boolean(previous.queryResponse && (
          previous.status !== incoming.status || previousApproval !== nextApproval
        ));
        if (changed && selected.current !== id) notifyTurn(id, incoming.turnId, response);
      }
      const pendingError = pendingApprovalErrors.current.get(id);
      if (pendingError) {
        const current = chatsRef.current[id]?.messages.find((message) => message.turnId === pendingError.turnId && message.role === "assistant");
        pendingApprovalErrors.current.delete(id);
        update(id, (chat) => ({ ...chat, error: approvalAdvanced(current, pendingError.approvalId) ? null : pendingError.error }));
      }
      return true;
    } catch (err) {
      if (reads.current.get(id) === request && revisions.current.get(id) === revision) {
        update(id, (chat) => ({ ...chat, error: pendingApprovalErrors.current.get(id)?.error || err }));
      }
      return false;
    } finally {
      if (reads.current.get(id) === request) update(id, (chat) => ({ ...chat, loading: false }));
    }
  };

  const select = (id: string | null) => {
    if (!mounted.current) return view.current;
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
    if (!mounted.current) return false;
    const version = select(id);
    const loaded = await readConversation(id);
    const stillSelected = mounted.current && view.current === version && selected.current === id;
    if (loaded && stillSelected) clearConversationNotifications(id);
    return loaded && stillSelected;
  };

  const obtainConversation = useCallback((title?: string) => {
    if (!createRequest.current) {
      if (mounted.current) setCreating(true);
      createRequest.current = apiCreateConversation(title).finally(() => {
        createRequest.current = null;
        if (mounted.current) setCreating(false);
      });
    }
    return createRequest.current;
  }, []);

  const createConversation = async (title?: string) => {
    if (!mounted.current) return false;
    const version = view.current;
    setError(null);
    try {
      const conversation = await obtainConversation(title);
      if (!mounted.current) return false;
      if (view.current === version) select(conversation.id);
      void refreshConversations();
      return true;
    } catch (err) {
      if (view.current === version) setError(errorMessage(err, "Không thể tạo cuộc trò chuyện."));
    }
  };

  const renameConversation = useCallback(async (id: string, title: string) => {
    await updateConversationTitle(id, title);
    if (mounted.current) void refreshConversations();
  }, [refreshConversations]);

  const deleteConversation = async (id: string) => {
    await apiDeleteConversation(id);
    if (!mounted.current) return;
    deleted.current.add(id);
    traceControllers.current.forEach((controller, key) => {
      if (key.startsWith(`${id}:`)) {
        controller.abort();
        traceControllers.current.delete(key);
      }
    });
    retiredApprovals.current.delete(id);
    pendingApprovalErrors.current.delete(id);
    clearConversationNotifications(id);
    notified.current.delete(id);
    const remaining = { ...chatsRef.current };
    delete remaining[id];
    chatsRef.current = remaining;
    setChats(remaining);
    retries.current.delete(id);
    if (selected.current === id) select(null);
    void refreshConversations();
  };

  const submitQuery = async (value: string): Promise<boolean> => {
    if (!mounted.current) return false;
    const question = value.trim();
    if (!question) return false;
    let version = view.current;
    let id = selected.current;
    if (!id) {
      try {
        const conversation = await obtainConversation();
        if (!mounted.current) return false;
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
    const traceController = startTraceStream(id, turnId);
    try {
      const response = await askQuery({ question, session_id: id, turn_id: turnId });
      if (!mounted.current || deleted.current.has(id)) return false;
      if (response.session_id !== id || (response.turn_id && response.turn_id !== turnId)) {
        throw new Error("Query response did not match request");
      }
      const turn = response.turn_id ? response : { ...response, turn_id: turnId };
      retries.current.delete(id);
      const existing = chatsRef.current[id]?.messages.find((message) => message.id === assistantId);
      const incoming = existing && { ...existing, isLoading: false, status: turn.status, queryResponse: turn, content: responseContent(turn) };
      const previousApproval = approvalId(existing?.queryResponse);
      const nextApproval = approvalId(turn);
      const changed = Boolean(existing && (existing.status !== turn.status || previousApproval !== nextApproval));
      const acceptsTurn = Boolean(existing && incoming && !staleApproval(id, existing, incoming)
        && (existing.isLoading || !existing.queryResponse || changed));
      if (acceptsTurn && existing && incoming) {
        advance(id);
        if (previousApproval && previousApproval !== nextApproval) retireApproval(id, previousApproval);
        update(id, (chat) => ({
          ...chat, activeTurn: isWaiting(turn.status),
          messages: chat.messages.map((message) => message.id === assistantId ? incoming : message),
        }));
        if (changed) notifyTurn(id, turnId, turn);
      }
      void refreshConversations();
      return true;
    } catch (err) {
      if (!mounted.current || deleted.current.has(id)) return false;
      const busy = err instanceof ApiError && err.code === "TURN_ACTIVE";
      const confirmedBeforeRead = Boolean(chatsRef.current[id]?.messages.some((message) =>
        message.id === assistantId && message.turnId === turnId && message.queryResponse && !message.isLoading));
      if (confirmedBeforeRead) retries.current.delete(id);
      else if (!(err instanceof ApiError) || err.status === 503 || busy) {
        retries.current.set(id, { question, turnId });
      }
      if (!confirmedBeforeRead) advance(id);
      update(id, (chat) => ({
        ...chat, error: confirmedBeforeRead ? null : err,
        messages: confirmedBeforeRead ? chat.messages : chat.messages.filter((message) => message.turnId !== turnId),
      }));
      if (busy && !confirmedBeforeRead) await readConversation(id);
      const confirmed = confirmedBeforeRead || Boolean(chatsRef.current[id]?.messages.some((message) =>
        message.id === assistantId && message.turnId === turnId && message.queryResponse && !message.isLoading));
      if (confirmed) retries.current.delete(id);
      update(id, (chat) => ({ ...chat, error: confirmed ? null : err }));
      return confirmed;
    } finally {
      traceController.abort();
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
    pendingApprovalErrors.current.delete(id);
    advance(id);
    update(id, (chat) => ({
      ...chat,
      approving: true,
      error: null,
      messages: chat.messages.map((message) => message.id === target.id
        ? { ...message, isLoading: true }
        : message),
    }));
    const lastTraceEvent = target.queryResponse?.trace_events?.at(-1)?.event_id
      || target.traceEvents?.at(-1)?.event_id
      || 0;
    const traceController = approved ? startTraceStream(id, turnId, lastTraceEvent, true) : null;
    try {
      const decision = await approveQuery({
        session_id: id, turn_id: turnId, approval_id: requestedId, task_id: taskId, approved,
      });
      if (!mounted.current || deleted.current.has(id) || decision.session_id !== id) return;
      const turn = decision.turn?.session_id === id && decision.turn.turn_id === turnId
        ? decision.turn
        : decision.status === "PROCESSING" && target.queryResponse
          ? { ...target.queryResponse, status: "PROCESSING_APPROVAL" as const, approval: null, approval_id: requestedId }
          : undefined;
      if (turn && requestedId !== approvalId(turn)) retireApproval(id, requestedId);
      const existing = chatsRef.current[id]?.messages.find((message) => message.id === target.id);
      const existingApproval = approvalId(existing?.queryResponse);
      const alreadyReconciled = Boolean(existing?.queryResponse && (
        (turn && existing.status === turn.status && existingApproval === approvalId(turn))
        || approvalAdvanced(existing, requestedId)
      ));
      if (turn) {
        const incoming = existing && { ...existing, status: turn.status, queryResponse: turn, isLoading: false, content: responseContent(turn) };
        const isNewState = Boolean(existing && (existing.status !== turn.status || existingApproval !== approvalId(turn)));
        const acceptsTurn = Boolean(existing && incoming
          && isNewState
          && (!existing.status || isWaiting(existing.status))
          && (!approvalId(existing.queryResponse) || approvalId(existing.queryResponse) === requestedId)
          && !staleApproval(id, existing, incoming));
        if (acceptsTurn && existing && incoming) {
          advance(id);
          update(id, (chat) => ({ ...chat, activeTurn: isWaiting(turn.status),
            messages: chat.messages.map((message) => message.id === target.id ? incoming : message) }));
          notifyTurn(id, turnId, turn);
        }
      }
      if (!alreadyReconciled && mounted.current && !deleted.current.has(id)) await readConversation(id);
    } catch (err) {
      if (!mounted.current || deleted.current.has(id)) return;
      const existing = chatsRef.current[id]?.messages.find((message) => message.id === target.id);
      if (approvalAdvanced(existing, requestedId)) return;
      if (chatsRef.current[id]?.loading) {
        pendingApprovalErrors.current.set(id, { turnId, approvalId: requestedId, error: err });
        update(id, (chat) => ({ ...chat, error: err }));
        return;
      }
      advance(id);
      await readConversation(id);
      if (!approvalAdvanced(chatsRef.current[id]?.messages.find((message) => message.id === target.id), requestedId)) {
        update(id, (chat) => ({ ...chat, error: err }));
      }
    } finally {
      traceController?.abort();
      deciding.current.delete(id);
      update(id, (chat) => ({
        ...chat,
        approving: false,
        messages: chat.messages.map((message) => message.id === target.id && message.isLoading
          ? { ...message, isLoading: false }
          : message),
      }));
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
    notifications, unreadConversationIds, dismissNotification,
    isDrawerOpen, toggleDrawer: () => setIsDrawerOpen((previous) => !previous),
    loadConversation, createConversation, renameConversation, deleteConversation,
    submitQuery, approveHitl, selectClarificationOption: submitQuery,
    resetConversation: () => select(null),
  };
}
