"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useAuth } from "@/context/AuthContext";
import {
  Sparkles,
  LayoutGrid,
  History,
  Database,
  Settings,
  HelpCircle,
  MoreHorizontal,
  Layers,
  Code2,
  PanelLeftClose,
  PanelLeftOpen,
  Gauge,
  BookmarkCheck,
} from "lucide-react";
import { DatabaseSwitcher } from "./DatabaseSwitcher";
import { cn } from "@/lib/utils";
import { useLanguage } from "@/context/LanguageContext";

export function AppSidebar() {
  const pathname = usePathname();
  const { t } = useLanguage();
  const { user } = useAuth();
  const [collapsed, setCollapsed] = useState(false);
  const toggleSidebar = () => setCollapsed((value) => !value);

  const workspaceNavItems = [
    { name: t("nav.workspace"), href: "/workspace", icon: Sparkles },
    { name: t("nav.overview"), href: "/overview", icon: Gauge },
    { name: t("nav.analyses"), href: "/analyses", icon: BookmarkCheck },
    ...(user.role === "Admin" ? [{ name: t("nav.dashboard"), href: "/dashboard", icon: LayoutGrid }] : []),
    { name: t("nav.history"), href: "/history", icon: History },
    { name: t("nav.sql"), href: "/sql", icon: Code2 },
  ];

  const dataNavItems = [
    { name: t("nav.dataSources"), href: "/data-sources", icon: Database },
    { name: t("nav.settings"), href: "/settings", icon: Settings },
  ];

  return (
    <aside className={cn(
      "sticky top-0 z-20 flex h-screen shrink-0 flex-col border-r border-line bg-surface p-3 transition-[width] duration-300 ease-in-out md:p-3.5",
      collapsed ? "w-[66px] md:px-2" : "w-[66px] md:w-[238px]",
    )}>
      {/* Brand Header */}
      <div className={cn(
        "flex items-center py-2 md:pb-5",
        collapsed ? "justify-center" : "gap-2.5 px-1.5 md:px-2.5",
      )}>
        {collapsed ? (
          <button
            type="button"
            aria-label={t("nav.expandSidebar")}
            aria-expanded={false}
            aria-controls="app-sidebar-navigation"
            onClick={toggleSidebar}
            className="group relative grid size-[34px] shrink-0 place-items-center rounded-[11px] bg-gradient-to-br from-[#7777f5] to-[#4b4bc5] text-white shadow-[0_5px_14px_rgba(82,82,210,0.23)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
          >
            <Layers aria-hidden className="size-5 transition-opacity group-hover:opacity-0 group-focus-visible:opacity-0" />
            <PanelLeftOpen aria-hidden className="absolute size-4 opacity-0 transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100" />
            <span aria-hidden className="pointer-events-none absolute left-full top-1/2 z-50 ml-3 -translate-y-1/2 whitespace-nowrap rounded-lg border border-line bg-surface px-3 py-1.5 text-[11px] font-semibold text-foreground opacity-0 shadow-panel transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100">
              {t("nav.expandSidebar")}
            </span>
          </button>
        ) : (
          <>
            <div className="grid size-[34px] shrink-0 place-items-center rounded-[11px] bg-gradient-to-br from-[#7777f5] to-[#4b4bc5] text-white shadow-[0_5px_14px_rgba(82,82,210,0.23)]">
              <Layers aria-hidden className="size-5" />
            </div>
            <div className="hidden min-w-0 flex-1 leading-none md:block">
              <div className="truncate text-[15px] font-bold tracking-tight text-foreground">QueryPilot</div>
              <div className="mt-1 truncate text-[10px] font-semibold uppercase tracking-wider text-muted">AI data workspace</div>
            </div>
            <button
              type="button"
              aria-label={t("nav.collapseSidebar")}
              aria-expanded={true}
              aria-controls="app-sidebar-navigation"
              onClick={toggleSidebar}
              className="group relative ml-auto hidden size-8 shrink-0 place-items-center rounded-lg text-muted transition-colors hover:bg-surface-2 hover:text-foreground focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary md:grid"
            >
              <PanelLeftClose aria-hidden className="size-4" />
              <span aria-hidden className="pointer-events-none absolute right-0 top-full z-50 mt-2 whitespace-nowrap rounded-lg border border-line bg-surface px-3 py-1.5 text-[11px] font-semibold text-foreground opacity-0 shadow-panel transition-opacity group-hover:opacity-100 group-focus-visible:opacity-100">
                {t("nav.collapseSidebar")}
              </span>
            </button>
          </>
        )}
      </div>

      {/* Database Switcher Widget */}
      <div className="mt-1">
        <DatabaseSwitcher compact={collapsed} />
      </div>

      {/* Navigation Links */}
      <div id="app-sidebar-navigation" className="flex-1 space-y-4 overflow-y-auto pt-2">
        <div>
          <div className={cn(
            "text-faint px-3 pb-2 text-[10px] font-bold uppercase tracking-wider",
            collapsed ? "hidden" : "hidden md:block",
          )}>
            {t("nav.workspace")}
          </div>
          <nav className="grid gap-1" aria-label="Workspace navigation">
            {workspaceNavItems.map((item) => {
              const isActive =
                pathname === item.href ||
                (item.href !== "/workspace" && pathname.startsWith(`${item.href}/`));
              const Icon = item.icon;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  aria-current={isActive ? "page" : undefined}
                  className={cn(
                    "flex items-center gap-3 rounded-lg py-2.5 text-xs font-semibold transition-colors duration-150 justify-center focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 motion-reduce:transition-none",
                    collapsed ? "md:px-2" : "md:justify-start md:px-3",
                    isActive
                      ? "bg-primary-soft text-primary font-bold shadow-sm"
                      : "text-muted hover:bg-surface-2 hover:text-foreground"
                  )}
                  title={item.name}
                >
                  <Icon className="w-4 h-4 shrink-0" aria-hidden="true" />
                  <span className={collapsed ? "sr-only" : "hidden md:inline truncate"}>{item.name}</span>
                </Link>
              );
            })}
          </nav>
        </div>

        <div>
          <div className={cn(
            "text-faint px-3 pb-2 pt-2 text-[10px] font-bold uppercase tracking-wider",
            collapsed ? "hidden" : "hidden md:block",
          )}>
            {t("nav.dataSection")}
          </div>
          <nav className="grid gap-1" aria-label="Data navigation">
            {dataNavItems.map((item) => {
              const isActive = pathname === item.href;
              const Icon = item.icon;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  className={cn(
                    "flex items-center gap-3 rounded-lg py-2.5 text-xs font-semibold transition-colors duration-150 justify-center",
                    collapsed ? "md:px-2" : "md:justify-start md:px-3",
                    isActive
                      ? "bg-primary-soft text-primary font-bold shadow-sm"
                      : "text-muted hover:bg-surface-2 hover:text-foreground"
                  )}
                  title={item.name}
                >
                  <Icon className="w-4 h-4 shrink-0" />
                  <span className={collapsed ? "sr-only" : "hidden md:inline truncate"}>{item.name}</span>
                </Link>
              );
            })}
          </nav>
        </div>
      </div>

      {/* Help Card (Desktop only) */}
      {!collapsed && (
        <div className="my-3 hidden rounded-xl border border-line bg-surface-2 p-3 md:block">
          <div className="mb-2 grid size-7 place-items-center rounded-lg bg-primary-soft text-primary">
            <HelpCircle className="size-4" />
          </div>
          <strong className="block text-[11px] font-bold text-foreground">
            {t("nav.helpCardTitle")}
          </strong>
          <p className="my-1.5 text-[10px] leading-relaxed text-muted">
            {t("nav.helpCardDesc")}
          </p>
          <Link
            href="/data-sources"
            className="inline-flex items-center gap-1 text-[10px] font-bold text-primary hover:underline"
          >
            {t("nav.docs")} →
          </Link>
        </div>
      )}

      {/* Profile Section */}
      <SidebarProfile collapsed={collapsed} />
    </aside>
  );
}

