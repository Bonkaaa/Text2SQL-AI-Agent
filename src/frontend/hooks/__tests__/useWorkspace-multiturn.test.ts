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
    vi.spyOn(apiClient, "fetchConversationDetail").mockImplementation(async (id) => ({
      id,
      title: id,
      created_at: "2026-11-10T00:00:00Z",
      updated_at: "2026-11-10T00:00:00Z",
      messages: [],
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
    await act(async () => { await result.current.loadConversation("A"); });
    expect(result.current.isLoading).toBe(true);

    await act(async () => {
      resolveA({
        session_id: "A",
        status: "COMPLETED",
        question: "Doanh thu năm 1995?",
        final_answer: "Kết quả riêng của A.",
      });
      await submitA;
    });
    expect(result.current.activeConversationId).toBe("A");
    expect(result.current.messages).toHaveLength(2);
    expect(result.current.currentResponse?.final_answer).toBe("Kết quả riêng của A.");
  });
});

describe("Workspace request recovery", () => {
  const detail = (content?: string): apiClient.ConversationDetail => ({
    id: "A", title: "A", created_at: "", updated_at: "",
    messages: content ? [{ id: "legacy", sender: "assistant", content, status: "SUCCESS", created_at: "" }] : [],
  });
  const answer: QueryResponse = { session_id: "A", status: "SUCCESS", question: "A?", final_answer: "Latest result" };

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
    expect(result.current.currentResponse).toEqual(answer);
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
});
