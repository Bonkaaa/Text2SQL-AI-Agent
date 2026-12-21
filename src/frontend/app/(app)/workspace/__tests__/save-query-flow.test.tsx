import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import WorkspacePage from "../page";
import * as apiClient from "@/lib/api-client";
import { getSavedQueries } from "@/lib/storage";
import { QueryResponse } from "@/types/api";
import { LanguageProvider } from "@/context/LanguageContext";

const navigation = vi.hoisted(() => ({ push: vi.fn(), replace: vi.fn() }));

vi.mock("@/lib/api-client");
vi.mock("next/navigation", () => ({
  useRouter: () => navigation,
  useSearchParams: () => new URLSearchParams(window.location.search),
  usePathname: () => "/workspace",
}));
vi.mock("@/context/AuthContext", () => ({ useAuth: () => ({ user: { role: "Analyst" }, logout: vi.fn() }) }));

const mockResponse: QueryResponse = {
  session_id: "sess_save_test",
  status: "COMPLETED",
  question: "How many items were returned in store channel 2003?",
  final_answer: "There were 18,450 store returns recorded in 2003.",
  sql: "SELECT COUNT(*) FROM store_returns JOIN date_dim ON sr_returned_date_sk = d_date_sk WHERE d_year = 2003;",
  data: [{ return_count: 18450 }],
  columns: ["return_count"],
};

describe("Save Query Flow from Workspace (TDD Suite 5)", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(apiClient.onSessionChanged).mockReturnValue(() => {});
    vi.mocked(apiClient.onAccountTokenChanged).mockReturnValue(() => {});
    vi.mocked(apiClient.fetchConversations).mockResolvedValue([]);
    vi.mocked(apiClient.createConversation).mockResolvedValue({
      id: mockResponse.session_id, title: "", created_at: "", updated_at: "", message_count: 0,
    });
    localStorage.clear();
  });

  it("keeps the bookmark action out of chat", async () => {
    vi.mocked(apiClient.askQuery).mockResolvedValueOnce(mockResponse);

    render(
      <LanguageProvider initialLocale="en">
        <WorkspacePage />
      </LanguageProvider>,
    );

    // 1. Submit query
    const input = screen.getByPlaceholderText(/Ask a question about your data/i);
    fireEvent.change(input, {
      target: { value: "How many items were returned in store channel 2003?" },
    });

    const submitBtn = screen.getByRole("button", { name: /Send question/i });
    fireEvent.click(submitBtn);

    // 2. Wait for response
    await waitFor(() => {
      expect(
        screen.getByText(/There were 18,450 store returns recorded/i)
      ).toBeInTheDocument();
    });

    // 3. Find and click "Save query" button in ResultCanvas
    expect(screen.queryByRole("button", { name: /Save query/i })).not.toBeInTheDocument();
  });
});
