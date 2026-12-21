import React from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, within } from "@testing-library/react";
import HistoryPage from "../page";

const mocks = vi.hoisted(() => ({
  push: vi.fn(),
  useAuth: vi.fn(),
  useQueryHistory: vi.fn(),
}));

vi.mock("next/navigation", () => ({ useRouter: () => ({ push: mocks.push }) }));
vi.mock("@/context/AuthContext", () => ({ useAuth: mocks.useAuth }));
vi.mock("@/hooks/useQueryHistory", () => ({ useQueryHistory: mocks.useQueryHistory }));

const personalItem = {
  id: "chat:conversation-1:turn-1",
  source: "chat" as const,
  conversation_id: "conversation-1",
  turn_id: "turn-1",
  question: "Which customers generated the most revenue?",
  sql: "SELECT customer_name, SUM(revenue) FROM orders GROUP BY 1",
  status: "SUCCESS" as const,
  row_count: 8,
  execution_time_ms: 186,
  timestamp: "2025-02-03T10:30:00Z",
};

const systemItems = [
  {
    ...personalItem,
    id: "chat:conversation-1:turn-1",
    actor_id: "user-1",
    actor_name: "Morgan Analyst",
    actor_email: "morgan@example.com",
  },
  {
    id: "sql:run-1",
    source: "sql" as const,
    sql_run_id: "run-1",
    question: "SELECT COUNT(*) FROM orders",
    sql: "SELECT COUNT(*) FROM orders",
    status: "BLOCKED" as const,
    row_count: null,
    execution_time_ms: null,
    timestamp: "2025-02-02T08:15:00Z",
    actor_id: "user-2",
    actor_name: "Alex Data",
    actor_email: "alex@example.com",
  },
];

function historyResult(items: typeof systemItems | typeof personalItem[] = []) {
  return {
    historyItems: items,
    counts: { SUCCESS: items.length, PARTIAL: 0, BLOCKED: 0, ERROR: 0, PENDING: 0 },
    total: items.length,
    loading: false,
    loadingMore: false,
    hasMore: false,
    error: false,
    loadMore: vi.fn(),
    refresh: vi.fn(),
  };
}

