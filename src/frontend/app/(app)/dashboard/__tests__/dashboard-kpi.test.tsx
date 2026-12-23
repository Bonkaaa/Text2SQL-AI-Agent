import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import DashboardPage from "../page";

const mocks = vi.hoisted(() => ({
  role: "Admin",
  replace: vi.fn(),
  fetchStats: vi.fn(),
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ replace: mocks.replace }),
}));

vi.mock("@/context/AuthContext", () => ({
  useAuth: () => ({ user: { role: mocks.role } }),
}));

vi.mock("@/lib/api-client", () => ({
  fetchDashboardStats: mocks.fetchStats,
}));

const stats = {
  total_queries: 3,
  success_rate: 66.7,
  bytes_scanned: 1024 * 1024,
  avg_execution_time_ms: 121.25,
  pending_approvals: 1,
  total_accounts: 4,
  total_conversations: 5,
  activity: [
    { date: "2026-11-11", count: 0, success: 0 },
    { date: "2026-11-12", count: 1, success: 1 },
    { date: "2026-11-13", count: 0, success: 0 },
    { date: "2026-11-14", count: 1, success: 0 },
    { date: "2026-11-15", count: 0, success: 0 },
    { date: "2026-11-16", count: 0, success: 0 },
    { date: "2026-11-17", count: 1, success: 1 },
  ],
  statuses: { SUCCESS: 2, BLOCKED_RBAC: 1 },
};

describe("Admin operations dashboard", () => {
  beforeEach(() => {
    mocks.role = "Admin";
    mocks.replace.mockClear();
    mocks.fetchStats.mockReset().mockResolvedValue(stats);
  });

  it("shows live dashboard metrics and status counts", async () => {
    render(<DashboardPage />);

    expect(await screen.findByTestId("kpi-total-events")).toHaveTextContent("3");
    expect(screen.getByTestId("kpi-success-rate")).toHaveTextContent("66.7%");
    expect(screen.getByTestId("kpi-average-time")).toHaveTextContent("121 ms");
    expect(screen.getByTestId("kpi-bytes-scanned")).toHaveTextContent("1.0 MB");
    expect(screen.getByTestId("kpi-pending-approvals")).toHaveTextContent("1");
    expect(screen.getByTestId("kpi-accounts")).toHaveTextContent("4");
    expect(screen.getByTestId("kpi-conversations")).toHaveTextContent("5");
    expect(screen.getByText("BLOCKED RBAC")).toBeInTheDocument();
    expect(mocks.fetchStats).toHaveBeenCalled();
  });

  it("redirects Analysts without fetching admin metrics", async () => {
    mocks.role = "Analyst";
    render(<DashboardPage />);

    expect(screen.getByRole("status")).toHaveTextContent(/Quản trị viên/i);
    await waitFor(() => expect(mocks.replace).toHaveBeenCalledWith("/workspace"));
    expect(mocks.fetchStats).not.toHaveBeenCalled();
  });
});
