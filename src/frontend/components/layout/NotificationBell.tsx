"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import Link from "next/link";
import { Bell, Circle } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { useLanguage } from "@/context/LanguageContext";
import { fetchNotifications, markNotificationsRead, NotificationInbox } from "@/lib/api-client";

export function NotificationBell({ onOpenConversation }: { onOpenConversation?: (id: string) => void }) {
  const { isAuthenticated } = useAuth();
  const { locale, t } = useLanguage();
  const [open, setOpen] = useState(false);
  const [inbox, setInbox] = useState<NotificationInbox>();
  const [loadError, setLoadError] = useState(false);
  const [markError, setMarkError] = useState(false);
  const [marking, setMarking] = useState(false);
  const request = useRef<AbortController>();
  const container = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);

  const refresh = useCallback(async () => {
    request.current?.abort();
    const controller = new AbortController();
    request.current = controller;
    setLoadError(false);
    try {
      const next = await fetchNotifications(controller.signal);
      if (!controller.signal.aborted) setInbox(next);
    } catch {
      if (!controller.signal.aborted) setLoadError(true);
    }
  }, []);

  useEffect(() => {
    if (!isAuthenticated) return;
    void refresh();
    const timer = window.setInterval(() => {
      if (!document.hidden) void refresh();
    }, 30_000);
    return () => {
      window.clearInterval(timer);
      request.current?.abort();
    };
  }, [isAuthenticated, refresh]);

  useEffect(() => {
    if (!open) return;
    const onPointerDown = (event: PointerEvent) => {
      if (!container.current?.contains(event.target as Node)) setOpen(false);
    };
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setOpen(false);
        trigger.current?.focus();
      }
    };
    document.addEventListener("pointerdown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("pointerdown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [open]);

  async function markAll() {
    const latestId = inbox?.items[0]?.id;
    if (!latestId) return;
    setMarking(true);
    setMarkError(false);
    try {
      await markNotificationsRead(latestId);
      if (container.current) await refresh();
    } catch {
      setMarkError(true);
    } finally {
      setMarking(false);
    }
  }

  const unread = inbox?.unread ?? 0;
  const dateTime = new Intl.DateTimeFormat(locale, { dateStyle: "short", timeStyle: "short" });

  return (
    <div ref={container} className="shrink-0 sm:relative">
      <button ref={trigger} type="button" aria-expanded={open} aria-controls="notification-inbox"
        aria-label={`${t("nav.notifications")}${unread ? ` (${unread} ${t("notifications.unread")})` : ""}`}
        title={t("nav.notifications")}
        className="relative grid size-9 place-items-center rounded-lg text-muted hover:bg-surface-2 hover:text-foreground"
        onClick={() => { if (!open) void refresh(); setOpen(!open); }}>
        <Bell className="size-4" aria-hidden />
        {unread > 0 && <span aria-hidden className="absolute right-0 top-0 min-w-4 rounded-full bg-primary px-0.5 text-center text-[9px] font-bold leading-4 text-white">{unread > 99 ? "99+" : unread}</span>}
      </button>
      {open && (
        <section id="notification-inbox" aria-label={t("nav.notifications")}
          className="absolute inset-x-3 top-full mt-2 rounded-xl border border-line bg-surface text-foreground shadow-panel sm:inset-x-auto sm:right-0 sm:w-80">
          <div className="flex items-center justify-between gap-2 border-b border-line px-4 py-3">
            <h2 className="text-sm font-bold">{t("nav.notifications")}</h2>
            {unread > 0 && <button type="button" disabled={marking} onClick={markAll} className="text-xs font-semibold text-primary hover:underline disabled:opacity-60">{t("notifications.markRead")}</button>}
          </div>
          {(loadError || markError) && <p role="alert" className="px-4 py-3 text-xs text-rose">{t(loadError ? "notifications.loadError" : "notifications.markError")}</p>}
          {!inbox && !loadError && <p role="status" className="p-4 text-xs text-muted">{t("notifications.loading")}</p>}
          {inbox && inbox.items.length === 0 && !loadError && <p className="p-4 text-xs text-muted">{t("notifications.empty")}</p>}
          <ul className="max-h-[55vh] divide-y divide-line overflow-y-auto">
            {inbox?.items.map((item) => (
              <li key={item.id} className={`flex items-start gap-2.5 px-4 py-3 ${item.read ? "" : "bg-primary-soft/40"}`}>
                <Circle aria-label={item.read ? undefined : t("notifications.unread")} className={`mt-1 size-2 shrink-0 ${item.read ? "invisible" : "fill-primary text-primary"}`} />
                <div className="min-w-0 flex-1">
                  <p className="text-xs font-semibold">{t(`notifications.kind.${item.kind}`, t("notifications.activity"))}</p>
                  <time dateTime={item.created_at} className="mt-0.5 block text-[11px] text-muted">{dateTime.format(new Date(item.created_at))}</time>
                </div>
                {item.conversation_id && (onOpenConversation ? (
                  <button type="button" className="text-xs text-primary hover:underline" onClick={() => {
                    setOpen(false);
                    onOpenConversation(item.conversation_id!);
                  }}>{t("notifications.open")}</button>
                ) : (
                  <Link href={`/workspace?conversation=${encodeURIComponent(item.conversation_id)}`} className="text-xs text-primary hover:underline">{t("notifications.open")}</Link>
                ))}
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
