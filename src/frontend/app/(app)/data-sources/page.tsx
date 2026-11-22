"use client";

import React, { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { RefreshCw } from "lucide-react";
import { DataSourceCard } from "@/components/sources/DataSourceCard";
import { SchemaExplorer } from "@/components/sources/SchemaExplorer";
import { TPCH_TABLES } from "@/data/tpchCatalog";
import { TableMetadata } from "@/types/schema";
import { useLanguage } from "@/context/LanguageContext";
import { fetchDataDictionary, WarehouseColumn } from "@/lib/api-client";

function mergeLiveColumns(
  tables: TableMetadata[],
  schema: Record<string, WarehouseColumn[]>,
): TableMetadata[] {
  return tables.flatMap((table) => {
    const liveColumns = schema[table.name];
    if (!liveColumns) return [];
    const modeledColumns = new Map(table.columns.map((column) => [column.name, column]));
    return [{
      ...table,
      columns: liveColumns.map((liveColumn) => {
        const modeled = modeledColumns.get(liveColumn.name);
        return {
          name: liveColumn.name,
          type: liveColumn.type,
          nullable: liveColumn.nullable,
          isPrimaryKey: modeled?.isPrimaryKey,
          isForeignKey: modeled?.isForeignKey,
          references: modeled?.references,
          description: modeled?.description || "",
          restricted: liveColumn.restricted,
        };
      }),
    }];
  });
}

export default function DataSourcesPage() {
  const router = useRouter();
  const { t } = useLanguage();
  const [tables, setTables] = useState<TableMetadata[]>([]);
  const [selectedTable, setSelectedTable] = useState<TableMetadata | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [loadError, setLoadError] = useState(false);

  const loadSchema = useCallback(async (signal?: AbortSignal) => {
    setIsLoading(true);
    setLoadError(false);
    try {
      const schema = await fetchDataDictionary(signal);
      if (signal?.aborted) return;
      const nextTables = mergeLiveColumns(TPCH_TABLES, schema);
      setTables(nextTables);
      setSelectedTable((current) => nextTables.find((table) => table.name === current?.name) ?? nextTables[0] ?? null);
    } catch {
      if (!signal?.aborted) setLoadError(true);
    } finally {
      if (!signal?.aborted) setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void loadSchema(controller.signal);
    return () => controller.abort();
  }, [loadSchema]);

  const handleAskQuestion = (question: string) => {
    router.push(`/workspace?draft=${encodeURIComponent(question)}`);
  };

  return (
    <div className="space-y-6">
      {/* Page Heading & Header Actions */}
      <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
        <div>
          <div className="text-primary text-[10px] font-extrabold uppercase tracking-widest mb-1.5">
            {t("sources.eyebrow")}
          </div>
          <h1 className="text-2xl md:text-3xl font-extrabold tracking-tight text-foreground">
            {t("sources.title")}
          </h1>
          <p className="text-muted text-xs md:text-sm mt-1 max-w-2xl leading-relaxed">
            {t("sources.description")}
          </p>
        </div>

        <button
          type="button"
          onClick={() => void loadSchema()}
          disabled={isLoading}
          className="inline-flex items-center gap-2 bg-primary hover:bg-primary-strong text-white px-3.5 py-2 rounded-lg text-xs font-bold transition shadow-sm disabled:opacity-50"
        >
          <RefreshCw className={`w-4 h-4 ${isLoading ? "animate-spin" : ""}`} />
          <span>{isLoading ? t("sources.syncing") : t("sources.syncSchema")}</span>
        </button>
      </div>

      {/* Connection Card Top */}
      <DataSourceCard
        tableCount={tables.length}
        columnCount={tables.reduce((total, table) => total + table.columns.length, 0)}
        status={isLoading ? "syncing" : loadError ? "disconnected" : "connected"}
      />

      {loadError && (
        <div role="alert" className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-rose/30 bg-rose/5 px-4 py-3 text-xs text-rose">
          <span>{t("sources.schemaLoadError")}</span>
          <button type="button" onClick={() => void loadSchema()} className="font-bold underline">{t("sources.schemaRetry")}</button>
        </div>
      )}
      {isLoading && !tables.length && (
        <p role="status" className="text-xs text-muted">{t("sources.schemaLoading")}</p>
      )}
      {!isLoading && tables.length > 0 && (
        <SchemaExplorer
          tables={tables}
          selectedTable={selectedTable}
          onSelectTable={setSelectedTable}
          onAskQuestion={handleAskQuestion}
        />
      )}
    </div>
  );
}
