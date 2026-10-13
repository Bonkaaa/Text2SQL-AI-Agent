import React from "react";
import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { ConversationDrawer } from "../ConversationDrawer";
import { ConversationItem } from "@/lib/api-client";
import { LanguageProvider } from "@/context/LanguageContext";

const mockConversations: ConversationItem[] = [
  {
    id: "conv_1",
    title: "Phân tích doanh số 2003",
    created_at: "2026-10-10T08:00:00Z",
    updated_at: "2026-10-10T08:30:00Z",
    message_count: 4,
  },
  {
    id: "conv_2",
    title: "Tồn kho Catalog Sales",
    created_at: "2026-10-10T09:00:00Z",
    updated_at: "2026-10-10T09:15:00Z",
    message_count: 2,
  },
];

describe("ConversationDrawer Component", () => {
  it("should render conversations list when open", () => {
    render(
      <LanguageProvider>
        <ConversationDrawer
          isOpen={true}
          onToggle={vi.fn()}
          conversations={mockConversations}
          activeConversationId="conv_1"
          onSelectConversation={vi.fn()}
          onNewConversation={vi.fn()}
          onRenameConversation={vi.fn()}
          onDeleteConversation={vi.fn()}
        />
      </LanguageProvider>
    );

    expect(screen.getByText("Phân tích doanh số 2003")).toBeInTheDocument();
    expect(screen.getByText("Tồn kho Catalog Sales")).toBeInTheDocument();
    expect(screen.getByText(/4 tin nhắn/i)).toBeInTheDocument();
  });

  it("should trigger callbacks for select, new, and delete", () => {
    const onSelect = vi.fn();
    const onNew = vi.fn();
    const onDelete = vi.fn();

    render(
      <LanguageProvider>
        <ConversationDrawer
          isOpen={true}
          onToggle={vi.fn()}
          conversations={mockConversations}
          activeConversationId="conv_1"
          onSelectConversation={onSelect}
          onNewConversation={onNew}
          onRenameConversation={vi.fn()}
          onDeleteConversation={onDelete}
        />
      </LanguageProvider>
    );

    // Select conversation
    fireEvent.click(screen.getByText("Tồn kho Catalog Sales"));
    expect(onSelect).toHaveBeenCalledWith("conv_2");

    // Click New conversation button
    const newBtn = screen.getByRole("button", { name: /Đoạn chat mới|New Conversation/i });
    fireEvent.click(newBtn);
    expect(onNew).toHaveBeenCalledTimes(1);

    // Delete conversation
    const deleteBtns = screen.getAllByTitle("Xóa");
    fireEvent.click(deleteBtns[0]);
    expect(onDelete).toHaveBeenCalledWith("conv_1");
  });

  it("should show collapse icon and hide list when isOpen is false", () => {
    const onToggle = vi.fn();
    render(
      <LanguageProvider>
        <ConversationDrawer
          isOpen={false}
          onToggle={onToggle}
          conversations={mockConversations}
          activeConversationId="conv_1"
          onSelectConversation={vi.fn()}
          onNewConversation={vi.fn()}
          onRenameConversation={vi.fn()}
          onDeleteConversation={vi.fn()}
        />
      </LanguageProvider>
    );

    expect(screen.queryByText("Phân tích doanh số 2003")).not.toBeInTheDocument();
    const expandBtn = screen.getByTitle("Mở rộng danh sách hội thoại");
    fireEvent.click(expandBtn);
    expect(onToggle).toHaveBeenCalledTimes(1);
  });
});
