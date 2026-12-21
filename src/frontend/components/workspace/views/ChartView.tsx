"use client";

import React, { useEffect, useLayoutEffect, useState } from "react";
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  AreaChart,
  Area,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from "recharts";
import { BarChart3, LineChart as LineIcon, AreaChart as AreaIcon, PieChart as PieIcon } from "lucide-react";
import { QueryResponse, ChartArtifact, TableArtifact, ColumnTypeMeta } from "@/types/api";
import { formatNumber } from "@/lib/formatters";
import { useLanguage } from "@/context/LanguageContext";

export type ChartKind = "bar" | "line" | "area" | "pie";

export interface ChartViewProps {
  response: QueryResponse;
  artifact?: ChartArtifact;
  disableAnimation?: boolean;
  chartType?: ChartKind | null;
  onChartTypeChange?: (nextType: ChartKind) => void;
}

const CANONICAL_INDEX_KEY = "__qpChartRowIdx";
const MAX_TIME_SERIES_POINTS = 366;
const PALETTE = ["#5B5BD6", "#17845D", "#B87214", "#8B5CF6", "#0E7490", "#DB2777"];
const NON_NUMERIC_COLUMN_TYPES = new Set(["string", "date", "timestamp", "time", "boolean"]);
const useIsomorphicLayoutEffect = typeof window !== "undefined" ? useLayoutEffect : useEffect;

function extractLegacySeriesLabels(series: unknown): Record<string, string> {
  if (!Array.isArray(series)) return {};
  const labels: Record<string, string> = {};
  for (const item of series) {
    if (item && typeof item === "object" && "key" in item) {
      const key = typeof (item as { key?: unknown }).key === "string" ? (item as { key: string }).key : "";
      const rawLabel =
        typeof (item as { label?: unknown }).label === "string"
          ? (item as { label: string }).label
          : typeof (item as { name?: unknown }).name === "string"
          ? (item as { name: string }).name
          : "";
      if (key && rawLabel.trim()) {
        labels[key] = rawLabel.trim();
      }
    }
  }
  return labels;
}

export function formatChartTooltipEntry(
  val: unknown,
  name: unknown,
  item: { dataKey?: unknown; payload?: Record<string, unknown> } | undefined,
  rawRows: Record<string, unknown>[],
  seriesLabels?: Record<string, string>,
  fallbackKey?: string,
  locale: "vi" | "en" = "en"
): [string, string] {
  const payload = item?.payload;
  const rawIdx =
    typeof payload?.[CANONICAL_INDEX_KEY] === "number" ? payload[CANONICAL_INDEX_KEY] : -1;
  const itemDataKey =
    typeof item?.dataKey === "string" && item.dataKey.length > 0 ? item.dataKey : "";
  const resolvedDataKey = fallbackKey
    ? itemDataKey && itemDataKey !== "value"
      ? itemDataKey
      : fallbackKey
    : itemDataKey || (typeof name === "string" ? name : "");
  const rawRow = rawIdx >= 0 && rawIdx < rawRows.length ? rawRows[rawIdx] : null;
  const canonicalVal =
    rawRow && resolvedDataKey && Object.prototype.hasOwnProperty.call(rawRow, resolvedDataKey)
      ? rawRow[resolvedDataKey]
      : undefined;
  const effectiveVal = canonicalVal !== undefined ? canonicalVal : val;

  const formattedVal =
    typeof effectiveVal === "number" || typeof effectiveVal === "string"
      ? formatNumber(effectiveVal, locale)
      : effectiveVal === null || effectiveVal === undefined
      ? ""
      : String(effectiveVal);

  const labelKey = resolvedDataKey || (typeof name === "string" ? name : "");
  const nameStr = typeof name === "string" ? name : "";
  const fallbackSeriesLabel = fallbackKey && seriesLabels?.[fallbackKey];
  const displayLabel =
    fallbackKey && nameStr && nameStr !== resolvedDataKey && fallbackSeriesLabel
      ? `${nameStr} · ${fallbackSeriesLabel}`
      : (labelKey && seriesLabels?.[labelKey]) || nameStr || labelKey;
  return [formattedVal, displayLabel];
}

