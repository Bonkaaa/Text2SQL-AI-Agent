import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, act } from "@testing-library/react";
import { SQLViewer } from "../SQLViewer";
import { QueryArtifact, AnalysisTask } from "@/types/api";
import { LanguageProvider } from "@/context/LanguageContext";

const renderSqlViewer = (ui: React.ReactElement) =>
  render(<LanguageProvider initialLocale="en">{ui}</LanguageProvider>);

describe("SQLViewer Multi-Query & Formatting (TDD)", () => {
  beforeEach(() => {
    Object.assign(navigator, {
      clipboard: {
        writeText: vi.fn().mockResolvedValue(undefined),
      },
    });
  });

  it("should render single SQL query with badges and line numbers", () => {
    const singleSql = "SELECT i_item_id, ss_net_paid FROM store_sales LIMIT 5;";
    renderSqlViewer(<SQLViewer sql={singleSql} dialect="duckdb" isAstVerified={true} />);

    expect(screen.getByText("AST Verified")).toBeInTheDocument();
    expect(screen.getByText("DUCKDB")).toBeInTheDocument();
    expect(screen.getByText(/SELECT/)).toBeInTheDocument();
    expect(screen.getByText(/store_sales/)).toBeInTheDocument();
    // No query selector tabs when only 1 query
    expect(screen.queryByRole("tablist")).not.toBeInTheDocument();
  });

  it("should render multi-query selector tabs when multiple artifacts exist", () => {
    const artifacts: QueryArtifact[] = [
      {
        artifact_id: "art_1",
        task_id: "task_1",
        sql: "SELECT SUM(ss_net_paid) FROM store_sales;",
        dialect: "duckdb",
        status: "SUCCESS",
        row_count: 1,
        execution_time_ms: 120,
        tables_used: ["store_sales"],
      },
      {
        artifact_id: "art_2",
        task_id: "task_2",
        sql: "SELECT SUM(ws_net_paid) FROM web_sales;",
        dialect: "duckdb",
        status: "SUCCESS",
        row_count: 1,
        execution_time_ms: 250,
        tables_used: ["web_sales"],
      },
    ];

    const tasks: AnalysisTask[] = [
      { task_id: "task_1", description: "Aggregate store sales", status: "COMPLETED" },
      { task_id: "task_2", description: "Aggregate web sales", status: "COMPLETED" },
    ];

    renderSqlViewer(
      <SQLViewer
        artifacts={artifacts}
        tasks={tasks}
        sql={artifacts[1].sql}
      />
    );

    // Should render multi-query switcher
    expect(screen.getByRole("tablist")).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /Aggregate store sales/i })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /Aggregate web sales/i })).toBeInTheDocument();

    // Default active is first query or primary
    expect(screen.getByText(/store_sales/i)).toBeInTheDocument();

    // Switch to query 2
    const tab2 = screen.getByRole("tab", { name: /Aggregate web sales/i });
    fireEvent.click(tab2);

    expect(screen.getByText(/web_sales/i)).toBeInTheDocument();
    expect(screen.getAllByText("250ms").length).toBeGreaterThanOrEqual(1);
  });

  it("should copy the active SQL query when Copy SQL is clicked", async () => {
    const singleSql = "SELECT count(*) FROM item;";
    renderSqlViewer(<SQLViewer sql={singleSql} />);

    const copyBtn = screen.getByRole("button", { name: /Copy SQL/i });
    await act(async () => {
      fireEvent.click(copyBtn);
      await Promise.resolve();
    });

    expect(navigator.clipboard.writeText).toHaveBeenCalledWith(
      expect.stringContaining("SELECT")
    );
  });

  it("shows SQL punctuation and copies the original query", async () => {
    const sql = "SELECT r.r_name, 1 - l_discount AS adjusted FROM region r;";
    const { container } = renderSqlViewer(<SQLViewer sql={sql} />);

    const visibleLines = Array.from(
      container.querySelectorAll('[data-sql-canvas] pre > span:nth-child(even)')
    ).map((line) => line.textContent ?? "");
    const visibleSql = visibleLines.join("\n");
    const copyButton = screen.getByRole("button", { name: /Copy SQL/i });

    await act(async () => {
      fireEvent.click(copyButton);
      await Promise.resolve();
    });

    expect(visibleSql).toContain("r.r_name");
    expect(visibleSql).toContain("1 - l_discount");
    expect(navigator.clipboard.writeText).toHaveBeenCalledWith(sql);
  });

  it("copies the exact source SQL, including quoted identifiers and literals", async () => {
    const sql = 'select o_orderdate::DATE AS "Ngày", \'north  and south\' || \'end\' FROM orders';
    const { container } = renderSqlViewer(<SQLViewer sql={sql} />);
    const canvas = container.querySelector("[data-sql-canvas]");
    expect(canvas?.textContent).toContain('"Ngày"');
    expect(canvas?.textContent).toContain("'north  and south' || 'end'");
    await act(async () => {
      fireEvent.click(screen.getByRole("button", { name: /Copy SQL/i }));
      await Promise.resolve();
    });
    expect(navigator.clipboard.writeText).toHaveBeenCalledWith(sql);
  });

  it("does not print internal task instructions in the SQL filename or tabs", () => {
    const artifacts: QueryArtifact[] = [
      { artifact_id: "a1", task_id: "t1", sql: "SELECT 1", dialect: "duckdb", status: "SUCCESS" },
      { artifact_id: "a2", task_id: "t2", sql: "SELECT 2", dialect: "duckdb", status: "SUCCESS" },
    ];
    const tasks: AnalysisTask[] = [
      { task_id: "t1", description: "Compare revenue\n=== CANONICAL BACKEND ANALYSIS SCOPE (AUTHORITATIVE) ===\nInternal instructions", status: "COMPLETED" },
      { task_id: "t2", description: "Second query", status: "COMPLETED" },
    ];
    const { container } = renderSqlViewer(<SQLViewer artifacts={artifacts} tasks={tasks} />);
    expect(screen.getByText("query_1.sql")).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /Compare revenue/ })).toBeInTheDocument();
    expect(container).not.toHaveTextContent("Internal instructions");
    expect(container).not.toHaveTextContent("CANONICAL BACKEND ANALYSIS SCOPE");
  });
});
