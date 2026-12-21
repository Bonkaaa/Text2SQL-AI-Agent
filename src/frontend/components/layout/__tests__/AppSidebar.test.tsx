import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { LanguageProvider } from "@/context/LanguageContext";
import { AppSidebar } from "../AppSidebar";

const mocks = vi.hoisted(() => ({
  usePathname: vi.fn(),
  useAuth: vi.fn(),
  push: vi.fn(),
}));

vi.mock("next/navigation", () => ({
  usePathname: mocks.usePathname,
  useRouter: () => ({ push: mocks.push }),
}));
vi.mock("@/context/AuthContext", () => ({ useAuth: mocks.useAuth }));
vi.mock("../DatabaseSwitcher", () => ({
  DatabaseSwitcher: () => <div data-testid="db-switcher" />,
}));
vi.mock("next/link", () => ({
  default: ({
    href,
    children,
    onClick,
    ...rest
  }: React.AnchorHTMLAttributes<HTMLAnchorElement> & { href: string }) => (
    <a
      href={href}
      {...rest}
      onClick={(event) => {
        event.preventDefault();
        onClick?.(event);
      }}
    >
      {children}
    </a>
  ),
}));

describe("AppSidebar", () => {
  beforeEach(() => {
    mocks.usePathname.mockReset();
    mocks.useAuth.mockReset();
    mocks.push.mockReset();
  });

  it("shows Overview and Saved analyses for Analyst while keeping Dashboard Admin-only", () => {
    mocks.usePathname.mockReturnValue("/analyses/sa-123");
    mocks.useAuth.mockReturnValue({
      user: { id: "u-1", name: "Morgan Analyst", email: "m@example.com", role: "Analyst" },
      logout: vi.fn(),
    });

    render(
      <LanguageProvider initialLocale="en">
        <AppSidebar />
      </LanguageProvider>
    );

    expect(screen.getByRole("link", { name: "KPI Overview" })).toHaveAttribute("href", "/overview");
    const analysesLink = screen.getByRole("link", { name: "Saved analyses" });
    expect(analysesLink).toHaveAttribute("href", "/analyses");
    expect(analysesLink).toHaveAttribute("aria-current", "page");
    expect(screen.queryByRole("link", { name: "Dashboard" })).not.toBeInTheDocument();
  });

  it("retains /dashboard for Admin alongside /overview and /analyses", () => {
    mocks.usePathname.mockReturnValue("/dashboard");
    mocks.useAuth.mockReturnValue({
      user: { id: "u-admin", name: "Admin User", email: "admin@example.com", role: "Admin" },
      logout: vi.fn(),
    });

    render(
      <LanguageProvider initialLocale="vi">
        <AppSidebar />
      </LanguageProvider>
    );

    expect(screen.getByRole("link", { name: "Tổng quan KPI" })).toHaveAttribute("href", "/overview");
    expect(screen.getByRole("link", { name: "Phân tích đã lưu" })).toHaveAttribute(
      "href",
      "/analyses"
    );
    const dashboardLink = screen.getByRole("link", { name: "Bảng điều khiển" });
    expect(dashboardLink).toHaveAttribute("href", "/dashboard");
    expect(dashboardLink).toHaveAttribute("aria-current", "page");
  });

  it.each(["/overview", "/analyses", "/sql"])(
    "renders an always-accessible account disclosure menu on %s for Preferences and Sign out",
    (route) => {
      const logout = vi.fn();
      mocks.usePathname.mockReturnValue(route);
      mocks.useAuth.mockReturnValue({
        user: { id: "u-1", name: "Morgan Analyst", email: "m@example.com", role: "Analyst" },
        logout,
      });

      render(
        <LanguageProvider initialLocale="en">
          <AppSidebar />
        </LanguageProvider>
      );

      const triggers = screen.getAllByRole("button", { name: "User account menu — Morgan Analyst — Role: Analyst" });
      expect(triggers).toHaveLength(1);
      const trigger = triggers[0];
      expect(trigger).not.toHaveClass("hidden");
      expect(trigger).toHaveAttribute("aria-expanded", "false");
      expect(trigger).toHaveAttribute("aria-controls", "app-sidebar-profile-menu");
      const icon = trigger.querySelector("svg");
      expect(icon).toHaveAttribute("aria-hidden", "true");

      trigger.focus();
      expect(trigger).toHaveFocus();

      fireEvent.click(trigger);
      expect(trigger).toHaveAttribute("aria-expanded", "true");
      expect(trigger).toHaveFocus();

      const menu = document.getElementById("app-sidebar-profile-menu");
      expect(menu).toBeInTheDocument();

      const prefsLink = screen.getByRole("link", { name: "Preferences" });
      const signOutBtn = screen.getByRole("button", { name: "Sign out" });
      expect(prefsLink).toHaveAttribute("href", "/settings");
      expect(trigger.compareDocumentPosition(prefsLink) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
      expect(prefsLink.compareDocumentPosition(signOutBtn) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();

      fireEvent.click(prefsLink);
      expect(trigger).toHaveAttribute("aria-expanded", "false");
      expect(document.getElementById("app-sidebar-profile-menu")).not.toBeInTheDocument();

      fireEvent.click(trigger);
      expect(trigger).toHaveAttribute("aria-expanded", "true");
      fireEvent.click(screen.getByRole("button", { name: "Sign out" }));
      expect(logout).toHaveBeenCalledTimes(1);
      expect(mocks.push).toHaveBeenCalledWith("/login");
      expect(trigger).toHaveAttribute("aria-expanded", "false");
    }
  );

  it("keeps a single accessible account disclosure button when the sidebar is collapsed", () => {
    const logout = vi.fn();
    mocks.usePathname.mockReturnValue("/overview");
    mocks.useAuth.mockReturnValue({
      user: { id: "u-1", name: "Morgan Analyst", email: "m@example.com", role: "Analyst" },
      logout,
    });

    render(
      <LanguageProvider initialLocale="vi">
        <AppSidebar />
      </LanguageProvider>
    );

    fireEvent.click(screen.getByRole("button", { name: "Thu gọn thanh bên" }));
    const triggers = screen.getAllByRole("button", { name: "Menu tài khoản người dùng — Morgan Analyst — Role: Analyst" });
    expect(triggers).toHaveLength(1);
    const trigger = triggers[0];
    expect(trigger).not.toHaveClass("hidden");
    expect(trigger).toHaveAttribute("aria-expanded", "false");
    expect(trigger).toHaveAttribute("aria-controls", "app-sidebar-profile-menu");

    fireEvent.click(trigger);
    expect(trigger).toHaveAttribute("aria-expanded", "true");
    fireEvent.click(screen.getByRole("button", { name: "Đăng xuất" }));
    expect(logout).toHaveBeenCalledTimes(1);
    expect(mocks.push).toHaveBeenCalledWith("/login");
  });
});
