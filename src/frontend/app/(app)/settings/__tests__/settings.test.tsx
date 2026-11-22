import React from "react";
import { describe, it, expect, beforeEach, vi } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { clearAuthToken, setAuthToken } from "@/lib/api-client";
import SettingsPage from "../page";
import { AuthProvider, useAuth } from "@/context/AuthContext";
import { LanguageProvider } from "@/context/LanguageContext";

const mockRouter = vi.hoisted(() => ({ replace: vi.fn() }));
vi.mock("next/navigation", () => ({ useRouter: () => mockRouter }));

function renderSettings(children: React.ReactNode) {
  return render(
    <LanguageProvider initialLocale="en">
      <AuthProvider>{children}</AuthProvider>
    </LanguageProvider>,
  );
}

describe("Workspace Settings Page (TDD Suite 4)", () => {
  beforeEach(() => {
    localStorage.clear();
    mockRouter.replace.mockClear();
  });

  it("should display the verified user profile", async () => {
    setAuthToken("session");
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(new Response(JSON.stringify({
      id: "test", full_name: "Test Analyst", email: "analyst@example.com", role: "Analyst",
    }))));
    function SettingsAfterAuthentication() {
      return useAuth().isAuthenticated ? <SettingsPage /> : null;
    }
    try {
      renderSettings(<SettingsAfterAuthentication />);
      expect(await screen.findByDisplayValue("Test Analyst")).toBeInTheDocument();
      expect(screen.getByDisplayValue("analyst@example.com")).toBeInTheDocument();
    } finally {
      clearAuthToken();
      vi.unstubAllGlobals();
    }
  });

  it("should toggle governance safety settings and developer telemetry", () => {
    renderSettings(<SettingsPage />);

    const readOnlyToggle = screen.getByRole("switch", {
      name: /Strict Read-Only SELECT Mode/i,
    });
    expect(readOnlyToggle).toHaveAttribute("aria-checked", "true");

    fireEvent.click(readOnlyToggle);
    expect(readOnlyToggle).toHaveAttribute("aria-checked", "false");

    const hitlToggle = screen.getByRole("switch", {
      name: /Require HITL Review/i,
    });
    // Default is true in useSettings
    expect(hitlToggle).toHaveAttribute("aria-checked", "true");
    fireEvent.click(hitlToggle);
    expect(hitlToggle).toHaveAttribute("aria-checked", "false");

    const traceToggle = screen.getByRole("switch", {
      name: /Show Agent Execution Trace/i,
    });
    expect(traceToggle).toHaveAttribute("aria-checked", "true");
    fireEvent.click(traceToggle);
    expect(traceToggle).toHaveAttribute("aria-checked", "false");
  });

  it("should allow changing default row limit via dropdown", () => {
    renderSettings(<SettingsPage />);

    const rowLimitSelect = screen.getByLabelText(/Default Row Limit/i);
    expect(rowLimitSelect).toHaveValue("100");

    fireEvent.change(rowLimitSelect, { target: { value: "250" } });
    expect(rowLimitSelect).toHaveValue("250");
  });

  it("should clear cache and reset demo data when reset button is clicked", () => {
    // Populate some data first
    localStorage.setItem("querypilot_custom_key", "custom_val");

    renderSettings(<SettingsPage />);

    const resetBtn = screen.getByRole("button", {
      name: /Reset Demo Data|Clear Cache/i,
    });
    fireEvent.click(resetBtn);

    expect(
      screen.getByText(/Data & Cache Reset Successfully|Demo data reset/i)
    ).toBeInTheDocument();
  });
});
