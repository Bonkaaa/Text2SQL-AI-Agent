"use client";

import { useState, useCallback, useRef, useEffect } from "react";
import { ApprovalPreview, QueryResponse } from "@/types/api";
import {
  approvalAdvanced,
  approvalId,
  isStaleApproval,
  isWaiting,
  mergeExistingMessage,
  notificationKind,
  responseContent,
} from "./workspace-message-state";
import type {
  WorkspaceMessage,
  WorkspaceNotification,
} from "./workspace-message-state";
import { WorkspaceTraceStreamLifecycle } from "./workspace-trace-stream";
export type {
  ResultTabType,
  WorkspaceMessage,
  WorkspaceNotification,
  WorkspaceNotificationKind,
} from "./workspace-message-state";
import {
  ApiError, askQuery, approveQuery, fetchConversations, getAuthToken, onAccountTokenChanged, onSessionChanged, streamTurnTrace,
  createConversation as apiCreateConversation, fetchConversationDetail,
  updateConversationTitle, deleteConversation as apiDeleteConversation,
  ConversationItem, ConversationDetail,
} from "@/lib/api-client";

const UUID_REGEX = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

const pageSize = 50;

const timestamp = (date = new Date()) => date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
const errorMessage = (error: unknown, fallback: string) => error instanceof Error ? error.message : fallback;

