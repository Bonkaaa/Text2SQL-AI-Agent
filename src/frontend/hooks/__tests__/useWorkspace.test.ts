import { describe, it, expect, beforeEach, vi, afterEach } from "vitest";
import { renderHook, act } from "@testing-library/react";
import { useWorkspace } from "../useWorkspace";
import * as apiClient from "@/lib/api-client";
import { QueryResponse } from "@/types/api";

describe("useWorkspace Hook (TDD Suite 2)", () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  beforeEach(() => {
    vi.spyOn(apiClient, "fetchConversations").mockResolvedValue([]);
    vi.spyOn(apiClient, "createConversation").mockResolvedValue({
      id: "sess_test", title: "", created_at: "", updated_at: "", message_count: 0,
    });
  });

  it("should initialize with default states and empty messages", () => {
    const { result } = renderHook(() => useWorkspace());

    expect(result.current.messages).toHaveLength(0);
    expect(result.current.isLoading).toBe(false);
    expect(result.current.currentResponse).toBeNull();
    expect(result.current.sessionId).toBeNull();
  });

  it("should successfully handle a completed query response and select chart tab if chart exists", async () => {
    const mockCompleted: QueryResponse = {
      session_id: "sess_test",
      status: "COMPLETED",
      question: "Top 10 products revenue",
      final_answer: "Top 10 items analyzed.",
      sql: "SELECT i_item_id, SUM(ss_net_paid) FROM store_sales GROUP BY 1 LIMIT 10;",
      data: [{ i_item_id: "Item-1", total: 50000 }],
      columns: ["i_item_id", "total"],
      response_package: {
        session_id: "sess_test",
        direct_answer: "Top 10 items analyzed.",
        artifacts: [
          {
            type: "chart",
            chart_type: "bar",
            title: "Top 10 items",
            x_key: "i_item_id",
            y_keys: ["total"],
            data: [{ i_item_id: "Item-1", total: 50000 }],
          },
        ],
      },
      execution_time_ms: 1200,
    };

    vi.spyOn(apiClient, "askQuery").mockResolvedValueOnce(mockCompleted);

    const { result } = renderHook(() => useWorkspace());

    await act(async () => {
      await result.current.submitQuery("Top 10 products revenue");
    });

    expect(result.current.messages).toHaveLength(2);
    expect(result.current.messages[0].role).toBe("user");
    expect(result.current.messages[0].content).toBe("Top 10 products revenue");

    expect(result.current.messages[1].role).toBe("assistant");
    expect(result.current.messages[1].content).toBe("Top 10 items analyzed.");
    expect(result.current.messages[1].status).toBe("COMPLETED");

    expect(result.current.currentResponse).toEqual(mockCompleted);
    expect(result.current.isLoading).toBe(false);
  });

  it("should handle CLARIFICATION_REQUIRED status and allow selecting options", async () => {
    const mockClarify: QueryResponse = {
      session_id: "sess_clarify",
      status: "CLARIFICATION_REQUIRED",
      question: "Doanh thu",
      is_ambiguous: true,
      clarification_question: "Chon kenh ban hang ban muon phan tich?",
      suggested_options: ["Store sales 2003", "Web sales 2003"],
      execution_time_ms: 300,
    };

    const mockFollowUp: QueryResponse = {
      session_id: "sess_clarify",
      status: "COMPLETED",
      question: "Store sales 2003",
      final_answer: "Store sales 2003 completed.",
      execution_time_ms: 800,
    };

    vi.spyOn(apiClient, "askQuery")
      .mockResolvedValueOnce(mockClarify)
      .mockResolvedValueOnce(mockFollowUp);

    const { result } = renderHook(() => useWorkspace());

    await act(async () => {
      await result.current.submitQuery("Doanh thu");
    });

    expect(result.current.messages[1].status).toBe("CLARIFICATION_REQUIRED");
    expect(result.current.messages[1].queryResponse?.suggested_options).toHaveLength(2);

    // Click option
    await act(async () => {
      await result.current.selectClarificationOption("Store sales 2003");
    });

    expect(result.current.messages).toHaveLength(4);
    expect(result.current.messages[2].content).toBe("Store sales 2003");
    expect(result.current.messages[3].content).toBe("Store sales 2003 completed.");
  });

  it("should handle HITL approval workflow", async () => {
    const mockHitlPending: QueryResponse = {
      session_id: "sess_hitl",
      status: "PENDING_APPROVAL",
      approval: { session_id: "sess_hitl", turn_id: "t1", approval_id: "pending_1", task_id: "step1",
        sql_preview: "SELECT r_name FROM region", expires_at: "2030-01-01T12:00:00Z" },
      approval_id: "pending_1",
      question: "Full scan scan large table",
      requires_hitl: true,
      estimated_cost_bytes: 52428800,
      sql: "SELECT * FROM store_sales;",
      execution_time_ms: 400,
    };

    const mockApproveRes = {
      session_id: "sess_hitl",
      approved: true,
      status: "SUCCESS",
      message: "Query approved and executed.",
      data: [{ id: 1, val: 100 }],
      columns: ["id", "val"],
    };

    vi.spyOn(apiClient, "askQuery").mockResolvedValueOnce(mockHitlPending);
    vi.spyOn(apiClient, "approveQuery").mockResolvedValueOnce(mockApproveRes);
    vi.spyOn(apiClient, "fetchConversationDetail").mockResolvedValueOnce({
      id: "sess_hitl", title: "", created_at: "", updated_at: "", active_turn_id: "t1",
      messages: [{ id: "assistant", turn_id: "t1", sender: "assistant", content: "", status: "PENDING_APPROVAL",
        created_at: "", metadata_json: mockHitlPending }],
    }).mockResolvedValue({
      id: "sess_hitl", title: "", created_at: "", updated_at: "",
      messages: [
        { id: "user", sender: "user", content: mockHitlPending.question, status: "COMPLETED", created_at: "" },
        { id: "assistant", sender: "assistant", content: mockApproveRes.message, status: "SUCCESS", created_at: "",
          metadata_json: { ...mockHitlPending, status: "SUCCESS", data: mockApproveRes.data } },
      ],
    });

    const { result } = renderHook(() => useWorkspace());

    await act(async () => {
      await result.current.loadConversation("sess_hitl");
    });

    expect(result.current.messages[0].status).toBe("PENDING_APPROVAL");

    await act(async () => {
      const preview = mockHitlPending.approval!;
      await Promise.all([result.current.approveHitl(preview, true), result.current.approveHitl(preview, false)]);
    });

    expect(apiClient.approveQuery).toHaveBeenCalledTimes(1);
    expect(apiClient.approveQuery).toHaveBeenCalledWith({ session_id: "sess_hitl", turn_id: "t1", approval_id: "pending_1", task_id: "step1", approved: true });
    expect(result.current.messages[1].status).toBe("SUCCESS");
    expect(result.current.messages[1].content).toBe("Query approved and executed.");
    expect(result.current.currentResponse?.data).toEqual([{ id: 1, val: 100 }]);
  });
  it("reconciles a late decision and the next approval in the source chat", async () => {
    const preview = { session_id: "a", turn_id: "t1", approval_id: "a1", task_id: "s1",
      sql_preview: "SELECT r_name FROM region", expires_at: "2030-01-01T12:00:00Z" };
    const pending: QueryResponse = { session_id: "a", turn_id: "t1", question: "Regions",
      status: "PENDING_APPROVAL", approval: preview };
    const next: QueryResponse = { ...pending, approval: { ...preview, approval_id: "a2", task_id: "s2" } };
    const detail = (id: string, turn?: QueryResponse) => ({
      id, title: "", created_at: "", updated_at: "", active_turn_id: turn ? "t1" : null,
      messages: turn ? [{ id: "assistant", turn_id: "t1", sender: "assistant" as const,
        status: turn.status, content: "", created_at: "", metadata_json: turn }] : [],
    });
    let current = pending;
    const read = vi.spyOn(apiClient, "fetchConversationDetail").mockImplementation(async (id) =>
      detail(id, id === "a" ? current : undefined));
    let resolveDecision!: (value: Awaited<ReturnType<typeof apiClient.approveQuery>>) => void;
    const approve = vi.spyOn(apiClient, "approveQuery").mockImplementationOnce(() =>
      new Promise((resolve) => { resolveDecision = resolve; }));
    const { result } = renderHook(() => useWorkspace());
    await act(async () => { await result.current.loadConversation("a"); });
    let decision!: Promise<void>;
    act(() => { decision = result.current.approveHitl(preview, true); });
    await act(async () => { await result.current.loadConversation("b"); });
    await act(async () => {
      resolveDecision({ session_id: "a", approval_id: "a1", approved: true, status: "SUCCESS", message: "", turn: next });
      await decision;
    });
    expect(result.current.activeConversationId).toBe("b");
    expect(result.current.messages).toEqual([]);
    expect(read).toHaveBeenLastCalledWith("a");
    await act(async () => { await result.current.loadConversation("a"); });
    expect(result.current.currentResponse?.approval?.approval_id).toBe("a2");
    current = next;
    await act(async () => { await result.current.approveHitl(preview, false); });
    expect(approve).toHaveBeenCalledTimes(1);

    approve.mockRejectedValueOnce(new apiClient.ApiError(503, "Save failed", "TURN_PERSISTENCE_FAILED"));
    await act(async () => { await result.current.approveHitl(next.approval!, false); });
    expect(result.current.activeTurn).toBe(true);
    expect(result.current.currentResponse?.approval?.approval_id).toBe("a2");
    expect(result.current.operationError).toMatchObject({ code: "TURN_PERSISTENCE_FAILED" });
    expect(approve).toHaveBeenCalledTimes(2);
  });
});