const TEMPORAL_AXIS_TOKENS = new Set([
  "year",
  "yr",
  "years",
  "nam",
  "period",
  "date",
  "time",
  "month",
  "mo",
  "months",
  "thang",
  "quarter",
  "qtr",
  "quy",
  "day",
  "days",
  "ngay",
  "week",
  "wk",
  "tuan",
  "orderdate",
  "shipdate",
  "commitdate",
  "receiptdate",
]);

function stripTablePrefix(identifier: string): string {
  const trimmed = identifier.trim();
  const dotIdx = trimmed.lastIndexOf(".");
  return (dotIdx >= 0 ? trimmed.slice(dotIdx + 1) : trimmed).toLowerCase();
}

function isTemporalAxisKey(xKey: string): boolean {
  const normalized = stripTablePrefix(xKey);
  if (!normalized) return false;
  if (TEMPORAL_AXIS_TOKENS.has(normalized)) return true;
  const camelSplit = xKey
    .slice(xKey.lastIndexOf(".") + 1)
    .replace(/([a-z0-9])([A-Z])/g, "$1_$2")
    .toLowerCase();
  const tokens = camelSplit.split(/[^a-z0-9]+/).filter(Boolean);
  return tokens.some((tok) => TEMPORAL_AXIS_TOKENS.has(tok));
}

function parseBoundYear(raw: unknown, isExclusiveEnd: boolean): number | null {
  if (typeof raw !== "string") return null;
  const trimmed = raw.trim();
  const m = /^(\d{4})(?:-(\d{2})-(\d{2}))?/.exec(trimmed);
  if (!m) return null;
  const year = Number(m[1]);
  if (!Number.isInteger(year) || year < 1000 || year > 9999) return null;
  if (isExclusiveEnd && m[2] === "01" && m[3] === "01") {
    return year - 1;
  }
  return year;
}

function extractAllowedYearBounds(analysisContext: unknown): [number, number] | null {
  if (!analysisContext || typeof analysisContext !== "object") return null;
  const ctx = analysisContext as Record<string, unknown>;
  const periods = [ctx.period, ctx.baseline, ctx.comparison_period].filter(
    (p): p is Record<string, unknown> => Boolean(p && typeof p === "object")
  );
  let minYear: number | null = null;
  let maxYear: number | null = null;
  for (const period of periods) {
    const startYear = parseBoundYear(period.start, false);
    const endYear =
      parseBoundYear(period.end_exclusive, true) ?? parseBoundYear(period.end, false);
    for (const candidate of [startYear, endYear]) {
      if (candidate === null) continue;
      minYear = minYear === null ? candidate : Math.min(minYear, candidate);
      maxYear = maxYear === null ? candidate : Math.max(maxYear, candidate);
    }
  }
  if (minYear === null || maxYear === null || minYear > maxYear) return null;
  return [minYear, maxYear];
}

export function isConfirmedTemporalAxis(options: {
  xKey: string;
  grain: string | null;
  rows: Record<string, unknown>[];
  dimensions?: string[];
  columnTypes?: Record<string, ColumnTypeMeta> | null;
  analysisContext?: unknown;
}): boolean {
  const { xKey, grain, rows, dimensions = [], columnTypes, analysisContext } = options;
  if (!grain || !xKey || rows.length < 2) return false;

  const normalizedX = stripTablePrefix(xKey);
  if (dimensions.some((dim) => typeof dim === "string" && stripTablePrefix(dim) === normalizedX)) {
    return false;
  }

  if (grain.toLowerCase() !== "year") {
    return true;
  }

  const bounds = extractAllowedYearBounds(analysisContext);
  if (bounds) {
    const [minAllowed, maxAllowed] = bounds;
    if (maxAllowed <= minAllowed) {
      return false;
    }
    for (const row of rows) {
      const parsed = parseTimeBucket(row[xKey], "year");
      if (!parsed || parsed.ordinal < minAllowed || parsed.ordinal > maxAllowed) {
        return false;
      }
    }
  }

  const declaredType = columnTypes?.[xKey]?.type?.toLowerCase();
  if (declaredType === "date" || declaredType === "timestamp" || declaredType === "time") {
    return true;
  }
  return isTemporalAxisKey(xKey);
}

interface ParsedPeriodBucket {
  ordinal: number;
  kind: "number" | "string";
  format: (ord: number) => string | number;
}

