import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent } from "@testing-library/react";
import { SQLViewer } from "../SQLViewer";
import { QueryArtifact, AnalysisTask } from "@/types/api";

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
    render(<SQLViewer sql={singleSql} dialect="duckdb" isAstVerified={true} />);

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

    render(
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
    render(<SQLViewer sql={singleSql} />);

    const copyBtn = screen.getByRole("button", { name: /Copy SQL/i });
    fireEvent.click(copyBtn);

    expect(navigator.clipboard.writeText).toHaveBeenCalledWith(
      expect.stringContaining("SELECT")
    );
  });
});
