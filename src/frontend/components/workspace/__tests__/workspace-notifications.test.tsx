import React from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { act, fireEvent, render, screen } from "@testing-library/react";
import { WorkspaceNotifications } from "../WorkspaceNotifications";
import { WorkspaceNotification } from "@/hooks/useWorkspace";
import { LanguageProvider } from "@/context/LanguageContext";

const notification: WorkspaceNotification = {
  id: "[\"chat-a\",\"turn-a\",\"result\",\"]",
  conversationId: "chat-a",
  turnId: "turn-a",
  kind: "result",
};

describe("WorkspaceNotifications", () => {
  afterEach(() => { vi.useRealTimers(); });

  it("pauses its ten-second dismissal while hovered and resumes with remaining time", () => {
    vi.useFakeTimers();
    const onDismiss = vi.fn();
    render(<LanguageProvider initialLocale="en"><WorkspaceNotifications
      notifications={[notification]}
      onDismiss={onDismiss}
      onOpen={vi.fn()}
    /></LanguageProvider>);

    act(() => { vi.advanceTimersByTime(9_000); });
    fireEvent.mouseEnter(screen.getByRole("group", { name: /Result ready.*Conversation/i }));
    act(() => { vi.advanceTimersByTime(20_000); });
    expect(onDismiss).not.toHaveBeenCalled();

    fireEvent.mouseLeave(screen.getByRole("group", { name: /Result ready.*Conversation/i }));
    act(() => { vi.advanceTimersByTime(999); });
    expect(onDismiss).not.toHaveBeenCalled();
    act(() => { vi.advanceTimersByTime(1); });
    expect(onDismiss).toHaveBeenCalledWith(notification.id);
  });

  it("opens the source conversation and turn, while keeping close separate", () => {
    const onDismiss = vi.fn();
    const onOpen = vi.fn();
    render(<LanguageProvider initialLocale="en"><WorkspaceNotifications
      notifications={[notification]}
      onDismiss={onDismiss}
      onOpen={onOpen}
    /></LanguageProvider>);

    fireEvent.click(screen.getByRole("button", { name: "Open conversation" }));
    expect(onOpen).toHaveBeenCalledWith(notification);
    fireEvent.click(screen.getByRole("button", { name: "Dismiss notification" }));
    expect(onDismiss).toHaveBeenCalledWith(notification.id);
  });
});
