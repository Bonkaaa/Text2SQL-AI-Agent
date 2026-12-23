import React from "react";
import { describe, expect, it, vi, beforeEach } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { LanguageProvider } from "@/context/LanguageContext";
import { SaveAnalysisDialog } from "../SaveAnalysisDialog";
import { SavedAnalysis } from "@/types/api";

const mocks = vi.hoisted(() => ({
  createSavedAnalysis: vi.fn(),
}));

vi.mock("@/lib/api-client", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api-client")>("@/lib/api-client");
  return {
    ...actual,
    createSavedAnalysis: mocks.createSavedAnalysis,
  };
});

vi.mock("next/link", () => ({
  default: ({ href, children, ...rest }: React.AnchorHTMLAttributes<HTMLAnchorElement> & { href: string }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));

const savedResponse: SavedAnalysis = {
  id: "sa-101",
  title: "Doanh thu Q1 1995",
  source_conversation_id: "conv-1",
  source_turn_id: "turn-1",
  schema_version: 1,
  snapshot: null,
  pinned: false,
  restricted: false,
  created_at: "2026-12-11T08:00:00Z",
  updated_at: "2026-12-11T08:00:00Z",
};

describe("SaveAnalysisDialog", () => {
  beforeEach(() => {
    mocks.createSavedAnalysis.mockReset();
  });

  it("submits strictly conversation_id, turn_id, and trimmed title, then shows success link", async () => {
    const onSaved = vi.fn();
    mocks.createSavedAnalysis.mockResolvedValue(savedResponse);

    render(
      <LanguageProvider initialLocale="en">
        <SaveAnalysisDialog
          open={true}
          conversationId="conv-1"
          turnId="turn-1"
          defaultTitle="  Doanh thu Q1 1995  "
          onClose={vi.fn()}
          onSaved={onSaved}
        />
      </LanguageProvider>
    );

    expect(screen.getByRole("dialog")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Save snapshot" }));

    await waitFor(() => {
      expect(mocks.createSavedAnalysis).toHaveBeenCalledTimes(1);
    });
    expect(mocks.createSavedAnalysis).toHaveBeenCalledWith({
      conversation_id: "conv-1",
      turn_id: "turn-1",
      title: "Doanh thu Q1 1995",
    });
    expect(onSaved).toHaveBeenCalledWith(savedResponse);
    expect(screen.getByRole("link", { name: "Open saved analysis" })).toHaveAttribute(
      "href",
      "/analyses/sa-101"
    );
  });

  it("validates empty title and keeps user input on failure so retry works", async () => {
    const customOnSave = vi
      .fn()
      .mockRejectedValueOnce(new Error("Network failure"))
      .mockResolvedValueOnce(savedResponse);

    render(
      <LanguageProvider initialLocale="vi">
        <SaveAnalysisDialog
          open={true}
          conversationId="conv-1"
          turnId="turn-1"
          defaultTitle=""
          onClose={vi.fn()}
          onSave={customOnSave}
        />
      </LanguageProvider>
    );

    const input = screen.getByLabelText("Tiêu đề bản chụp");
    fireEvent.click(screen.getByRole("button", { name: "Lưu bản chụp" }));
    expect(screen.getByRole("alert")).toHaveTextContent("Vui lòng nhập tiêu đề.");
    expect(customOnSave).not.toHaveBeenCalled();

    fireEvent.change(input, { target: { value: "Bản chụp giữ lại khi lỗi" } });
    fireEvent.click(screen.getByRole("button", { name: "Lưu bản chụp" }));

    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent(
        "Không thể lưu phân tích. Tiêu đề bạn nhập vẫn được giữ lại để thử lại."
      );
    });
    expect(screen.getByLabelText("Tiêu đề bản chụp")).toHaveValue("Bản chụp giữ lại khi lỗi");

    fireEvent.click(screen.getByRole("button", { name: "Lưu bản chụp" }));
    await waitFor(() => {
      expect(screen.getByText("Đã lưu bản chụp phân tích")).toBeInTheDocument();
    });
    expect(customOnSave).toHaveBeenCalledTimes(2);
  });

  it("closes on Escape and restores focus to the trigger element", () => {
    function Wrapper() {
      const [open, setOpen] = React.useState(false);
      return (
        <LanguageProvider initialLocale="en">
          <button type="button" onClick={() => setOpen(true)}>
            Trigger save
          </button>
          <SaveAnalysisDialog
            open={open}
            conversationId="conv-1"
            turnId="turn-1"
            onClose={() => setOpen(false)}
          />
        </LanguageProvider>
      );
    }

    render(<Wrapper />);
    const trigger = screen.getByRole("button", { name: "Trigger save" });
    trigger.focus();
    fireEvent.click(trigger);

    expect(screen.getByRole("dialog")).toBeInTheDocument();
    fireEvent.keyDown(window, { key: "Escape" });
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(trigger).toHaveFocus();
  });
});
