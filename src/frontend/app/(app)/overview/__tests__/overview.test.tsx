import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { act, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { LanguageProvider } from "@/context/LanguageContext";
import OverviewPage from "../page";
import { SavedAnalysis } from "@/types/api";

const mocks = vi.hoisted(() => ({
  useAuth: vi.fn(),
  fetchSavedAnalyses: vi.fn(),
  fetchSavedAnalysis: vi.fn(),
  updateSavedAnalysis: vi.fn(),
  askQuery: vi.fn(),
}));

vi.mock("@/context/AuthContext", () => ({ useAuth: mocks.useAuth }));
vi.mock("next/link", () => ({
  default: ({ href, children, ...rest }: React.AnchorHTMLAttributes<HTMLAnchorElement> & { href: string }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));
vi.mock("@/lib/api-client", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api-client")>("@/lib/api-client");
  return {
    ...actual,
    fetchSavedAnalyses: mocks.fetchSavedAnalyses,
    fetchSavedAnalysis: mocks.fetchSavedAnalysis,
    updateSavedAnalysis: mocks.updateSavedAnalysis,
    askQuery: mocks.askQuery,
  };
});

const pinnedSummary1: SavedAnalysis = {
  id: "sa-pin-1",
  title: "Q1 1995 Revenue",
  schema_version: 1,
  snapshot: null,
  pinned: true,
  restricted: false,
  created_at: "2026-12-10T10:00:00Z",
  updated_at: "2026-12-10T10:00:00Z",
};

const pinnedSummary2: SavedAnalysis = {
  id: "sa-pin-2",
  title: "1996 Late Shipment Rate",
  schema_version: 1,
  snapshot: null,
  pinned: true,
  restricted: false,
  created_at: "2026-12-11T10:00:00Z",
  updated_at: "2026-12-11T10:00:00Z",
};

const pinnedDetail1: SavedAnalysis = {
  ...pinnedSummary1,
  snapshot: {
    schema_version: 1,
    source_conversation_id: "conv-1",
    source_turn_id: "turn-1",
    source_title: "Chat 1",
    source_created_at: "2026-12-10T09:50:00Z",
    response: {
      status: "COMPLETED",
      response_type: "answer",
      analysis_context: {
        context_hash: "scope-q1-1995",
        period: { kind: "range", start: "1995-01-01", end_exclusive: "1995-04-01", grain: "quarter" },
        date_role: "o_orderdate",
      },
      verification: {
        overall_verdict: "verified",
        facts: [
          {
            fact_id: "f-1",
            metric_or_measure: "Net Revenue",
            canonical_value: "100000.250000",
            display_value: "100000.250000",
            unit: "currency",
            currency: "USD",
            period_label: "Q1 1995",
            task_id: "t-1",
            artifact_key: "a-1",
            sql_hash: "h-1",
            verdict: "verified",
          },
        ],
      },
    },
  },
};

const pinnedDetail2: SavedAnalysis = {
  ...pinnedSummary2,
  snapshot: {
    schema_version: 1,
    source_conversation_id: "conv-2",
    source_turn_id: "turn-2",
    source_title: "Chat 2",
    source_created_at: "2026-12-11T09:50:00Z",
    response: {
      status: "COMPLETED",
      response_type: "answer",
      analysis_context: {
        context_hash: "scope-fy-1996",
        period: { kind: "range", start: "1996-01-01", end_exclusive: "1997-01-01", grain: "year" },
        date_role: "l_shipdate",
      },
      verification: {
        overall_verdict: "verified",
      },
      response_package: {
        artifacts: [
          {
            type: "kpi",
            title: "Late Shipment Rate",
            value: "12.5",
            unit: "%",
            delta: 4.2,
            delta_type: "increase",
          },
        ],
      },
    },
  },
};

describe("OverviewPage", () => {
  beforeEach(() => {
    mocks.useAuth.mockReset();
    mocks.fetchSavedAnalyses.mockReset();
    mocks.fetchSavedAnalysis.mockReset();
    mocks.updateSavedAnalysis.mockReset();
    mocks.askQuery.mockReset();

    mocks.useAuth.mockReturnValue({
      user: { id: "analyst-1", name: "Morgan Analyst", email: "morgan@example.com", role: "Analyst" },
      isAuthenticated: true,
    });
  });

  it("renders scoped pinned KPIs without summing across scopes, preserves decimal precision, uses neutral delta styling, and never calls askQuery", async () => {
    mocks.fetchSavedAnalyses.mockResolvedValue({
      items: [pinnedSummary1, pinnedSummary2],
      total: 2,
      offset: 0,
      limit: 24,
    });
    mocks.fetchSavedAnalysis.mockImplementation(async (id: string) =>
      id === "sa-pin-1" ? pinnedDetail1 : pinnedDetail2
    );

    render(
      <LanguageProvider initialLocale="en">
        <OverviewPage />
      </LanguageProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("100000.250000")).toBeInTheDocument();
    });

    expect(mocks.askQuery).not.toHaveBeenCalled();
    expect(mocks.fetchSavedAnalyses).toHaveBeenCalledWith(
      { pinned: true, offset: 0, limit: 24 },
      expect.any(AbortSignal)
    );
    expect(
      screen.getByText(
        "Pinned items have different scopes, periods, or filters. KPIs are displayed separately and are never summed together."
      )
    ).toBeInTheDocument();

    // Positive delta on Late Shipment Rate must NOT use emerald/green polarity styling
    const deltaText = screen.getByText("+4.2%");
    const deltaChip = deltaText.closest("span");
    expect(deltaChip?.className).not.toContain("emerald");
    expect(deltaChip?.className).not.toContain("green");

    // Unpin sends strictly { pinned: false }
    mocks.updateSavedAnalysis.mockResolvedValueOnce({ ...pinnedSummary2, pinned: false });
    fireEvent.click(screen.getByRole("button", { name: "Unpin: 1996 Late Shipment Rate" }));
    await waitFor(() => {
      expect(mocks.updateSavedAnalysis).toHaveBeenCalledWith("sa-pin-2", { pinned: false });
      expect(screen.queryByText("1996 Late Shipment Rate")).not.toBeInTheDocument();
    });
  });

  it("never fabricates a KPI from row 0 when snapshot has only table rows and no verified facts/kpi artifacts", async () => {
    mocks.fetchSavedAnalyses.mockResolvedValue({
      items: [pinnedSummary1],
      total: 1,
      offset: 0,
      limit: 24,
    });
    mocks.fetchSavedAnalysis.mockResolvedValue({
      ...pinnedSummary1,
      snapshot: {
        schema_version: 1,
        source_conversation_id: "conv-1",
        source_turn_id: "turn-1",
        source_title: "Legacy row table",
        source_created_at: "2026-12-10T09:50:00Z",
        response: {
          status: "COMPLETED",
          final_answer: "Top region is ASIA.",
          data: [{ region: "ASIA", arbitrary_num: 99999 }],
          columns: ["region", "arbitrary_num"],
        },
      },
    });

    render(
      <LanguageProvider initialLocale="en">
        <OverviewPage />
      </LanguageProvider>
    );

    await waitFor(() => {
      expect(
        screen.getByText(
          "No explicit KPI fact recorded in this snapshot. Open the snapshot to inspect tables and narrative."
        )
      ).toBeInTheDocument();
    });
    expect(screen.queryByText("99999")).not.toBeInTheDocument();
    expect(screen.getByText("Unverified legacy result")).toBeInTheDocument();
  });

  it("renders empty state and isolates per-card load errors", async () => {
    mocks.fetchSavedAnalyses.mockResolvedValueOnce({
      items: [],
      total: 0,
      offset: 0,
      limit: 24,
    });

    const view = render(
      <LanguageProvider initialLocale="vi">
        <OverviewPage />
      </LanguageProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("Chưa có KPI nào được ghim")).toBeInTheDocument();
    });

    mocks.fetchSavedAnalyses.mockResolvedValueOnce({
      items: [pinnedSummary1, pinnedSummary2],
      total: 2,
      offset: 0,
      limit: 24,
    });
    mocks.fetchSavedAnalysis
      .mockRejectedValueOnce(new Error("Timeout"))
      .mockResolvedValueOnce(pinnedDetail2);

    fireEvent.click(screen.getByRole("button", { name: "Làm mới" }));
    await waitFor(() => {
      expect(screen.getByText("Không thể tải chi tiết bản chụp của mục đã ghim này.")).toBeInTheDocument();
      expect(screen.getByText("12.5")).toBeInTheDocument();
    });

    mocks.fetchSavedAnalysis.mockResolvedValueOnce(pinnedDetail1);
    fireEvent.click(screen.getByRole("button", { name: "Thử lại" }));
    await waitFor(() => {
      expect(screen.getByText("100000.250000")).toBeInTheDocument();
    });
    void view;
  });

  it("R1, R4 & R5: renders entity_key group labels, sample_floor, and paginates past 24 pinned items using total", async () => {
    const firstPageSummaries: SavedAnalysis[] = Array.from({ length: 24 }, (_, idx) => ({
      ...pinnedSummary1,
      id: `sa-pin-${idx + 1}`,
      title: `Pinned item ${idx + 1}`,
    }));
    const item25Summary: SavedAnalysis = {
      ...pinnedSummary2,
      id: "sa-pin-25",
      title: "Pinned item 25 (Page 2)",
    };

    const groupedDetail = (id: string, title: string): SavedAnalysis => ({
      ...pinnedDetail1,
      id,
      title,
      snapshot: {
        ...pinnedDetail1.snapshot!,
        response: {
          status: "COMPLETED",
          response_type: "answer",
          analysis_context: {
            context_hash: `scope-${id}`,
            period: { kind: "range", start: "1995-01-01", end_exclusive: "1995-04-01", grain: "quarter" },
            sample_floor: { metric_or_column: "order_count", operator: "gte", min_count: 30 },
          },
          verification: {
            overall_verdict: "verified",
            facts: [
              {
                fact_id: `${id}-asia`,
                metric_or_measure: "net_revenue",
                entity_key: { r_name: "ASIA" },
                canonical_value: "100.00",
                display_value: "100.00",
                period_label: "Q1 1995",
                task_id: "t-1",
                artifact_key: "a-1",
                sql_hash: "h-1",
                verdict: "verified",
              },
              {
                fact_id: `${id}-europe`,
                metric_or_measure: "net_revenue",
                entity_key: { r_name: "EUROPE" },
                canonical_value: "90.00",
                display_value: "90.00",
                period_label: "Q1 1995",
                task_id: "t-1",
                artifact_key: "a-1",
                sql_hash: "h-1",
                verdict: "verified",
              },
            ],
          },
        },
      },
    });

    mocks.fetchSavedAnalyses
      .mockResolvedValueOnce({
        items: firstPageSummaries,
        total: 25,
        offset: 0,
        limit: 24,
      })
      .mockResolvedValueOnce({
        items: [item25Summary],
        total: 25,
        offset: 24,
        limit: 24,
      });

    mocks.fetchSavedAnalysis.mockImplementation(async (id: string) =>
      id === "sa-pin-25"
        ? groupedDetail(id, "Pinned item 25 (Page 2)")
        : groupedDetail(id, `Pinned item ${id.replace("sa-pin-", "")}`)
    );

    render(
      <LanguageProvider initialLocale="en">
        <OverviewPage />
      </LanguageProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("Loaded 24 of 25 pinned snapshots")).toBeInTheDocument();
    });
    expect(screen.getAllByText("ASIA").length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText("EUROPE").length).toBeGreaterThanOrEqual(1);
    expect(screen.getAllByText("order_count >= 30").length).toBeGreaterThanOrEqual(1);
    expect(screen.queryByText("Pinned item 25 (Page 2)")).not.toBeInTheDocument();

    const loadMoreBtn = screen.getByRole("button", { name: "Load more (1 remaining)" });
    fireEvent.click(loadMoreBtn);

    await waitFor(() => {
      expect(screen.getByText("Pinned item 25 (Page 2)")).toBeInTheDocument();
    });
    expect(mocks.fetchSavedAnalyses).toHaveBeenNthCalledWith(
      2,
      { pinned: true, offset: 24, limit: 24 },
      expect.any(AbortSignal)
    );
    expect(screen.getByText("Pinned snapshots: 25")).toBeInTheDocument();
    expect(mocks.askQuery).not.toHaveBeenCalled();
  });

  it("ignores a stale load-more response after an item is unpinned", async () => {
    const firstPage: SavedAnalysis[] = Array.from({ length: 24 }, (_, idx) => ({
      ...pinnedSummary1,
      id: `sa-race-${idx + 1}`,
      title: `Race item ${idx + 1}`,
    }));
    const nextItem: SavedAnalysis = {
      ...pinnedSummary2,
      id: "sa-race-25",
      title: "Race item 25",
    };
    let resolvePage!: (response: { items: SavedAnalysis[]; total: number; offset: number; limit: number }) => void;
    mocks.fetchSavedAnalyses
      .mockResolvedValueOnce({ items: firstPage, total: 25, offset: 0, limit: 24 })
      .mockImplementationOnce(() => new Promise((resolve) => { resolvePage = resolve; }));
    mocks.fetchSavedAnalysis.mockImplementation(async (id: string) => ({
      ...pinnedDetail1,
      id,
      title: firstPage.find((item) => item.id === id)?.title ?? nextItem.title,
    }));
    mocks.updateSavedAnalysis.mockResolvedValue({ ...firstPage[0], pinned: false });

    render(
      <LanguageProvider initialLocale="en">
        <OverviewPage />
      </LanguageProvider>
    );

    fireEvent.click(await screen.findByRole("button", { name: "Load more (1 remaining)" }));
    fireEvent.click(screen.getByRole("button", { name: "Unpin: Race item 1" }));

    await waitFor(() => {
      expect(screen.queryByText("Race item 1")).not.toBeInTheDocument();
      expect(mocks.updateSavedAnalysis).toHaveBeenCalledWith("sa-race-1", { pinned: false });
    });

    await act(async () => {
      resolvePage({ items: [nextItem], total: 25, offset: 24, limit: 24 });
    });

    expect(screen.queryByText("Race item 25")).not.toBeInTheDocument();
    expect(screen.getByText("Loaded 23 of 24 pinned snapshots")).toBeInTheDocument();
  });

  it("keeps a card retry result when pagination runs at the same time", async () => {
    const firstPage: SavedAnalysis[] = Array.from({ length: 24 }, (_, idx) => ({
      ...pinnedSummary1,
      id: `sa-retry-${idx + 1}`,
      title: `Retry item ${idx + 1}`,
    }));
    const nextItem: SavedAnalysis = {
      ...pinnedSummary2,
      id: "sa-retry-25",
      title: "Retry item 25",
    };
    let resolveRetry!: (response: SavedAnalysis) => void;
    let targetDetailCalls = 0;
    mocks.fetchSavedAnalyses
      .mockResolvedValueOnce({ items: firstPage, total: 25, offset: 0, limit: 24 })
      .mockResolvedValueOnce({ items: [nextItem], total: 25, offset: 24, limit: 24 });
    mocks.fetchSavedAnalysis.mockImplementation((id: string) => {
      if (id === "sa-retry-1" && targetDetailCalls++ === 0) return Promise.reject(new Error("Timeout"));
      if (id === "sa-retry-1") return new Promise((resolve) => { resolveRetry = resolve; });
      return Promise.resolve({ ...pinnedDetail1, id, title: `Retry item ${id.split("-").at(-1)}` });
    });

    render(
      <LanguageProvider initialLocale="en">
        <OverviewPage />
      </LanguageProvider>
    );

    const retryButton = await screen.findByRole("button", { name: "Retry" });
    fireEvent.click(retryButton);
    fireEvent.click(await screen.findByRole("button", { name: "Load more (1 remaining)" }));
    await screen.findByText("Retry item 25");

    await act(async () => {
      resolveRetry({ ...pinnedDetail1, id: "sa-retry-1", title: "Retry item 1" });
    });

    const retryCard = screen.getByRole("link", { name: "Retry item 1" }).closest("article");
    expect(retryCard?.querySelector('[role="alert"]')).not.toBeInTheDocument();
    expect(retryCard).toHaveTextContent("100000.250000");
  });

  it("applies a double-clicked unpin only once", async () => {
    let resolveUnpin!: (response: SavedAnalysis) => void;
    mocks.fetchSavedAnalyses.mockResolvedValue({
      items: [pinnedSummary1],
      total: 1,
      offset: 0,
      limit: 24,
    });
    mocks.fetchSavedAnalysis.mockResolvedValue(pinnedDetail1);
    mocks.updateSavedAnalysis.mockImplementation(() => new Promise((resolve) => { resolveUnpin = resolve; }));

    render(
      <LanguageProvider initialLocale="en">
        <OverviewPage />
      </LanguageProvider>
    );

    const unpinButton = await screen.findByRole("button", { name: "Unpin: Q1 1995 Revenue" });
    await act(async () => {
      fireEvent.click(unpinButton);
      fireEvent.click(unpinButton);
    });
    expect(mocks.updateSavedAnalysis).toHaveBeenCalledTimes(1);

    await act(async () => {
      resolveUnpin({ ...pinnedSummary1, pinned: false });
    });
    await waitFor(() => {
      expect(screen.getByText("No pinned KPIs yet")).toBeInTheDocument();
      expect(screen.getByText("Pinned snapshots: 0")).toBeInTheDocument();
    });
  });

  it.each([false, true])("finishes refresh cancellation when unpin fails=%s", async (fails) => {
    let resolveRefresh!: (response: { items: SavedAnalysis[]; total: number; offset: number; limit: number }) => void;
    mocks.fetchSavedAnalyses
      .mockResolvedValueOnce({ items: [pinnedSummary1], total: 1, offset: 0, limit: 24 })
      .mockImplementationOnce(() => new Promise((resolve) => { resolveRefresh = resolve; }));
    mocks.fetchSavedAnalysis.mockResolvedValue(pinnedDetail1);
    if (fails) mocks.updateSavedAnalysis.mockRejectedValue(new Error("Unavailable"));
    else mocks.updateSavedAnalysis.mockResolvedValue({ ...pinnedSummary1, pinned: false });

    render(<LanguageProvider initialLocale="en"><OverviewPage /></LanguageProvider>);
    const unpin = await screen.findByRole("button", { name: "Unpin: Q1 1995 Revenue" });
    const refresh = screen.getByRole("button", { name: /refresh/i });
    fireEvent.click(refresh);
    expect(refresh).toBeDisabled();
    fireEvent.click(unpin);
    await waitFor(() => expect(mocks.updateSavedAnalysis).toHaveBeenCalledTimes(1));
    await act(async () => {
      resolveRefresh({ items: [pinnedSummary1], total: 1, offset: 0, limit: 24 });
    });
    expect(refresh).toBeEnabled();
    if (fails) {
      expect(screen.getByRole("alert")).toBeInTheDocument();
      expect(screen.getByRole("link", { name: "Q1 1995 Revenue" })).toBeInTheDocument();
    } else {
      expect(screen.getByText("No pinned KPIs yet")).toBeInTheDocument();
      expect(screen.queryByRole("link", { name: "Q1 1995 Revenue" })).not.toBeInTheDocument();
    }
  });
});
