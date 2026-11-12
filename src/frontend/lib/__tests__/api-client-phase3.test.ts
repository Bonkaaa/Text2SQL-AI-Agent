import { describe, it, expect, beforeEach, vi, afterEach } from "vitest";
import {
  setAuthToken,
  getAuthToken,
  clearAuthToken,
  loginUser,
  quickLoginUser,
  registerUser,
  getCurrentUser,
  fetchConversations,
  createConversation,
  fetchConversationDetail,
  updateConversationTitle,
  deleteConversation,
  fetchSavedQueries,
  createSavedQuery,
  deleteSavedQuery,
  fetchDashboardStats,
} from "../api-client";

describe("API Client Phase 3 Extensions", () => {
  beforeEach(() => {
    vi.stubGlobal("fetch", vi.fn());
    clearAuthToken();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("should manage and attach Bearer token in headers", async () => {
    setAuthToken("test_token_123");
    expect(getAuthToken()).toBe("test_token_123");

    (global.fetch as any).mockResolvedValueOnce({
      ok: true,
      json: async () => ({ id: "u1", email: "u@ai.com", role: "Analyst" }),
    });

    await getCurrentUser("test_token_123");
    const [, options] = (global.fetch as any).mock.calls[0];
    expect(options.headers["Authorization"]).toBe("Bearer test_token_123");
  });

  it("returns the quick-login token for the caller to verify and store", async () => {
    const mockAuthRes = {
      access_token: "jwt_quick_456",
      token_type: "bearer",
      user: { id: "analyst_alex", email: "analyst@enterprise.ai", full_name: "Alex", role: "Analyst" },
    };

    (global.fetch as any).mockResolvedValueOnce({
      ok: true,
      json: async () => mockAuthRes,
    });

    const res = await quickLoginUser("analyst");
    expect(res).toEqual(mockAuthRes);
    expect(getAuthToken()).toBeNull();

    const [url, options] = (global.fetch as any).mock.calls[0];
    expect(url).toContain("/api/v1/auth/quick-login");
    expect(options.method).toBe("POST");
    expect(JSON.parse(options.body)).toEqual({ persona_id: "analyst_alex" });
  });

  it("should call conversation CRUD APIs with Bearer token", async () => {
    setAuthToken("jwt_token_conv");

    // 1. fetchConversations
    (global.fetch as any).mockResolvedValueOnce({
      ok: true,
      json: async () => [{ id: "c1", title: "Chat 1", message_count: 2 }],
    });
    const convs = await fetchConversations();
    expect(convs).toHaveLength(1);
    expect((global.fetch as any).mock.calls[0][0]).toContain("/api/v1/conversations");

    // 2. createConversation
    (global.fetch as any).mockResolvedValueOnce({
      ok: true,
      json: async () => ({ id: "c2", title: "New Chat" }),
    });
    const created = await createConversation("New Chat");
    expect(created.id).toBe("c2");

    // 3. fetchConversationDetail
    (global.fetch as any).mockResolvedValueOnce({
      ok: true,
      json: async () => ({ id: "c1", title: "Chat 1", messages: [] }),
    });
    const detail = await fetchConversationDetail("c1");
    expect(detail.id).toBe("c1");

    // 4. updateConversationTitle
    (global.fetch as any).mockResolvedValueOnce({
      ok: true,
      json: async () => ({ id: "c1", title: "Renamed Chat" }),
    });
    const updated = await updateConversationTitle("c1", "Renamed Chat");
    expect(updated.title).toBe("Renamed Chat");

    // 5. deleteConversation
    (global.fetch as any).mockResolvedValueOnce({
      ok: true,
      json: async () => ({ status: "deleted", id: "c1" }),
    });
    const delRes = await deleteConversation("c1");
    expect(delRes.status).toBe("deleted");
  });

  it("should call saved queries and dashboard stats APIs", async () => {
    setAuthToken("jwt_token_dash");

    // fetchSavedQueries
    (global.fetch as any).mockResolvedValueOnce({
      ok: true,
      json: async () => [{ id: "sq1", title: "Query 1", sql: "SELECT 1" }],
    });
    const queries = await fetchSavedQueries();
    expect(queries).toHaveLength(1);

    // fetchDashboardStats
    (global.fetch as any).mockResolvedValueOnce({
      ok: true,
      json: async () => ({ total_queries: 10, success_rate: 95.0, bytes_scanned: 5000 }),
    });
    const stats = await fetchDashboardStats();
    expect(stats.total_queries).toBe(10);
  });
});