export function useWorkspace(accountId?: string | null) {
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
  const traceLifecycle = useRef<WorkspaceTraceStreamLifecycle | null>(null);
  const readConversationRef = useRef<
    ((id: string, resumeActiveTrace?: boolean) => Promise<boolean>) | null
  >(null);
  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      traceLifecycle.current?.abortAll();
    };
  }, []);
  const reads = useRef(new Map<string, number>());
  const revisions = useRef(new Map<string, number>());
  const accountGeneration = useRef(0);
  const readSequence = useRef(0);
  const revisionSequence = useRef(0);
  const update = (id: string, change: (chat: Chat) => Chat) => {
    if (!mounted.current || deleted.current.has(id)) return;
    const next = { ...chatsRef.current, [id]: change(chatsRef.current[id] || empty) };
    chatsRef.current = next;
    setChats(next);
  };
  const traceStreamLifecycle = traceLifecycle.current ??= new WorkspaceTraceStreamLifecycle({
    streamTrace: streamTurnTrace,
    readConversation: (id, resumeActiveTrace) =>
      readConversationRef.current?.(id, resumeActiveTrace) ?? Promise.resolve(false),
    isMounted: () => mounted.current,
    accountGeneration: () => accountGeneration.current,
    isDeleted: (id) => deleted.current.has(id),
    isTurnLoading: (id, turnId) =>
      chatsRef.current[id]?.messages.some((message) =>
        message.role === "assistant" &&
        message.turnId === turnId &&
        message.isLoading,
      ) ?? false,
    onEvent: (id, turnId, event) => update(id, (chat) => ({
      ...chat,
      messages: chat.messages.map((message) => {
        if (message.role !== "assistant" || message.turnId !== turnId) return message;
        const previous = message.traceEvents || [];
        if (previous.some((item) => item.event_id === event.event_id)) return message;
        return { ...message, traceEvents: [...previous, event] };
      }),
    })),
  });
  const startTraceStream = (
    conversationId: string,
    turnId: string,
    afterEventId = 0,
    resume = false,
    reconcileOnError = false,
  ) => traceStreamLifecycle.start(
    conversationId,
    turnId,
    afterEventId,
    resume,
    reconcileOnError,
  );
  const advance = (id: string) => revisions.current.set(id, ++revisionSequence.current);
  const retireApproval = (conversationId: string, id?: string) => {
    if (!id) return;
    const retired = retiredApprovals.current.get(conversationId) || new Set<string>();
    retired.add(id);
    retiredApprovals.current.set(conversationId, retired);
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
  const retries = useRef(new Map<string, {
    question: string;
    turnId: string;
    referenceTurnId: string | null;
    referenceAnalysisId: string | null;
  }>());
  const prevAccountId = useRef<string | null | undefined>(accountId);

  const resetAllWorkspaceState = useCallback(() => {
    accountGeneration.current += 1;
    traceStreamLifecycle.abortAll();
    listVersion.current += 1;
    view.current += 1;
    selected.current = null;
    chatsRef.current = {};
    reads.current.clear();
    revisions.current.clear();
    deleted.current.clear();
    notified.current.clear();
    retiredApprovals.current.clear();
    pendingApprovalErrors.current.clear();
    deciding.current.clear();
    sending.current.clear();
    retries.current.clear();
    createRequest.current = null;
    failedOffset.current = 0;
    pageOffset.current = 0;
    if (!mounted.current) return;
    setActiveConversationId(null);
    setConversations([]);
    setHasMore(false);
    setChats({});
    setNotifications([]);
    setUnreadConversationIds(new Set());
    setError(null);
    setListError(null);
    setCreating(false);
  }, []);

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
    const epoch = accountGeneration.current;
    const version = ++listVersion.current;
    setListError(null);
    setListLoading(true);
    try {
      const items = await fetchConversations(pageSize, offset);
      if (!mounted.current || epoch !== accountGeneration.current || version !== listVersion.current) return;
      setConversations((previous) => offset
        ? Array.from(new Map([...previous, ...items].map((item) => [item.id, item])).values())
        : items);
      pageOffset.current = offset + items.length;
      setHasMore(items.length === pageSize);
    } catch (err) {
      if (mounted.current && epoch === accountGeneration.current && version === listVersion.current) {
        failedOffset.current = offset;
        setListError(errorMessage(err, "Không thể tải danh sách hội thoại."));
      }
    } finally {
      if (mounted.current && epoch === accountGeneration.current && version === listVersion.current) setListLoading(false);
    }
  }, []);

  useEffect(() => { void refreshConversations(); }, [refreshConversations]);

  useEffect(() => {
    if (prevAccountId.current !== accountId) {
      prevAccountId.current = accountId;
      resetAllWorkspaceState();
      if (accountId) void refreshConversations();
    }
  }, [accountId, refreshConversations, resetAllWorkspaceState]);

  useEffect(() => {
    const handleSessionReset = (shouldReload: boolean) => {
      resetAllWorkspaceState();
      if (shouldReload && getAuthToken()) {
        void refreshConversations();
      }
    };
    const unsubSession = onSessionChanged((reason) => {
      handleSessionReset(reason !== "logout");
    });
    const unsubToken = onAccountTokenChanged(() => {
      handleSessionReset(Boolean(getAuthToken()));
    });
    return () => {
      unsubSession();
      unsubToken();
    };
  }, [refreshConversations, resetAllWorkspaceState]);

  const readConversation = async (id: string, resumeActiveTrace = true): Promise<boolean> => {
    if (!mounted.current || deleted.current.has(id)) return false;
    const epoch = accountGeneration.current;
    const request = ++readSequence.current;
    const revision = revisions.current.get(id) ?? 0;
    reads.current.set(id, request);
    update(id, (chat) => ({ ...chat, loading: true, error: null }));
    try {
      const detail: ConversationDetail = await fetchConversationDetail(id);
      if (
        !mounted.current
        || epoch !== accountGeneration.current
        || deleted.current.has(id)
        || reads.current.get(id) !== request
        || (revisions.current.get(id) ?? 0) !== revision
      ) return false;
      if (detail.id !== id) {
        const pendingError = pendingApprovalErrors.current.get(id);
        update(id, (chat) => ({ ...chat, error: pendingError?.error || new Error("Conversation response did not match request") }));
        return false;
      }
      const restored = (detail.messages || []).map((message): WorkspaceMessage => {
        const validServerTurnId = message.turn_id && UUID_REGEX.test(message.turn_id) ? message.turn_id : undefined;
        return {
          id: message.turn_id ? (message.sender === "user" ? message.turn_id : `assistant-${message.turn_id}`) : message.id,
          turnId: message.turn_id || (message.sender === "assistant" ? message.id : undefined),
          serverTurnId: validServerTurnId,
          role: message.sender,
          content: message.content,
          timestamp: message.created_at ? timestamp(new Date(message.created_at)) : "",
          status: message.status as WorkspaceMessage["status"],
          traceEvents: message.metadata_json?.trace_events,
          queryResponse: message.metadata_json ? {
            ...message.metadata_json,
            session_id: message.metadata_json.session_id || id,
            turn_id: message.metadata_json.turn_id ?? validServerTurnId ?? undefined,
          } : undefined,
          isLoading: message.status === "RUNNING" || message.status === "PROCESSING_APPROVAL",
        };
      });
      const transitions: Array<{ incoming: WorkspaceMessage; previous: WorkspaceMessage }> = [];
      update(id, (chat) => {
        const messages = restored.map((incoming) => {
          const existing = chat.messages.find((message) => message.id === incoming.id);
          if (!existing) return incoming;
          // A running response has no result provenance yet. Keep only the question
          // already submitted in this session until the server resolves the turn.
          if (chat.sending && incoming.role === "user" && incoming.turnId === detail.active_turn_id
            && chat.messages.some((message) => message.role === "assistant"
              && message.turnId === incoming.turnId && message.isLoading)) {
            return { ...incoming, content: existing.content };
          }
          const merged = mergeExistingMessage(
            existing,
            incoming,
            retiredApprovals.current.get(id),
          );
          if (!merged.accepted) return merged.message;
          transitions.push({ incoming, previous: existing });
          return merged.message;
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
      if (
        mounted.current
        && epoch === accountGeneration.current
        && !deleted.current.has(id)
        && reads.current.get(id) === request
        && (revisions.current.get(id) ?? 0) === revision
      ) {
        update(id, (chat) => ({ ...chat, error: pendingApprovalErrors.current.get(id)?.error || err }));
      }
      return false;
    } finally {
      if (mounted.current && epoch === accountGeneration.current && reads.current.get(id) === request) {
        update(id, (chat) => ({ ...chat, loading: false }));
      }
    }
  };
  readConversationRef.current = readConversation;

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
    const epoch = accountGeneration.current;
    const version = select(id);
    const loaded = await readConversation(id);
    const stillSelected = mounted.current && epoch === accountGeneration.current && view.current === version && selected.current === id;
    if (loaded && stillSelected) clearConversationNotifications(id);
    return loaded && stillSelected;
  };

  const obtainConversation = useCallback((title?: string) => {
    if (!createRequest.current) {
      const epoch = accountGeneration.current;
      if (mounted.current) setCreating(true);
      const pending = apiCreateConversation(title).finally(() => {
        if (createRequest.current === pending) createRequest.current = null;
        if (mounted.current && epoch === accountGeneration.current) setCreating(false);
      });
      createRequest.current = pending;
    }
    return createRequest.current;
  }, []);

  const createConversation = async (title?: string) => {
    if (!mounted.current) return false;
    const epoch = accountGeneration.current;
    const version = view.current;
    setError(null);
    try {
      const conversation = await obtainConversation(title);
      if (!mounted.current || epoch !== accountGeneration.current) return false;
      if (view.current === version) select(conversation.id);
      void refreshConversations();
      return true;
    } catch (err) {
      if (mounted.current && epoch === accountGeneration.current && view.current === version) {
        setError(errorMessage(err, "Không thể tạo cuộc trò chuyện."));
      }
    }
  };

  const renameConversation = useCallback(async (id: string, title: string) => {
    const epoch = accountGeneration.current;
    await updateConversationTitle(id, title);
    if (mounted.current && epoch === accountGeneration.current) void refreshConversations();
  }, [refreshConversations]);

  const deleteConversation = async (id: string) => {
    const epoch = accountGeneration.current;
    await apiDeleteConversation(id);
    if (!mounted.current || epoch !== accountGeneration.current) return;
    deleted.current.add(id);
    traceStreamLifecycle.abortConversation(id);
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

  const submitQuery = async (
    value: string,
    options?: {
      referenceTurnId?: string | null;
      referenceAnalysisId?: string | null;
      turnId?: string | null;
    },
  ): Promise<boolean> => {
    if (!mounted.current) return false;
    const epoch = accountGeneration.current;
    const question = value.trim();
    if (!question) return false;
    const rawRef = options?.referenceTurnId;
    const requestedReferenceTurnId = rawRef && rawRef.trim() ? rawRef.trim().toLowerCase() : null;
    const requestedReferenceAnalysisId = options?.referenceAnalysisId?.trim() || null;
    if (requestedReferenceTurnId !== null && !UUID_REGEX.test(requestedReferenceTurnId)) {
      const invalidRefErr = new ApiError(
        422,
        "Lượt tham chiếu không hợp lệ (chỉ dùng ID lượt do server cấp).",
        "INVALID_REFERENCE_TURN",
      );
      if (selected.current) {
        update(selected.current, (chat) => ({ ...chat, error: invalidRefErr }));
      } else {
        setError(invalidRefErr.message);
      }
      return false;
    }
    if (requestedReferenceAnalysisId && requestedReferenceAnalysisId.length > 64) {
      const invalidRefErr = new ApiError(422, "Phân tích tham chiếu không hợp lệ.", "INVALID_REFERENCE_ANALYSIS");
      if (selected.current) update(selected.current, (chat) => ({ ...chat, error: invalidRefErr }));
      else setError(invalidRefErr.message);
      return false;
    }
    if (requestedReferenceTurnId && requestedReferenceAnalysisId) {
      const mixedRefErr = new ApiError(422, "Chỉ được chọn một tham chiếu.", "INVALID_REFERENCE");
      if (selected.current) update(selected.current, (chat) => ({ ...chat, error: mixedRefErr }));
      else setError(mixedRefErr.message);
      return false;
    }
    const requestedTurnId = options?.turnId?.trim().toLowerCase() || null;
    if (requestedTurnId && !UUID_REGEX.test(requestedTurnId)) {
      const invalidTurnErr = new ApiError(422, "Mã lượt không hợp lệ.", "INVALID_TURN_ID");
      if (selected.current) update(selected.current, (chat) => ({ ...chat, error: invalidTurnErr }));
      else setError(invalidTurnErr.message);
      return false;
    }
    let version = view.current;
    let id = selected.current;
    if (!id) {
      try {
        const conversation = await obtainConversation();
        if (!mounted.current || epoch !== accountGeneration.current) return false;
        if (view.current !== version && selected.current !== conversation.id) return false;
        id = conversation.id;
        if (selected.current !== id) version = select(id);
        else version = view.current;
      } catch (err) {
        if (mounted.current && epoch === accountGeneration.current && view.current === version) {
          setError(errorMessage(err, "Không thể tạo cuộc trò chuyện."));
        }
        return false;
      }
    }
    if (sending.current.has(id) || chats[id]?.activeTurn || chats[id]?.loading || deleted.current.has(id)) return false;
    sending.current.add(id);
    const retry = retries.current.get(id);
    const matchesRetry = Boolean(
      retry && retry.question === question
        && retry.referenceTurnId === requestedReferenceTurnId
        && retry.referenceAnalysisId === requestedReferenceAnalysisId
        && (!requestedTurnId || retry.turnId === requestedTurnId),
    );
    const turnId = matchesRetry && retry ? retry.turnId : requestedTurnId || crypto.randomUUID();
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
      const payload = {
        question,
        session_id: id,
        turn_id: turnId,
        ...(requestedReferenceTurnId ? { reference_turn_id: requestedReferenceTurnId } : {}),
        ...(requestedReferenceAnalysisId ? { reference_analysis_id: requestedReferenceAnalysisId } : {}),
      };
      const response = await askQuery(payload);
      if (!mounted.current || epoch !== accountGeneration.current || deleted.current.has(id)) return false;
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
      const acceptsTurn = Boolean(existing && incoming && !isStaleApproval(
        existing,
        incoming,
        retiredApprovals.current.get(id),
      )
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
      if (!mounted.current || epoch !== accountGeneration.current || deleted.current.has(id)) return false;
      const busy = err instanceof ApiError && err.code === "TURN_ACTIVE";
      const confirmedBeforeRead = Boolean(chatsRef.current[id]?.messages.some((message) =>
        message.id === assistantId && message.turnId === turnId && message.queryResponse && !message.isLoading));
      if (confirmedBeforeRead) retries.current.delete(id);
      else if (!(err instanceof ApiError) || err.status === 503 || busy) {
        retries.current.set(id, {
          question,
          turnId,
          referenceTurnId: requestedReferenceTurnId,
          referenceAnalysisId: requestedReferenceAnalysisId,
        });
      }
      if (!confirmedBeforeRead) advance(id);
      update(id, (chat) => ({
        ...chat, error: confirmedBeforeRead ? null : err,
        messages: confirmedBeforeRead ? chat.messages : chat.messages.filter((message) => message.turnId !== turnId),
      }));
      if (busy && !confirmedBeforeRead) await readConversation(id);
      if (!mounted.current || epoch !== accountGeneration.current || deleted.current.has(id)) return false;
      const confirmed = confirmedBeforeRead || Boolean(chatsRef.current[id]?.messages.some((message) =>
        message.id === assistantId && message.turnId === turnId && message.queryResponse && !message.isLoading));
      if (confirmed) retries.current.delete(id);
      update(id, (chat) => ({ ...chat, error: confirmed ? null : err }));
      return confirmed;
    } finally {
      traceController.abort();
      if (epoch === accountGeneration.current) {
        sending.current.delete(conversationId);
        update(conversationId, (chat) => ({ ...chat, sending: false }));
      }
    }
  };

  const chat = (activeConversationId && chats[activeConversationId]) || empty;
  const { messages, activeTurn, approving: isApproving } = chat;
  const currentResponse = [...messages].reverse().find((message) => message.queryResponse)?.queryResponse || null;
  const approveHitl = async (preview: ApprovalPreview, approved: boolean) => {
    const epoch = accountGeneration.current;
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
      if (!mounted.current || epoch !== accountGeneration.current || deleted.current.has(id) || decision.session_id !== id) return;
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
          && !isStaleApproval(existing, incoming, retiredApprovals.current.get(id)));
        if (acceptsTurn && existing && incoming) {
          advance(id);
          update(id, (chat) => ({ ...chat, activeTurn: isWaiting(turn.status),
            messages: chat.messages.map((message) => message.id === target.id ? incoming : message) }));
          notifyTurn(id, turnId, turn);
        }
      }
      if (!alreadyReconciled && mounted.current && epoch === accountGeneration.current && !deleted.current.has(id)) await readConversation(id);
    } catch (err) {
      if (!mounted.current || epoch !== accountGeneration.current || deleted.current.has(id)) return;
      const existing = chatsRef.current[id]?.messages.find((message) => message.id === target.id);
      if (approvalAdvanced(existing, requestedId)) return;
      if (chatsRef.current[id]?.loading) {
        pendingApprovalErrors.current.set(id, { turnId, approvalId: requestedId, error: err });
        update(id, (chat) => ({ ...chat, error: err }));
        return;
      }
      advance(id);
      await readConversation(id);
      if (!mounted.current || epoch !== accountGeneration.current || deleted.current.has(id)) return;
      if (!approvalAdvanced(chatsRef.current[id]?.messages.find((message) => message.id === target.id), requestedId)) {
        update(id, (chat) => ({ ...chat, error: err }));
      }
    } finally {
      traceController?.abort();
      if (epoch === accountGeneration.current) {
        deciding.current.delete(id);
        update(id, (chat) => ({
          ...chat,
          approving: false,
          messages: chat.messages.map((message) => message.id === target.id && message.isLoading
            ? { ...message, isLoading: false }
            : message),
        }));
      }
    }
  };

  return {
    messages, isLoading: chat.loading || chat.sending || (!activeConversationId && creating), loadingDetail: chat.loading, activeTurn, isApproving, currentResponse,
    sessionId: activeConversationId, error: chat.error ? errorMessage(chat.error, "Request failed") : error, operationError: chat.error, conversations, activeConversationId,
    retryQuestion: activeConversationId ? retries.current.get(activeConversationId)?.question : undefined,
    retryReferenceTurnId: activeConversationId ? retries.current.get(activeConversationId)?.referenceTurnId ?? null : null,
    retryReferenceAnalysisId: activeConversationId ? retries.current.get(activeConversationId)?.referenceAnalysisId ?? null : null,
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
