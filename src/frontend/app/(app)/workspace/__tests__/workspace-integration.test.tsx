import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor, act } from "@testing-library/react";
import WorkspacePage from "../page";
import * as apiClient from "@/lib/api-client";
import { QueryResponse } from "@/types/api";
import { LanguageProvider } from "@/context/LanguageContext";

vi.mock("@/lib/api-client");
vi.mock("next/navigation", () => ({
  useRouter: () => ({
    push: (href: string) => window.history.pushState({}, "", href),
    replace: (href: string) => window.history.replaceState({}, "", href),
  }),
  useSearchParams: () => new URLSearchParams(window.location.search),
  usePathname: () => "/workspace",
}));
vi.mock("@/context/AuthContext", () => ({ useAuth: () => ({ user: { role: "Analyst" }, logout: vi.fn() }) }));

const renderWorkspace = () => render(
  <LanguageProvider initialLocale="en">
    <WorkspacePage />
  </LanguageProvider>,
);

const mockResponse: QueryResponse = {
  session_id: "sess_integration_1",
  status: "COMPLETED",
  question: "Top 10 products revenue",
  final_answer: "Top 10 products analyzed successfully. Item-102 leads sales.",
  sql: "SELECT i_item_id, SUM(ss_net_paid) AS revenue FROM store_sales GROUP BY 1 LIMIT 10;",
  data: [
    { i_item_id: "Item-102", revenue: 98400 },
    { i_item_id: "Item-204", revenue: 84700 },
  ],
  columns: ["i_item_id", "revenue"],
  response_package: {
    session_id: "sess_integration_1",
    direct_answer: "Top 10 products analyzed successfully. Item-102 leads sales.",
    detailed_insight: ["Item-102 leads sales by 16%."],
    artifacts: [
      {
        type: "kpi",
        title: "Top Product Revenue",
        value: 98400,
        unit: "USD",
      },
      {
        type: "chart",
        chart_type: "bar",
        title: "Revenue by Product",
        x_key: "i_item_id",
        y_keys: ["revenue"],
        data: [
          { i_item_id: "Item-102", revenue: 98400 },
          { i_item_id: "Item-204", revenue: 84700 },
        ],
      },
    ],
  },
  tasks: [
    {
      task_id: "t1",
      description: "Retrieve schema for item and store sales",
      status: "COMPLETED",
    },
  ],
  artifacts: [
    {
      artifact_id: "a1",
      task_id: "t1",
      sql: "SELECT i_item_id, SUM(ss_net_paid) AS revenue FROM store_sales GROUP BY 1 LIMIT 10;",
      dialect: "duckdb",
      tables_used: ["store_sales", "item"],
      status: "SUCCESS",
      execution_time_ms: 150,
      row_count: 2,
    },
  ],
  execution_time_ms: 850,
};

