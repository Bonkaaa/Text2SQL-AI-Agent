import React from "react";
import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { LanguageProvider } from "@/context/LanguageContext";
import { AnalysisScopeBar } from "../AnalysisScopeBar";

const fullScopeContext: Record<string, unknown> = {
  schema_version: 1,
  context_id: "ctx-1",
  context_hash: "hash-abc",
  original_question: "So sánh doanh thu thuần theo khu vực quý 1 1995 so với quý trước",
  metrics: [
    {
      metric_id: "net_revenue",
      version: "tpch-v1",
      definition_source: "catalog",
      label: "Doanh thu thuần (Net Revenue)",
      display_unit: "USD",
      verification_status: "catalog_defined",
    },
    {
      metric_id: "adhoc_margin",
      definition_source: "user",
      label: "Biên lợi nhuận ước tính theo cấu phần đơn hàng",
      verification_status: "unverified_expression",
    },
  ],
  period: {
    kind: "range",
    start: "1995-01-01",
    end_exclusive: "1995-04-01",
    grain: "quarter",
  },
  baseline: {
    kind: "previous_period",
    source: "derived",
    start: "1994-10-01",
    end_exclusive: "1995-01-01",
    grain: "quarter",
  },
  date_role: "o_orderdate",
  dimensions: ["region.r_name", "nation.n_name"],
  filters: [
    {
      column: "orders.o_orderstatus",
      operator: "eq",
      value: "F",
      values: [],
    },
  ],
  sort: { by: "net_revenue", direction: "desc" },
  top_n: 10,
  assumptions: [
    {
      field: "date_role",
      source: "catalog_default",
      message: "Áp dụng ngày đặt hàng o_orderdate theo chuẩn danh mục doanh thu.",
    },
  ],
  source_id: "duckdb_tpch_main",
  source_trusted: true,
  business_reference_date: "1998-08-02",
  analytics_timezone: "UTC",
};

