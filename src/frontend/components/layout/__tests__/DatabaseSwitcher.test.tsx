import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { LanguageProvider } from "@/context/LanguageContext";
import { fetchWarehouseStatus, reconnectWarehouse } from "@/lib/api-client";
import { DatabaseSwitcher } from "../DatabaseSwitcher";

vi.mock("@/lib/api-client", () => ({
  fetchWarehouseStatus: vi.fn(),
  reconnectWarehouse: vi.fn(),
}));

describe("DuckDB connection status", () => {
  beforeEach(() => {
    vi.mocked(fetchWarehouseStatus).mockResolvedValue({
      status: "disconnected",
      checked_at: "2026-11-18T00:00:00Z",
      message: "Unavailable",
    });
    vi.mocked(reconnectWarehouse).mockResolvedValue({
      status: "connected",
      checked_at: "2026-11-18T00:01:00Z",
      message: null,
    });
  });

  it("shows the confirmed disconnected state and updates only after reconnect succeeds", async () => {
    render(
      <LanguageProvider initialLocale="en">
        <DatabaseSwitcher />
      </LanguageProvider>,
    );

    const statusButton = await screen.findByRole("button", { name: /TPC-H warehouse: Disconnected/i });
    fireEvent.click(statusButton);
    fireEvent.click(screen.getByRole("button", { name: "Reconnect" }));
    await waitFor(() => expect(reconnectWarehouse).toHaveBeenCalledOnce());
    await screen.findByRole("button", { name: /TPC-H warehouse: Ready/i });
  });
});
