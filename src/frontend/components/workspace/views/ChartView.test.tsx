import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import * as ChartViewModule from "./ChartView";
import { ChartView } from "./ChartView";
import type { QueryResponse } from "@/types/api";

vi.mock("@/context/LanguageContext", () => ({
  useLanguage: () => ({
    language: "vi",
    locale: "en",
    t: (key: string) => key,
  }),
}));

it("formats chart tooltips in the selected locale without rounding canonical values", () => {
  expect(ChartViewModule.formatChartTooltipEntry(
    "1234567.8900", "revenue", undefined, [], undefined, undefined, "vi"
  )).toEqual(["1.234.567,8900", "revenue"]);
});

let rectSpy: { mockRestore: () => void } | null = null;

function mockRechartsBoundingRect() {
  return vi
    .spyOn(HTMLElement.prototype, "getBoundingClientRect")
    .mockImplementation(function (this: HTMLElement) {
      const isContainer = this.classList?.contains("recharts-responsive-container");
      const width = isContainer ? 640 : 40;
      const height = isContainer ? 340 : 14;
      return {
        width,
        height,
        top: 0,
        left: 0,
        bottom: height,
        right: width,
        x: 0,
        y: 0,
        toJSON: () => ({}),
      } as DOMRect;
    });
}

describe("ChartView canonical typed-v1 fallback", () => {
  afterEach(() => {
    rectSpy?.mockRestore();
    rectSpy = null;
  });
  it("plots explicitly typed decimal columns without mutating canonical data and ignores numeric-looking VARCHAR", () => {
    const response: QueryResponse = {
      session_id: "sess-1",
      status: "COMPLETED",
      question: "Doanh thu theo phân khúc",
      columns: ["segment", "net_revenue", "order_count", "numeric_looking_code"],
      data_schema_version: 1,
      data_encoding: "typed-v1",
      column_types: {
        segment: { type: "string" },
        net_revenue: { type: "decimal", precision: 38, scale: 4 },
        order_count: { type: "integer" },
        numeric_looking_code: { type: "string" },
      },
      data: [
        {
          segment: "AUTOMOBILE",
          net_revenue: "260320364.7229",
          order_count: 42,
          numeric_looking_code: "12345.67",
        },
        {
          segment: "BUILDING",
          net_revenue: "12345678901234567890.1234",
          order_count: 19,
          numeric_looking_code: "99999.99",
        },
      ],
    };

    render(<ChartView response={response} />);

    expect(screen.queryByText("workspace.noChart")).not.toBeInTheDocument();
    expect(screen.getByText("segment")).toBeInTheDocument();
    expect(screen.getByText("net_revenue, order_count")).toBeInTheDocument();
    expect(screen.queryByText(/numeric_looking_code/)).not.toBeInTheDocument();

    // Canonical response data must never be mutated to float
    expect(response.data?.[0].net_revenue).toBe("260320364.7229");
    expect(response.data?.[1].net_revenue).toBe("12345678901234567890.1234");
    expect(response.data?.[0].numeric_looking_code).toBe("12345.67");
  });

  it("preserves legacy untyped fallback behavior without guessing numeric strings", () => {
    const response: QueryResponse = {
      session_id: "sess-legacy",
      status: "COMPLETED",
      question: "Legacy payload",
      columns: ["segment", "amount", "code_str"],
      data: [{ segment: "ASIA", amount: 100, code_str: "555.55" }],
    };

    render(<ChartView response={response} />);

    expect(screen.queryByText("workspace.noChart")).not.toBeInTheDocument();
    expect(screen.getByText("amount")).toBeInTheDocument();
    expect(screen.queryByText(/code_str/)).not.toBeInTheDocument();
  });

  it("projects typed-v1 decimal strings on explicit ChartArtifact using sibling TableArtifact column_types without mutating source data", () => {
    const chartRows = [
      { segment: "FURNITURE", net_revenue: "9876543210123456.7891" },
      { segment: "HOUSEHOLD", net_revenue: "123456.7890" },
    ];
    const response: QueryResponse = {
      session_id: "sess-chart-typed",
      status: "COMPLETED",
      question: "Biểu đồ doanh thu typed-v1",
      response_package: {
        artifacts: [
          {
            type: "table",
            task_id: "task_rev",
            title: "Bảng doanh thu",
            columns: ["segment", "net_revenue"],
            rows: chartRows,
            data_schema_version: 1,
            data_encoding: "typed-v1",
            column_types: {
              segment: { type: "string" },
              net_revenue: { type: "decimal", precision: 38, scale: 4 },
            },
          },
          {
            type: "chart",
            task_id: "task_rev",
            chart_type: "bar",
            title: "Doanh thu thuần",
            x_key: "segment",
            y_keys: ["net_revenue"],
            data: chartRows,
          },
        ],
      },
    };

    render(<ChartView response={response} />);

    expect(screen.queryByText("workspace.noChart")).not.toBeInTheDocument();
    expect(screen.getByText("segment")).toBeInTheDocument();
    expect(screen.getByText("net_revenue")).toBeInTheDocument();
    expect(chartRows[0].net_revenue).toBe("9876543210123456.7891");
  });

  it("ignores blank decimal strings and falls through empty sibling TableArtifact column_types", () => {
    const response: QueryResponse = {
      session_id: "sess-chart-blank",
      status: "COMPLETED",
      question: "Fallback column_types & blank decimal string",
      artifacts: [
        {
          artifact_id: "art-1",
          task_id: "task_gap",
          sql: "SELECT segment, net_revenue FROM t",
          dialect: "duckdb",
          status: "SUCCESS",
          columns: ["segment", "net_revenue"],
          column_types: {
            segment: { type: "string" },
            net_revenue: { type: "decimal", precision: 38, scale: 4 },
          },
          data: [
            { segment: "EMPTY_ROW", net_revenue: "   " },
            { segment: "REAL_ROW", net_revenue: "420.5000" },
          ],
        },
      ],
      response_package: {
        artifacts: [
          {
            type: "table",
            task_id: "task_gap",
            title: "Empty metadata table",
            columns: ["segment", "net_revenue"],
            rows: [
              { segment: "EMPTY_ROW", net_revenue: "   " },
              { segment: "REAL_ROW", net_revenue: "420.5000" },
            ],
            column_types: {},
          },
          {
            type: "chart",
            task_id: "task_gap",
            chart_type: "bar",
            title: "Gap chart",
            x_key: "segment",
            y_keys: ["net_revenue"],
            data: [
              { segment: "EMPTY_ROW", net_revenue: "   " },
              { segment: "REAL_ROW", net_revenue: "420.5000" },
            ],
          },
        ],
      },
    };

    render(<ChartView response={response} />);

    expect(screen.queryByText("workspace.noChart")).not.toBeInTheDocument();
    expect(screen.getByText("net_revenue")).toBeInTheDocument();
    expect((response.artifacts?.[0].data?.[0] as Record<string, any>).net_revenue).toBe("   ");
  });

  it("reserves expanded Y-axis width for long formatted tick labels to avoid left-edge clipping", () => {
    const response: QueryResponse = {
      session_id: "sess-wide-ticks",
      status: "COMPLETED",
      question: "Large revenue values",
      response_package: {
        artifacts: [
          {
            type: "chart",
            task_id: "t1",
            chart_type: "bar",
            title: "Wide ticks",
            x_key: "region",
            y_keys: ["revenue"],
            data: [
              { region: "ASIA", revenue: 52100450123456 },
              { region: "EUROPE", revenue: 12345678901234 },
            ],
          },
        ],
      },
    };

    rectSpy = mockRechartsBoundingRect();

    const { container } = render(<ChartView response={response} disableAnimation />);
    const canvas = container.querySelector("[data-yaxis-width]");
    expect(canvas).not.toBeNull();
    expect(Number(canvas?.getAttribute("data-yaxis-width"))).toBeGreaterThan(100);
  });

  it("exposes accessible chart switcher state and disables Pie chart when negative values exist", () => {
    const response: QueryResponse = {
      session_id: "sess-negative-pie",
      status: "COMPLETED",
      question: "Contribution mix",
      response_package: {
        artifacts: [
          {
            type: "chart",
            task_id: "t1",
            chart_type: "pie",
            title: "Net contribution",
            x_key: "segment",
            y_keys: ["delta_pct"],
            data: [
              { segment: "AUTOMOBILE", delta_pct: 42.8 },
              { segment: "FURNITURE", delta_pct: -15.4 },
            ],
          },
        ],
      },
    };

    render(<ChartView response={response} />);

    const barBtn = screen.getByRole("button", { name: "workspace.chartBar" });
    const pieBtn = screen.getByRole("button", {
      name: /workspace\.chartPieDisabledNegative/i,
    });
    expect(barBtn).toHaveAttribute("aria-pressed", "true");
    expect(pieBtn).toBeDisabled();
    expect(pieBtn).toHaveAttribute("aria-pressed", "false");
  });

  it("projects uppercase DECIMAL negative strings and enforces negative-value Pie guard", () => {
    const response: QueryResponse = {
      session_id: "sess-upper-decimal-neg",
      status: "COMPLETED",
      question: "Negative uppercase DECIMAL",
      response_package: {
        artifacts: [
          {
            type: "table",
            task_id: "t-dec",
            title: "Decimal table",
            columns: ["segment", "delta_pct"],
            rows: [
              { segment: "AUTO", delta_pct: "42.80" },
              { segment: "FURN", delta_pct: "-15.40" },
            ],
            column_types: {
              segment: { type: "STRING" },
              delta_pct: { type: "DECIMAL", precision: 10, scale: 2 },
            },
          },
          {
            type: "chart",
            task_id: "t-dec",
            chart_type: "pie",
            title: "Contribution uppercase DECIMAL",
            x_key: "segment",
            y_keys: ["delta_pct"],
            data: [
              { segment: "AUTO", delta_pct: "42.80" },
              { segment: "FURN", delta_pct: "-15.40" },
            ],
          },
        ],
      },
    };

    render(<ChartView response={response} />);

    const barBtn = screen.getByRole("button", { name: "workspace.chartBar" });
    const pieBtn = screen.getByRole("button", {
      name: /workspace\.chartPieDisabledNegative/i,
    });
    expect(barBtn).toHaveAttribute("aria-pressed", "true");
    expect(pieBtn).toBeDisabled();
  });

  it("R2: preserves full Decimal string precision and series_labels in Pie labels, Legend, and Tooltip formatting", () => {
    const response: QueryResponse = {
      session_id: "sess-r2-decimal-precision",
      status: "COMPLETED",
      question: "Precision Pie & Legend",
      response_package: {
        artifacts: [
          {
            type: "table",
            task_id: "t-r2",
            title: "Extreme decimal precision",
            columns: ["segment", "net_revenue"],
            rows: [
              { segment: "WHALE", net_revenue: "123456789012345.678900" },
              { segment: "TINY", net_revenue: "0.000120" },
            ],
            column_types: {
              segment: { type: "STRING" },
              net_revenue: { type: "DECIMAL", precision: 38, scale: 6 },
            },
          },
          {
            type: "chart",
            task_id: "t-r2",
            chart_type: "pie",
            title: "Share by Segment",
            x_key: "segment",
            y_keys: ["net_revenue"],
            series_labels: { net_revenue: "Net Revenue (USD)" },
            data: [
              { segment: "WHALE", net_revenue: "123456789012345.678900" },
              { segment: "TINY", net_revenue: "0.000120" },
            ],
          },
        ],
      },
    };

    rectSpy = mockRechartsBoundingRect();

    const { container } = render(<ChartView response={response} disableAnimation />);

    // Pie SVG labels must preserve canonical Decimal precision instead of rounded float strings
    expect(container.textContent).toContain("123,456,789,012,345.678900");
    expect(container.textContent).toContain("0.000120");
    expect(screen.queryByText("0")).not.toBeInTheDocument();

    // Switch to Bar so Legend displays series_labels
    const barBtn = screen.getByRole("button", { name: "workspace.chartBar" });
    fireEvent.click(barBtn);
    expect(screen.getByText("Net Revenue (USD)")).toBeInTheDocument();

    // Tooltip formatter contract must return canonical Decimal string + series label (including negative)
    const formatChartTooltipEntry = (ChartViewModule as Record<string, unknown>)
      .formatChartTooltipEntry as
      | ((
          val: unknown,
          name: unknown,
          item: { dataKey?: unknown; payload?: Record<string, unknown> },
          rawRows: Record<string, unknown>[],
          seriesLabels?: Record<string, string>,
          fallbackKey?: string
        ) => [string, string])
      | undefined;

    expect(typeof formatChartTooltipEntry).toBe("function");
    const rawRows = [
      { segment: "WHALE", net_revenue: "123456789012345.678900" },
      { segment: "TINY", net_revenue: "0.000120" },
      { segment: "REFUND", net_revenue: "-0.000120" },
    ];
    expect(
      formatChartTooltipEntry!(
        123456789012345.67,
        "net_revenue",
        { dataKey: "net_revenue", payload: { __qpChartRowIdx: 0 } },
        rawRows,
        { net_revenue: "Net Revenue (USD)" }
      )
    ).toEqual(["123,456,789,012,345.678900", "Net Revenue (USD)"]);
    expect(
      formatChartTooltipEntry!(
        0.00012,
        "net_revenue",
        { dataKey: "net_revenue", payload: { __qpChartRowIdx: 1 } },
        rawRows,
        { net_revenue: "Net Revenue (USD)" }
      )
    ).toEqual(["0.000120", "Net Revenue (USD)"]);
    expect(
      formatChartTooltipEntry!(
        -0.00012,
        "net_revenue",
        { dataKey: "net_revenue", payload: { __qpChartRowIdx: 2 } },
        rawRows,
        { net_revenue: "Net Revenue (USD)" }
      )
    ).toEqual(["-0.000120", "Net Revenue (USD)"]);
  });

  it("R4: inserts explicit null gaps chronologically for missing time-series periods on Line/Area without mutating input or affecting categorical charts", () => {
    const monthlyGapResponse: QueryResponse = {
      session_id: "sess-r4-time-gap",
      status: "COMPLETED",
      question: "Monthly revenue trend",
      analysis_context: {
        schema_version: 1,
        period: {
          kind: "range",
          start: "1995-01-01",
          end_exclusive: "1995-04-01",
          grain: "month",
        },
      },
      response_package: {
        artifacts: [
          {
            type: "chart",
            task_id: "t-r4",
            chart_type: "line",
            title: "Monthly Revenue",
            x_key: "month",
            y_keys: ["revenue"],
            series_labels: { revenue: "Revenue (USD)" },
            // Deliberately out of order & missing 1995-02
            data: [
              { month: "1995-03", revenue: 300 },
              { month: "1995-01", revenue: 100 },
            ],
          },
        ],
      },
    };

    rectSpy = mockRechartsBoundingRect();

    const { container } = render(<ChartView response={monthlyGapResponse} disableAnimation />);
    const canvas = container.querySelector("[data-chart-gap-count]");
    expect(canvas).toHaveAttribute("data-chart-gap-count", "1");
    expect(container.textContent).toContain("1995-01");
    expect(container.textContent).toContain("1995-02");
    expect(container.textContent).toContain("1995-03");
    // Input must remain unmutated
    expect(monthlyGapResponse.response_package?.artifacts?.[0]).toMatchObject({
      data: [
        { month: "1995-03", revenue: 300 },
        { month: "1995-01", revenue: 100 },
      ],
    });

    const insertTimeSeriesGaps = (ChartViewModule as Record<string, unknown>)
      .insertTimeSeriesGaps as
      | ((
          rows: Record<string, unknown>[],
          xKey: string,
          yKeys: string[],
          grain?: string | null
        ) => Record<string, unknown>[])
      | undefined;

    expect(typeof insertTimeSeriesGaps).toBe("function");
    const gapRows = insertTimeSeriesGaps!(
      [
        { month: "1995-03", revenue: 300 },
        { month: "1995-01", revenue: 100 },
      ],
      "month",
      ["revenue"],
      "month"
    );
    expect(gapRows).toEqual([
      { month: "1995-01", revenue: 100 },
      { month: "1995-02", revenue: null },
      { month: "1995-03", revenue: 300 },
    ]);

    // Categorical or ambiguous x labels must remain untouched
    const categorical = [
      { bucket: "Q1-SPECIAL", revenue: 100 },
      { bucket: "EUROPE", revenue: 200 },
    ];
    expect(insertTimeSeriesGaps!(categorical, "bucket", ["revenue"], "month")).toBe(
      categorical
    );
  });

  it("R2 Round 2: preserves Decimal precision when Bar/Line/Area series key is literally 'value' with a display label", () => {
    const response: QueryResponse = {
      session_id: "sess-r2-key-value",
      status: "COMPLETED",
      question: "Series keyed as value with display label",
      response_package: {
        artifacts: [
          {
            type: "table",
            task_id: "t-r2-val",
            title: "Value column table",
            columns: ["period", "value"],
            rows: [
              { period: "A", value: "123456789012345.678900" },
              { period: "B", value: "0.000120" },
              { period: "C", value: "-0.000120" },
            ],
            column_types: {
              period: { type: "STRING" },
              value: { type: "DECIMAL", precision: 38, scale: 6 },
            },
          },
          {
            type: "chart",
            task_id: "t-r2-val",
            chart_type: "bar",
            title: "Value Key Chart",
            x_key: "period",
            y_keys: ["value"],
            series_labels: { value: "Revenue (USD)" },
            data: [
              { period: "A", value: "123456789012345.678900" },
              { period: "B", value: "0.000120" },
              { period: "C", value: "-0.000120" },
            ],
          },
        ],
      },
    };

    rectSpy = mockRechartsBoundingRect();
    render(<ChartView response={response} disableAnimation />);
    expect(screen.getByText("Revenue (USD)")).toBeInTheDocument();

    const formatChartTooltipEntry = (ChartViewModule as Record<string, unknown>)
      .formatChartTooltipEntry as (
      val: unknown,
      name: unknown,
      item: { dataKey?: unknown; payload?: Record<string, unknown> },
      rawRows: Record<string, unknown>[],
      seriesLabels?: Record<string, string>,
      fallbackKey?: string
    ) => [string, string];

    const rawRows = [
      { period: "A", value: "123456789012345.678900" },
      { period: "B", value: "0.000120" },
      { period: "C", value: "-0.000120" },
    ];

    // Bar/Line/Area: Recharts sets name="Revenue (USD)" and dataKey="value"
    expect(
      formatChartTooltipEntry(
        123456789012345.67,
        "Revenue (USD)",
        { dataKey: "value", payload: { __qpChartRowIdx: 0 } },
        rawRows,
        { value: "Revenue (USD)" }
      )
    ).toEqual(["123,456,789,012,345.678900", "Revenue (USD)"]);

    expect(
      formatChartTooltipEntry(
        0.00012,
        "Revenue (USD)",
        { dataKey: "value", payload: { __qpChartRowIdx: 1 } },
        rawRows,
        { value: "Revenue (USD)" }
      )
    ).toEqual(["0.000120", "Revenue (USD)"]);

    expect(
      formatChartTooltipEntry(
        -0.00012,
        "Revenue (USD)",
        { dataKey: "value", payload: { __qpChartRowIdx: 2 } },
        rawRows,
        { value: "Revenue (USD)" }
      )
    ).toEqual(["-0.000120", "Revenue (USD)"]);

    // Pie fallback with fallbackKey="value" still resolves slice label + series label
    expect(
      formatChartTooltipEntry(
        123456789012345.67,
        "A",
        { dataKey: "value", payload: { __qpChartRowIdx: 0 } },
        rawRows,
        { value: "Revenue (USD)" },
        "value"
      )
    ).toEqual(["123,456,789,012,345.678900", "A · Revenue (USD)"]);
  });

  it("R4 Round 2: inserts chronological null gaps for numeric 4-digit years on Line & Area without mutating rows or altering small integers", () => {
    const numericYearResponse: QueryResponse = {
      session_id: "sess-r4-numeric-year",
      status: "COMPLETED",
      question: "Numeric year revenue trend",
      analysis_context: {
        schema_version: 1,
        period: {
          kind: "range",
          start: "1995-01-01",
          end_exclusive: "1998-01-01",
          grain: "year",
        },
      },
      response_package: {
        artifacts: [
          {
            type: "chart",
            task_id: "t-r4-yr",
            chart_type: "line",
            title: "Yearly Revenue",
            x_key: "year",
            y_keys: ["value"],
            series_labels: { value: "Revenue (USD)" },
            data: [
              { year: 1997, value: 75 },
              { year: 1995, value: 100 },
            ],
          },
        ],
      },
    };

    rectSpy = mockRechartsBoundingRect();
    const { container } = render(<ChartView response={numericYearResponse} disableAnimation />);
    const canvas = container.querySelector("[data-chart-gap-count]");
    expect(canvas).toHaveAttribute("data-chart-gap-count", "1");
    expect(container.textContent).toContain("1995");
    expect(container.textContent).toContain("1996");
    expect(container.textContent).toContain("1997");

    // Switch to Area -> must also keep null gap and render SVG dots for isolated observations
    fireEvent.click(screen.getByRole("button", { name: "workspace.chartArea" }));
    expect(container.querySelector("[data-chart-gap-count]")).toHaveAttribute(
      "data-chart-gap-count",
      "1"
    );
    expect(container.textContent).toContain("1996");
    expect(container.querySelectorAll(".recharts-area-dots circle").length).toBe(2);

    // Canonical input remains unmutated
    expect(numericYearResponse.response_package?.artifacts?.[0]).toMatchObject({
      data: [
        { year: 1997, value: 75 },
        { year: 1995, value: 100 },
      ],
    });

    const insertTimeSeriesGaps = (ChartViewModule as Record<string, unknown>)
      .insertTimeSeriesGaps as (
      rows: Record<string, unknown>[],
      xKey: string,
      yKeys: string[],
      grain?: string | null
    ) => Record<string, unknown>[];

    expect(
      insertTimeSeriesGaps(
        [
          { year: 1997, value: 75 },
          { year: 1995, value: 100 },
        ],
        "year",
        ["value"],
        "year"
      )
    ).toEqual([
      { year: 1995, value: 100 },
      { year: 1996, value: null },
      { year: 1997, value: 75 },
    ]);

    expect(
      insertTimeSeriesGaps(
        [
          { year: "1997", value: 75 },
          { year: "1995", value: 100 },
        ],
        "year",
        ["value"],
        "year"
      )
    ).toEqual([
      { year: "1995", value: 100 },
      { year: "1996", value: null },
      { year: "1997", value: 75 },
    ]);

    // Non-year integers, mixed types, and categorical labels remain untouched
    const smallInts = [
      { year: 1, value: 10 },
      { year: 3, value: 30 },
    ];
    expect(insertTimeSeriesGaps(smallInts, "year", ["value"], "year")).toBe(smallInts);

    const mixedTypes = [
      { year: 1995, value: 10 },
      { year: "1997", value: 30 },
    ];
    expect(insertTimeSeriesGaps(mixedTypes, "year", ["value"], "year")).toBe(mixedTypes);
  });

  it("R5 Round 2: treats explicit empty legacy recharts_config.data=[] as no chart instead of falling back to response.data", () => {
    const emptyCfgWithResponseData: QueryResponse = {
      session_id: "sess-r5-empty-cfg",
      status: "COMPLETED",
      question: "Empty legacy chart config",
      recharts_config: {
        type: "bar",
        x_axis: "name",
        series: ["amount"],
        data: [],
      },
      data: [{ name: "RESPONSE_DATA_ROW", amount: 200 }],
      columns: ["name", "amount"],
    };

    rectSpy = mockRechartsBoundingRect();
    const { unmount } = render(<ChartView response={emptyCfgWithResponseData} disableAnimation />);
    expect(screen.getByText("workspace.noChart")).toBeInTheDocument();
    unmount();

    const omittedDataCfg: QueryResponse = {
      session_id: "sess-r5-omitted-cfg",
      status: "COMPLETED",
      question: "Legacy chart omitting data property",
      recharts_config: {
        type: "bar",
        x_axis: "name",
        series: [{ key: "amount", label: "Amount (USD)" }],
      },
      data: [{ name: "RESPONSE_DATA_ROW", amount: 200 }],
      columns: ["name", "amount"],
    };

    render(<ChartView response={omittedDataCfg} disableAnimation />);
    expect(screen.getByText("Amount (USD)")).toBeInTheDocument();
  });

  it("R4 Round 3 (Finding 1): Area chart renders visible SVG dots for isolated points and mixed continuous+isolated segments without bridging the gap", () => {
    const mixedAreaResponse: QueryResponse = {
      session_id: "sess-r4-area-mixed",
      status: "COMPLETED",
      question: "Mixed continuous and isolated yearly Area chart",
      analysis_context: {
        schema_version: 1,
        period: {
          kind: "range",
          start: "1994-01-01",
          end_exclusive: "1998-01-01",
          grain: "year",
        },
      },
      response_package: {
        artifacts: [
          {
            type: "chart",
            task_id: "t-r4-area",
            chart_type: "area",
            title: "Yearly Area Mixed Gap",
            x_key: "year",
            y_keys: ["value"],
            series_labels: { value: "Revenue (USD)" },
            data: [
              { year: 1994, value: 85 },
              { year: 1995, value: 100 },
              { year: 1997, value: 75 },
            ],
          },
        ],
      },
    };

    rectSpy = mockRechartsBoundingRect();
    const { container } = render(<ChartView response={mixedAreaResponse} disableAnimation />);
    expect(container.querySelector("[data-chart-gap-count]")).toHaveAttribute(
      "data-chart-gap-count",
      "1"
    );
    const areaDots = container.querySelectorAll(".recharts-area-dots circle");
    expect(areaDots).toHaveLength(3);
    expect(container.textContent).toContain("1996");
  });

  it("R4 Round 3 (Finding 2): preserves 4-digit product/category keys when switching Bar -> Line -> Area even under period.grain='year'", () => {
    const partKeyResponse: QueryResponse = {
      session_id: "sess-r4-partkey",
      status: "COMPLETED",
      question: "Top products in 1995",
      analysis_context: {
        schema_version: 1,
        period: {
          kind: "range",
          start: "1995-01-01",
          end_exclusive: "1996-01-01",
          grain: "year",
        },
        dimensions: ["part.p_partkey"],
      },
      response_package: {
        artifacts: [
          {
            type: "chart",
            task_id: "t-partkey",
            chart_type: "bar",
            title: "Top products",
            x_key: "p_partkey",
            y_keys: ["value"],
            data: [
              { p_partkey: 1003, value: 100 },
              { p_partkey: 1001, value: 75 },
            ],
          },
        ],
      },
    };

    rectSpy = mockRechartsBoundingRect();
    const { container, unmount } = render(<ChartView response={partKeyResponse} disableAnimation />);

    const assertPreservesProductOrder = () => {
      expect(container.querySelector("[data-chart-gap-count]")).toHaveAttribute(
        "data-chart-gap-count",
        "0"
      );
      const xTicks = Array.from(container.querySelectorAll(".recharts-xAxis text")).map(
        (n) => n.textContent
      );
      expect(xTicks).toEqual(["1003", "1001"]);
      expect(xTicks).not.toContain("1002");
    };

    assertPreservesProductOrder();
    fireEvent.click(screen.getByRole("button", { name: "workspace.chartLine" }));
    assertPreservesProductOrder();
    fireEvent.click(screen.getByRole("button", { name: "workspace.chartArea" }));
    assertPreservesProductOrder();
    unmount();

    // Even without analysis_context.dimensions, non-temporal 4-digit keys like sku_code must stay categorical
    const skuResponse: QueryResponse = {
      session_id: "sess-r4-sku",
      status: "COMPLETED",
      question: "Revenue by SKU code",
      analysis_context: {
        schema_version: 1,
        period: {
          kind: "range",
          start: "1995-01-01",
          end_exclusive: "1998-01-01",
          grain: "year",
        },
      },
      response_package: {
        artifacts: [
          {
            type: "chart",
            task_id: "t-sku",
            chart_type: "line",
            title: "SKU ranking",
            x_key: "sku_code",
            y_keys: ["value"],
            data: [
              { sku_code: 1997, value: 75 },
              { sku_code: 1995, value: 100 },
            ],
          },
        ],
      },
    };
    const skuRender = render(<ChartView response={skuResponse} disableAnimation />);
    expect(skuRender.container.querySelector("[data-chart-gap-count]")).toHaveAttribute(
      "data-chart-gap-count",
      "0"
    );
    const skuTicks = Array.from(skuRender.container.querySelectorAll(".recharts-xAxis text")).map(
      (n) => n.textContent
    );
    expect(skuTicks).toEqual(["1997", "1995"]);
    expect(skuTicks).not.toContain("1996");
  });

  it("R2 Round 3 (Finding 3): resolves series_labels once per real dataKey in multi-series tooltips even when a label matches another key", () => {
    const multiSeriesResponse: QueryResponse = {
      session_id: "sess-r2-multiseries-collision",
      status: "COMPLETED",
      question: "Multi-series DECIMAL with colliding label",
      response_package: {
        artifacts: [
          {
            type: "table",
            task_id: "t-ms",
            title: "Multi-series DECIMAL",
            columns: ["period", "value", "revenue"],
            rows: [{ period: "A", value: "50.000120", revenue: "75.678900" }],
            column_types: {
              period: { type: "STRING" },
              value: { type: "DECIMAL", precision: 18, scale: 6 },
              revenue: { type: "DECIMAL", precision: 18, scale: 6 },
            },
          },
          {
            type: "chart",
            task_id: "t-ms",
            chart_type: "bar",
            title: "Value & Revenue Bar",
            x_key: "period",
            y_keys: ["value", "revenue"],
            series_labels: { value: "revenue", revenue: "Gross revenue" },
            data: [{ period: "A", value: "50.000120", revenue: "75.678900" }],
          },
        ],
      },
    };

    rectSpy = mockRechartsBoundingRect();
    const { container } = render(<ChartView response={multiSeriesResponse} disableAnimation />);

    // Legend preserves distinct labels matching series_labels
    const legendItems = Array.from(container.querySelectorAll(".recharts-legend-item-text")).map(
      (n) => n.textContent
    );
    expect(legendItems).toEqual(["revenue", "Gross revenue"]);

    const formatChartTooltipEntry = (ChartViewModule as Record<string, unknown>)
      .formatChartTooltipEntry as (
      val: unknown,
      name: unknown,
      item: { dataKey?: unknown; payload?: Record<string, unknown> },
      rawRows: Record<string, unknown>[],
      seriesLabels?: Record<string, string>,
      fallbackKey?: string
    ) => [string, string];

    const rawRows = [{ period: "A", value: "50.000120", revenue: "75.678900" }];
    const seriesLabels = { value: "revenue", revenue: "Gross revenue" };

    // Must resolve label once from item.dataKey ("value" -> "revenue"), NOT double-lookup into "Gross revenue"
    expect(
      formatChartTooltipEntry(
        50.00012,
        "revenue",
        { dataKey: "value", payload: { __qpChartRowIdx: 0 } },
        rawRows,
        seriesLabels
      )
    ).toEqual(["50.000120", "revenue"]);

    expect(
      formatChartTooltipEntry(
        75.6789,
        "Gross revenue",
        { dataKey: "revenue", payload: { __qpChartRowIdx: 0 } },
        rawRows,
        seriesLabels
      )
    ).toEqual(["75.678900", "Gross revenue"]);
  });

  it("R4 Round 4: reads analysis_context.baseline alongside period for year bounds and avoids bridging 1996 on Line & Area in both row orders", () => {
    rectSpy = mockRechartsBoundingRect();

    const orders: Array<{
      label: string;
      rows: Array<{ year: number; value: number }>;
    }> = [
      {
        label: "ascending",
        rows: [
          { year: 1995, value: 100 },
          { year: 1997, value: 75 },
        ],
      },
      {
        label: "reversed",
        rows: [
          { year: 1997, value: 75 },
          { year: 1995, value: 100 },
        ],
      },
    ];

    for (const order of orders) {
      const originalSnapshot = order.rows.map((row) => ({ ...row }));
      const response: QueryResponse = {
        session_id: `sess-r4-baseline-${order.label}`,
        status: "COMPLETED",
        question: "Compare 1997 revenue vs 1995 baseline",
        analysis_context: {
          schema_version: 1,
          period: {
            kind: "range",
            start: "1997-01-01",
            end_exclusive: "1998-01-01",
            grain: "year",
          },
          baseline: {
            kind: "explicit",
            source: "explicit",
            start: "1995-01-01",
            end_exclusive: "1996-01-01",
            grain: "year",
          },
          dimensions: [],
        },
        response_package: {
          artifacts: [
            {
              type: "chart",
              task_id: `t-r4-baseline-${order.label}`,
              chart_type: "line",
              title: "Yearly revenue",
              x_key: "year",
              y_keys: ["value"],
              data: order.rows,
            },
          ],
        },
      };

      const { container, unmount } = render(<ChartView response={response} disableAnimation />);

      // Line mode: gap at 1996, 2 SVG dots (1995 & 1997), and SVG line curve does not bridge across 1996
      expect(container.querySelector("[data-chart-gap-count]")).toHaveAttribute(
        "data-chart-gap-count",
        "1"
      );
      const lineTicks = Array.from(
        container.querySelectorAll(".recharts-xAxis .recharts-cartesian-axis-tick-value")
      ).map((n) => n.textContent?.trim());
      expect(lineTicks).toEqual(["1995", "1996", "1997"]);
      expect(container.querySelectorAll(".recharts-line-dots circle")).toHaveLength(2);
      const lineCurves = Array.from(container.querySelectorAll(".recharts-line-curve"));
      for (const path of lineCurves) {
        const d = path.getAttribute("d") ?? "";
        expect(d).not.toMatch(/[LCQ]/i);
      }

      // Switch to Area mode: gap at 1996 preserved, 2 SVG dots, SVG area curve does not bridge across 1996
      fireEvent.click(screen.getByRole("button", { name: "workspace.chartArea" }));
      expect(container.querySelector("[data-chart-gap-count]")).toHaveAttribute(
        "data-chart-gap-count",
        "1"
      );
      const areaTicks = Array.from(
        container.querySelectorAll(".recharts-xAxis .recharts-cartesian-axis-tick-value")
      ).map((n) => n.textContent?.trim());
      expect(areaTicks).toEqual(["1995", "1996", "1997"]);
      expect(container.querySelectorAll(".recharts-area-dots circle")).toHaveLength(2);
      const areaCurves = Array.from(container.querySelectorAll(".recharts-area-curve"));
      for (const path of areaCurves) {
        const d = path.getAttribute("d") ?? "";
        expect(d).not.toMatch(/[LCQ]/i);
      }

      // Canonical input rows remain unmutated in their original order
      expect(response.response_package?.artifacts?.[0]).toMatchObject({
        data: originalSnapshot,
      });

      unmount();
    }
  });

  it("R4 Round 4 counter-case: keeps categorical guards intact with baseline present and rejects multi-year data when only a single-year period is scoped", () => {
    rectSpy = mockRechartsBoundingRect();

    // 1. Categorical p_partkey stays un-gapped and un-sorted across Bar -> Line -> Area even when baseline is present
    const partKeyWithBaseline: QueryResponse = {
      session_id: "sess-r4-partkey-baseline",
      status: "COMPLETED",
      question: "Top parts in 1997 vs 1995 baseline",
      analysis_context: {
        schema_version: 1,
        period: {
          kind: "range",
          start: "1997-01-01",
          end_exclusive: "1998-01-01",
          grain: "year",
        },
        baseline: {
          kind: "explicit",
          source: "explicit",
          start: "1995-01-01",
          end_exclusive: "1996-01-01",
          grain: "year",
        },
        dimensions: ["part.p_partkey"],
      },
      response_package: {
        artifacts: [
          {
            type: "chart",
            task_id: "t-r4-pk-base",
            chart_type: "bar",
            title: "Top parts",
            x_key: "p_partkey",
            y_keys: ["value"],
            data: [
              { p_partkey: 1003, value: 120 },
              { p_partkey: 1001, value: 80 },
            ],
          },
        ],
      },
    };

    const partRender = render(<ChartView response={partKeyWithBaseline} disableAnimation />);
    const assertCategoricalParts = () => {
      expect(partRender.container.querySelector("[data-chart-gap-count]")).toHaveAttribute(
        "data-chart-gap-count",
        "0"
      );
      const ticks = Array.from(
        partRender.container.querySelectorAll(".recharts-xAxis .recharts-cartesian-axis-tick-value")
      ).map((n) => n.textContent?.trim());
      expect(ticks).toEqual(["1003", "1001"]);
    };
    assertCategoricalParts();
    fireEvent.click(screen.getByRole("button", { name: "workspace.chartLine" }));
    assertCategoricalParts();
    fireEvent.click(screen.getByRole("button", { name: "workspace.chartArea" }));
    assertCategoricalParts();
    partRender.unmount();

    // 2. Single-year period WITHOUT baseline must NOT expand years (scope check remains enforced)
    const singlePeriodOnly: QueryResponse = {
      session_id: "sess-r4-single-period-no-baseline",
      status: "COMPLETED",
      question: "Year scoped strictly to 1997 without baseline",
      analysis_context: {
        schema_version: 1,
        period: {
          kind: "range",
          start: "1997-01-01",
          end_exclusive: "1998-01-01",
          grain: "year",
        },
        dimensions: [],
      },
      response_package: {
        artifacts: [
          {
            type: "chart",
            task_id: "t-r4-single-yr",
            chart_type: "line",
            title: "Single year scoped",
            x_key: "year",
            y_keys: ["value"],
            data: [
              { year: 1995, value: 100 },
              { year: 1997, value: 75 },
            ],
          },
        ],
      },
    };

    const singleRender = render(<ChartView response={singlePeriodOnly} disableAnimation />);
    expect(singleRender.container.querySelector("[data-chart-gap-count]")).toHaveAttribute(
      "data-chart-gap-count",
      "0"
    );
    const singleTicks = Array.from(
      singleRender.container.querySelectorAll(".recharts-xAxis .recharts-cartesian-axis-tick-value")
    ).map((n) => n.textContent?.trim());
    expect(singleTicks).toEqual(["1995", "1997"]);
    singleRender.unmount();
  });
});
