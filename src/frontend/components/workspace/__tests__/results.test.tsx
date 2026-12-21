import React from "react";
import { describe, it, expect, vi } from "vitest";
import { render, screen, fireEvent, within } from "@testing-library/react";
import { AnswerView } from "../views/AnswerView";
import { DataTableView } from "../views/DataTableView";
import { SQLViewer } from "../views/SQLViewer";
import { TraceView } from "../views/TraceView";
import { ResultCanvas } from "../ResultCanvas";
import { QueryResponse } from "@/types/api";
import { LanguageProvider } from "@/context/LanguageContext";
import { TurnResult } from "../TurnResult";

const mockResponse: QueryResponse = {
  session_id: "sess_100",
  status: "COMPLETED",
  question: "Top 10 products revenue",
  final_answer: "Top 10 items analyzed. Item-102 generated highest revenue.",
  sql: "SELECT i_item_id, SUM(ss_net_paid) AS revenue FROM store_sales GROUP BY 1 LIMIT 10;",
  data: [
    { i_item_id: "Item-102", revenue: 98400 },
    { i_item_id: "Item-204", revenue: 84700 },
  ],
  columns: ["i_item_id", "revenue"],
  response_package: {
    session_id: "sess_100",
    direct_answer: "Top 10 items analyzed. Item-102 generated highest revenue.",
    detailed_insight: [
      "Item-102 leads sales by 16% over runner up.",
      "Apparel category dominates the top 5.",
    ],
    artifacts: [
      {
        type: "kpi",
        title: "Top Product Revenue",
        value: 98400,
        unit: "USD",
        delta: 12.8,
        delta_type: "increase",
      },
      {
        type: "chart",
        chart_type: "bar",
        title: "Revenue by product",
        x_key: "i_item_id",
        y_keys: ["revenue"],
        data: [
          { i_item_id: "Item-102", revenue: 98400 },
          { i_item_id: "Item-204", revenue: 84700 },
        ],
      },
      {
        type: "table",
        title: "Revenue Table",
        columns: ["i_item_id", "revenue"],
        rows: [
          { i_item_id: "Item-102", revenue: 98400 },
          { i_item_id: "Item-204", revenue: 84700 },
        ],
      },
    ],
  },
  tasks: [
    { task_id: "t1", description: "Retrieve schema for item and store sales", status: "COMPLETED" },
    { task_id: "t2", description: "Execute SQL and aggregate net paid", status: "COMPLETED" },
  ],
  artifacts: [
    {
      artifact_id: "a1",
      task_id: "t1",
      sql: "SELECT i_item_id, SUM(ss_net_paid) AS revenue FROM store_sales GROUP BY 1 LIMIT 10;",
      dialect: "duckdb",
      tables_used: ["store_sales", "item", "date_dim"],
      status: "SUCCESS",
      row_count: 2,
      execution_time_ms: 186,
    },
  ],
  execution_time_ms: 1470,
};

