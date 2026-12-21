import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { LanguageProvider } from "@/context/LanguageContext";
import AnalysesListPage from "../page";
import { SavedAnalysis } from "@/types/api";

const mocks = vi.hoisted(() => ({
  useAuth: vi.fn(),
  fetchSavedAnalyses: vi.fn(),
  updateSavedAnalysis: vi.fn(),
  deleteSavedAnalysis: vi.fn(),
  askQuery: vi.fn(),
  fetchConversationDetail: vi.fn(),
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
    updateSavedAnalysis: mocks.updateSavedAnalysis,
    deleteSavedAnalysis: mocks.deleteSavedAnalysis,
    askQuery: mocks.askQuery,
    fetchConversationDetail: mocks.fetchConversationDetail,
  };
});

const item1: SavedAnalysis = {
  id: "sa-1",
  title: "Q1 1995 Net Revenue",
  source_conversation_id: "conv-1",
  source_turn_id: "turn-1",
  schema_version: 1,
  snapshot: null,
  pinned: false,
  restricted: false,
  created_at: "2026-12-10T09:00:00Z",
  updated_at: "2026-12-10T09:00:00Z",
};

const restrictedItem: SavedAnalysis = {
  id: "sa-2",
  title: "Kết quả bị giới hạn theo quyền hiện tại",
  source_conversation_id: "conv-2",
  source_turn_id: "turn-2",
  schema_version: 1,
  snapshot: null,
  pinned: true,
  restricted: true,
  created_at: "2026-12-09T09:00:00Z",
  updated_at: "2026-12-09T09:00:00Z",
};

