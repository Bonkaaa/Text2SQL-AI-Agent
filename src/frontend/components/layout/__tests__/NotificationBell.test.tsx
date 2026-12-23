import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { NotificationInbox } from "@/lib/api-client";
import { LanguageProvider } from "@/context/LanguageContext";
import { NotificationBell } from "../NotificationBell";

const mocks = vi.hoisted(() => ({
  fetchNotifications: vi.fn(),
  markNotificationsRead: vi.fn(),
}));

vi.mock("@/lib/api-client", () => mocks);
vi.mock("@/context/AuthContext", () => ({
  useAuth: () => ({ isAuthenticated: true }),
}));

const unreadInbox: NotificationInbox = {
  unread: 1,
  items: [{
    id: 17,
    kind: "SUCCESS",
    conversation_id: "conversation-1",
    read: false,
    created_at: "2026-11-17T08:00:00Z",
  }],
};

const readInbox: NotificationInbox = {
  unread: 0,
  items: [{ ...unreadInbox.items[0], read: true }],
};

describe("NotificationBell", () => {
  beforeEach(() => {
    let currentInbox = unreadInbox;
    mocks.fetchNotifications.mockReset().mockImplementation(async () => currentInbox);
    mocks.markNotificationsRead.mockReset().mockImplementation(async () => {
      currentInbox = readInbox;
    });
  });

  it("shows unread items, marks through the latest item and opens its conversation", async () => {
    const onOpenConversation = vi.fn();
    render(
      <LanguageProvider initialLocale="en">
        <NotificationBell onOpenConversation={onOpenConversation} />
      </LanguageProvider>,
    );

    const trigger = await screen.findByRole("button", { name: "Notifications (1 unread)" });
    fireEvent.click(trigger);
    expect(await screen.findByText("Query completed")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Mark all as read" }));
    await waitFor(() => expect(mocks.markNotificationsRead).toHaveBeenCalledWith(17));
    await waitFor(() => expect(screen.getByRole("button", { name: "Notifications" })).toBeInTheDocument());

    fireEvent.click(screen.getByRole("button", { name: "Open" }));
    expect(onOpenConversation).toHaveBeenCalledWith("conversation-1");
  });
});
