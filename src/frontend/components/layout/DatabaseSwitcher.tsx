"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Check, Database, Loader2, RefreshCw, X } from "lucide-react";
import { useLanguage } from "@/context/LanguageContext";
import { fetchWarehouseStatus, reconnectWarehouse } from "@/lib/api-client";

type ConnectionState = "checking" | "connected" | "disconnected" | "unknown";

export function DatabaseSwitcher({ compact = false }: { compact?: boolean }) {
  const { t } = useLanguage();
  const [state, setState] = useState<ConnectionState>("checking");
  const [checkedAt, setCheckedAt] = useState<string | null>(null);
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);

  const checkStatus = useCallback(async () => {
    setState("checking");
    try {
      const status = await fetchWarehouseStatus();
      setState(status.status);
      setCheckedAt(status.checked_at);
    } catch {
      setState("unknown");
    }
  }, []);

  useEffect(() => {
    void checkStatus();
  }, [checkStatus]);

  const reconnect = async () => {
    setBusy(true);
    try {
      const status = await reconnectWarehouse();
      setState(status.status);
      setCheckedAt(status.checked_at);
    } catch {
      setState("unknown");
    } finally {
      setBusy(false);
    }
  };

  const statusLabel = state === "checking" ? t("warehouse.checking")
    : state === "connected" ? t("warehouse.connected")
    : state === "disconnected" ? t("warehouse.disconnected")
    : t("warehouse.unknown");
  const dotColor = state === "connected" ? "bg-emerald"
    : state === "disconnected" ? "bg-rose"
    : state === "checking" ? "bg-muted animate-pulse"
    : "bg-amber";

  return (
    <div className="relative mx-1 mb-5 w-[calc(100%-8px)] max-w-full">
      <button
        type="button"
        aria-expanded={open}
        aria-label={`${t("nav.tpchSource")}: ${statusLabel}`}
        onClick={() => setOpen((value) => !value)}
        className={compact
          ? "relative mx-auto flex size-[34px] items-center justify-center rounded-xl border border-line bg-surface-2 p-0 text-left text-foreground hover:border-line-strong"
          : "relative mx-auto flex size-[34px] items-center justify-center rounded-xl border border-line bg-surface-2 p-0 text-left text-foreground hover:border-line-strong md:mx-0 md:h-auto md:w-full md:justify-start md:gap-2.5 md:p-2.5"}
      >
        <span className="grid size-[30px] shrink-0 place-items-center rounded-lg border border-line bg-surface text-primary shadow-sm">
          <Database className="size-4" />
        </span>
        {!compact && <span className="hidden min-w-0 flex-1 md:block">
          <strong className="block truncate text-[11px] font-bold leading-tight">
            {t("nav.tpchSource")}
          </strong>
          <span className="mt-0.5 flex items-center gap-1.5 truncate text-[10px] text-muted">
            <span aria-hidden className={`size-1.5 shrink-0 rounded-full ${dotColor}`} />
            <span>DuckDB · {statusLabel}</span>
          </span>
        </span>}
        <span
          aria-hidden
          className={`absolute right-0.5 top-0.5 size-2 rounded-full ring-2 ring-surface ${compact ? "" : "md:hidden"} ${dotColor}`}
        />
      </button>

      {open && (
        <div className="absolute left-0 top-full z-50 mt-2 w-64 rounded-xl border border-line bg-surface p-3 text-foreground shadow-card">
          <div className="flex items-start gap-2">
            {state === "connected" ? <Check aria-hidden className="mt-0.5 size-4 text-emerald" />
              : state === "disconnected" ? <X aria-hidden className="mt-0.5 size-4 text-rose" />
              : <Database aria-hidden className="mt-0.5 size-4 text-muted" />}
            <div className="min-w-0 flex-1">
              <p className="text-xs font-bold">DuckDB · {statusLabel}</p>
              <p className="mt-1 text-[11px] leading-relaxed text-muted">
                {state === "connected" ? t("warehouse.readyMessage")
                  : state === "unknown" ? t("warehouse.unknownMessage")
                  : state === "checking" ? t("warehouse.checking")
                  : t("warehouse.disconnectedMessage")}
              </p>
              {checkedAt && <p className="mt-1 text-[10px] text-faint">{t("warehouse.lastChecked")}: {new Date(checkedAt).toLocaleTimeString()}</p>}
            </div>
          </div>
          <button
            type="button"
            disabled={busy || state === "checking"}
            onClick={() => state === "unknown" ? void checkStatus() : void reconnect()}
            className="mt-3 flex w-full items-center justify-center gap-2 rounded-lg bg-primary px-3 py-2 text-xs font-bold text-white hover:bg-primary-strong disabled:opacity-50"
          >
            {busy || state === "checking" ? <Loader2 aria-hidden className="size-3.5 animate-spin" />
              : <RefreshCw aria-hidden className="size-3.5" />}
            {busy ? t("warehouse.reconnecting")
              : state === "unknown" ? t("warehouse.checkAgain")
              : t("warehouse.reconnect")}
          </button>
        </div>
      )}
    </div>
  );
}