describe("AnalysisScopeBar", () => {
  it("renders full scope metadata, assumptions, source/as-of, and invokes evidence callback", () => {
    const onInspectEvidence = vi.fn();

    render(
      <LanguageProvider initialLocale="vi">
        <AnalysisScopeBar
          analysisContext={fullScopeContext}
          verification={{
            facts: [
              {
                fact_id: "fact-1",
                task_id: "task-1",
                artifact_key: "art-1",
                attempt_id: "att-1",
                sql_hash: "sql-hash-1",
                verdict: "verified",
              },
            ],
          }}
          evidenceRef={{
            taskId: "task-1",
            factId: "fact-1",
            artifactKey: "art-1",
            attemptId: "att-1",
            sqlHash: "sql-hash-1",
          }}
          sourceCreatedAt="2026-12-11T08:00:00Z"
          sourceTitle="Phân tích khu vực Q1 1995"
          onInspectEvidence={onInspectEvidence}
        />
      </LanguageProvider>
    );

    expect(screen.getByRole("region", { name: "Phạm vi phân tích" })).toBeInTheDocument();
    expect(screen.getByText("Doanh thu thuần (Net Revenue)")).toBeInTheDocument();
    expect(screen.getByText("(tpch-v1)")).toBeInTheDocument();
    expect(screen.getByText(/Biểu thức chưa chuẩn hóa danh mục/)).toBeInTheDocument();
    expect(screen.getByText("1995-01-01 đến trước 1995-04-01 (quarter)")).toBeInTheDocument();
    expect(screen.getByText(/1994-10-01 đến trước 1995-01-01/)).toBeInTheDocument();
    expect(screen.getByText("o_orderdate")).toBeInTheDocument();
    expect(screen.getByText("region.r_name")).toBeInTheDocument();
    expect(screen.getByText("orders.o_orderstatus eq F")).toBeInTheDocument();
    expect(screen.getByText(/Áp dụng ngày đặt hàng o_orderdate/)).toBeInTheDocument();
    expect(screen.getByText(/1998-08-02/)).toBeInTheDocument();
    expect(screen.getByText("duckdb_tpch_main")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Xem bằng chứng" }));
    expect(onInspectEvidence).toHaveBeenCalledTimes(1);
    expect(onInspectEvidence).toHaveBeenCalledWith({
      taskId: "task-1",
      factId: "fact-1",
      artifactKey: "art-1",
      attemptId: "att-1",
      sqlHash: "sql-hash-1",
    });
  });

  it("renders stale/untrusted source notice and dropped reference notice", () => {
    render(
      <LanguageProvider initialLocale="en">
        <AnalysisScopeBar
          analysisContext={{
            ...fullScopeContext,
            source_trusted: false,
            source_untrusted_reason: "DuckDB WAL file modified after snapshot.",
            dropped_reference_notice: "Metric changed; previous turn filters were cleared.",
          }}
          evidenceDisabledReason="Evidence panel awaiting workspace hook."
        />
      </LanguageProvider>
    );

    const note = screen.getByRole("note");
    expect(note).toHaveTextContent("Unverified source snapshot");
    expect(note).toHaveTextContent("DuckDB WAL file modified after snapshot.");
    expect(note).toHaveTextContent("Follow-up reference was reset");

    const disabledBtn = screen.getByRole("button", { name: "Inspect evidence" });
    expect(disabledBtn).toBeDisabled();
    expect(disabledBtn).toHaveAttribute("title", "Evidence panel awaiting workspace hook.");
  });

  it("handles legacy null analysisContext without parsing SQL or fabricating scope", () => {
    render(
      <LanguageProvider initialLocale="en">
        <AnalysisScopeBar
          analysisContext={null}
          sourceCreatedAt="2026-12-10T10:00:00Z"
        />
      </LanguageProvider>
    );

    expect(
      screen.getByText("Structured scope metadata is not available for this result.")
    ).toBeInTheDocument();
    expect(screen.queryByText("o_orderdate")).not.toBeInTheDocument();
  });

  it("hides all scope details when restricted", () => {
    const onInspectEvidence = vi.fn();
    render(
      <LanguageProvider initialLocale="vi">
        <AnalysisScopeBar
          analysisContext={fullScopeContext}
          restricted={true}
          sourceTitle="DO-NOT-LEAK-SOURCE"
          sourceCreatedAt="2026-12-11T08:00:00Z"
          onInspectEvidence={onInspectEvidence}
        />
      </LanguageProvider>
    );

    expect(
      screen.getByText("Thông tin phạm vi được ẩn theo quyền truy cập hiện tại của bạn.")
    ).toBeInTheDocument();
    expect(screen.queryByText("Doanh thu thuần (Net Revenue)")).not.toBeInTheDocument();
    expect(screen.queryByText("DO-NOT-LEAK-SOURCE")).not.toBeInTheDocument();
    expect(screen.queryByRole("button", { name: "Xem bằng chứng" })).not.toBeInTheDocument();
  });

  it("R5 & R6: renders sample_floor in full and compact modes without other filters and shows explicit exclusive end dates", () => {
    const sampleFloorOnlyContext: Record<string, unknown> = {
      schema_version: 1,
      context_id: "ctx-floor",
      context_hash: "hash-floor",
      original_question: "Top suppliers with at least 30 orders",
      metrics: [
        {
          metric_id: "late_delivery_rate",
          version: "1.0.0",
          label: "Late delivery rate",
          display_unit: "%",
          verification_status: "catalog_defined",
        },
      ],
      period: {
        kind: "range",
        start: "1995-01-01",
        end_exclusive: "1995-04-01",
        grain: "quarter",
      },
      baseline: {
        kind: "previous_period",
        source: "derived",
        start: "1994-10-01",
        end_exclusive: "1995-01-01",
        grain: "quarter",
      },
      sample_floor: {
        metric_or_column: "order_count",
        operator: "gte",
        min_count: 30,
      },
    };

    const view = render(
      <LanguageProvider initialLocale="en">
        <AnalysisScopeBar analysisContext={sampleFloorOnlyContext} />
      </LanguageProvider>
    );

    expect(screen.getByText("1995-01-01 to before 1995-04-01 (quarter)")).toBeInTheDocument();
    expect(screen.getByText(/1994-10-01 to before 1995-01-01/)).toBeInTheDocument();
    expect(screen.getByText("order_count >= 30")).toBeInTheDocument();
    const englishConstraintCard = screen.getByText("order_count >= 30").closest("div.rounded-lg");
    expect(englishConstraintCard?.textContent?.match(/Sample floor/g)).toHaveLength(1);
    view.unmount();

    render(
      <LanguageProvider initialLocale="vi">
        <AnalysisScopeBar compact analysisContext={sampleFloorOnlyContext} />
      </LanguageProvider>
    );

    expect(screen.getByText("1995-01-01 đến trước 1995-04-01 (quarter)")).toBeInTheDocument();
    expect(screen.getByText("order_count >= 30")).toBeInTheDocument();
    const vietnameseConstraintCard = screen.getByText("order_count >= 30").closest("div.rounded-lg");
    expect(vietnameseConstraintCard?.textContent?.match(/Ngưỡng mẫu tối thiểu/g)).toHaveLength(1);
  });
});
