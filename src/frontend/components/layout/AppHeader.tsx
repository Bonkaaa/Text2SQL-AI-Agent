"use client";

import { ReactNode } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Database, LayoutGrid, LogOut, Settings } from "lucide-react";
import { LanguageSwitcher } from "./LanguageSwitcher";
import { NotificationBell } from "./NotificationBell";
import { useAuth } from "@/context/AuthContext";
import { useLanguage } from "@/context/LanguageContext";

const links = [
  { href: "/dashboard", label: "nav.dashboard", Icon: LayoutGrid, adminOnly: true },
  { href: "/data-sources", label: "nav.dataSources", Icon: Database },
  { href: "/settings", label: "nav.settings", Icon: Settings },
] as const;

const titles: Record<string, string> = {
  "/overview": "nav.overview",
  "/analyses": "nav.analyses",
  "/dashboard": "nav.dashboard",
  "/data-sources": "nav.dataSources",
  "/settings": "nav.settings",
  "/history": "nav.history",
  "/sql": "nav.sql",
};

function resolveHeaderTitleKey(pathname: string): string {
  if (titles[pathname]) return titles[pathname];
  if (pathname.startsWith("/analyses/")) return "nav.analyses";
  return "nav.workspace";
}

export function AppHeader({ chat = false, leading, onOpenConversation }: {
  chat?: boolean;
  leading?: ReactNode;
  onOpenConversation?: (id: string) => void;
} = {}) {
  const { user, logout } = useAuth();
  const pathname = usePathname();
  const { t } = useLanguage();

  return (
    <header className={chat
      ? "relative z-[60] flex min-h-14 shrink-0 items-center gap-1 border-b border-line bg-surface px-2 sm:gap-2 sm:px-4"
      : "sticky top-0 z-10 flex h-16 shrink-0 items-center gap-2 border-b border-line bg-surface px-3 md:px-8"}>
      {leading}
      <div className="mr-auto flex min-w-0 items-center gap-2">
        {chat ? <strong className="text-sm sm:text-base">QueryPilot</strong> : (
          <>
            <Link href="/workspace" className="text-xs font-semibold text-muted hover:text-primary">QueryPilot</Link>
            <span aria-hidden className="text-faint">›</span>
            <strong className="truncate text-xs">{t(resolveHeaderTitleKey(pathname))}</strong>
          </>
        )}
      </div>
      {chat && links.map(({ href, label, Icon, ...item }) => {
        if ("adminOnly" in item && user.role !== "Admin") return null;
        return (
          <Link key={href} href={href} aria-label={t(label)} title={t(label)}
            className="flex h-9 shrink-0 items-center justify-center gap-1.5 rounded-lg px-2 text-xs font-semibold text-muted hover:bg-surface-2 hover:text-foreground">
            <Icon className="size-4" aria-hidden /><span className="hidden lg:inline">{t(label)}</span>
          </Link>
        );
      })}
      <NotificationBell onOpenConversation={onOpenConversation} />
      <LanguageSwitcher />
      {chat && <button type="button" onClick={logout} aria-label={t("workspace.signOut")} title={t("workspace.signOut")}
        className="flex h-9 shrink-0 items-center gap-1.5 rounded-lg px-2 text-xs text-muted hover:bg-surface-2 hover:text-foreground">
        <LogOut aria-hidden className="size-4 sm:hidden" /><span className="hidden sm:inline">{t("workspace.signOut")}</span>
      </button>}
    </header>
  );
}
