import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { renderHook, act } from "@testing-library/react";
import { useWorkspace } from "../useWorkspace";
import * as apiClient from "@/lib/api-client";
import { QueryResponse } from "@/types/api";

describe("useWorkspace Multi-turn Hydration & Management", () => {
  beforeEach(() => {
    vi.spyOn(apiClient, "fetchConversations").mockResolvedValue([]);
  });

  afterEach(() => {
    vi.restoreAllMocks();
  });

  it("should load conversation and hydrate messages and currentResponse from metadata_json", async () => {
    const mockQueryResponse: QueryResponse = {
      session_id: "conv_100",
      status: "PARTIAL",
      question: "Doanh thu kenh store 2003",
      final_answer: "Doanh thu dat 120 ty VND.",
      sql: "SELECT SUM(ss_net_paid) FROM store_sales",
      data: [{ revenue: 120000000 }],
      columns: ["revenue"],
      recharts_config: { chart_type: "bar", title: "Revenue", x_key: "revenue", y_keys: ["revenue"] },
    };

    const mockDetail: apiClient.ConversationDetail = {
      id: "conv_100",
      title: "Phan tich doanh thu",
      created_at: "2026-10-10T10:00:00Z",
      updated_at: "2026-10-10T10:05:00Z",
      messages: [
        {
          id: "m1",
          sender: "user",
          content: "Doanh thu kenh store 2003",
          status: "PARTIAL",
          created_at: "2026-10-10T10:00:00Z",
        },
        {
          id: "m2",
          sender: "assistant",
          content: "Doanh thu dat 120 ty VND.",
          status: "PARTIAL",
          metadata_json: mockQueryResponse,
          created_at: "2026-10-10T10:00:05Z",
        },
      ],
    };

    vi.spyOn(apiClient, "fetchConversationDetail").mockResolvedValueOnce(mockDetail);

    const { result } = renderHook(() => useWorkspace());

    await act(async () => {
      await result.current.loadConversation("conv_100");
    });

    expect(result.current.activeConversationId).toBe("conv_100");
    expect(result.current.sessionId).toBe("conv_100");
    expect(result.current.messages).toHaveLength(2);
    expect(result.current.messages[0].role).toBe("user");
    expect(result.current.messages[1].role).toBe("assistant");
    expect(result.current.currentResponse).toEqual(mockQueryResponse);
    expect(result.current.messages[1].status).toBe("PARTIAL");
  });

  it("should create new conversation and reset workspace state", async () => {
    vi.spyOn(apiClient, "createConversation").mockResolvedValueOnce({
      id: "conv_new_999",
      title: "Cuoc tro chuyen moi",
      created_at: "2026-10-10T10:00:00Z",
      updated_at: "2026-10-10T10:00:00Z",
      message_count: 0,
    });
    const { result } = renderHook(() => useWorkspace());

    await act(async () => {
      await result.current.createConversation("Cuoc tro chuyen moi");
    });

    expect(result.current.activeConversationId).toBe("conv_new_999");
    expect(result.current.sessionId).toBe("conv_new_999");
    expect(result.current.messages).toHaveLength(0);
    expect(result.current.currentResponse).toBeNull();
  });

  it("keeps A's late response out of B", async () => {
    let storedA: QueryResponse | null = null;
    vi.spyOn(apiClient, "fetchConversationDetail").mockImplementation(async (id) => ({
      id,
      title: id,
      created_at: "2026-11-10T00:00:00Z",
      updated_at: "2026-11-10T00:00:00Z",
      messages: id === "A" && storedA ? [
        { id: "user-a", turn_id: storedA.turn_id, sender: "user", content: storedA.question, status: storedA.status, created_at: "" },
        { id: "assistant-a", turn_id: storedA.turn_id, sender: "assistant", content: storedA.final_answer || "", status: storedA.status, created_at: "", metadata_json: storedA },
      ] : [],
    }));
    let resolveA!: (response: QueryResponse) => void;
    const responseA = new Promise<QueryResponse>((resolve) => { resolveA = resolve; });
    const ask = vi.spyOn(apiClient, "askQuery").mockReturnValueOnce(responseA).mockResolvedValueOnce({
      session_id: "B", status: "SUCCESS", question: "B?", final_answer: "Result B",
    });
    const { result } = renderHook(() => useWorkspace());

    await act(async () => {
      await result.current.loadConversation("A");
    });
    let submitA!: Promise<boolean>;
    act(() => {
      submitA = result.current.submitQuery("Doanh thu năm 1995?");
    });
    expect(ask).toHaveBeenCalledWith(expect.objectContaining({ session_id: "A", turn_id: expect.any(String) }));

    await act(async () => {
      await result.current.loadConversation("B");
    });
    expect(result.current.activeConversationId).toBe("B");
    expect(result.current.currentResponse).toBeNull();

    await act(async () => { await result.current.submitQuery("B?"); });
    expect(result.current.currentResponse?.final_answer).toBe("Result B");

    await act(async () => {
      storedA = {
        session_id: "A",
        turn_id: ask.mock.calls[0][0].turn_id,
        status: "COMPLETED",
        question: "Doanh thu năm 1995?",
        final_answer: "Kết quả riêng của A.",
      };
      resolveA(storedA);
      await submitA;
    });
    expect(result.current.activeConversationId).toBe("B");
    expect(result.current.currentResponse?.final_answer).toBe("Result B");
    expect(result.current.notifications).toHaveLength(1);
    expect(result.current.notifications[0]).toMatchObject({ conversationId: "A", turnId: expect.any(String), kind: "result" });
    expect(result.current.unreadConversationIds.has("A")).toBe(true);
    act(() => { result.current.dismissNotification(result.current.notifications[0].id); });
    expect(result.current.notifications).toHaveLength(0);
    expect(result.current.unreadConversationIds.has("A")).toBe(true);

    await act(async () => { await result.current.loadConversation("A"); });
    expect(result.current.messages).toHaveLength(2);
    expect(result.current.currentResponse?.final_answer).toBe("Kết quả riêng của A.");
    expect(result.current.notifications).toHaveLength(0);
    expect(result.current.unreadConversationIds.has("A")).toBe(false);
  });
});

