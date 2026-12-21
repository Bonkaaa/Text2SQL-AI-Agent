import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen } from "@testing-library/react";
import { AuthProvider } from "@/context/AuthContext";
import { LanguageProvider } from "@/context/LanguageContext";

import LoginPage from "@/app/(auth)/login/page";
import WorkspacePage from "@/app/(app)/workspace/page";
import DashboardPage from "@/app/(app)/dashboard/page";
import DataSourcesPage from "@/app/(app)/data-sources/page";
import SavedQueriesPage from "@/app/(app)/saved-queries/page";
import HistoryPage from "@/app/(app)/history/page";
import SettingsPage from "@/app/(app)/settings/page";

const mockNavigation = vi.hoisted(() => ({
  push: vi.fn(),
  replace: vi.fn(),
}));

vi.mock("next/navigation", () => ({
  useRouter: () => mockNavigation,
  useSearchParams: () => new URLSearchParams(),
  usePathname: () => "/workspace",
  redirect: (path: string) => {
    throw new Error(`NEXT_REDIRECT:${path}`);
  },
}));

function renderPage(page: React.ReactNode) {
  return render(
    <LanguageProvider initialLocale="en">
      <AuthProvider>{page}</AuthProvider>
    </LanguageProvider>,
  );
}

describe("Current application route smoke checks", () => {
  beforeEach(() => {
    localStorage.clear();
    mockNavigation.push.mockClear();
    mockNavigation.replace.mockClear();
  });

  it("renders the English sign-in page", () => {
    renderPage(<LoginPage />);

    expect(screen.getByRole("heading", { name: "Welcome to QueryPilot" })).toBeInTheDocument();
    expect(screen.getByLabelText("Email Address")).toBeInTheDocument();
    expect(screen.getByLabelText("Password")).toBeInTheDocument();
  });

  it("renders the chat-first workspace composer", () => {
    renderPage(<WorkspacePage />);

    expect(screen.getByPlaceholderText(/Ask a question about your data/i)).toBeInTheDocument();
  });

  it("keeps the dashboard restricted to the current non-admin role", () => {
    renderPage(<DashboardPage />);

    expect(screen.getByRole("status")).toHaveTextContent("This dashboard is available to administrators.");
    expect(mockNavigation.replace).toHaveBeenCalledWith("/workspace");
  });

  it("renders the data-source schema route and reports connection state", async () => {
    renderPage(<DataSourcesPage />);

    expect(screen.getByRole("heading", { name: "Data sources & Schema" })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /sync/i })).toBeInTheDocument();
    expect(await screen.findByText("Unavailable")).toBeInTheDocument();
  });

  it("redirects the retired saved-query route to the workspace", () => {
    expect(() => SavedQueriesPage()).toThrow("NEXT_REDIRECT:/workspace");
  });

  it("renders account-scoped history filters without fixture history", () => {
    renderPage(<HistoryPage />);

    expect(screen.getByRole("heading", { name: "Query History" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "New query in Workspace" })).toHaveAttribute("href", "/workspace");
    expect(screen.getByRole("searchbox", { name: "Search questions or SQL..." })).toBeInTheDocument();
  });

  it("renders the currently specified profile, appearance, and password settings", () => {
    renderPage(<SettingsPage />);

    expect(screen.getByRole("heading", { name: "Workspace Settings" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Analyst Profile" })).toBeInTheDocument();
    expect(screen.getByRole("radio", { name: "Light" })).toBeInTheDocument();
    expect(screen.getByLabelText("Current password")).toBeInTheDocument();
  });
});