describe("Result Canvas & Views (TDD Suite 4)", () => {
  describe("AnswerView", () => {
    it("should render executive summary and KPI cards", () => {
      render(
        <AnswerView
          response={mockResponse}
          onJumpToTable={vi.fn()}
        />
      );

      expect(screen.getByText(/Item-102 generated highest revenue/i)).toBeInTheDocument();
      expect(screen.getByText("Top Product Revenue")).toBeInTheDocument();
      expect(screen.getByText("$98.4K")).toBeInTheDocument();
      expect(screen.getByText(/Item-102 leads sales by 16%/i)).toBeInTheDocument();
    });
  });

  describe("DataTableView", () => {
    it("renders rows without exporting a browser-side CSV", () => {
      render(
        <DataTableView
          data={mockResponse.data!}
          columns={mockResponse.columns!}
        />
      );

      expect(screen.getByText("i_item_id")).toBeInTheDocument();
      expect(screen.getByText("Item-102")).toBeInTheDocument();
      expect(screen.getByText("Item-204")).toBeInTheDocument();
      expect(screen.queryByRole("button", { name: /Export CSV/i })).not.toBeInTheDocument();
    });

    it("sorts typed Decimal strings exactly and preserves their displayed precision", () => {
      render(
        <LanguageProvider initialLocale="en">
        <DataTableView
          data={[
            { revenue: "9007199254740993.01" },
            { revenue: "9007199254740992.99" },
          ]}
          columns={["revenue"]}
          columnTypes={{ revenue: { type: "DECIMAL", precision: 38, scale: 2 } }}
        />
        </LanguageProvider>
      );

      fireEvent.click(screen.getByRole("button", { name: /revenue/i }));
      const rows = screen.getAllByRole("row");
      expect(rows[1]).toHaveTextContent("9,007,199,254,740,992.99");
      expect(rows[2]).toHaveTextContent("9,007,199,254,740,993.01");
    });
  });

  describe("SQLViewer", () => {
    it("should render formatted SQL and AST verified badge", () => {
      render(
        <LanguageProvider initialLocale="en">
          <SQLViewer sql={mockResponse.sql!} isAstVerified />
        </LanguageProvider>
      );
      expect(screen.getByText(/SELECT/)).toBeInTheDocument();
      expect(screen.getByText(/store_sales/)).toBeInTheDocument();
      expect(screen.getByText("AST Verified")).toBeInTheDocument();
    });
  });

  describe("TraceView", () => {
    it("should render execution steps with tables used and timing", () => {
      render(<TraceView response={mockResponse} />);
      expect(screen.getByText(/Retrieve schema for item and store sales/i)).toBeInTheDocument();
      expect(screen.getByText(/store_sales, item, date_dim/i)).toBeInTheDocument();
      expect(screen.getByText("186ms")).toBeInTheDocument();
    });
  });

  describe("ResultCanvas", () => {
    it("should switch between tabs when clicked", () => {
      const handleTabChange = vi.fn();
      render(
        <ResultCanvas
          response={mockResponse}
          activeTab="chart"
          onTabChange={handleTabChange}
        />
      );

      const tableTab = screen.getByRole("tab", { name: /Table|Bảng dữ liệu/i });
      fireEvent.click(tableTab);
      expect(handleTabChange).toHaveBeenCalledWith("table");
    });
  });

  it("opens the SQL attempt named by the verification lineage", () => {
    const response: QueryResponse = {
      ...mockResponse,
      turn_id: "55555555-5555-4555-8555-555555555555",
      analysis_context: {
        context_hash: "scope-1",
        metrics: [{ metric_id: "net_revenue", label: "Net revenue" }],
        period: { kind: "range", start: "1995-01-01", end_exclusive: "1996-01-01" },
      },
      verification: {
        overall_verdict: "verified",
        facts: [{
          fact_id: "fact-1",
          task_id: "t1",
          artifact_key: "t1:att-2",
          attempt_id: "att-2",
          sql_hash: "hash-2",
          verdict: "verified",
          display_value: "2",
        }],
        artifact_lineage: [{
          task_id: "t1",
          artifact_key: "t1:att-2",
          attempt_id: "att-2",
          sql_hash: "hash-2",
          lineage_valid: true,
          status: "SUCCESS",
        }],
      },
      artifacts: [
        {
          artifact_id: "query-1",
          task_id: "t1",
          attempt_id: "att-1",
          sql_hash: "hash-1",
          sql: "SELECT 1 AS value",
          dialect: "duckdb",
          status: "SUCCESS",
        },
        {
          artifact_id: "query-2",
          task_id: "t1",
          attempt_id: "att-2",
          sql_hash: "hash-2",
          sql: "SELECT 2 AS value",
          dialect: "duckdb",
          status: "SUCCESS",
        },
      ],
    };

    render(
      <LanguageProvider initialLocale="en">
        <TurnResult response={response} />
      </LanguageProvider>
    );

    fireEvent.click(screen.getAllByRole("button", { name: "Inspect evidence" })[0]);
    const panel = screen.getByRole("tabpanel");
    expect(panel.textContent).toContain("SELECT 2 AS value");
    expect(panel.textContent).not.toContain("SELECT 1 AS value");
  });

  it("preserves Decimal metadata when building the workspace table from a query artifact", async () => {
    const response: QueryResponse = {
      ...mockResponse,
      status: "PARTIAL",
      response_package: undefined,
      output_artifacts: [],
      data: undefined,
      columns: undefined,
      artifacts: [{
        artifact_id: "decimal-query",
        task_id: "task-decimal",
        attempt_id: "attempt-decimal",
        sql_hash: "hash-decimal",
        sql: "SELECT amount FROM revenue ORDER BY amount",
        dialect: "duckdb",
        status: "SUCCESS",
        columns: ["amount"],
        data: [{ amount: "2.00" }, { amount: "10.00" }],
        data_schema_version: 1,
        data_encoding: "typed-v1",
        column_types: { amount: { type: "DECIMAL", precision: 38, scale: 2 } },
        row_count: 2,
      }],
    };

    render(
      <LanguageProvider initialLocale="en">
        <TurnResult response={response} />
      </LanguageProvider>
    );

    fireEvent.click(document.querySelector("summary")!);
    await screen.findByRole("tab", { name: /table/i });
    fireEvent.click(screen.getByRole("button", { name: /amount/i }));
    const tables = screen.getAllByRole("table");
    const rows = within(tables[tables.length - 1]).getAllByRole("row");
    expect(rows[1]).toHaveTextContent("2.00");
    expect(rows[2]).toHaveTextContent("10.00");
  });
});