describe("Workspace request recovery", () => {
  const detail = (content?: string): apiClient.ConversationDetail => ({
    id: "A", title: "A", created_at: "", updated_at: "",
    messages: content ? [{ id: "legacy", sender: "assistant", content, status: "SUCCESS", created_at: "" }] : [],
  });
  const answer: QueryResponse = { session_id: "A", status: "SUCCESS", question: "A?", final_answer: "Latest result" };
  const approvalTurn = (id: string): QueryResponse => {
    const approval = { session_id: "A", turn_id: "t1", approval_id: id, task_id: `task-${id}`,
      sql_preview: "SELECT 1", expires_at: "2030-01-01T00:00:00Z" };
    return { session_id: "A", turn_id: "t1", status: "PENDING_APPROVAL", question: "A?", approval, approval_id: id };
  };
  const turnDetail = (turn: QueryResponse): apiClient.ConversationDetail => ({
    ...detail(), active_turn_id: turn.turn_id,
    messages: [{ id: `assistant-${turn.turn_id}`, turn_id: turn.turn_id, sender: "assistant",
      content: "", status: turn.status, created_at: "", metadata_json: turn }],
  });

  beforeEach(() => { vi.spyOn(apiClient, "fetchConversations").mockResolvedValue([]); });
  afterEach(() => { vi.restoreAllMocks(); });

  it("drops out-of-order details and details finishing after deletion", async () => {
    const get = vi.spyOn(apiClient, "fetchConversationDetail");
    let resolve!: (value: apiClient.ConversationDetail) => void;
    get.mockImplementationOnce(() => new Promise((done) => { resolve = done; }))
      .mockResolvedValueOnce(detail("Fresh history"))
      .mockImplementationOnce(() => new Promise((done) => { resolve = done; }));
    vi.spyOn(apiClient, "deleteConversation").mockResolvedValue({ id: "A", status: "deleted" });
    const { result } = renderHook(useWorkspace);
    act(() => { void result.current.loadConversation("A"); });
    await act(async () => { await result.current.loadConversation("A"); });
    await act(async () => { resolve(detail("Old history")); });
    expect(result.current.messages.map((message) => message.content)).toEqual(["Fresh history"]);
    act(() => { void result.current.loadConversation("A"); });
    await act(async () => { await result.current.deleteConversation("A"); });
    await act(async () => { resolve(detail("Deleted history")); });
    expect(result.current.activeConversationId).toBeNull();
    expect(result.current.messages).toEqual([]);
  });

  it("preserves the ask result when an earlier detail read finishes later", async () => {
    let resolveDetail!: (value: apiClient.ConversationDetail) => void;
    let resolveAsk!: (value: QueryResponse) => void;
    vi.spyOn(apiClient, "fetchConversationDetail").mockResolvedValueOnce(detail())
      .mockImplementationOnce(() => new Promise((done) => { resolveDetail = done; }));
    vi.spyOn(apiClient, "askQuery").mockImplementation(() => new Promise((done) => { resolveAsk = done; }));
    const { result } = renderHook(useWorkspace);
    await act(async () => { await result.current.loadConversation("A"); });
    act(() => { void result.current.submitQuery("A?"); });
    act(() => { void result.current.loadConversation("A"); });
    await act(async () => { resolveAsk(answer); });
    await act(async () => { resolveDetail(detail()); });
    expect(result.current.messages).toHaveLength(2);
    expect(result.current.currentResponse).toMatchObject(answer);
    expect(result.current.currentResponse?.turn_id).toBeDefined();
  });

  it.each([new apiClient.ApiError(503, "Could not save", "TURN_PERSISTENCE_FAILED"), new TypeError("Offline")])(
    "retries a failed send using the original turn",
    async (error) => {
      vi.spyOn(apiClient, "fetchConversationDetail").mockResolvedValue(detail());
      const ask = vi.spyOn(apiClient, "askQuery").mockRejectedValueOnce(error).mockResolvedValueOnce(answer);
      const { result } = renderHook(useWorkspace);
      await act(async () => { await result.current.loadConversation("A"); });
      await act(async () => { expect(await result.current.submitQuery("A?")).toBe(false); });
      expect(result.current.retryQuestion).toBe("A?");
      await act(async () => { expect(await result.current.submitQuery("A?")).toBe(true); });
      expect(ask.mock.calls[0][0]).toEqual(ask.mock.calls[1][0]);
      expect(result.current.messages).toHaveLength(2);
    },
  );

  it("reloads active history on a busy response", async () => {
    vi.spyOn(apiClient, "fetchConversationDetail").mockResolvedValueOnce(detail())
      .mockResolvedValueOnce({ ...detail(), active_turn_id: "server-turn" });
    vi.spyOn(apiClient, "askQuery").mockRejectedValueOnce(new apiClient.ApiError(409, "Busy", "TURN_ACTIVE"));
    const { result } = renderHook(useWorkspace);
    await act(async () => { await result.current.loadConversation("A"); });
    await act(async () => { await result.current.submitQuery("A?"); });
    expect(result.current.activeTurn).toBe(true);
    expect(result.current.messages).toEqual([]);
  });

  it("keeps the unread marker if opening a conversation is superseded", async () => {
    let resolveSecondA!: (detail: apiClient.ConversationDetail) => void;
    let aReads = 0;
    vi.spyOn(apiClient, "fetchConversationDetail").mockImplementation((id) => {
      if (id === "A" && ++aReads === 2) return new Promise((resolve) => { resolveSecondA = resolve; });
      return Promise.resolve({ ...detail(), id });
    });
    let resolveAsk!: (response: QueryResponse) => void;
    vi.spyOn(apiClient, "askQuery").mockImplementation(() => new Promise((resolve) => { resolveAsk = resolve; }));
    const { result } = renderHook(useWorkspace);
    await act(async () => { await result.current.loadConversation("A"); });
    let pending!: Promise<boolean>;
    act(() => { pending = result.current.submitQuery("A?"); });
    await act(async () => { await result.current.loadConversation("B"); });
    await act(async () => {
      resolveAsk({ session_id: "A", status: "COMPLETED", question: "A?", final_answer: "A result" });
      await pending;
    });
    expect(result.current.unreadConversationIds.has("A")).toBe(true);

    let openA!: Promise<boolean>;
    act(() => { openA = result.current.loadConversation("A"); });
    await act(async () => { await result.current.loadConversation("B"); });
    await act(async () => { resolveSecondA(detail("A")); });

    expect(await openA).toBe(false);
    expect(result.current.activeConversationId).toBe("B");
    expect(result.current.notifications).toHaveLength(1);
    expect(result.current.unreadConversationIds.has("A")).toBe(true);
  });

  it("keeps the unread marker when opening a conversation fails", async () => {
    vi.spyOn(apiClient, "fetchConversationDetail").mockImplementation(async (id) => ({ ...detail(), id }));
    let resolveAsk!: (response: QueryResponse) => void;
    vi.spyOn(apiClient, "askQuery").mockImplementation(() => new Promise((resolve) => { resolveAsk = resolve; }));
    const { result } = renderHook(useWorkspace);
    await act(async () => { await result.current.loadConversation("A"); });
    let pending!: Promise<boolean>;
    act(() => { pending = result.current.submitQuery("A?"); });
    await act(async () => { await result.current.loadConversation("B"); });
    await act(async () => {
      resolveAsk({ session_id: "A", status: "SUCCESS", question: "A?", final_answer: "A result" });
      await pending;
    });
    expect(result.current.unreadConversationIds.has("A")).toBe(true);

    vi.mocked(apiClient.fetchConversationDetail).mockRejectedValueOnce(new Error("Offline"));
    await act(async () => { expect(await result.current.loadConversation("A")).toBe(false); });

    expect(result.current.notifications).toHaveLength(1);
    expect(result.current.unreadConversationIds.has("A")).toBe(true);
  });

  it("does not invalidate a toast open or reannounce a result already accepted by GET", async () => {
    let currentTurn: QueryResponse | undefined;
    let resolveAsk!: (response: QueryResponse) => void;
    let resolveBackgroundDetail!: (detail: apiClient.ConversationDetail) => void;
    let resolveOpenDetail!: (detail: apiClient.ConversationDetail) => void;
    let aReads = 0;
    vi.spyOn(apiClient, "fetchConversationDetail").mockImplementation((id) => {
      if (id !== "A") return Promise.resolve({ ...detail(), id });
      const read = ++aReads;
      if (read === 2) return new Promise((resolve) => { resolveBackgroundDetail = resolve; });
      if (read === 3) return new Promise((resolve) => { resolveOpenDetail = resolve; });
      return Promise.resolve(currentTurn ? turnDetail(currentTurn) : detail());
    });
    vi.spyOn(apiClient, "askQuery").mockImplementation(({ session_id, turn_id }) => {
      currentTurn = { session_id: session_id!, turn_id, status: "SUCCESS", question: "A?", final_answer: "A result" };
      return new Promise((resolve) => { resolveAsk = resolve; });
    });
    const { result } = renderHook(useWorkspace);
    await act(async () => { await result.current.loadConversation("A"); });
    let pending!: Promise<boolean>;
    act(() => { pending = result.current.submitQuery("A?"); });
    let backgroundRead!: Promise<boolean>;
    act(() => { backgroundRead = result.current.loadConversation("A"); });
    await act(async () => { await result.current.loadConversation("B"); });
    await act(async () => { resolveBackgroundDetail(turnDetail(currentTurn!)); });
    await act(async () => { expect(await backgroundRead).toBe(false); });
    expect(result.current.notifications).toHaveLength(1);
    expect(result.current.unreadConversationIds.has("A")).toBe(true);

    let openNotification!: Promise<boolean>;
    act(() => { openNotification = result.current.loadConversation("A"); });
    await act(async () => { resolveAsk(currentTurn!); await pending; });

    await act(async () => { resolveOpenDetail(turnDetail(currentTurn!)); });
    await act(async () => { expect(await openNotification).toBe(true); });
    expect(result.current.activeConversationId).toBe("A");
    expect(result.current.notifications).toHaveLength(0);
    expect(result.current.unreadConversationIds.has("A")).toBe(false);
    expect(result.current.currentResponse?.final_answer).toBe("A result");
  });

  it("keeps a GET-confirmed result and its single toast when the matching POST fails", async () => {
    let currentTurn: QueryResponse | undefined;
    let rejectAsk!: (error: Error) => void;
    let resolveBackgroundDetail!: (detail: apiClient.ConversationDetail) => void;
    let resolveOpenDetail!: (detail: apiClient.ConversationDetail) => void;
    let aReads = 0;
    vi.spyOn(apiClient, "fetchConversationDetail").mockImplementation((id) => {
      if (id !== "A") return Promise.resolve({ ...detail(), id });
      if (++aReads === 2) return new Promise((resolve) => { resolveBackgroundDetail = resolve; });
      if (aReads === 3) return new Promise((resolve) => { resolveOpenDetail = resolve; });
      return Promise.resolve(currentTurn ? turnDetail(currentTurn) : detail());
    });
    vi.spyOn(apiClient, "askQuery").mockImplementation(({ session_id, turn_id }) => {
      currentTurn = { session_id: session_id!, turn_id, status: "SUCCESS", question: "A?", final_answer: "A result" };
      return new Promise((_, reject) => { rejectAsk = reject; });
    });
    const { result } = renderHook(useWorkspace);
    await act(async () => { await result.current.loadConversation("A"); });
    let pending!: Promise<boolean>;
    act(() => { pending = result.current.submitQuery("A?"); });
    let openingA!: Promise<boolean>;
    act(() => { openingA = result.current.loadConversation("A"); });
    await act(async () => { await result.current.loadConversation("B"); });
    await act(async () => { resolveBackgroundDetail(turnDetail(currentTurn!)); });
    await act(async () => { expect(await openingA).toBe(false); });
    expect(result.current.notifications).toHaveLength(1);
    expect(result.current.unreadConversationIds.has("A")).toBe(true);

    let openNotification!: Promise<boolean>;
    act(() => { openNotification = result.current.loadConversation("A"); });
    await act(async () => {
      rejectAsk(new TypeError("Offline"));
      expect(await pending).toBe(true);
    });
    await act(async () => { resolveOpenDetail(turnDetail(currentTurn!)); });
    await act(async () => { expect(await openNotification).toBe(true); });
    expect(result.current.notifications).toHaveLength(0);
    expect(result.current.unreadConversationIds.has("A")).toBe(false);
    expect(result.current.currentResponse?.final_answer).toBe("A result");

    await act(async () => { await result.current.loadConversation("B"); });
    expect(result.current.notifications).toHaveLength(0);
    expect(result.current.unreadConversationIds.has("A")).toBe(false);
    await act(async () => { await result.current.loadConversation("A"); });
    expect(result.current.currentResponse?.final_answer).toBe("A result");
    expect(result.current.retryQuestion).toBeUndefined();
  });

  it("retires an approval learned through GET before accepting a stale snapshot", async () => {
    const a1 = approvalTurn("a1");
    const a2 = approvalTurn("a2");
    let aReads = 0;
    let resolveStale!: (detail: apiClient.ConversationDetail) => void;
    vi.spyOn(apiClient, "fetchConversationDetail").mockImplementation((id) => {
      if (id !== "A") return Promise.resolve({ ...detail(), id });
      const read = ++aReads;
      if (read === 1) return Promise.resolve(turnDetail(a1));
      if (read === 2) return Promise.resolve(turnDetail(a2));
      if (read === 3) return new Promise((resolve) => { resolveStale = resolve; });
      return Promise.resolve(turnDetail(a1));
    });
    const { result } = renderHook(useWorkspace);
    await act(async () => { await result.current.loadConversation("A"); });
    await act(async () => { await result.current.loadConversation("A"); });
    expect(result.current.currentResponse?.approval?.approval_id).toBe("a2");
    await act(async () => { await result.current.loadConversation("B"); });

    let staleOpen!: Promise<boolean>;
    act(() => { staleOpen = result.current.loadConversation("A"); });
    await act(async () => { await result.current.loadConversation("B"); });
    await act(async () => { resolveStale(turnDetail(a1)); });
    expect(await staleOpen).toBe(false);
    expect(result.current.notifications).toHaveLength(0);

    await act(async () => { await result.current.loadConversation("A"); });
    expect(result.current.currentResponse?.approval?.approval_id).toBe("a2");
    expect(result.current.notifications).toHaveLength(0);
  });

  it.each(["success", "failure"] as const)("does not interrupt a toast open when approval %s follows GET reconciliation", async (outcome) => {
    const a1 = approvalTurn("a1");
    const a2 = approvalTurn("a2");
    let aReads = 0;
    let resolveBackground!: (detail: apiClient.ConversationDetail) => void;
    let resolveOpen!: (detail: apiClient.ConversationDetail) => void;
    vi.spyOn(apiClient, "fetchConversationDetail").mockImplementation((id) => {
      if (id !== "A") return Promise.resolve({ ...detail(), id });
      const read = ++aReads;
      if (read === 1) return Promise.resolve(turnDetail(a1));
      if (read === 2) return new Promise((resolve) => { resolveBackground = resolve; });
      if (read === 3) return new Promise((resolve) => { resolveOpen = resolve; });
      return Promise.resolve(turnDetail(a2));
    });
    let resolveDecision!: (value: Awaited<ReturnType<typeof apiClient.approveQuery>>) => void;
    let rejectDecision!: (error: Error) => void;
    const approve = vi.spyOn(apiClient, "approveQuery").mockImplementation(() =>
      new Promise((resolve, reject) => { resolveDecision = resolve; rejectDecision = reject; }));
    const { result } = renderHook(useWorkspace);
    await act(async () => { await result.current.loadConversation("A"); });

    let decision!: Promise<void>;
    act(() => { decision = result.current.approveHitl(a1.approval!, true); });
    let backgroundRead!: Promise<boolean>;
    act(() => { backgroundRead = result.current.loadConversation("A"); });
    await act(async () => { await result.current.loadConversation("B"); });
    await act(async () => { resolveBackground(turnDetail(a2)); });
    await act(async () => { expect(await backgroundRead).toBe(false); });
    expect(result.current.notifications).toHaveLength(1);
    expect(result.current.notifications[0]).toMatchObject({ conversationId: "A", kind: "approval", approvalId: "a2" });

    let openNotification!: Promise<boolean>;
    act(() => { openNotification = result.current.loadConversation("A"); });
    await act(async () => {
      if (outcome === "success") {
        resolveDecision({ session_id: "A", approval_id: "a1", approved: true, status: "SUCCESS", message: "", turn: a2 });
      } else {
        rejectDecision(new TypeError("Offline"));
      }
      await decision;
    });
    await act(async () => { resolveOpen(turnDetail(a2)); });
    await act(async () => { expect(await openNotification).toBe(true); });

    expect(approve).toHaveBeenCalledTimes(1);
    expect(vi.mocked(apiClient.fetchConversationDetail).mock.calls.filter(([id]) => id === "A")).toHaveLength(3);
    expect(result.current.activeConversationId).toBe("A");
    expect(result.current.notifications).toHaveLength(0);
    expect(result.current.unreadConversationIds.has("A")).toBe(false);
    expect(result.current.currentResponse?.approval?.approval_id).toBe("a2");
    expect(result.current.operationError).toBeNull();
  });

  it("shows an approval error when the in-flight detail still confirms the same approval", async () => {
    const a1 = approvalTurn("a1");
    let aReads = 0;
    let resolveDetail!: (detail: apiClient.ConversationDetail) => void;
    vi.spyOn(apiClient, "fetchConversationDetail").mockImplementation((id) => {
      if (id !== "A") return Promise.resolve({ ...detail(), id });
      if (++aReads === 1) return Promise.resolve(turnDetail(a1));
      if (aReads === 2) return new Promise((resolve) => { resolveDetail = resolve; });
      return Promise.resolve(turnDetail(a1));
    });
    let rejectDecision!: (error: Error) => void;
    vi.spyOn(apiClient, "approveQuery").mockImplementation(() =>
      new Promise((_, reject) => { rejectDecision = reject; }));
    const { result } = renderHook(useWorkspace);
    await act(async () => { await result.current.loadConversation("A"); });

    let decision!: Promise<void>;
    act(() => { decision = result.current.approveHitl(a1.approval!, true); });
    await act(async () => { await result.current.loadConversation("B"); });
    let openA!: Promise<boolean>;
    act(() => { openA = result.current.loadConversation("A"); });
    await act(async () => {
      rejectDecision(new TypeError("Offline"));
      await decision;
    });
    await act(async () => { resolveDetail(turnDetail(a1)); });
    await act(async () => { expect(await openA).toBe(true); });

    expect(vi.mocked(apiClient.fetchConversationDetail).mock.calls.filter(([id]) => id === "A")).toHaveLength(2);
    expect(result.current.currentResponse?.approval?.approval_id).toBe("a1");
    expect(result.current.operationError).toBeInstanceOf(TypeError);
    expect(result.current.operationError).toHaveProperty("message", "Offline");
  });

  it("ignores a GET event whose metadata turn ID disagrees with its message row", async () => {
    const pending = approvalTurn("a1");
    let resolveMismatch!: (detail: apiClient.ConversationDetail) => void;
    let aReads = 0;
    vi.spyOn(apiClient, "fetchConversationDetail").mockImplementation((id) => {
      if (id !== "A") return Promise.resolve({ ...detail(), id });
      if (++aReads === 1) return Promise.resolve(turnDetail(pending));
      return new Promise((resolve) => { resolveMismatch = resolve; });
    });
    const { result } = renderHook(useWorkspace);
    await act(async () => { await result.current.loadConversation("A"); });
    let mismatchRead!: Promise<boolean>;
    act(() => { mismatchRead = result.current.loadConversation("A"); });
    await act(async () => { await result.current.loadConversation("B"); });
    await act(async () => {
      resolveMismatch({
        ...detail(), messages: [{ id: "assistant-t1", turn_id: "t1", sender: "assistant", content: "",
          status: "ERROR", created_at: "", metadata_json: { ...pending, status: "ERROR", turn_id: "different-turn" } }],
      });
    });

    expect(await mismatchRead).toBe(false);
    expect(result.current.notifications).toHaveLength(0);
    expect(result.current.unreadConversationIds.has("A")).toBe(false);
  });

  it("does not continue a new-chat submit after the workspace unmounts", async () => {
    let resolveCreate!: (conversation: apiClient.ConversationItem) => void;
    vi.spyOn(apiClient, "createConversation").mockImplementation(() =>
      new Promise((resolve) => { resolveCreate = resolve; }));
    const ask = vi.spyOn(apiClient, "askQuery");
    const replaceState = vi.spyOn(window.history, "replaceState");
    const { result, unmount } = renderHook(useWorkspace);
    let submit!: Promise<boolean>;
    act(() => { submit = result.current.submitQuery("User A question"); });
    unmount();

    await act(async () => {
      resolveCreate({ id: "A", title: "", created_at: "", updated_at: "", message_count: 0 });
      expect(await submit).toBe(false);
    });

    expect(ask).not.toHaveBeenCalled();
    expect(replaceState).not.toHaveBeenCalled();
  });

  it.each([
    ["COMPLETED", "result"],
    ["CLARIFICATION_REQUIRED", "clarification"],
    ["PENDING_APPROVAL", "approval"],
    ["ERROR", "error"],
  ] as const)("notifies the open chat for a hidden %s server result", async (status, kind) => {
    vi.spyOn(apiClient, "fetchConversationDetail").mockImplementation(async (id) => ({ ...detail(), id }));
    vi.spyOn(apiClient, "askQuery").mockImplementation(async ({ session_id, turn_id }) => ({
      session_id,
      turn_id,
      status,
      question: "Question",
      ...(status === "PENDING_APPROVAL" ? { approval: {
        session_id, turn_id, approval_id: "approval-1", sql_preview: "SELECT 1", expires_at: "2030-01-01T00:00:00Z",
      } } : {}),
    } as QueryResponse));
    const { result } = renderHook(useWorkspace);
    await act(async () => { await result.current.loadConversation("A"); });
    let pending!: Promise<boolean>;
    act(() => { pending = result.current.submitQuery("Question"); });
    await act(async () => { await result.current.loadConversation("B"); });
    await act(async () => { await pending; });

    expect(result.current.notifications).toHaveLength(1);
    expect(result.current.notifications[0]).toMatchObject({ conversationId: "A", kind });
    expect(result.current.unreadConversationIds.has("A")).toBe(true);
  });

  it("keeps simultaneous hidden conversation events separate", async () => {
    vi.spyOn(apiClient, "fetchConversationDetail").mockImplementation(async (id) => ({ ...detail(), id }));
    const pending: Array<(response: QueryResponse) => void> = [];
    vi.spyOn(apiClient, "askQuery").mockImplementation(({ session_id, turn_id }) =>
      new Promise((resolve) => pending.push((response) => resolve({ ...response, session_id, turn_id }))));
    const { result } = renderHook(useWorkspace);
    await act(async () => { await result.current.loadConversation("A"); });
    let requestA!: Promise<boolean>;
    act(() => { requestA = result.current.submitQuery("A?"); });
    await act(async () => { await result.current.loadConversation("B"); });
    let requestB!: Promise<boolean>;
    act(() => { requestB = result.current.submitQuery("B?"); });
    await act(async () => { await result.current.loadConversation("C"); });
    await act(async () => {
      pending[1]({ status: "SUCCESS", question: "B?", final_answer: "B result" } as QueryResponse);
      pending[0]({ status: "COMPLETED", question: "A?", final_answer: "A result" } as QueryResponse);
      await Promise.all([requestA, requestB]);
    });

    expect(result.current.activeConversationId).toBe("C");
    expect(result.current.notifications.map(({ conversationId, kind }) => [conversationId, kind]))
      .toEqual([["B", "result"], ["A", "result"]]);
    expect(result.current.unreadConversationIds).toEqual(new Set(["A", "B"]));
  });
});
