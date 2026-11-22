"use client";

import React, { useEffect, useMemo, useState } from "react";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { DailyActivity } from "@/lib/api-client";
import { useLanguage } from "@/context/LanguageContext";

interface ActivityChartProps {
  activity: DailyActivity[];
  locale: string;
}

export function ActivityChart({ activity, locale }: ActivityChartProps) {
  const { t } = useLanguage();
  const [isMounted, setIsMounted] = useState(false);

  useEffect(() => setIsMounted(true), []);

  const chartData = useMemo(
    () =>
      activity.map((item) => ({
        ...item,
        label: new Intl.DateTimeFormat(locale, {
          weekday: "short",
          timeZone: "UTC",
        }).format(new Date(`${item.date}T00:00:00Z`)),
      })),
    [activity, locale],
  );

  if (!isMounted) {
    return (
      <div
        data-testid="activity-chart-container"
        className="flex h-56 items-center justify-center rounded-lg border border-line bg-surface-2/40 text-xs text-muted"
      >
        {t("dashboard.loading")}
      </div>
    );
  }

  return (
    <div data-testid="activity-chart-container" className="h-56 w-full">
      <ResponsiveContainer width="100%" height="100%" minHeight={220}>
        <BarChart data={chartData} margin={{ top: 12, right: 12, left: -20, bottom: 4 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" vertical={false} />
          <XAxis dataKey="label" tick={{ fontSize: 11, fill: "var(--muted)" }} axisLine={{ stroke: "var(--line)" }} tickLine={false} />
          <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: "var(--muted)" }} axisLine={false} tickLine={false} />
          <Tooltip
            cursor={{ fill: "rgba(91, 91, 214, 0.06)" }}
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              const item = payload[0].payload as DailyActivity & { label: string };
              return (
                <div className="rounded-lg border border-line bg-surface p-2.5 text-xs shadow-card">
                  <p className="mb-1 font-bold text-foreground">{item.label}</p>
                  <p className="font-mono tabular-nums text-primary">
                    {t("dashboard.eventCount")}: <strong>{item.count}</strong>
                  </p>
                  <p className="text-[11px] text-emerald">
                    {t("dashboard.successCount")}: {item.success}
                  </p>
                </div>
              );
            }}
          />
          <Bar dataKey="count" fill="var(--primary)" radius={[4, 4, 0, 0]} maxBarSize={32} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