function SidebarProfile({ collapsed }: { collapsed: boolean }) {
  const { user, logout } = useAuth();
  const { t } = useLanguage();
  const router = useRouter();
  const [profileOpen, setProfileOpen] = useState(false);

  const initials = user.name
    .split(" ")
    .map((n) => n[0])
    .join("")
    .substring(0, 2)
    .toUpperCase();

  const handleSignOut = () => {
    logout();
    setProfileOpen(false);
    router.push("/login");
  };

  const toggleProfile = () => setProfileOpen((open) => !open);

  return (
    <div className={cn(
      "relative flex items-center gap-2 border-t border-line pt-3",
      collapsed ? "justify-center" : "justify-center md:justify-start",
    )}>
      <button
        type="button"
        onClick={toggleProfile}
        className={cn(
          "group flex items-center rounded-lg text-left transition-colors hover:bg-surface-2 focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary",
          collapsed
            ? "size-[34px] justify-center"
            : "size-[34px] justify-center md:h-auto md:w-full md:justify-start md:gap-2 md:p-1",
        )}
        aria-label={`${t("nav.accountMenu")} — ${user.name} — Role: ${user.role}`}
        aria-expanded={profileOpen}
        aria-controls="app-sidebar-profile-menu"
        title={user.name}
      >
        <span className="grid size-[31px] shrink-0 place-items-center rounded-full bg-[#dcdcff] text-[10px] font-bold text-[#4242a9]">
          {initials}
        </span>
        {!collapsed && (
          <>
            <span className="hidden min-w-0 flex-1 leading-tight md:block">
              <span className="block truncate text-[11px] font-bold text-foreground">{user.name}</span>
              <span className="block truncate text-[10px] text-muted">Role: {user.role}</span>
            </span>
            <MoreHorizontal
              aria-hidden="true"
              className="ml-auto hidden h-4 w-4 shrink-0 text-muted transition-colors group-hover:text-foreground md:block"
            />
          </>
        )}
      </button>

      {/* Profile Dropdown */}
      {profileOpen && (
        <div id="app-sidebar-profile-menu" className="absolute bottom-12 left-0 z-30 w-48 animate-in fade-in zoom-in-95 rounded-lg border border-line bg-surface p-1.5 shadow-panel">
          <div className="px-2.5 py-1.5 border-b border-line mb-1">
            <div className="text-[11px] font-bold truncate">{user.email}</div>
            <div className="text-[9px] text-muted">Role: {user.role}</div>
          </div>
          <Link
            href="/settings"
            onClick={() => setProfileOpen(false)}
            className="w-full text-left px-2.5 py-1.5 text-xs rounded hover:bg-surface-2 text-foreground block"
          >
            {t("nav.preferences")}
          </Link>
          <button
            type="button"
            onClick={handleSignOut}
            className="w-full text-left px-2.5 py-1.5 text-xs rounded hover:bg-surface-2 text-rose"
          >
            {t("nav.signOut")}
          </button>
        </div>
      )}
    </div>
  );
}
