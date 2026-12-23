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

  it("should expose the appearance choices listed in the frontend specification", () => {
    renderSettings(<SettingsPage />);

    expect(screen.getByRole("radio", { name: "Light" })).toBeChecked();
    expect(screen.getByRole("radio", { name: "Dark" })).toBeInTheDocument();
    expect(screen.getByRole("radio", { name: "Use system setting" })).toBeInTheDocument();
  });

  it("should show the password change form specified for account settings", () => {
    renderSettings(<SettingsPage />);

    expect(screen.getByLabelText("Current password")).toHaveAttribute("type", "password");
    expect(screen.getByLabelText("New password")).toHaveAttribute("minLength", "6");
    expect(screen.getByLabelText("Confirm new password")).toBeRequired();
  });

  it("should reject mismatched password confirmation before submitting", () => {
    renderSettings(<SettingsPage />);

    fireEvent.change(screen.getByLabelText("Current password"), { target: { value: "old-secret" } });
    fireEvent.change(screen.getByLabelText("New password"), { target: { value: "new-secret" } });
    fireEvent.change(screen.getByLabelText("Confirm new password"), { target: { value: "different" } });
    fireEvent.click(screen.getByRole("button", { name: "Change password" }));

    expect(screen.getByRole("alert")).toHaveTextContent("The new passwords do not match.");
  });
});