function parseTimeBucket(raw: unknown, grain: string): ParsedPeriodBucket | null {
  const normalizedGrain = grain.toLowerCase();
  if (normalizedGrain === "year" && typeof raw === "number") {
    if (!Number.isInteger(raw) || raw < 1000 || raw > 9999) return null;
    return {
      ordinal: raw,
      kind: "number",
      format: (ord) => ord,
    };
  }

  if (typeof raw !== "string") return null;
  const value = raw.trim();
  if (!value) return null;

  switch (normalizedGrain) {
    case "year": {
      const m = /^(\d{4})$/.exec(value);
      if (!m) return null;
      const y = Number(m[1]);
      return {
        ordinal: y,
        kind: "string",
        format: (ord) => String(ord).padStart(4, "0"),
      };
    }
    case "quarter": {
      const m = /^(\d{4})-Q([1-4])$/i.exec(value);
      if (!m) return null;
      const y = Number(m[1]);
      const q = Number(m[2]);
      return {
        ordinal: y * 4 + (q - 1),
        kind: "string",
        format: (ord) => {
          const year = Math.floor(ord / 4);
          const quarter = (ord % 4) + 1;
          return `${String(year).padStart(4, "0")}-Q${quarter}`;
        },
      };
    }
    case "month": {
      const m = /^(\d{4})-(\d{2})(?:-01)?$/.exec(value);
      if (!m) return null;
      const y = Number(m[1]);
      const mo = Number(m[2]);
      if (mo < 1 || mo > 12) return null;
      const keepDaySuffix = value.endsWith("-01") && value.length === 10;
      return {
        ordinal: y * 12 + (mo - 1),
        kind: "string",
        format: (ord) => {
          const year = Math.floor(ord / 12);
          const month = (ord % 12) + 1;
          const base = `${String(year).padStart(4, "0")}-${String(month).padStart(2, "0")}`;
          return keepDaySuffix ? `${base}-01` : base;
        },
      };
    }
    case "day": {
      const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value);
      if (!m) return null;
      const y = Number(m[1]);
      const mo = Number(m[2]);
      const d = Number(m[3]);
      const utc = new Date(Date.UTC(y, mo - 1, d));
      if (
        utc.getUTCFullYear() !== y ||
        utc.getUTCMonth() + 1 !== mo ||
        utc.getUTCDate() !== d
      ) {
        return null;
      }
      const ord = Math.floor(utc.getTime() / 86400000);
      return {
        ordinal: ord,
        kind: "string",
        format: (nextOrd) => new Date(nextOrd * 86400000).toISOString().slice(0, 10),
      };
    }
    default:
      return null;
  }
}

export function insertTimeSeriesGaps(
  rows: Record<string, unknown>[],
  xKey: string,
  yKeys: string[],
  grain?: string | null
): Record<string, unknown>[] {
  if (!grain || !xKey || rows.length < 2) return rows;

  const parsedEntries: {
    ordinal: number;
    kind: "number" | "string";
    row: Record<string, unknown>;
    format: (o: number) => string | number;
  }[] = [];
  const seenOrdinals = new Set<number>();
  let expectedKind: "number" | "string" | null = null;

  for (const row of rows) {
    const parsed = parseTimeBucket(row[xKey], grain);
    if (!parsed || seenOrdinals.has(parsed.ordinal)) {
      return rows;
    }
    if (expectedKind && parsed.kind !== expectedKind) {
      return rows;
    }
    expectedKind = parsed.kind;
    seenOrdinals.add(parsed.ordinal);
    parsedEntries.push({
      ordinal: parsed.ordinal,
      kind: parsed.kind,
      row,
      format: parsed.format,
    });
  }

  parsedEntries.sort((a, b) => a.ordinal - b.ordinal);
  const minOrd = parsedEntries[0].ordinal;
  const maxOrd = parsedEntries[parsedEntries.length - 1].ordinal;
  const span = maxOrd - minOrd + 1;
  if (span > MAX_TIME_SERIES_POINTS || span <= parsedEntries.length) {
    return parsedEntries.map((entry) => entry.row);
  }

  const byOrdinal = new Map(parsedEntries.map((entry) => [entry.ordinal, entry.row]));
  const formatBucket = parsedEntries[0].format;
  const result: Record<string, unknown>[] = [];

  for (let ord = minOrd; ord <= maxOrd; ord += 1) {
    const existing = byOrdinal.get(ord);
    if (existing) {
      result.push(existing);
    } else {
      const gapRow: Record<string, unknown> = { [xKey]: formatBucket(ord) };
      for (const yKey of yKeys) {
        gapRow[yKey] = null;
      }
      result.push(gapRow);
    }
  }

  return result;
}

