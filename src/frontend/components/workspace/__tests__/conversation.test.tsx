import React from "react";
import { describe, it, expect, vi } from "vitest";
import { act, render, screen, fireEvent } from "@testing-library/react";
import { QueryComposer } from "../QueryComposer";
import { ClarificationChips } from "../ClarificationChips";
import { HITLApprovalBanner } from "../HITLApprovalBanner";
import { MessageItem } from "../MessageItem";
import { ConversationPanel } from "../ConversationPanel";
import { WorkspaceMessage } from "@/hooks/useWorkspace";
import { LanguageProvider } from "@/context/LanguageContext";

vi.mock("@/context/AuthContext", () => ({ useAuth: () => ({ user: { role: "Admin" } }) }));

function renderEnglish(ui: React.ReactNode) {
  return render(<LanguageProvider initialLocale="en">{ui}</LanguageProvider>);
}

describe("Conversation Panel Components (TDD Suite 3)", () => {
  it("scrolls to and focuses the requested assistant turn", () => {
    const scrollIntoView = vi.fn();
    HTMLElement.prototype.scrollIntoView = scrollIntoView;
    const reached = vi.fn();
    const messages: WorkspaceMessage[] = [
      { id: "u1", turnId: "turn-1", role: "user", content: "Question", timestamp: "" },
      { id: "a1", turnId: "turn-1", role: "assistant", content: "Answer", timestamp: "", status: "SUCCESS" },
    ];

    renderEnglish(
      <ConversationPanel
        messages={messages}
        isLoading={false}
        isApproving={false}
        onSubmitQuery={vi.fn()}
        onApproveHitl={vi.fn()}
        onSelectOption={vi.fn()}
        conversationId="conv-1"
        scrollToTurnId="turn-1"
        onTargetReached={reached}
      />
    );

    const target = document.querySelector('[data-turn-id="turn-1"]')!;
    expect(scrollIntoView).toHaveBeenCalledWith({ behavior: "smooth", block: "center" });
    expect(target).toHaveFocus();
    expect(reached).toHaveBeenCalledTimes(1);
  });

  describe("QueryComposer", () => {
    it("should call onSubmit on Enter without Shift", async () => {
      const handleSubmit = vi.fn();
      renderEnglish(<QueryComposer onSubmit={handleSubmit} isLoading={false} />);

      const textarea = screen.getByPlaceholderText(/Ask a question about your data/i);
      fireEvent.change(textarea, { target: { value: "Show store sales 2003" } });
      await act(async () => { fireEvent.keyDown(textarea, { key: "Enter", shiftKey: false }); });

      expect(handleSubmit).toHaveBeenCalledWith("Show store sales 2003");
    });

    it("should not call onSubmit on Shift+Enter", () => {
      const handleSubmit = vi.fn();
      renderEnglish(<QueryComposer onSubmit={handleSubmit} isLoading={false} />);

      const textarea = screen.getByPlaceholderText(/Ask a question about your data/i);
      fireEvent.change(textarea, { target: { value: "Line 1" } });
      fireEvent.keyDown(textarea, { key: "Enter", shiftKey: true });

      expect(handleSubmit).not.toHaveBeenCalled();
    });

    it("should disable button when loading", () => {
      renderEnglish(<QueryComposer onSubmit={vi.fn()} isLoading={true} />);
      const button = screen.getByRole("button", { name: /send question/i });
      expect(button).toBeDisabled();
    });
  });

  describe("ClarificationChips", () => {
    it("should render question and clickable options", () => {
      const handleSelect = vi.fn();
      renderEnglish(
        <ClarificationChips
          question="Bạn muốn lọc theo năm nào?"
          options={["Năm 2002", "Năm 2003"]}
          onSelectOption={handleSelect}
        />
      );

      expect(screen.getByText("Bạn muốn lọc theo năm nào?")).toBeInTheDocument();
      const optionBtn = screen.getByText("Năm 2003");
      fireEvent.click(optionBtn);

      expect(handleSelect).toHaveBeenCalledWith("Năm 2003");
    });
  });

  describe("HITLApprovalBanner", () => {
    it("should display estimated cost and trigger onApprove", () => {
      const handleApprove = vi.fn();
      const preview = { session_id: "c1", turn_id: "t1", approval_id: "a1",
        expires_at: "2030-01-01T12:00:00Z", estimated_bytes: 0, sql_preview: "SELECT r_name FROM region" };
      render(
        <HITLApprovalBanner
          preview={preview}
          onApprove={handleApprove}
          isApproving={false}
        />
      );

      expect(screen.getByText(/^0 B$/)).toBeInTheDocument();
      const approveBtn = screen.getByRole("button", { name: /^Tiếp tục$/ });
      fireEvent.click(approveBtn);

      expect(handleApprove).toHaveBeenCalledWith(preview, true);
    });
  });

  describe("MessageItem", () => {
    it("should render user message", () => {
      const msg: WorkspaceMessage = {
        id: "1",
        role: "user",
        content: "Top 10 products",
        timestamp: "10:00 AM",
      };
      renderEnglish(<MessageItem message={msg} />);
      expect(screen.getByText("Top 10 products")).toBeInTheDocument();
    });

    it("should render assistant message with execution time badge", () => {
      const msg: WorkspaceMessage = {
        id: "2",
        role: "assistant",
        content: "Result summarized.",
        timestamp: "10:01 AM",
        queryResponse: {
          session_id: "sess_1",
          status: "COMPLETED",
          question: "Top 10 products",
          execution_time_ms: 1250,
        },
      };
      msg.queryResponse!.status = "PARTIAL";
      renderEnglish(<MessageItem message={msg} />);
      expect(screen.getByRole("status")).toHaveTextContent("Results may be incomplete");
      expect(screen.getByText("Result summarized.")).toBeInTheDocument();
      expect(screen.getByText("1.25s total")).toBeInTheDocument();
    });
  });
  it("keeps executed steps in a cancelled turn and excludes unexecuted SQL", () => {
    renderEnglish(<MessageItem message={{
      id: "assistant-t1", turnId: "t1", role: "assistant", timestamp: "", content: "",
      queryResponse: {
        session_id: "c1", status: "CANCELLED", question: "Regions", is_partial: true,
        sql: "SELECT n_name FROM nation",
        tasks: [
          { task_id: "s1", description: "Regions", status: "COMPLETED" },
          { task_id: "s2", description: "Nations", status: "SKIPPED", skip_reason: "Cancelled by owner" },
        ],
        response_package: { artifacts: [], executed_queries: [{ task_id: "s2", sql: "SELECT n_name FROM nation" }] },
        artifacts: [{ task_id: "s1", artifact_id: "r1", status: "SUCCESS", dialect: "duckdb",
          sql: "SELECT r_name FROM region", data: [], columns: ["r_name"], row_count: 0 },
          { task_id: "s2", artifact_id: "r2", status: "BLOCKED_COST", dialect: "duckdb", sql: "SELECT n_name FROM nation" }],
      },
    }} />);
    expect(screen.getByText("Results may be incomplete")).toBeInTheDocument();
    expect(screen.getByText("(Ran)")).toBeInTheDocument();
    expect(screen.getByText("(Did not run)")).toBeInTheDocument();
    expect(screen.getByText("Cancelled by owner")).toBeInTheDocument();
    expect(screen.getByText("No matching rows.")).toBeInTheDocument();
    const details = screen.getByText("View details").closest("details")!;
    details.open = true;
    fireEvent(details, new Event("toggle", { bubbles: true }));
    fireEvent.click(screen.getByRole("tab", { name: "SQL" }));
    const sqlPanel = screen.getByRole("tabpanel");
    const displayedSql = Array.from(sqlPanel.querySelectorAll("pre > span:nth-child(even)"))
      .map((line) => line.textContent)
      .join("\n");
    expect(displayedSql).toContain("SELECT r_name");
    expect(displayedSql).toContain("FROM region");
    expect(displayedSql).not.toContain("SELECT n_name");
  });

  it.each(["EXPIRED", "SECURITY_BLOCKED"] as const)("shows %s without a decision action", (status) => {
    const approve = vi.fn();
    renderEnglish(<MessageItem conversationId="c1" onApprove={approve} message={{
      id: "assistant-t1", turnId: "t1", role: "assistant", timestamp: "", content: "",
      queryResponse: {
        session_id: "c1", status, question: "Regions",
        refusal_reason: "The query exceeds the resource limit.",
        approval: { session_id: "c1", turn_id: "t1", approval_id: "a1",
          sql_preview: "SELECT r_name FROM region", expires_at: "2030-01-01T12:00:00Z" },
      },
    }} />);
    expect(screen.getByRole("status")).toHaveTextContent(status === "EXPIRED" ? "Expired" : "The query was blocked.");
    expect(screen.getByText(status === "EXPIRED" ? "Send a new question to estimate the query again."
      : "The query exceeds the resource limit.")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Continue" })).not.toBeInTheDocument();
  });
});
