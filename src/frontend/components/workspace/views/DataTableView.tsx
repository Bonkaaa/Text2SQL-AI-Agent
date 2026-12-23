"use client";

import React, { useState, useMemo } from "react";
import {
  Copy,
  Check,
  ChevronUp,
  ChevronDown,
  ChevronsUpDown,
  Search,
  ChevronLeft,
  ChevronRight,
} from "lucide-react";
import { compareDecimalStrings } from "@/lib/formatters";
import { displayTableCell } from "@/lib/table-display";
import { useLanguage } from "@/context/LanguageContext";
import { ColumnTypeMeta } from "@/types/api";

interface DataTableViewProps {
  data: Record<string, any>[];
  columns: string[];
  columnLabels?: Record<string, string>;
  totalRowCount?: number;
  columnTypes?: Record<string, ColumnTypeMeta> | null;
  printAllRows?: boolean;
  showLoadedRowsNote?: boolean;
  regionLabel?: string;
}

type SortDirection = "asc" | "desc" | null;

function isNumericColumn(
  data: Record<string, any>[],
  columnTypes: Record<string, ColumnTypeMeta> | null | undefined,
  column: string
): boolean {
  const type = columnTypes?.[column]?.type?.toUpperCase();
  return Boolean(
    type && ["DECIMAL", "NUMERIC", "INTEGER", "BIGINT", "SMALLINT", "TINYINT", "HUGEINT", "FLOAT", "DOUBLE", "REAL"].includes(type)
  ) || data.some((row) => typeof row[column] === "number");
}