export interface ResolvedLegacyChartConfig {
  xKey: string;
  yKeys: string[];
  seriesLabels: Record<string, string>;
  rows: Record<string, any>[];
  title: string;
  baseType: ChartKind;
}

export function resolveLegacyRechartsConfig(
  legacyConfig: unknown,
  rawResponseData: unknown,
  fallbackTitle = ""
): ResolvedLegacyChartConfig | null {
  if (!legacyConfig || typeof legacyConfig !== "object") return null;
  const cfg = legacyConfig as Record<string, unknown>;
  const xKey =
    typeof cfg.x_axis === "string" && cfg.x_axis.trim()
      ? cfg.x_axis.trim()
      : typeof cfg.x_key === "string" && cfg.x_key.trim()
      ? cfg.x_key.trim()
      : "";
  const series = Array.isArray(cfg.series) ? cfg.series : [];
  const yKeys: string[] = [];
  for (const entry of series) {
    if (typeof entry === "string" && entry.trim()) {
      yKeys.push(entry.trim());
    } else if (
      entry &&
      typeof entry === "object" &&
      typeof (entry as { key?: unknown }).key === "string"
    ) {
      const key = (entry as { key: string }).key.trim();
      if (key) yKeys.push(key);
    }
  }
  const seriesLabels = extractLegacySeriesLabels(series);
  // Explicit cfg.data (including []) is authoritative; fall back to rawResponseData only when omitted/null.
  const rows = Array.isArray(cfg.data)
    ? (cfg.data as Record<string, any>[])
    : (cfg.data === undefined || cfg.data === null) && Array.isArray(rawResponseData)
    ? (rawResponseData as Record<string, any>[])
    : [];
  if (!xKey || yKeys.length === 0 || rows.length === 0) return null;

  const rawType =
    typeof cfg.type === "string"
      ? cfg.type
      : typeof cfg.chart_type === "string"
      ? cfg.chart_type
      : "bar";
  const baseType: ChartKind =
    rawType === "line" || rawType === "area" || rawType === "pie" || rawType === "bar"
      ? rawType
      : "bar";
  const title =
    typeof cfg.title === "string" && cfg.title.trim() ? cfg.title.trim() : fallbackTitle;
  return { xKey, yKeys, seriesLabels, rows, title, baseType };
}

function pickNonEmptyTypes(
  ...candidates: (Record<string, ColumnTypeMeta> | null | undefined)[]
): Record<string, ColumnTypeMeta> | null | undefined {
  return candidates.find((ct) => ct && Object.keys(ct).length > 0);
}

function projectRowsForChart(
  rows: Record<string, any>[],
  columnTypes?: Record<string, ColumnTypeMeta> | null
): Record<string, any>[] {
  if (!columnTypes) {
    return rows;
  }
  return rows.map((row, idx) => {
    const projected: Record<string, any> = { ...row, [CANONICAL_INDEX_KEY]: idx };
    for (const [col, meta] of Object.entries(columnTypes)) {
      const raw = row[col];
      const colType = meta?.type?.toLowerCase();
      if ((colType === "decimal" || colType === "numeric") && typeof raw === "string" && raw.trim() !== "") {
        const parsed = Number(raw);
        if (Number.isFinite(parsed)) {
          projected[col] = parsed;
        }
      }
    }
    return projected;
  });
}

