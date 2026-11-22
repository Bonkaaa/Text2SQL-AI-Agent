"use client";

import React, { useEffect, useRef, useState } from "react";
import { CheckCircle2, Gauge, MessageCircleQuestion, TriangleAlert, X } from "lucide-react";
import { useLanguage } from "@/context/LanguageContext";
import { WorkspaceNotification } from "@/hooks/useWorkspace";

interface WorkspaceNotificationsProps {
  notifications: WorkspaceNotification[];
  onDismiss: (id: string) => void;
  onOpen: (notification: WorkspaceNotification) => void | Promise<void>;
}

const notificationContent = {
  result: { label: "workspace.notificationResult", Icon: CheckCircle2, color: "text-emerald" },
  clarification: { label: "workspace.notificationClarification", Icon: MessageCircleQuestion, color: "text-primary" },
  approval: { label: "workspace.notificationApproval", Icon: Gauge, color: "text-amber" },
  error: { label: "workspace.notificationError", Icon: TriangleAlert, color: "text-rose" },
} as const;

function NotificationToast({
  notification,
  title,
  onDismiss,
  onOpen,
}: {
  notification: WorkspaceNotification;
  title: string;
  onDismiss: (id: string) => void;
  onOpen: (notification: WorkspaceNotification) => void | Promise<void>;
}) {
  const { t } = useLanguage();
  const [paused, setPaused] = useState(false);
  const hovered = useRef(false);
  const focused = useRef(false);
  const remaining = useRef(10_000);
  const startedAt = useRef(0);
  const dismissRef = useRef(onDismiss);
  dismissRef.current = onDismiss;

  useEffect(() => {
    if (paused) return;
    startedAt.current = Date.now();
    const timer = window.setTimeout(() => dismissRef.current(notification.id), remaining.current);
    return () => {
      window.clearTimeout(timer);
      remaining.current = Math.max(0, remaining.current - (Date.now() - startedAt.current));
    };
  }, [notification.id, paused]);

  const content = notificationContent[notification.kind];
  const Icon = content.Icon;
  return (
    <div
      role="group"
      aria-label={`${t(content.label)} · ${title}`}
      onMouseEnter={() => { hovered.current = true; setPaused(true); }}
      onMouseLeave={() => { hovered.current = false; setPaused(focused.current); }}
      onFocusCapture={() => { focused.current = true; setPaused(true); }}
      onBlurCapture={(event) => {
        if (!event.currentTarget.contains(event.relatedTarget as Node | null)) {
          focused.current = false;
          setPaused(hovered.current);
        }
      }}
      className="rounded-lg border border-line bg-surface p-3 text-foreground shadow-panel"
    >
      <div className="flex items-start gap-2.5">
        <Icon aria-hidden className={`mt-0.5 size-4 shrink-0 ${content.color}`} />
        <div className="min-w-0 flex-1">
          <p className="text-sm font-semibold">{t(content.label)}</p>
          <p className="mt-0.5 truncate text-xs text-muted" title={title}>{title}</p>
          <button
            type="button"
            onClick={() => void onOpen(notification)}
            className="mt-2 min-h-9 rounded-md px-2 text-xs font-semibold text-primary hover:bg-primary-soft focus-visible:outline"
          >
            {t("workspace.notificationOpen")}
          </button>
        </div>
        <button
          type="button"
          aria-label={t("workspace.notificationDismiss")}
          onClick={() => onDismiss(notification.id)}
          className="grid size-8 shrink-0 place-items-center rounded-md text-muted hover:bg-surface-2 hover:text-foreground focus-visible:outline"
        >
          <X aria-hidden className="size-4" />
        </button>
      </div>
    </div>
  );
}

export function WorkspaceNotifications({ notifications, onDismiss, onOpen }: WorkspaceNotificationsProps) {
  const { t } = useLanguage();
  return (
    <div
      aria-live="polite"
      aria-relevant="additions"
      className="fixed right-4 top-[4.5rem] z-50 flex max-h-[55vh] w-[min(22rem,calc(100vw-2rem))] flex-col gap-2 overflow-y-auto sm:right-6"
    >
      {notifications.map((notification) => <NotificationToast
        key={notification.id}
        notification={notification}
        title={t("workspace.notificationConversation")}
        onDismiss={onDismiss}
        onOpen={onOpen}
      />)}
    </div>
  );
}