describe("Query History page", () => {
  const originalTimezone = process.env.TZ;

  beforeEach(() => {
    process.env.TZ = "Asia/Bangkok";
    mocks.push.mockReset();
    mocks.useAuth.mockReset();
    mocks.useQueryHistory.mockReset();
    localStorage.clear();
    mocks.useAuth.mockReturnValue({
      user: { id: "analyst-1", name: "Morgan Analyst", email: "morgan@example.com", role: "Analyst" },
      isAuthenticated: true,
    });
    mocks.useQueryHistory.mockImplementation((_q, _status, options) =>
      options?.admin ? historyResult(systemItems) : historyResult([personalItem])
    );
  });

  afterEach(() => {
    if (originalTimezone === undefined) delete process.env.TZ;
    else process.env.TZ = originalTimezone;
  });

  it("keeps a regular account's history personal and opens its own conversation", () => {
    render(<HistoryPage />);

    expect(screen.getByText(/Which customers generated the most revenue/i)).toBeInTheDocument();
    expect(screen.getByText("186ms")).toBeInTheDocument();
    expect(screen.queryByRole("tab", { name: /All accounts/i })).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Mở" }));
    expect(mocks.push).toHaveBeenCalledWith("/workspace?conversation=conversation-1&turn=turn-1");
  });

  it("shows system-wide actors and opens a read-only details dialog for Admin", () => {
    mocks.useAuth.mockReturnValue({
      user: { id: "admin-1", name: "Admin", email: "admin@example.com", role: "Admin" },
      isAuthenticated: true,
    });
    render(<HistoryPage />);

    expect(screen.getByRole("tab", { name: "Toàn hệ thống" })).toHaveAttribute("aria-selected", "true");
    expect(screen.getByText("Morgan Analyst")).toBeInTheDocument();
    expect(screen.getByText("Alex Data")).toBeInTheDocument();
    expect(screen.getByText("user-1")).toBeInTheDocument();

    fireEvent.click(screen.getAllByRole("button", { name: "Chi tiết lượt chạy" })[0]);
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    expect(within(screen.getByRole("dialog")).getByText("SELECT customer_name, SUM(revenue) FROM orders GROUP BY 1")).toBeInTheDocument();
    expect(mocks.push).not.toHaveBeenCalled();
  });

  it("passes global actor and source filters to the server hook and can switch to own history", () => {
    mocks.useAuth.mockReturnValue({
      user: { id: "admin-1", name: "Admin", email: "admin@example.com", role: "Admin" },
      isAuthenticated: true,
    });
    render(<HistoryPage />);

    fireEvent.change(screen.getByRole("searchbox", { name: /Tìm kiếm câu hỏi/i }), {
      target: { value: "all-user search" },
    });
    fireEvent.change(screen.getByRole("searchbox", { name: /Lọc theo tên/i }), {
      target: { value: "Morgan" },
    });
    fireEvent.change(screen.getByRole("combobox", { name: "Nguồn" }), {
      target: { value: "sql" },
    });
    fireEvent.change(screen.getByLabelText("Từ ngày"), {
      target: { value: "2025-04-02" },
    });
    fireEvent.change(screen.getByLabelText("Đến hết ngày"), {
      target: { value: "2025-04-03" },
    });
    const systemCalls = mocks.useQueryHistory.mock.calls.filter(
      ([, , options]) => options?.admin && options.actor === "Morgan"
    );
    const systemOptions = systemCalls[systemCalls.length - 1]?.[2];
    expect(systemCalls[systemCalls.length - 1]?.slice(0, 2)).toEqual([
      "all-user search",
      "ALL",
    ]);
    expect(systemOptions.source).toBe("sql");
    expect(new Date(2025, 3, 2).getTimezoneOffset()).toBe(-420);
    const fromBoundary = new Date(2025, 3, 2).toISOString();
    const toBoundary = new Date(2025, 3, 4).toISOString();
    expect(systemOptions.from_ts).toBe(fromBoundary);
    expect(systemOptions.to_ts).toBe(toBoundary);

    fireEvent.click(screen.getByRole("tab", { name: "Của tôi" }));
    expect(mocks.useQueryHistory.mock.calls.some(([, , options]) => options?.enabled && !options?.admin)).toBe(true);
    fireEvent.change(screen.getByRole("searchbox", { name: /Tìm kiếm câu hỏi/i }), {
      target: { value: "my own search" },
    });
    fireEvent.click(screen.getByRole("tab", { name: /Bị chặn/ }));
    expect(mocks.useQueryHistory.mock.calls.some(([q, status, options]) =>
      q === "my own search" && status === "BLOCKED" && options?.enabled && !options?.admin
    )).toBe(true);

    fireEvent.click(screen.getByRole("tab", { name: "Toàn hệ thống" }));
    const activeSystemCalls = mocks.useQueryHistory.mock.calls.filter(
      ([, , options]) => options?.admin && options.enabled
    );
    const restoredSystemCall = activeSystemCalls[activeSystemCalls.length - 1];
    expect(restoredSystemCall?.slice(0, 2)).toEqual(["all-user search", "ALL"]);
    expect(restoredSystemCall?.[2]).toMatchObject({
      admin: true,
      actor: "Morgan",
      source: "sql",
      from_ts: fromBoundary,
      to_ts: toBoundary,
    });
  });

  it("keys history requests to the signed-in account and avoids an empty message on load failure", () => {
    mocks.useAuth.mockReturnValue({
      user: { id: "admin-1", name: "Admin", email: "admin@example.com", role: "Admin" },
      isAuthenticated: true,
    });
    const view = render(<HistoryPage />);
    expect(mocks.useQueryHistory.mock.calls.some(([, , options]) => options?.sessionKey === "admin-1")).toBe(true);

    mocks.useAuth.mockReturnValue({
      user: { id: "admin-2", name: "Second Admin", email: "second@example.com", role: "Admin" },
      isAuthenticated: true,
    });
    view.rerender(<HistoryPage />);
    expect(mocks.useQueryHistory.mock.calls.some(([, , options]) => options?.sessionKey === "admin-2")).toBe(true);

    mocks.useAuth.mockReturnValue({
      user: { id: "analyst-1", name: "Morgan Analyst", email: "morgan@example.com", role: "Analyst" },
      isAuthenticated: true,
    });
    mocks.useQueryHistory.mockImplementation((_q, _status, options) => ({
      ...historyResult([]),
      enabled: options?.enabled,
      error: !options?.admin,
    }));
    view.rerender(<HistoryPage />);
    expect(screen.getByRole("alert")).toBeInTheDocument();
    expect(screen.queryByText(/Không tìm thấy lượt thực thi/i)).not.toBeInTheDocument();
  });
});
