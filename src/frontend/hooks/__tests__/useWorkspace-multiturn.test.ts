import { describe, it, expect, beforeEach, vi } from "vitest";
import { renderHook, act } from "@testing-library/react";
import { useWorkspace } from "../useWorkspace";
import * as apiClient from "@/lib/api-client";
import { QueryResponse } from "@/types/api";

describe("useWorkspace Multi-turn Hydration & Management", () => {
  beforeEach(() => {
    vi.clearAllMocks();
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
    expect(result.current.activeTab).toBe("chart");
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
    vi.spyOn(apiClient, "fetchConversations").mockResolvedValueOnce([]);

    const { result } = renderHook(() => useWorkspace());

    await act(async () => {
      await result.current.createConversation("Cuoc tro chuyen moi");
    });

    expect(result.current.activeConversationId).toBe("conv_new_999");
    expect(result.current.sessionId).toBe("conv_new_999");
    expect(result.current.messages).toHaveLength(0);
    expect(result.current.currentResponse).toBeNull();
  });
});
