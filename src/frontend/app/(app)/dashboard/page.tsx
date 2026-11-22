"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  Activity,
  CheckCircle2,
  Clock3,
  Database,
  RefreshCw,
  ShieldAlert,
  Users,
  Waypoints,
} from "lucide-react";
import { ActivityChart } from "@/components/dashboard/ActivityChart";
import { useAuth } from "@/context/AuthContext";
import { useLanguage } from "@/context/LanguageContext";
import { DashboardStats, fetchDashboardStats } from "@/lib/api-client";

function formatBytes(value: number, locale: string): string {
  if (value >= 1024 ** 3) return `${(value / 1024 ** 3).toFixed(1)} GB`;
  if (value >= 1024 ** 2) return `${(value / 1024 ** 2).toFixed(1)} MB`;
  if (value >= 1024) return `${(value / 1024).toFixed(1)} KB`;
  return new Intl.NumberFormat(locale).format(value) + " B";
}

export default function DashboardPage() {
  const router = useRouter();
  const { user } = useAuth();
  const { t, locale } = useLanguage();
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(false);

  const load = useCallback(async (signal?: AbortSignal) => {
    setLoading(true);
    setError(false);
    try {
      const result = await fetchDashboardStats(signal);
      if (!signal?.aborted) setStats(result);
    } catch {
      if (!signal?.aborted) setError(true);
    } finally {
      if (!signal?.aborted) setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (user.role !== "Admin") {
      router.replace("/workspace");
      return;
    }
    const controller = new AbortController();
    void load(controller.signal);
    return () => controller.abort();
  }, [load, router, user.role]);

  if (user.role !== "Admin") {
    return <p role="status" className="text-sm text-muted">{t("dashboard.adminOnly")}</p>;
  }

  const metrics = stats ? [
    { id: "total-events", label: t("dashboard.kpiTotalQueries"), value: new Intl.NumberFormat(locale).format(stats.total_queries), note: t("dashboard.liveTelemetry"), Icon: Activity, style: "bg-primary-soft text-primary" },
    { id: "success-rate", label: t("dashboard.kpiSuccessRate"), value: stats.success_rate === null ? "—" : `${stats.success_rate.toFixed(1)}%`, note: t("dashboard.astValidated"), Icon: CheckCircle2, style: "bg-emerald-soft text-emerald" },
    { id: "average-time", label: t("dashboard.kpiAvgLatency"), value: stats.avg_execution_time_ms === null ? "—" : `${Math.round(stats.avg_execution_time_ms)} ms`, note: t("dashboard.olapSpeed"), Icon: Clock3, style: "bg-primary-soft text-primary" },
    { id: "bytes-scanned", label: t("dashboard.kpiSavedInsights"), value: formatBytes(stats.bytes_scanned, locale), note: t("dashboard.pinnedQueries"), Icon: Database, style: "bg-amber-soft text-amber" },
    { id: "pending-approvals", label: t("dashboard.pendingApprovals"), value: new Intl.NumberFormat(locale).format(stats.pending_approvals), note: t("dashboard.pendingApprovals"), Icon: ShieldAlert, style: "bg-amber-soft text-amber" },
    { id: "accounts", label: t("dashboard.accounts"), value: new Intl.NumberFormat(locale).format(stats.total_accounts), note: t("dashboard.accounts"), Icon: Users, style: "bg-primary-soft text-primary" },
    { id: "conversations", label: t("dashboard.conversations"), value: new Intl.NumberFormat(locale).format(stats.total_conversations), note: t("dashboard.conversations"), Icon: Waypoints, style: "bg-primary-soft text-primary" },
  ] : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
        <div>
          <div className="mb-1.5 text-[10px] font-extrabold uppercase tracking-widest text-primary">
            {t("dashboard.eyebrow")}
          </div>
          <h1 className="text-2xl font-extrabold tracking-tight text-foreground md:text-3xl">
            {t("dashboard.title")}
          </h1>
          <p className="mt-1 max-w-2xl text-xs leading-relaxed text-muted md:text-sm">
            {t("dashboard.description")}
          </p>
        </div>
        <button type="button" onClick={() => void load()} disabled={loading}
          className="inline-flex items-center gap-2 self-start rounded-lg border border-line bg-surface px-3.5 py-2 text-xs font-bold text-foreground shadow-sm hover:bg-surface-2 disabled:opacity-50">
          <RefreshCw aria-hidden className={`size-4 ${loading ? "animate-spin" : ""}`} />
          {t("dashboard.refresh")}
        </button>
      </div>

      {error && (
        <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-rose/30 bg-rose/5 px-4 py-3 text-xs text-rose">
          <span>{t("dashboard.loadError")}</span>
          <button type="button" onClick={() => void load()} className="font-bold underline">{t("dashboard.refresh")}</button>
        </div>
      )}

      {!stats && loading && <p role="status" className="text-xs text-muted">{t("dashboard.loading")}</p>}

      {stats && (
        <>
          <section aria-label={t("dashboard.title")} className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {metrics.map(({ id, label, value, note, Icon, style }) => (
              <article key={label} className="rounded-xl border border-line bg-surface p-4 shadow-panel">
                <div className="flex items-center justify-between gap-2 text-xs font-semibold text-muted">
                  <span>{label}</span>
                  <span className={`grid size-8 place-items-center rounded-lg ${style}`}><Icon aria-hidden className="size-4" /></span>
                </div>
                <p data-testid={`kpi-${id}`} className="mt-3 font-mono text-2xl font-extrabold tabular-nums text-foreground">{value}</p>
                <p className="mt-1.5 text-[10px] text-muted">{note}</p>
              </article>
            ))}
          </section>

          <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
            <section className="space-y-4 rounded-xl border border-line bg-surface p-4 shadow-panel md:p-5 xl:col-span-8">
              <div>
                <h2 className="text-xs font-bold text-foreground">{t("dashboard.activityTitle")}</h2>
                <p className="text-[10px] text-muted">{t("dashboard.activitySubtitle")}</p>
              </div>
              <ActivityChart activity={stats.activity} locale={locale} />
            </section>
            <section className="space-y-4 rounded-xl border border-line bg-surface p-4 shadow-panel md:p-5 xl:col-span-4">
              <div>
                <h2 className="text-xs font-bold text-foreground">{t("dashboard.statusCounts")}</h2>
                <p className="text-[10px] text-muted">{t("dashboard.statusDescription")}</p>
              </div>
              {Object.keys(stats.statuses).length === 0 ? (
                <p className="rounded-lg bg-surface-2 p-4 text-center text-xs text-muted">{t("dashboard.noEvents")}</p>
              ) : (
                <ul className="divide-y divide-line">
                  {Object.entries(stats.statuses).sort((a, b) => b[1] - a[1]).map(([status, count]) => (
                    <li key={status} className="flex items-center justify-between gap-3 py-2.5 text-xs">
                      <span className="font-medium text-foreground">{status.replace(/_/g, " ")}</span>
                      <span className="font-mono tabular-nums text-muted">{new Intl.NumberFormat(locale).format(count)}</span>
                    </li>
                  ))}
                </ul>
              )}
              <p className="border-t border-line pt-3 text-[10px] leading-relaxed text-muted">
                {t("dashboard.auditEventNote")}
              </p>
            </section>
          </div>
        </>
      )}
    </div>
  );
}
