"use client";

import { Database } from "lucide-react";
import { useLanguage } from "@/context/LanguageContext";

interface DataSourceCardProps {
  tableCount?: number;
  columnCount?: number;
  status?: "connected" | "disconnected" | "syncing";
}

export function DataSourceCard({
  tableCount = 0,
  columnCount = 0,
  status,
}: DataSourceCardProps) {
  const { t } = useLanguage();
  const statusLabel = status === "connected"
    ? t("nav.dbConnected")
    : status === "syncing"
      ? t("sources.syncing")
      : t("sources.disconnected");

  return (
    <section className="space-y-3 rounded-xl border border-line bg-surface p-4 shadow-card">
      <div className="flex flex-wrap items-center gap-3">
        <div className="grid size-9 place-items-center rounded-lg bg-primary-soft text-primary">
          <Database aria-hidden className="size-5" />
        </div>
        <div>
          <div className="flex items-center gap-2">
            <h2 className="text-sm font-bold text-foreground">{t("sources.dataSourceName")}</h2>
            <span className="inline-flex items-center gap-1 rounded-full border border-line px-2 py-0.5 text-[10px] font-bold text-muted">
              <span className={`size-1.5 rounded-full ${status === "connected" ? "animate-pulse bg-emerald" : status === "syncing" ? "animate-pulse bg-amber" : "bg-rose"}`} />
              {statusLabel}
            </span>
          </div>
          <p className="text-[11px] text-muted">{t("sources.cardSubtitle")}</p>
        </div>
        <span className="ml-auto text-[10px] font-semibold text-primary">{t("sources.schemaLive")}</span>
      </div>

      <div className="grid grid-cols-2 gap-2 border-t border-line/60 pt-3 sm:grid-cols-4">
        {[
          [t("sources.totalTables"), tableCount],
          [t("sources.columnCount"), columnCount],
          [t("sources.salesChannels"), "TPC-H"],
          [t("sources.sqlEngine"), "DuckDB"],
        ].map(([label, value]) => (
          <div key={label} className="rounded-lg border border-line bg-surface-2 p-2">
            <span className="block text-[10px] font-semibold text-muted">{label}</span>
            <strong className="font-mono text-base font-extrabold tabular-nums text-foreground">{value}</strong>
          </div>
        ))}
      </div>
    </section>
  );
}