describe("Workspace Full Integration Flow (TDD Suite 5)", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    window.history.replaceState({}, "", "/workspace");
    vi.mocked(apiClient.onSessionChanged).mockReturnValue(() => {});
    vi.mocked(apiClient.onAccountTokenChanged).mockReturnValue(() => {});
    vi.mocked(apiClient.fetchConversations).mockResolvedValue([]);
    vi.mocked(apiClient.createConversation).mockResolvedValue({
      id: mockResponse.session_id, title: "", created_at: "", updated_at: "", message_count: 0,
    });
  });

  it("should execute full query lifecycle, update messages, and render result tabs", async () => {
    vi.mocked(apiClient.askQuery).mockResolvedValueOnce(mockResponse);

    renderWorkspace();

    // 1. Initial State Checks
    expect(screen.getByPlaceholderText(/Ask a question about your data/i)).toBeInTheDocument();
    expect(screen.queryByText("This turn is no longer available in the conversation.")).not.toBeInTheDocument();

    // 2. Submit a natural language question
    const input = screen.getByPlaceholderText(/Ask a question about your data/i);
    fireEvent.change(input, { target: { value: "Top 10 products revenue" } });

    const submitBtn = screen.getByRole("button", { name: /Send question/i });
    fireEvent.click(submitBtn);

    // 3. Verify user query and assistant response appear in conversation panel
    await waitFor(() => {
      expect(screen.getAllByText(/Item-102 leads sales/i).length).toBeGreaterThan(0);
    });

    expect(apiClient.askQuery).toHaveBeenCalledWith(
      expect.objectContaining({
        question: "Top 10 products revenue",
        session_id: mockResponse.session_id,
        turn_id: expect.any(String),
      })
    );

    // 4. Verify ResultCanvas automatically opened and shows result
    // Test switching to Table view
    expect(screen.getByText("Item-102")).toBeInTheDocument();
    const summary = screen.getByText("View details");
    const details = summary.closest("details")!;
    details.open = true;
    fireEvent(details, new Event("toggle"));
    fireEvent.click(screen.getByRole("tab", { name: "SQL" }));
    expect(await screen.findByText(/store_sales/i)).toBeInTheDocument();
  });

  it("waits for the selected conversation history before focusing a toast target", async () => {
    vi.mocked(apiClient.fetchConversations).mockResolvedValue([
      { id: "A", title: "Sensitive first question", created_at: "", updated_at: "", message_count: 0 },
      { id: "B", title: "Other chat", created_at: "", updated_at: "", message_count: 0 },
    ]);
    let aReads = 0;
    let resolveHistory!: (detail: apiClient.ConversationDetail) => void;
    vi.mocked(apiClient.fetchConversationDetail).mockImplementation((id) => {
      if (id === "A" && ++aReads === 2) return new Promise((resolve) => { resolveHistory = resolve; });
      return Promise.resolve({ id, title: "", created_at: "", updated_at: "", messages: [] });
    });
    let resolveQuery!: (response: QueryResponse) => void;
    let request: { session_id: string; turn_id: string } | undefined;
    vi.mocked(apiClient.askQuery).mockImplementation((payload) => {
      request = payload;
      return new Promise((resolve) => { resolveQuery = resolve; });
    });
    const scrollIntoView = vi.fn();
    HTMLElement.prototype.scrollIntoView = scrollIntoView;
    HTMLDialogElement.prototype.close = vi.fn();

    renderWorkspace();
    fireEvent.click(await screen.findByRole("button", { name: "Sensitive first question" }));
    await screen.findByPlaceholderText(/Ask a question about your data/i);
    fireEvent.change(screen.getByPlaceholderText(/Ask a question about your data/i), { target: { value: "Sensitive first question" } });
    fireEvent.click(screen.getByRole("button", { name: /Send question/i }));
    fireEvent.click(screen.getByRole("button", { name: "Other chat" }));
    await waitFor(() => expect(apiClient.fetchConversationDetail).toHaveBeenCalledWith("B"));

    await act(async () => {
      resolveQuery({ ...mockResponse, session_id: "A", turn_id: request!.turn_id });
    });
    const open = await screen.findByRole("button", { name: "Open conversation" });
    expect(open.closest('[role="group"]')).toHaveTextContent("Conversation");
    expect(open.closest('[role="group"]')).not.toHaveTextContent("Sensitive first question");
    fireEvent.click(open);

    await waitFor(() => expect(aReads).toBe(2));
    expect(scrollIntoView).not.toHaveBeenCalled();
    expect(document.querySelector(`[data-turn-id="${request!.turn_id}"]`)).not.toHaveFocus();

    await act(async () => {
      resolveHistory({
        id: "A", title: "", created_at: "", updated_at: "", messages: [
          { id: "user", turn_id: request!.turn_id, sender: "user", content: "Question", status: "COMPLETED", created_at: "" },
          { id: "assistant", turn_id: request!.turn_id, sender: "assistant", content: "Done", status: "COMPLETED", created_at: "",
            metadata_json: { ...mockResponse, session_id: "A", turn_id: request!.turn_id } },
        ],
      });
    });

    await waitFor(() => {
      const target = document.querySelector(`[data-turn-id="${request!.turn_id}"]`);
      expect(target).toHaveFocus();
      expect(scrollIntoView).toHaveBeenCalledWith({ behavior: "smooth", block: "center" });
    });
  });

  it("clearly reports when a saved analysis reference is stale", async () => {
    vi.mocked(apiClient.askQuery).mockRejectedValueOnce(
      Object.assign(
        new Error("Warehouse source content changed since this analysis was saved."),
        { status: 409, code: "ANALYSIS_SOURCE_STALE" },
      ),
    );
    const turnId = "55555555-5555-4555-8555-555555555555";
    window.history.replaceState(
      {},
      "",
      `/workspace?q=Rerun%20saved%20analysis&reference_analysis_id=sa-current&turn_id=${turnId}`,
    );
    renderWorkspace();

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "The data source or metric definition changed since this analysis was saved.",
    );
    expect(apiClient.askQuery).toHaveBeenCalledWith(
      expect.objectContaining({
        reference_analysis_id: "sa-current",
        turn_id: turnId,
      }),
    );
  });
});