describe("AnalysesListPage", () => {
  beforeEach(() => {
    mocks.useAuth.mockReset();
    mocks.fetchSavedAnalyses.mockReset();
    mocks.updateSavedAnalysis.mockReset();
    mocks.deleteSavedAnalysis.mockReset();
    mocks.askQuery.mockReset();
    mocks.fetchConversationDetail.mockReset();

    mocks.useAuth.mockReturnValue({
      user: { id: "analyst-1", name: "Morgan Analyst", email: "morgan@example.com", role: "Analyst" },
      isAuthenticated: true,
    });
  });

  it("loads list without calling askQuery/conversations, supports pinned filter, pin, rename with error input retention, and delete", async () => {
    mocks.fetchSavedAnalyses.mockResolvedValue({
      items: [item1, restrictedItem],
      total: 2,
      offset: 0,
      limit: 12,
    });
    mocks.updateSavedAnalysis
      .mockResolvedValueOnce({ ...item1, pinned: true })
      .mockRejectedValueOnce(new Error("Rename failed"))
      .mockResolvedValueOnce({ ...item1, pinned: true, title: "Updated Q1 Revenue" });
    mocks.deleteSavedAnalysis.mockResolvedValueOnce(undefined);

    render(
      <LanguageProvider initialLocale="en">
        <AnalysesListPage />
      </LanguageProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("Q1 1995 Net Revenue")).toBeInTheDocument();
    });
    expect(screen.getByText("Restricted")).toBeInTheDocument();
    expect(mocks.askQuery).not.toHaveBeenCalled();
    expect(mocks.fetchConversationDetail).not.toHaveBeenCalled();

    // Restricted item rename button must be disabled
    expect(
      screen.getByRole("button", { name: "Rename: Kết quả bị giới hạn theo quyền hiện tại" })
    ).toBeDisabled();

    // Pin item1 (sends strictly { pinned: true })
    fireEvent.click(screen.getByRole("button", { name: "Pin to overview: Q1 1995 Net Revenue" }));
    await waitFor(() => {
      expect(mocks.updateSavedAnalysis).toHaveBeenCalledWith("sa-1", { pinned: true });
    });

    // Rename with failed first attempt keeps modal & input intact
    fireEvent.click(screen.getByRole("button", { name: "Rename: Q1 1995 Net Revenue" }));
    const dialog = screen.getByRole("dialog");
    const input = within(dialog).getByLabelText("Analysis title");
    fireEvent.change(input, { target: { value: "Updated Q1 Revenue" } });
    fireEvent.click(within(dialog).getByRole("button", { name: "Save title" }));

    await waitFor(() => {
      expect(within(dialog).getByRole("alert")).toHaveTextContent(
        "Could not rename this analysis. Your input was kept so you can retry."
      );
    });
    expect(within(dialog).getByLabelText("Analysis title")).toHaveValue("Updated Q1 Revenue");

    // Retry succeeds
    fireEvent.click(within(dialog).getByRole("button", { name: "Save title" }));
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
    expect(mocks.updateSavedAnalysis).toHaveBeenLastCalledWith("sa-1", {
      title: "Updated Q1 Revenue",
    });
    expect(screen.getByText("Updated Q1 Revenue")).toBeInTheDocument();

    // Switch filter to Pinned
    mocks.fetchSavedAnalyses.mockResolvedValueOnce({
      items: [restrictedItem],
      total: 1,
      offset: 0,
      limit: 12,
    });
    fireEvent.click(screen.getByRole("tab", { name: "Pinned" }));
    await waitFor(() => {
      expect(mocks.fetchSavedAnalyses).toHaveBeenLastCalledWith(
        { offset: 0, limit: 12, pinned: true },
        expect.any(AbortSignal)
      );
    });

    // Delete item
    fireEvent.click(
      screen.getByRole("button", { name: "Delete: Kết quả bị giới hạn theo quyền hiện tại" })
    );
    const deleteDialog = screen.getByRole("dialog");
    expect(
      within(deleteDialog).getByText(
        "Deleting a saved snapshot does not delete the original conversation or warehouse data."
      )
    ).toBeInTheDocument();
    fireEvent.click(within(deleteDialog).getByRole("button", { name: "Delete snapshot" }));

    await waitFor(() => {
      expect(mocks.deleteSavedAnalysis).toHaveBeenCalledWith("sa-2");
    });
    expect(mocks.askQuery).not.toHaveBeenCalled();
  });

  it("shows error recovery without showing empty message when load fails, and supports pagination", async () => {
    mocks.fetchSavedAnalyses
      .mockRejectedValueOnce(new Error("Server unavailable"))
      .mockResolvedValueOnce({
        items: [item1],
        total: 15,
        offset: 0,
        limit: 12,
      })
      .mockResolvedValueOnce({
        items: [restrictedItem],
        total: 15,
        offset: 12,
        limit: 12,
      });

    render(
      <LanguageProvider initialLocale="en">
        <AnalysesListPage />
      </LanguageProvider>
    );

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent(
        "Could not load saved analyses. Please try again."
      );
    });
    expect(screen.queryByText("No saved analyses yet")).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    await waitFor(() => {
      expect(screen.getByText("Q1 1995 Net Revenue")).toBeInTheDocument();
    });
    expect(screen.getByText("Showing 1–1 of 15")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    await waitFor(() => {
      expect(mocks.fetchSavedAnalyses).toHaveBeenLastCalledWith(
        { offset: 12, limit: 12, pinned: undefined },
        expect.any(AbortSignal)
      );
    });
  });

  it("shows empty state and resets state when signed-in user changes", async () => {
    mocks.fetchSavedAnalyses.mockResolvedValue({
      items: [],
      total: 0,
      offset: 0,
      limit: 12,
    });

    const view = render(
      <LanguageProvider initialLocale="vi">
        <AnalysesListPage />
      </LanguageProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("Chưa có phân tích nào được lưu")).toBeInTheDocument();
    });

    mocks.useAuth.mockReturnValue({
      user: { id: "analyst-2", name: "Alex", email: "alex@example.com", role: "Analyst" },
      isAuthenticated: true,
    });
    view.rerender(
      <LanguageProvider initialLocale="vi">
        <AnalysesListPage />
      </LanguageProvider>
    );

    await waitFor(() => {
      expect(mocks.fetchSavedAnalyses).toHaveBeenCalledTimes(2);
    });
  });

  it("R3: ignores stale Refresh and pagination responses after filter or page change", async () => {
    const createDeferred = <T,>() => {
      let resolve!: (value: T) => void;
      let reject!: (reason?: unknown) => void;
      const promise = new Promise<T>((res, rej) => {
        resolve = res;
        reject = rej;
      });
      return { promise, resolve, reject };
    };

    type ListPayload = {
      items: SavedAnalysis[];
      total: number;
      offset: number;
      limit: number;
    };

    const initialAll = createDeferred<ListPayload>();
    const refreshAll = createDeferred<ListPayload>();
    const pinnedReq = createDeferred<ListPayload>();
    const allAgainReq = createDeferred<ListPayload>();
    const page2Req = createDeferred<ListPayload>();
    const pinnedAfterPage2Req = createDeferred<ListPayload>();

    mocks.fetchSavedAnalyses
      .mockReturnValueOnce(initialAll.promise)
      .mockReturnValueOnce(refreshAll.promise)
      .mockReturnValueOnce(pinnedReq.promise)
      .mockReturnValueOnce(allAgainReq.promise)
      .mockReturnValueOnce(page2Req.promise)
      .mockReturnValueOnce(pinnedAfterPage2Req.promise);

    render(
      <LanguageProvider initialLocale="en">
        <AnalysesListPage />
      </LanguageProvider>
    );

    initialAll.resolve({
      items: [item1, restrictedItem],
      total: 15,
      offset: 0,
      limit: 12,
    });
    await waitFor(() => {
      expect(screen.getByText("Q1 1995 Net Revenue")).toBeInTheDocument();
    });

    // Trigger manual Refresh on All, keep it pending
    fireEvent.click(screen.getByRole("button", { name: "Refresh" }));
    expect(mocks.fetchSavedAnalyses).toHaveBeenCalledTimes(2);

    // Switch to Pinned and resolve Pinned first
    fireEvent.click(screen.getByRole("tab", { name: "Pinned" }));
    pinnedReq.resolve({
      items: [restrictedItem],
      total: 1,
      offset: 0,
      limit: 12,
    });
    await waitFor(() => {
      expect(screen.getByText("Showing 1–1 of 1")).toBeInTheDocument();
    });
    expect(screen.queryByText("Q1 1995 Net Revenue")).not.toBeInTheDocument();

    // Now resolve the stale All Refresh; Pinned list & total must NOT be overwritten
    refreshAll.resolve({
      items: [item1, restrictedItem],
      total: 2,
      offset: 0,
      limit: 12,
    });
    await waitFor(() => {
      expect(screen.getByRole("tab", { name: "Pinned" })).toHaveAttribute(
        "aria-selected",
        "true"
      );
    });
    expect(screen.getByText("Showing 1–1 of 1")).toBeInTheDocument();
    expect(screen.queryByText("Q1 1995 Net Revenue")).not.toBeInTheDocument();

    // Pagination race: return to All -> click Next (page 2 pending) -> switch to Pinned -> reject stale page 2
    fireEvent.click(screen.getByRole("tab", { name: "All" }));
    allAgainReq.resolve({
      items: [item1],
      total: 15,
      offset: 0,
      limit: 12,
    });
    await waitFor(() => {
      expect(screen.getByRole("button", { name: "Next" })).toBeEnabled();
    });

    fireEvent.click(screen.getByRole("button", { name: "Next" }));
    fireEvent.click(screen.getByRole("tab", { name: "Pinned" }));

    pinnedAfterPage2Req.resolve({
      items: [restrictedItem],
      total: 1,
      offset: 0,
      limit: 12,
    });
    page2Req.reject(new Error("Stale page 2 failure"));

    await waitFor(() => {
      expect(screen.getByText("Showing 1–1 of 1")).toBeInTheDocument();
    });
    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  });

  it("R3b: late Unpin PATCH from Pinned view does not remove items or decrement total in All view, and supports concurrent Unpin", async () => {
    const createDeferred = <T,>() => {
      let resolve!: (value: T) => void;
      let reject!: (reason?: unknown) => void;
      const promise = new Promise<T>((res, rej) => {
        resolve = res;
        reject = rej;
      });
      return { promise, resolve, reject };
    };

    const itemA: SavedAnalysis = { ...item1, id: "sa-a", title: "Analysis A", pinned: false };
    const itemB: SavedAnalysis = { ...item1, id: "sa-b", title: "Analysis B", pinned: true };
    const itemC: SavedAnalysis = { ...item1, id: "sa-c", title: "Analysis C", pinned: true };

    mocks.fetchSavedAnalyses
      .mockResolvedValueOnce({ items: [itemA, itemB, itemC], total: 3, offset: 0, limit: 12 })
      .mockResolvedValueOnce({ items: [itemB, itemC], total: 2, offset: 0, limit: 12 })
      .mockResolvedValueOnce({ items: [itemA, itemB, itemC], total: 3, offset: 0, limit: 12 })
      .mockResolvedValueOnce({ items: [itemB, itemC], total: 2, offset: 0, limit: 12 });

    const unpinB = createDeferred<SavedAnalysis>();
    const unpinBConcurrent = createDeferred<SavedAnalysis>();
    const unpinCConcurrent = createDeferred<SavedAnalysis>();
    mocks.updateSavedAnalysis
      .mockReturnValueOnce(unpinB.promise)
      .mockReturnValueOnce(unpinBConcurrent.promise)
      .mockReturnValueOnce(unpinCConcurrent.promise);

    render(
      <LanguageProvider initialLocale="en">
        <AnalysesListPage />
      </LanguageProvider>
    );

    // 1. All displays A/B/C, total = 3
    await waitFor(() => {
      expect(screen.getByText("Showing 1–3 of 3")).toBeInTheDocument();
    });
    expect(screen.getByText("Analysis A")).toBeInTheDocument();
    expect(screen.getByText("Analysis B")).toBeInTheDocument();
    expect(screen.getByText("Analysis C")).toBeInTheDocument();

    // 2. Switch to Pinned -> B/C, total = 2
    fireEvent.click(screen.getByRole("tab", { name: "Pinned" }));
    await waitFor(() => {
      expect(screen.getByText("Showing 1–2 of 2")).toBeInTheDocument();
    });

    // 3. Click Unpin on B (PATCH stays pending)
    fireEvent.click(screen.getByRole("button", { name: "Unpin: Analysis B" }));
    expect(mocks.updateSavedAnalysis).toHaveBeenCalledWith("sa-b", { pinned: false });

    // 4. Switch to All -> GET All finishes with A/B/C, total = 3
    fireEvent.click(screen.getByRole("tab", { name: "All" }));
    await waitFor(() => {
      expect(screen.getByText("Showing 1–3 of 3")).toBeInTheDocument();
    });
    expect(screen.getByText("Analysis A")).toBeInTheDocument();
    expect(screen.getByText("Analysis B")).toBeInTheDocument();
    expect(screen.getByText("Analysis C")).toBeInTheDocument();

    // 5. Resolve late PATCH Unpin B -> All must still show A/B/C with total = 3, and B becomes unpinned
    unpinB.resolve({ ...itemB, pinned: false });
    await waitFor(() => {
      expect(screen.getByRole("button", { name: "Pin to overview: Analysis B" })).toBeInTheDocument();
    });
    expect(screen.getByRole("tab", { name: "All" })).toHaveAttribute("aria-selected", "true");
    expect(screen.getByText("Showing 1–3 of 3")).toBeInTheDocument();
    expect(screen.getByText("Analysis A")).toBeInTheDocument();
    expect(screen.getByText("Analysis B")).toBeInTheDocument();
    expect(screen.getByText("Analysis C")).toBeInTheDocument();

    // 6. Concurrent Unpin of B and C while staying on Pinned
    fireEvent.click(screen.getByRole("tab", { name: "Pinned" }));
    await waitFor(() => {
      expect(screen.getByText("Showing 1–2 of 2")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: "Unpin: Analysis B" }));
    fireEvent.click(screen.getByRole("button", { name: "Unpin: Analysis C" }));
    expect(screen.getByRole("button", { name: "Unpin: Analysis B" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Unpin: Analysis C" })).toBeDisabled();

    unpinCConcurrent.resolve({ ...itemC, pinned: false });
    unpinBConcurrent.resolve({ ...itemB, pinned: false });

    await waitFor(() => {
      expect(screen.getByText("No pinned analyses")).toBeInTheDocument();
    });
  });
});