export function ChartView({
  response,
  artifact,
  disableAnimation = false,
  chartType,
  onChartTypeChange,
}: ChartViewProps) {
  const { t, locale } = useLanguage();
  const [isMounted, setIsMounted] = useState(false);
  const [prefersReducedMotion, setPrefersReducedMotion] = useState(false);
  const [internalChartTypeOverride, setInternalChartTypeOverride] = useState<ChartKind | null>(null);
  const chartTypeOverride = chartType !== undefined ? chartType : internalChartTypeOverride;
  const setChartTypeOverride = (nextType: ChartKind) => {
    if (onChartTypeChange) {
      onChartTypeChange(nextType);
    } else {
      setInternalChartTypeOverride(nextType);
    }
  };

  useIsomorphicLayoutEffect(() => {
    setIsMounted(true);
  }, []);

  useEffect(() => {
    if (typeof window === "undefined" || typeof window.matchMedia !== "function") return;
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    setPrefersReducedMotion(mq.matches);
    const handler = (event: MediaQueryListEvent) => setPrefersReducedMotion(event.matches);
    mq.addEventListener?.("change", handler);
    return () => mq.removeEventListener?.("change", handler);
  }, []);

  // 1. Try finding typed chart artifact from response_package
  const chartArtifact = artifact || response.response_package?.artifacts?.find(
    (a) => a.type === "chart"
  ) as ChartArtifact | undefined;

  // 2. Try legacy recharts_config
  const legacyConfig = response.recharts_config;

  // 3. Fallback derivation from raw data
  let rawRows: Record<string, any>[] = [];
  let data: Record<string, any>[] = [];
  let xKey = "";
  let yKeys: string[] = [];
  let seriesLabels: Record<string, string> = {};
  let activeColumnTypes: Record<string, ColumnTypeMeta> | null | undefined = response.column_types;
  let title = "";
  let baseType: "bar" | "line" | "area" | "pie" = "bar";

  if (chartArtifact) {
    const pkgTableTypes = response.response_package?.artifacts?.find(
      (a): a is TableArtifact =>
        a.type === "table" &&
        (!chartArtifact.task_id || a.task_id === chartArtifact.task_id)
    )?.column_types;
    const outputTableTypes = (
      response.output_artifacts?.find(
        (a): a is TableArtifact =>
          a.type === "table" &&
          (!chartArtifact.task_id || a.task_id === chartArtifact.task_id)
      ) as TableArtifact | undefined
    )?.column_types;
    const queryArtTypes = response.artifacts?.find(
      (a) => !chartArtifact.task_id || a.task_id === chartArtifact.task_id
    )?.column_types;
    const chartColumnTypes = pickNonEmptyTypes(
      pkgTableTypes,
      outputTableTypes,
      queryArtTypes,
      response.column_types
    );
    activeColumnTypes = chartColumnTypes;
    rawRows = chartArtifact.data || [];
    data = projectRowsForChart(rawRows, chartColumnTypes);
    xKey = chartArtifact.x_key;
    yKeys = chartArtifact.y_keys || [];
    seriesLabels = chartArtifact.series_labels ?? {};
    title = chartArtifact.title || t("workspace.chartTitleFallback");
    baseType = (chartArtifact.chart_type === "composed" ? "bar" : chartArtifact.chart_type) || "bar";
  } else if (legacyConfig) {
    const resolvedLegacy = resolveLegacyRechartsConfig(
      legacyConfig,
      response.data,
      t("workspace.chartTitleFallback")
    );
    if (resolvedLegacy) {
      rawRows = resolvedLegacy.rows;
      data = projectRowsForChart(rawRows, response.column_types);
      xKey = resolvedLegacy.xKey;
      yKeys = resolvedLegacy.yKeys;
      seriesLabels = resolvedLegacy.seriesLabels;
      title = resolvedLegacy.title;
      baseType = resolvedLegacy.baseType;
    }
  } else if (response.data && response.data.length > 0 && response.columns && response.columns.length > 1) {
    const columnTypes = response.column_types;
    activeColumnTypes = columnTypes;
    rawRows = response.data;
    data = projectRowsForChart(rawRows, columnTypes);
    xKey = response.columns[0];
    yKeys = response.columns.slice(1).filter((col) => {
      const declared = columnTypes?.[col]?.type?.toLowerCase();
      if (declared && NON_NUMERIC_COLUMN_TYPES.has(declared)) {
        return false;
      }
      return data.some((r) => typeof r[col] === "number" && Number.isFinite(r[col]));
    });
    title = t("workspace.chartTitleFallback");
    baseType = "bar";
  }

  const getSeriesLabel = (key: string) =>
    seriesLabels[key]?.trim() ? seriesLabels[key].trim() : key;

  const analysisCtx =
    response.analysis_context && typeof response.analysis_context === "object"
      ? (response.analysis_context as Record<string, unknown>)
      : null;
  const readPeriodGrain = (value: unknown): string | null =>
    value &&
    typeof value === "object" &&
    "grain" in value &&
    typeof (value as { grain?: unknown }).grain === "string"
      ? (value as { grain: string }).grain
      : null;
  const periodGrain = analysisCtx
    ? readPeriodGrain(analysisCtx.period) ?? readPeriodGrain(analysisCtx.baseline)
    : null;
  const contextDimensions =
    analysisCtx && Array.isArray(analysisCtx.dimensions)
      ? analysisCtx.dimensions.filter((d): d is string => typeof d === "string")
      : [];

  const hasNegativeValues = data.some((row) =>
    yKeys.some((key) => typeof row[key] === "number" && Number.isFinite(row[key]) && row[key] < 0)
  );
  const requestedType = chartTypeOverride || baseType;
  const activeType = hasNegativeValues && requestedType === "pie" ? "bar" : requestedType;
  const shouldDisableAnimation = disableAnimation || prefersReducedMotion;

  const shouldInsertTemporalGaps =
    (activeType === "line" || activeType === "area") &&
    isConfirmedTemporalAxis({
      xKey,
      grain: periodGrain,
      rows: data,
      dimensions: contextDimensions,
      columnTypes: activeColumnTypes,
      analysisContext: analysisCtx,
    });
  const plottedData = shouldInsertTemporalGaps
    ? insertTimeSeriesGaps(data, xKey, yKeys, periodGrain)
    : data;
  const chartGapCount = shouldInsertTemporalGaps
    ? Math.max(0, plottedData.length - data.length)
    : 0;

  const maxTickChars = data.reduce((max, row) => {
    for (const key of yKeys) {
      const val = row[key];
      if (typeof val === "number" && Number.isFinite(val)) {
        max = Math.max(max, formatNumber(val, locale).length);
      } else if (val !== null && val !== undefined) {
        max = Math.max(max, String(val).length);
      }
    }
    return max;
  }, 6);
  const yAxisWidth = Math.min(164, Math.max(64, (maxTickChars + 1) * 7 + 14));

  if (!data || data.length === 0 || !xKey || yKeys.length === 0) {
    return (
      <div className="bg-surface border border-line rounded-xl p-8 text-center text-muted text-xs">
        {t("workspace.noChart")}
      </div>
    );
  }

  if (!isMounted) {
    return (
      <div className="h-[360px] bg-surface border border-line rounded-xl flex items-center justify-center text-xs text-muted">
        {t("workspace.loadingChart")}
      </div>
    );
  }

  const renderChart = () => {
    switch (activeType) {
      case "line":
        return (
          <ResponsiveContainer width="100%" height={340} initialDimension={{ width: 640, height: 340 }}>
            <LineChart data={plottedData} margin={{ top: 10, right: 20, left: 10, bottom: 25 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" />
              <XAxis dataKey={xKey} tick={{ fontSize: 11, fill: "var(--muted)" }} dy={8} />
              <YAxis width={yAxisWidth} tick={{ fontSize: 11, fill: "var(--muted)" }} tickFormatter={(v) => formatNumber(v, locale)} />
              <Tooltip
                formatter={(val: any, name: any, item: any) =>
                  formatChartTooltipEntry(val, name, item, rawRows, seriesLabels, undefined, locale)
                }
                contentStyle={{ backgroundColor: "var(--surface)", color: "var(--text)", borderColor: "var(--line)", borderRadius: "8px", fontSize: "12px" }}
              />
              <Legend
                wrapperStyle={{ fontSize: "11px", paddingTop: "10px", color: "var(--text)" }}
                formatter={(value) => <span className="text-foreground">{value}</span>}
              />
              {yKeys.map((key, idx) => (
                <Line
                  key={key}
                  type="monotone"
                  dataKey={key}
                  name={getSeriesLabel(key)}
                  stroke={PALETTE[idx % PALETTE.length]}
                  strokeWidth={2}
                  dot={{ r: 3 }}
                  activeDot={{ r: 5 }}
                  connectNulls={false}
                  isAnimationActive={!shouldDisableAnimation}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        );

      case "area":
        return (
          <ResponsiveContainer width="100%" height={340} initialDimension={{ width: 640, height: 340 }}>
            <AreaChart data={plottedData} margin={{ top: 10, right: 20, left: 10, bottom: 25 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" />
              <XAxis dataKey={xKey} tick={{ fontSize: 11, fill: "var(--muted)" }} dy={8} />
              <YAxis width={yAxisWidth} tick={{ fontSize: 11, fill: "var(--muted)" }} tickFormatter={(v) => formatNumber(v, locale)} />
              <Tooltip
                formatter={(val: any, name: any, item: any) =>
                  formatChartTooltipEntry(val, name, item, rawRows, seriesLabels, undefined, locale)
                }
                contentStyle={{ backgroundColor: "var(--surface)", color: "var(--text)", borderColor: "var(--line)", borderRadius: "8px", fontSize: "12px" }}
              />
              <Legend
                wrapperStyle={{ fontSize: "11px", paddingTop: "10px", color: "var(--text)" }}
                formatter={(value) => <span className="text-foreground">{value}</span>}
              />
              {yKeys.map((key, idx) => (
                <Area
                  key={key}
                  type="monotone"
                  dataKey={key}
                  name={getSeriesLabel(key)}
                  stroke={PALETTE[idx % PALETTE.length]}
                  fill={PALETTE[idx % PALETTE.length]}
                  fillOpacity={0.2}
                  dot={{ r: 3 }}
                  activeDot={{ r: 5 }}
                  connectNulls={false}
                  isAnimationActive={!shouldDisableAnimation}
                />
              ))}
            </AreaChart>
          </ResponsiveContainer>
        );

      case "pie":
        const pieValueKey = yKeys[0];
        return (
          <ResponsiveContainer width="100%" height={340} initialDimension={{ width: 640, height: 340 }}>
            <PieChart>
              <Tooltip
                formatter={(val: any, name: any, item: any) =>
                  formatChartTooltipEntry(val, name, item, rawRows, seriesLabels, pieValueKey, locale)
                }
                contentStyle={{ backgroundColor: "var(--surface)", color: "var(--text)", borderColor: "var(--line)", borderRadius: "8px", fontSize: "12px" }}
              />
              <Legend
                wrapperStyle={{ fontSize: "11px", color: "var(--text)" }}
                formatter={(value) => <span className="text-foreground">{value}</span>}
              />
              <Pie
                data={data}
                dataKey={pieValueKey}
                nameKey={xKey}
                cx="50%"
                cy="50%"
                outerRadius={110}
                isAnimationActive={!shouldDisableAnimation}
                label={({ x, y, textAnchor, dominantBaseline, payload, index, value }) => {
                  const rawIdx =
                    typeof payload?.[CANONICAL_INDEX_KEY] === "number"
                      ? payload[CANONICAL_INDEX_KEY]
                      : index;
                  const canonical =
                    rawIdx >= 0 && rawIdx < rawRows.length
                      ? rawRows[rawIdx]?.[pieValueKey]
                      : undefined;
                  const displayVal = canonical !== undefined ? canonical : value;
                  const formattedPieVal =
                    typeof displayVal === "number" || typeof displayVal === "string"
                      ? formatNumber(displayVal, locale)
                      : String(displayVal ?? "");
                  return (
                    <text
                      x={x}
                      y={y}
                      fill="var(--text)"
                      fontSize={11}
                      textAnchor={textAnchor}
                      dominantBaseline={dominantBaseline}
                    >
                      {`${String(payload?.[xKey] ?? "")}: ${formattedPieVal}`}
                    </text>
                  );
                }}
              >
                {data.map((_, idx) => (
                  <Cell key={`cell-${idx}`} fill={PALETTE[idx % PALETTE.length]} />
                ))}
              </Pie>
            </PieChart>
          </ResponsiveContainer>
        );

      case "bar":
      default:
        return (
          <ResponsiveContainer width="100%" height={340} initialDimension={{ width: 640, height: 340 }}>
            <BarChart data={data} margin={{ top: 10, right: 20, left: 10, bottom: 25 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--line)" />
              <XAxis dataKey={xKey} tick={{ fontSize: 11, fill: "var(--muted)" }} dy={8} />
              <YAxis width={yAxisWidth} tick={{ fontSize: 11, fill: "var(--muted)" }} tickFormatter={(v) => formatNumber(v, locale)} />
              <Tooltip
                formatter={(val: any, name: any, item: any) =>
                  formatChartTooltipEntry(val, name, item, rawRows, seriesLabels, undefined, locale)
                }
                contentStyle={{ backgroundColor: "var(--surface)", color: "var(--text)", borderColor: "var(--line)", borderRadius: "8px", fontSize: "12px" }}
              />
              <Legend
                wrapperStyle={{ fontSize: "11px", paddingTop: "10px", color: "var(--text)" }}
                formatter={(value) => <span className="text-foreground">{value}</span>}
              />
              {yKeys.map((key, idx) => (
                <Bar
                  key={key}
                  dataKey={key}
                  name={getSeriesLabel(key)}
                  fill={PALETTE[idx % PALETTE.length]}
                  radius={[4, 4, 0, 0]}
                  isAnimationActive={!shouldDisableAnimation}
                />
              ))}
            </BarChart>
          </ResponsiveContainer>
        );
    }
  };

  return (
    <div className="space-y-3">
      {/* Chart Header & Type Switcher */}
      <div className="flex flex-wrap items-center justify-between gap-2 p-3 bg-surface border border-line rounded-xl shadow-card">
        <div>
          <h4 className="text-xs font-bold text-foreground">{title}</h4>
          <span className="text-[10px] text-muted">
            X: <span className="font-mono text-foreground">{xKey}</span> • Y:{" "}
            <span className="font-mono text-foreground">{yKeys.join(", ")}</span>
          </span>
        </div>

        <div
          role="group"
          aria-label={t("workspace.chartTypeGroup")}
          data-print-hide="true"
          className="flex items-center gap-1 bg-surface-2 p-1 rounded-lg border border-line"
        >
          <button
            type="button"
            onClick={() => setChartTypeOverride("bar")}
            aria-pressed={activeType === "bar"}
            aria-label={t("workspace.chartBar")}
            className={`p-1.5 rounded transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary ${
              activeType === "bar"
                ? "bg-surface shadow-xs text-primary font-bold"
                : "text-muted hover:text-foreground"
            }`}
            title={t("workspace.chartBar")}
          >
            <BarChart3 className="w-3.5 h-3.5" aria-hidden="true" />
          </button>
          <button
            type="button"
            onClick={() => setChartTypeOverride("line")}
            aria-pressed={activeType === "line"}
            aria-label={t("workspace.chartLine")}
            className={`p-1.5 rounded transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary ${
              activeType === "line"
                ? "bg-surface shadow-xs text-primary font-bold"
                : "text-muted hover:text-foreground"
            }`}
            title={t("workspace.chartLine")}
          >
            <LineIcon className="w-3.5 h-3.5" aria-hidden="true" />
          </button>
          <button
            type="button"
            onClick={() => setChartTypeOverride("area")}
            aria-pressed={activeType === "area"}
            aria-label={t("workspace.chartArea")}
            className={`p-1.5 rounded transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary ${
              activeType === "area"
                ? "bg-surface shadow-xs text-primary font-bold"
                : "text-muted hover:text-foreground"
            }`}
            title={t("workspace.chartArea")}
          >
            <AreaIcon className="w-3.5 h-3.5" aria-hidden="true" />
          </button>
          <button
            type="button"
            disabled={hasNegativeValues}
            onClick={() => setChartTypeOverride("pie")}
            aria-pressed={activeType === "pie"}
            aria-label={
              hasNegativeValues
                ? t("workspace.chartPieDisabledNegative")
                : t("workspace.chartPie")
            }
            className={`p-1.5 rounded transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary disabled:cursor-not-allowed disabled:opacity-45 ${
              activeType === "pie"
                ? "bg-surface shadow-xs text-primary font-bold"
                : "text-muted hover:text-foreground"
            }`}
            title={
              hasNegativeValues
                ? t("workspace.chartPieDisabledNegative")
                : t("workspace.chartPie")
            }
          >
            <PieIcon className="w-3.5 h-3.5" aria-hidden="true" />
          </button>
        </div>
      </div>

      {/* Chart Canvas */}
      <div
        data-yaxis-width={yAxisWidth}
        data-chart-gap-count={chartGapCount}
        className="bg-surface border border-line rounded-xl p-4 shadow-card"
      >
        {renderChart()}
      </div>
    </div>
  );
}