export function DataTableView({
  data = [],
  columns = [],
  columnLabels,
  totalRowCount,
  columnTypes,
  printAllRows = false,
  showLoadedRowsNote = false,
  regionLabel,
}: DataTableViewProps) {
  const { t, locale } = useLanguage();
  const [copied, setCopied] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");
  const [sortColumn, setSortColumn] = useState<string | null>(null);
  const [sortDirection, setSortDirection] = useState<SortDirection>(null);
  const [currentPage, setCurrentPage] = useState(1);
  const pageSize = 15;

  const handleSort = (column: string) => {
    if (sortColumn !== column) {
      setSortColumn(column);
      setSortDirection("asc");
    } else if (sortDirection === "asc") {
      setSortDirection("desc");
    } else {
      setSortColumn(null);
      setSortDirection(null);
    }
    setCurrentPage(1);
  };

  const filteredData = useMemo(() => {
    if (!searchTerm.trim()) return data;
    const term = searchTerm.toLowerCase();
    return data.filter((row) =>
      columns.some((col) => {
        const val = row[col];
        if (val === null || val === undefined) return false;
        return String(val).toLowerCase().includes(term)
          || displayTableCell(col, val, locale, isNumericColumn(data, columnTypes, col)).toLowerCase().includes(term);
      })
    );
  }, [data, columns, searchTerm, locale, columnTypes]);

  const sortedData = useMemo(() => {
    if (!sortColumn || !sortDirection) return filteredData;

    return [...filteredData].sort((a, b) => {
      const aVal = a[sortColumn];
      const bVal = b[sortColumn];

      if (aVal === bVal) return 0;
      if (aVal === null || aVal === undefined) return 1;
      if (bVal === null || bVal === undefined) return -1;

      if (isNumericColumn(data, columnTypes, sortColumn)) {
        const compared = compareDecimalStrings(String(aVal), String(bVal));
        if (compared !== null) return sortDirection === "asc" ? compared : -compared;
      }

      const aStr = String(aVal);
      const bStr = String(bVal);
      return sortDirection === "asc"
        ? aStr.localeCompare(bStr)
        : bStr.localeCompare(aStr);
    });
  }, [data, filteredData, sortColumn, sortDirection, columnTypes]);

  const totalPages = Math.max(1, Math.ceil(sortedData.length / pageSize));
  const paginatedData = useMemo(() => {
    const start = (currentPage - 1) * pageSize;
    return sortedData.slice(start, start + pageSize);
  }, [sortedData, currentPage, pageSize]);
  const displayedData = printAllRows ? sortedData : paginatedData;

  const copyToClipboard = async () => {
    if (!data.length || !columns.length) return;
    const headerRow = columns.join("\t");
    const rows = sortedData.map((row) =>
      columns.map((col) => (row[col] === null || row[col] === undefined ? "" : String(row[col]))).join("\t")
    );
    const tsvContent = [headerRow, ...rows].join("\n");

    try {
      await navigator.clipboard.writeText(tsvContent);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      // Fallback
    }
  };

  if (!data || data.length === 0) {
    return (
      <div className="bg-surface border border-line rounded-xl p-8 text-center text-muted text-xs">
        {t("workspace.noData")}
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {/* Table Toolbar */}
      <div data-print-hide="true" className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-2.5">
        <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
          <span className="font-semibold text-foreground">
            {totalRowCount || data.length} {t("common.rows")}
          </span>
          {searchTerm && <span>({sortedData.length} {t("common.rows")})</span>}
          <span>•</span>
          <span>{columns.length} {t("sources.cols")}</span>
          {showLoadedRowsNote && (
            <span className="text-[11px] text-muted">· {t("analyses.tableLoadedRowsOnlyNote")}</span>
          )}
        </div>

        <div className="flex items-center gap-2 w-full sm:w-auto">
          {/* Quick search */}
          <div className="relative flex-1 sm:w-48">
            <Search className="w-3.5 h-3.5 text-muted absolute left-2.5 top-1/2 -translate-y-1/2" aria-hidden="true" />
            <input
              type="text"
              aria-label={t("workspace.filterRowsPlaceholder")}
              placeholder={t("workspace.filterRowsPlaceholder")}
              value={searchTerm}
              onChange={(e) => {
                setSearchTerm(e.target.value);
                setCurrentPage(1);
              }}
              className="w-full text-xs pl-8 pr-3 py-1.5 rounded-lg border border-line bg-surface text-foreground placeholder:text-muted focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus:border-primary"
            />
          </div>

          {/* Copy Table */}
          <button
            type="button"
            onClick={copyToClipboard}
            className="inline-flex items-center gap-1.5 text-xs font-semibold px-2.5 py-1.5 rounded-lg border border-line bg-surface hover:bg-surface-2 text-foreground transition-colors"
            title={t("workspace.copyTable")}
          >
            {copied ? (
              <>
                <Check className="w-3.5 h-3.5 text-emerald" />
                <span className="text-emerald">{t("workspace.copied")}</span>
              </>
            ) : (
              <>
                <Copy className="w-3.5 h-3.5 text-muted" />
                <span>{t("common.copy")}</span>
              </>
            )}
          </button>

        </div>
      </div>

      {/* Print Filter Disclosure Banner */}
      {printAllRows && searchTerm.trim().length > 0 && (
        <div className="rounded-lg border border-amber/30 bg-amber-soft px-3 py-2 text-[11px] font-medium text-foreground">
          {t("analyses.tablePrintFilterApplied")
            .replace("{query}", searchTerm.trim())
            .replace("{shown}", String(sortedData.length))
            .replace("{total}", String(data.length))}
        </div>
      )}

      {/* Table Canvas with Sticky Header */}
      <div className="border border-line rounded-xl bg-surface overflow-hidden shadow-card print:overflow-visible">
        <div
          data-briefing-table-scroll="true"
          role={regionLabel ? "region" : undefined}
          aria-label={regionLabel}
          tabIndex={regionLabel && !printAllRows ? 0 : undefined}
          className="overflow-x-auto max-h-[520px] focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
        >
          <table className="w-full text-xs border-collapse">
            <thead className="bg-surface-2 border-b border-line sticky top-0 z-10 print:static">
              <tr>
                <th scope="col" className="w-10 px-3 py-2 text-[10px] font-bold text-muted text-center border-r border-line/60">
                  #
                </th>
                {columns.map((col) => {
                  const isNum = isNumericColumn(data, columnTypes, col);
                  const isSorted = sortColumn === col;

                  return (
                    <th
                      key={col}
                      scope="col"
                      aria-sort={isSorted ? (sortDirection === "asc" ? "ascending" : "descending") : "none"}
                      className={`px-3 py-2 font-bold text-foreground ${isNum ? "text-right" : "text-left"}`}
                    >
                      <button
                        type="button"
                        onClick={() => handleSort(col)}
                        className={`group inline-flex items-center gap-1 rounded-sm hover:text-primary focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary focus-visible:outline-offset-2 ${isNum ? "justify-end" : "justify-start"}`}
                      >
                        <span>{columnLabels?.[col] || col}</span>
                        {isSorted ? (
                          sortDirection === "asc" ? (
                            <ChevronUp className="w-3 h-3 text-primary" />
                          ) : (
                            <ChevronDown className="w-3 h-3 text-primary" />
                          )
                        ) : (
                          <ChevronsUpDown className="w-3 h-3 text-muted/60 opacity-0 group-hover:opacity-100" />
                        )}
                      </button>
                    </th>
                  );
                })}
              </tr>
            </thead>
            <tbody className="divide-y divide-line/70">
              {displayedData.map((row, rowIdx) => {
                const actualIndex = printAllRows
                  ? rowIdx + 1
                  : (currentPage - 1) * pageSize + rowIdx + 1;
                return (
                  <tr
                    key={rowIdx}
                    className="hover:bg-primary-soft/20 transition-colors"
                  >
                    <td className="px-3 py-2 text-[10px] text-muted text-center font-mono tabular-nums border-r border-line/60 bg-surface-2/40">
                      {actualIndex}
                    </td>
                    {columns.map((col) => {
                      const val = row[col];
                      const isNum = isNumericColumn(data, columnTypes, col);

                      return (
                        <td
                          key={col}
                          className={`px-3 py-2 text-foreground ${
                            isNum
                              ? "text-right font-mono tabular-nums"
                              : "text-left"
                          }`}
                        >
                          {val === null || val === undefined ? (
                            <span className="text-muted italic">-</span>
                          ) : (
                            displayTableCell(col, val, locale, isNum)
                          )}
                        </td>
                      );
                    })}
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* Pagination footer */}
        {!printAllRows && totalPages > 1 && (
          <div data-print-hide="true" className="flex items-center justify-between px-3 py-2 border-t border-line bg-surface-2/60 text-xs text-muted">
            <span>
              {t("workspace.pageOf")} {currentPage} {t("workspace.of")} {totalPages}
            </span>
            <div className="flex items-center gap-1">
              <button
                type="button"
                disabled={currentPage <= 1}
                onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                className="p-1 rounded hover:bg-surface-2 disabled:opacity-40 disabled:cursor-not-allowed focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
                aria-label={t("analyses.previousPage")}
              >
                <ChevronLeft className="w-4 h-4" aria-hidden="true" />
              </button>
              <button
                type="button"
                disabled={currentPage >= totalPages}
                onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                className="p-1 rounded hover:bg-surface-2 disabled:opacity-40 disabled:cursor-not-allowed focus-visible:outline focus-visible:outline-2 focus-visible:outline-primary"
                aria-label={t("analyses.nextPage")}
              >
                <ChevronRight className="w-4 h-4" aria-hidden="true" />
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
