import React from "react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { act, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { LanguageProvider, useLanguage } from "@/context/LanguageContext";
import { ApiError } from "@/lib/api-client";
import AnalysisDetailPage from "../page";
import { SavedAnalysis } from "@/types/api";

const mocks = vi.hoisted(() => ({
  analysisId: "sa-detail-1",
  push: vi.fn(),
  useAuth: vi.fn(),
  fetchSavedAnalysis: vi.fn(),
  downloadSavedAnalysisExport: vi.fn(),
  updateSavedAnalysis: vi.fn(),
  deleteSavedAnalysis: vi.fn(),
  askQuery: vi.fn(),
  fetchConversationDetail: vi.fn(),
}));

vi.mock("next/navigation", () => ({
  useParams: () => ({ id: mocks.analysisId }),
  useRouter: () => ({ push: mocks.push }),
}));
vi.mock("@/context/AuthContext", () => ({ useAuth: mocks.useAuth }));
vi.mock("next/link", () => ({
  default: ({ href, children, ...rest }: React.AnchorHTMLAttributes<HTMLAnchorElement> & { href: string }) => (
    <a href={href} {...rest}>
      {children}
    </a>
  ),
}));
vi.mock("@/lib/api-client", async () => {
  const actual = await vi.importActual<typeof import("@/lib/api-client")>("@/lib/api-client");
  return {
    ...actual,
    fetchSavedAnalysis: mocks.fetchSavedAnalysis,
    downloadSavedAnalysisExport: mocks.downloadSavedAnalysisExport,
    updateSavedAnalysis: mocks.updateSavedAnalysis,
    deleteSavedAnalysis: mocks.deleteSavedAnalysis,
    askQuery: mocks.askQuery,
    fetchConversationDetail: mocks.fetchConversationDetail,
  };
});

const fullAnalysis: SavedAnalysis = {
  id: "sa-detail-1",
  title: "Regional Revenue Snapshot",
  source_conversation_id: "deleted-conv-99",
  source_turn_id: "turn-99",
  schema_version: 1,
  pinned: false,
  restricted: false,
  export_artifacts: [{
    artifact_key: "task-1:att-1",
    task_id: "task-1",
    title: "Regional revenue",
    columns: ["region", "revenue"],
    row_count: 1,
    total_row_count: 1,
    truncated: false,
  }],
  created_at: "2026-12-11T09:00:00Z",
  updated_at: "2026-12-11T09:00:00Z",
  snapshot: {
    schema_version: 1,
    source_conversation_id: "deleted-conv-99",
    source_turn_id: "turn-99",
    source_title: null,
    source_created_at: "2026-12-10T16:30:00Z",
    response: {
      status: "PARTIAL",
      question: "Net revenue in ASIA in 1995",
      response_type: "partial",
      is_partial: true,
      final_answer: "Net revenue in ASIA reached 123456789012345.678900 USD in 1995.",
      analysis_context: {
        schema_version: 1,
        context_id: "ctx-99",
        context_hash: "hash-99",
        original_question: "Net revenue in ASIA in 1995",
        metrics: [
          {
            metric_id: "net_revenue",
            version: "tpch-v1",
            label: "Net Revenue",
            display_unit: "USD",
            verification_status: "catalog_defined",
          },
        ],
        period: {
          kind: "range",
          start: "1995-01-01",
          end_exclusive: "1996-01-01",
          grain: "year",
        },
        date_role: "o_orderdate",
        assumptions: [
          {
            field: "date_role",
            source: "catalog_default",
            message: "Uses o_orderdate by default.",
          },
        ],
        source_trusted: false,
        source_untrusted_reason: "Warehouse snapshot changed after save.",
      },
      verification: {
        schema_version: 1,
        overall_verdict: "partial",
        facts: [
          {
            fact_id: "fact-1",
            metric_or_measure: "ASIA Net Revenue",
            canonical_value: "123456789012345.678900",
            display_value: "123456789012345.678900",
            numeric_type: "decimal",
            unit: "currency",
            currency: "USD",
            period_label: "1995",
            rank: 1,
            task_id: "task-1",
            artifact_key: "art-1",
            sql_hash: "hash-sql",
            verdict: "verified",
          },
        ],
        requirement_verdicts: [
          {
            requirement_id: "req-1",
            kind: "metric",
            summary: "ASIA 1995 Net Revenue",
            verdict: "satisfied",
            reason: "Matched task-1.",
          },
          {
            requirement_id: "req-2",
            kind: "comparison",
            summary: "1994 baseline",
            verdict: "missing",
            reason: "Skipped due to query cap.",
          },
        ],
        limitations: ["Baseline comparison for 1994 is missing."],
      },
      response_package: {
        direct_answer: "Net revenue in ASIA reached 123456789012345.678900 USD in 1995.",
        detailed_insight: ["ASIA holds rank #1 in this snapshot."],
        artifacts: [
          {
            type: "table",
            task_id: "task-1",
            title: "Regional revenue",
            columns: ["region", "revenue"],
            rows: [{ region: "ASIA", revenue: "123456789012345.678900" }],
          },
          {
            type: "chart",
            task_id: "task-1",
            chart_type: "bar",
            title: "Revenue by region",
            x_key: "region",
            y_keys: ["revenue"],
            data: [{ region: "ASIA", revenue: 123 }],
          },
        ],
        executed_queries: [{ task_id: "task-1", sql: "SELECT r_name AS region FROM region" }],
      },
    },
  },
};

function LocaleSwitch() {
  const { setLocale } = useLanguage();
  return <button type="button" onClick={() => setLocale("vi")}>Switch to Vietnamese</button>;
}

describe("AnalysisDetailPage", () => {
  beforeEach(() => {
    mocks.analysisId = "sa-detail-1";
    mocks.push.mockReset();
    mocks.useAuth.mockReset();
    mocks.fetchSavedAnalysis.mockReset();
    mocks.downloadSavedAnalysisExport.mockReset();
    mocks.updateSavedAnalysis.mockReset();
    mocks.deleteSavedAnalysis.mockReset();
    mocks.askQuery.mockReset();
    mocks.fetchConversationDetail.mockReset();

    mocks.useAuth.mockReturnValue({
      user: { id: "analyst-1", name: "Morgan Analyst", email: "morgan@example.com", role: "Analyst" },
      isAuthenticated: true,
    });
  });

  it("renders snapshot even when source chat was deleted, preserves canonical decimal string, and never calls askQuery/fetchConversationDetail", async () => {
    mocks.fetchSavedAnalysis.mockResolvedValue(fullAnalysis);

    render(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Regional Revenue Snapshot" })).toBeInTheDocument();
    });

    expect(mocks.fetchConversationDetail).not.toHaveBeenCalled();
    expect(mocks.askQuery).not.toHaveBeenCalled();
    expect(
      screen.getByText("Source conversation title unavailable (deleted or legacy).")
    ).toBeInTheDocument();
    expect(screen.getByText("Warehouse snapshot changed after save.")).toBeInTheDocument();
    expect(screen.getAllByText("123456789012345.678900").length).toBeGreaterThanOrEqual(2);
    expect(screen.getByText("Partial answer")).toBeInTheDocument();
    expect(screen.getByText("Baseline comparison for 1994 is missing.")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Retry" }));
    const rerunUrl = new URL(mocks.push.mock.calls[0][0], "https://querypilot.test");
    expect(rerunUrl.pathname).toBe("/workspace");
    expect(rerunUrl.searchParams.get("q")).toBe("Net revenue in ASIA in 1995");
    expect(rerunUrl.searchParams.get("reference_analysis_id")).toBe("sa-detail-1");
    expect(rerunUrl.searchParams.get("turn_id")).toMatch(/^[0-9a-f-]{36}$/i);

    mocks.downloadSavedAnalysisExport.mockResolvedValue(undefined);
    fireEvent.click(screen.getByRole("button", { name: "Download HTML report" }));
    await waitFor(() => expect(mocks.downloadSavedAnalysisExport).toHaveBeenCalled());
    expect(mocks.downloadSavedAnalysisExport.mock.calls[0].slice(0, 3)).toEqual(["sa-detail-1", "html", undefined]);
    expect(mocks.downloadSavedAnalysisExport.mock.calls[0][3]).toBeInstanceOf(AbortSignal);
    fireEvent.click(screen.getByText("CSV tables"));
    fireEvent.click(screen.getByRole("button", { name: /CSV · Regional revenue/ }));
    await waitFor(() => expect(mocks.downloadSavedAnalysisExport).toHaveBeenCalledTimes(2));
    expect(mocks.downloadSavedAnalysisExport.mock.calls[1].slice(0, 3)).toEqual(["sa-detail-1", "csv", "task-1:att-1"]);
    expect(mocks.downloadSavedAnalysisExport.mock.calls[1][3]).toBeInstanceOf(AbortSignal);

    // Keyboard tab switching to Chart shows accessible chart data table fallback
    const chartTab = screen.getByRole("tab", { name: "Chart" });
    fireEvent.click(chartTab);
    expect(screen.getByText("Chart data table")).toBeInTheDocument();
  });

  it("handles null snapshot and restricted analysis", async () => {
    mocks.fetchSavedAnalysis.mockResolvedValueOnce({
      ...fullAnalysis,
      snapshot: null,
    });

    const view = render(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("Snapshot unavailable")).toBeInTheDocument();
    });
    view.unmount();

    mocks.fetchSavedAnalysis.mockResolvedValueOnce({
      ...fullAnalysis,
      restricted: true,
      title: "Kết quả bị giới hạn theo quyền hiện tại",
      snapshot: {
        ...fullAnalysis.snapshot!,
        source_title: null,
        response: {
          status: "SECURITY_BLOCKED",
          response_type: "blocked",
          metadata: { projection_restricted: true, projection_reason: "ANALYST_PII_DENIED" },
        },
      },
    });
    render(
      <LanguageProvider initialLocale="vi">
        <AnalysisDetailPage />
      </LanguageProvider>
    );

    await waitFor(() => {
      expect(screen.getAllByText("Bị giới hạn").length).toBeGreaterThanOrEqual(1);
    });
    expect(screen.getByText("ANALYST_PII_DENIED")).toBeInTheDocument();
  });

  it("renders 404 state on ApiError 404 and supports delete redirect", async () => {
    mocks.fetchSavedAnalysis.mockRejectedValueOnce(new ApiError(404, "Not found"));

    const view = render(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("Saved analysis not found")).toBeInTheDocument();
    });

    mocks.fetchSavedAnalysis.mockResolvedValueOnce(fullAnalysis);
    mocks.deleteSavedAnalysis.mockResolvedValueOnce(undefined);
    mocks.useAuth.mockReturnValue({
      user: { id: "analyst-2", name: "Alex", email: "alex@example.com", role: "Analyst" },
      isAuthenticated: true,
    });
    view.rerender(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Regional Revenue Snapshot" })).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole("button", { name: "Delete" }));
    fireEvent.click(screen.getByRole("button", { name: "Delete snapshot" }));

    await waitFor(() => {
      expect(mocks.deleteSavedAnalysis).toHaveBeenCalledWith("sa-detail-1");
      expect(mocks.push).toHaveBeenCalledWith("/analyses");
    });
  });

  it("ignores a late pin response after navigating to another saved analysis", async () => {
    const analysisA = { ...fullAnalysis, id: "sa-a", title: "Analysis A" };
    const analysisB = { ...fullAnalysis, id: "sa-b", title: "Analysis B" };
    mocks.fetchSavedAnalysis.mockImplementation((id: string) =>
      Promise.resolve(id === "sa-a" ? analysisA : analysisB)
    );

    let resolvePin: (value: SavedAnalysis) => void = () => {};
    mocks.updateSavedAnalysis.mockImplementation(() => new Promise((resolve) => {
      resolvePin = resolve;
    }));
    mocks.analysisId = "sa-a";
    const view = render(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );

    await screen.findByRole("heading", { name: "Analysis A" });
    fireEvent.click(screen.getByRole("button", { name: "Pin to overview" }));

    mocks.analysisId = "sa-b";
    view.rerender(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );
    await screen.findByRole("heading", { name: "Analysis B" });

    await act(async () => {
      resolvePin({ ...analysisA, pinned: true });
    });
    expect(screen.getByRole("heading", { name: "Analysis B" })).toBeInTheDocument();
    expect(screen.queryByRole("heading", { name: "Analysis A" })).not.toBeInTheDocument();
  });

  it("clears the pending pin state when its response arrives after a locale reload", async () => {
    mocks.fetchSavedAnalysis.mockResolvedValue(fullAnalysis);
    let resolvePin: (value: SavedAnalysis) => void = () => {};
    mocks.updateSavedAnalysis.mockImplementation(() => new Promise<SavedAnalysis>((resolve) => {
      resolvePin = resolve;
    }));

    render(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
        <LocaleSwitch />
      </LanguageProvider>
    );

    await screen.findByRole("heading", { name: "Regional Revenue Snapshot" });
    fireEvent.click(screen.getByRole("button", { name: "Pin to overview" }));
    fireEvent.click(screen.getByRole("button", { name: "Switch to Vietnamese" }));
    await waitFor(() => expect(mocks.fetchSavedAnalysis).toHaveBeenCalledTimes(2));

    await act(async () => {
      resolvePin({ ...fullAnalysis, pinned: true });
    });
    await waitFor(() => {
      expect(screen.getByRole("button", { name: /ghim/i })).toBeEnabled();
    });
  });

  it("aborts a pending export when the viewed analysis changes", async () => {
    const analysisA = { ...fullAnalysis, id: "sa-a", title: "Analysis A" };
    const analysisB = { ...fullAnalysis, id: "sa-b", title: "Analysis B" };
    mocks.fetchSavedAnalysis.mockImplementation((id: string) =>
      Promise.resolve(id === "sa-a" ? analysisA : analysisB)
    );

    let resolveExport: () => void = () => {};
    mocks.downloadSavedAnalysisExport.mockImplementation(() => new Promise<void>((resolve) => {
      resolveExport = resolve;
    }));
    mocks.analysisId = "sa-a";
    const view = render(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );

    await screen.findByRole("heading", { name: "Analysis A" });
    fireEvent.click(screen.getByRole("button", { name: "Download HTML report" }));
    const signal = mocks.downloadSavedAnalysisExport.mock.calls[0][3] as AbortSignal | undefined;
    expect(signal).toBeDefined();

    mocks.analysisId = "sa-b";
    view.rerender(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );
    await screen.findByRole("heading", { name: "Analysis B" });
    expect(signal?.aborted).toBe(true);
    await act(async () => {
      resolveExport();
    });
  });

  it("R1: renders distinct entity_key group labels alongside identical metric_or_measure facts", async () => {
    mocks.fetchSavedAnalysis.mockResolvedValueOnce({
      ...fullAnalysis,
      snapshot: {
        ...fullAnalysis.snapshot!,
        response: {
          status: "COMPLETED",
          response_type: "answer",
          final_answer: "Grouped revenue by region in Q1 1995.",
          verification: {
            schema_version: 1,
            overall_verdict: "verified",
            facts: [
              {
                fact_id: "f_asia",
                metric_or_measure: "net_revenue",
                entity_key: { r_name: "ASIA" },
                display_value: "100.00",
                canonical_value: "100.00",
                period_label: "Q1 1995",
                task_id: "task-1",
                artifact_key: "art-1",
                sql_hash: "h1",
                verdict: "verified",
              },
              {
                fact_id: "f_europe",
                metric_or_measure: "net_revenue",
                entity_key: { r_name: "EUROPE" },
                display_value: "90.00",
                canonical_value: "90.00",
                period_label: "Q1 1995",
                task_id: "task-1",
                artifact_key: "art-1",
                sql_hash: "h1",
                verdict: "verified",
              },
            ],
          },
        },
      },
    });

    render(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );

    await waitFor(() => {
      expect(screen.getByText("ASIA")).toBeInTheDocument();
    });
    expect(screen.getByText("EUROPE")).toBeInTheDocument();
    expect(screen.getByText("100.00")).toBeInTheDocument();
    expect(screen.getByText("90.00")).toBeInTheDocument();
  });

  it("renders briefing in 5-step analytical order with numerator/denominator basis and exact evidence inspection", async () => {
    const richBriefing: SavedAnalysis = {
      ...fullAnalysis,
      snapshot: {
        ...fullAnalysis.snapshot!,
        source_title: "Q1 1995 APAC Briefing Chat",
        response: {
          ...fullAnalysis.snapshot!.response,
          artifacts: [
            {
              artifact_id: "task-1:att-1",
              task_id: "task-1",
              attempt_id: "att-1",
              sql_hash: "hash-sql",
              sql: "SELECT r_name AS region, SUM(l_extendedprice * (1 - l_discount)) AS revenue FROM region",
              dialect: "duckdb",
              status: "SUCCESS",
              row_count: 1,
            },
          ],
          verification: {
            ...fullAnalysis.snapshot!.response.verification!,
            artifact_lineage: [
              {
                artifact_key: "task-1:att-1",
                task_id: "task-1",
                attempt_id: "att-1",
                sql_hash: "hash-sql",
                status: "SUCCESS",
                lineage_valid: true,
                returned_row_count: 1,
                ui_projected_row_count: 1,
                is_sql_limited: false,
                is_truncated_at_cap: false,
              },
            ],
            facts: [
              {
                fact_id: "fact-1",
                metric_or_measure: "ASIA Share of Revenue",
                canonical_value: "34.50",
                display_value: "34.50%",
                numeric_type: "ratio_percent",
                unit: "percent",
                numerator: "123456789012345.678900",
                denominator: "357845765253175.880870",
                period_label: "1995",
                rank: 1,
                task_id: "task-1",
                attempt_id: "att-1",
                artifact_key: "task-1:att-1",
                sql_hash: "hash-sql",
                verdict: "verified",
              },
            ],
          },
        },
      },
    };
    mocks.fetchSavedAnalysis.mockResolvedValueOnce(richBriefing);

    render(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );

    await waitFor(() => {
      expect(screen.getByRole("heading", { name: "Regional Revenue Snapshot" })).toBeInTheDocument();
    });

    const scopeSection = screen.getByRole("region", { name: "Analysis scope" });
    const answerSection = screen.getByRole("region", { name: "Executive answer" });
    const dataSection = screen.getByRole("region", { name: "Data & charts" });
    const verificationSection = screen.getByRole("region", { name: "Verification & completeness" });
    const evidenceSection = screen.getByRole("region", { name: "Evidence & source" });

    const ordered = [scopeSection, answerSection, dataSection, verificationSection, evidenceSection];
    for (let i = 0; i < ordered.length - 1; i++) {
      expect(
        ordered[i].compareDocumentPosition(ordered[i + 1]) & Node.DOCUMENT_POSITION_FOLLOWING
      ).toBeTruthy();
    }

    expect(answerSection).toHaveTextContent("Net revenue in ASIA in 1995");
    expect(answerSection).toHaveTextContent("123456789012345.678900 / 357845765253175.880870");
    expect(dataSection).toHaveTextContent(/rows loaded in this snapshot/i);
    expect(evidenceSection).toHaveTextContent("Q1 1995 APAC Briefing Chat");

    const inspectButtons = screen.getAllByRole("button", { name: "Inspect evidence" });
    fireEvent.click(inspectButtons[0]);
    expect(evidenceSection).toHaveTextContent(/SELECT r_name AS region/i);
    expect(evidenceSection).toHaveTextContent(/l_discount/i);
    expect(screen.getByText(/exact verified SQL attempt/i)).toBeInTheDocument();
  });

  it("supports accessible CSV menu Escape/focus restore, empty-CSV disabled state, and export error retry", async () => {
    mocks.fetchSavedAnalysis.mockResolvedValueOnce(fullAnalysis);

    const view = render(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );

    const csvTrigger = await screen.findByRole("button", { name: /CSV tables/i });
    expect(csvTrigger).toHaveAttribute("aria-expanded", "false");
    fireEvent.click(csvTrigger);
    expect(csvTrigger).toHaveAttribute("aria-expanded", "true");

    fireEvent.keyDown(document, { key: "Escape" });
    expect(csvTrigger).toHaveAttribute("aria-expanded", "false");
    expect(csvTrigger).toHaveFocus();

    fireEvent.click(csvTrigger);
    mocks.downloadSavedAnalysisExport
      .mockRejectedValueOnce(new ApiError(502, "Export gateway timeout"))
      .mockResolvedValueOnce(undefined);

    fireEvent.click(screen.getByRole("button", { name: /CSV · Regional revenue/ }));
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("Export gateway timeout");

    const retryExportBtn = screen.getByRole("button", { name: "Retry export" });
    fireEvent.click(retryExportBtn);
    await waitFor(() => {
      expect(mocks.downloadSavedAnalysisExport).toHaveBeenCalledTimes(2);
      expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    });
    expect(mocks.downloadSavedAnalysisExport.mock.calls[1].slice(0, 3)).toEqual([
      "sa-detail-1",
      "csv",
      "task-1:att-1",
    ]);
    expect(mocks.downloadSavedAnalysisExport.mock.calls[1][3]).toBeInstanceOf(AbortSignal);
    view.unmount();

    // Empty export_artifacts disables CSV button with clear reason
    mocks.fetchSavedAnalysis.mockResolvedValueOnce({
      ...fullAnalysis,
      export_artifacts: [],
    });
    render(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );
    const disabledCsv = await screen.findByRole("button", { name: /CSV tables/i });
    expect(disabledCsv).toBeDisabled();
    expect(disabledCsv).toHaveAttribute(
      "title",
      "No verified table artifacts are available for CSV export in this snapshot."
    );
  });

  it("supports browser print-to-PDF unpaginating >15 table rows alongside charts, and recovers if print throws", async () => {
    const twentyRows = Array.from({ length: 20 }, (_, i) => ({
      region: `REGION_${i + 1}`,
      revenue: `${(i + 1) * 100}.00`,
    }));
    mocks.fetchSavedAnalysis.mockResolvedValueOnce({
      ...fullAnalysis,
      snapshot: {
        ...fullAnalysis.snapshot!,
        response: {
          ...fullAnalysis.snapshot!.response,
          response_package: {
            ...fullAnalysis.snapshot!.response.response_package!,
            artifacts: [
              {
                type: "table",
                task_id: "task-1",
                title: "Regional revenue",
                columns: ["region", "revenue"],
                rows: twentyRows,
                total_row_count: 20,
              },
              {
                type: "chart",
                task_id: "task-1",
                chart_type: "bar",
                title: "Revenue by region",
                x_key: "region",
                y_keys: ["revenue"],
                data: [{ region: "REGION_1", revenue: 100 }],
              },
            ],
          },
        },
      },
    });

    const printSpy = vi.spyOn(window, "print").mockImplementation(() => {
      expect(screen.queryByText(/Loading chart container/i)).not.toBeInTheDocument();
      expect(document.querySelector(".recharts-responsive-container")).not.toBeNull();
    });
    render(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );

    await screen.findByRole("heading", { name: "Regional Revenue Snapshot" });
    expect(screen.queryByText("REGION_20")).not.toBeInTheDocument();
    const scrollRegion = document.querySelector('[data-briefing-table-scroll="true"]');
    expect(scrollRegion).toHaveAttribute("role", "region");
    expect(scrollRegion).toHaveAttribute("tabindex", "0");

    fireEvent.click(screen.getByRole("button", { name: "Print / Save PDF" }));
    expect(printSpy).toHaveBeenCalledTimes(1);

    act(() => {
      window.dispatchEvent(new Event("beforeprint"));
    });

    await waitFor(() => {
      expect(screen.getByText("REGION_20")).toBeInTheDocument();
    });
    expect(screen.getByText("Chart data table")).toBeInTheDocument();
    expect(screen.getByRole("region", { name: "Analysis scope" })).toBeInTheDocument();
    expect(screen.getByText("Baseline comparison for 1994 is missing.")).toBeInTheDocument();

    act(() => {
      window.dispatchEvent(new Event("afterprint"));
    });
    await waitFor(() => {
      expect(screen.queryByText("REGION_20")).not.toBeInTheDocument();
    });

    printSpy.mockImplementationOnce(() => {
      throw new Error("Print blocked");
    });
    fireEvent.click(screen.getByRole("button", { name: "Print / Save PDF" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/Ctrl\+P/i);
    printSpy.mockRestore();
  });

  it("restores focus to Rename trigger on Escape and renders insufficient_data/no_data snapshot cleanly", async () => {
    mocks.fetchSavedAnalysis.mockResolvedValueOnce({
      ...fullAnalysis,
      export_artifacts: [],
      snapshot: {
        ...fullAnalysis.snapshot!,
        response: {
          status: "COMPLETED",
          response_type: "insufficient_data",
          final_answer: "",
          analysis_context: fullAnalysis.snapshot!.response.analysis_context,
          verification: {
            schema_version: 1,
            overall_verdict: "insufficient_data",
            facts: [],
            requirement_verdicts: [
              {
                requirement_id: "req-missing",
                kind: "metric",
                summary: "Return rate in 1995",
                verdict: "missing",
                reason: "No rows matched the strict filter.",
              },
            ],
            limitations: ["No matching orders found for the selected filter."],
          },
          response_package: {
            artifacts: [],
            executed_queries: [],
          },
        },
      },
    });

    render(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );

    const renameBtn = await screen.findByRole("button", { name: "Rename" });
    expect(screen.getByText("Insufficient data")).toBeInTheDocument();
    expect(screen.getByText("No table rows recorded in this snapshot.")).toBeInTheDocument();
    expect(screen.getByText("Return rate in 1995")).toBeInTheDocument();

    renameBtn.focus();
    fireEvent.click(renameBtn);
    const dialog = await screen.findByRole("dialog");
    expect(dialog).toContainElement(document.activeElement as HTMLElement | null);
    expect(document.activeElement?.tagName).toBe("INPUT");

    fireEvent.keyDown(window, { key: "Escape" });
    await waitFor(() => {
      expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    });
    expect(renameBtn).toHaveFocus();
  });

  it("R1: preserves table sort/filter, SQL query selection, and chart type override across print mode and afterprint", async () => {
    const richAnalysis: SavedAnalysis = {
      ...fullAnalysis,
      id: "sa-r1-state",
      export_artifacts: [
        {
          artifact_key: "task-1:att-1",
          task_id: "task-1",
          title: "Regional revenue",
          columns: ["region", "revenue"],
          row_count: 3,
          total_row_count: 3,
          truncated: false,
        },
      ],
      snapshot: {
        ...fullAnalysis.snapshot!,
        response: {
          ...fullAnalysis.snapshot!.response,
          sql_history: [
            "SELECT region, SUM(revenue) AS revenue FROM orders_1 GROUP BY 1",
            "SELECT region, COUNT(*) AS second_query FROM orders_2 GROUP BY 1",
          ],
          executed_queries: [
            {
              task_id: "task-1",
              sql: "SELECT region, SUM(revenue) AS revenue FROM orders_1 GROUP BY 1",
            },
            {
              task_id: "task-2",
              sql: "SELECT region, COUNT(*) AS second_query FROM orders_2 GROUP BY 1",
            },
          ],
          response_package: {
            artifacts: [
              {
                type: "table",
                task_id: "task-1",
                title: "Regional revenue",
                columns: ["region", "revenue"],
                rows: [
                  { region: "ASIA", revenue: 100 },
                  { region: "EUROPE", revenue: 300 },
                  { region: "AMERICA", revenue: 200 },
                ],
                total_row_count: 3,
              },
              {
                type: "chart",
                task_id: "task-1",
                chart_type: "bar",
                title: "Regional revenue chart",
                x_key: "region",
                y_keys: ["revenue"],
                data: [
                  { region: "ASIA", revenue: 100 },
                  { region: "EUROPE", revenue: 300 },
                  { region: "AMERICA", revenue: 200 },
                ],
              },
            ],
            query_artifacts: [
              {
                artifact_id: "qa-1",
                task_id: "task-1",
                attempt_id: "att-1",
                sql: "SELECT region, SUM(revenue) AS revenue FROM orders_1 GROUP BY 1",
                status: "SUCCESS",
                row_count: 3,
              },
              {
                artifact_id: "qa-2",
                task_id: "task-2",
                attempt_id: "att-1",
                sql: "SELECT region, COUNT(*) AS second_query FROM orders_2 GROUP BY 1",
                status: "SUCCESS",
                row_count: 3,
              },
            ],
            executed_queries: [
              {
                task_id: "task-1",
                sql: "SELECT region, SUM(revenue) AS revenue FROM orders_1 GROUP BY 1",
              },
              {
                task_id: "task-2",
                sql: "SELECT region, COUNT(*) AS second_query FROM orders_2 GROUP BY 1",
              },
            ],
          },
        },
      },
    };
    mocks.analysisId = "sa-r1-state";
    mocks.fetchSavedAnalysis.mockResolvedValue(richAnalysis);

    render(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );

    // Wait for table and sort descending by revenue: EUROPE (300) before AMERICA (200) before ASIA (100)
    const revenueHeaderBtn = await screen.findByRole("button", { name: /revenue/i });
    fireEvent.click(revenueHeaderBtn);
    fireEvent.click(revenueHeaderBtn);

    const searchInput = screen.getByPlaceholderText("Filter rows...");
    fireEvent.change(searchInput, { target: { value: "E" } }); // matches EUROPE & AMERICA

    const bodyRowsBeforePrint = screen
      .getByRole("table")
      .querySelectorAll("tbody tr");
    expect(bodyRowsBeforePrint).toHaveLength(2);
    expect(within(bodyRowsBeforePrint[0] as HTMLElement).getByText("EUROPE")).toBeInTheDocument();
    expect(within(bodyRowsBeforePrint[1] as HTMLElement).getByText("AMERICA")).toBeInTheDocument();

    // Select Query 2 in SQLViewer
    const query2Btn = screen.getByRole("tab", { name: /#2/i });
    fireEvent.click(query2Btn);
    expect(screen.getByText(/second_query/i)).toBeInTheDocument();

    // Switch Data tab to Chart and change Bar -> Line
    fireEvent.click(screen.getByRole("tab", { name: "Chart" }));
    const lineBtn = screen.getByRole("button", { name: "Line Chart" });
    fireEvent.click(lineBtn);
    expect(lineBtn).toHaveAttribute("aria-pressed", "true");

    const printSpy = vi.spyOn(window, "print").mockImplementation(() => {});
    try {
      // Trigger Print button (enters print mode synchronously)
      fireEvent.click(screen.getByRole("button", { name: /Print \/ Save PDF/i }));

      // In print mode:
      // 1. Filtered rows notice is shown, sorted EUROPE -> AMERICA preserved
      expect(screen.getByText(/Filtered rows printed/i)).toBeInTheDocument();
      const tableInPrint = screen.getAllByRole("table")[0];
      const bodyRowsInPrint = tableInPrint.querySelectorAll("tbody tr");
      expect(bodyRowsInPrint).toHaveLength(2);
      expect(within(bodyRowsInPrint[0] as HTMLElement).getByText("EUROPE")).toBeInTheDocument();

      // 2. ChartView still has Line pressed
      expect(screen.getByRole("button", { name: "Line Chart" })).toHaveAttribute(
        "aria-pressed",
        "true"
      );

      // 3. SQLViewer still shows Query 2
      expect(screen.getByText(/second_query/i)).toBeInTheDocument();

      // Exit print mode via afterprint and verify interactive state remains preserved
      act(() => {
        window.dispatchEvent(new Event("afterprint"));
      });

      expect(screen.getByRole("button", { name: "Line Chart" })).toHaveAttribute(
        "aria-pressed",
        "true"
      );
      fireEvent.click(screen.getByRole("tab", { name: /^Table\b/i }));
      expect((screen.getByPlaceholderText("Filter rows...") as HTMLInputElement).value).toBe("E");
      const bodyRowsAfterPrint = screen.getAllByRole("table")[0].querySelectorAll("tbody tr");
      expect(within(bodyRowsAfterPrint[0] as HTMLElement).getByText("EUROPE")).toBeInTheDocument();
      expect(screen.getByText(/second_query/i)).toBeInTheDocument();
    } finally {
      printSpy.mockRestore();
    }
  });

  it("R3: attributes table truncation per artifact rather than globally from sibling truncated tasks", async () => {
    const buildMultiArtifactAnalysis = (reversedOrder: boolean): SavedAnalysis => {
      const completeArtifact = {
        type: "table" as const,
        task_id: "task-complete",
        title: "COMPLETE_A",
        columns: ["region", "revenue"],
        rows: Array.from({ length: 20 }, (_, idx) => ({
          region: `COMPLETE_ROW_${idx + 1}`,
          revenue: `${(idx + 1) * 10}.00`,
        })),
        total_row_count: 20,
      };
      const cappedArtifact = {
        type: "table" as const,
        task_id: "task-capped",
        title: "CAPPED_B",
        columns: ["region", "revenue"],
        rows: [{ region: "CAPPED_ROW_1", revenue: "99.00" }],
        total_row_count: 25,
      };

      const exportComplete = {
        artifact_key: "task-complete:att-1",
        task_id: "task-complete",
        title: "COMPLETE_A",
        columns: ["region", "revenue"],
        row_count: 20,
        total_row_count: 20,
        truncated: false,
      };
      const exportCapped = {
        artifact_key: "task-capped:att-1",
        task_id: "task-capped",
        title: "CAPPED_B",
        columns: ["region", "revenue"],
        row_count: 1,
        total_row_count: 25,
        truncated: true,
      };

      return {
        ...fullAnalysis,
        id: reversedOrder ? "sa-r3-rev" : "sa-r3-fwd",
        export_artifacts: reversedOrder ? [exportCapped, exportComplete] : [exportComplete, exportCapped],
        snapshot: {
          ...fullAnalysis.snapshot!,
          response: {
            ...fullAnalysis.snapshot!.response,
            verification: {
              ...fullAnalysis.snapshot!.response.verification!,
              artifact_lineage: [
                {
                  artifact_key: "task-complete:att-1",
                  task_id: "task-complete",
                  attempt_id: "att-1",
                  sql_hash: "h-1",
                  status: "SUCCESS",
                  lineage_valid: true,
                  returned_row_count: 20,
                  ui_projected_row_count: 20,
                  is_sql_limited: false,
                  is_truncated_at_cap: false,
                },
                {
                  artifact_key: "task-capped:att-1",
                  task_id: "task-capped",
                  attempt_id: "att-1",
                  sql_hash: "h-2",
                  status: "SUCCESS",
                  lineage_valid: true,
                  returned_row_count: 1,
                  ui_projected_row_count: 25,
                  is_sql_limited: true,
                  sql_limit_value: 1,
                  is_truncated_at_cap: true,
                },
              ],
            },
            response_package: {
              artifacts: reversedOrder
                ? [cappedArtifact, completeArtifact]
                : [completeArtifact, cappedArtifact],
            },
          },
        },
      };
    };

    // Case 1: COMPLETE_A selected by default -> must NOT say Truncated even though CAPPED_B is truncated
    mocks.analysisId = "sa-r3-fwd";
    mocks.fetchSavedAnalysis.mockResolvedValueOnce(buildMultiArtifactAnalysis(false));

    const { unmount } = render(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );

    const dataRegion1 = await screen.findByRole("region", { name: "Data & charts" });
    expect(within(dataRegion1).getByText("COMPLETE_ROW_1")).toBeInTheDocument();
    expect(within(dataRegion1).queryByText(/Truncated/)).not.toBeInTheDocument();

    // Switch table selector to CAPPED_B -> now Truncated MUST appear
    const tableSelect1 = within(dataRegion1).getByLabelText("Select table");
    fireEvent.change(tableSelect1, { target: { value: "1" } });
    expect(within(dataRegion1).getByText("CAPPED_ROW_1")).toBeInTheDocument();
    expect(within(dataRegion1).getByText(/Truncated/)).toBeInTheDocument();
    unmount();

    // Case 2: Reversed order (CAPPED_B first) -> CAPPED_B shows Truncated, switching to COMPLETE_A clears it
    mocks.analysisId = "sa-r3-rev";
    mocks.fetchSavedAnalysis.mockResolvedValueOnce(buildMultiArtifactAnalysis(true));

    const { unmount: unmount2 } = render(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );

    const dataRegion2 = await screen.findByRole("region", { name: "Data & charts" });
    expect(within(dataRegion2).getByText(/Truncated/)).toBeInTheDocument();
    const tableSelect2 = within(dataRegion2).getByLabelText("Select table");
    fireEvent.change(tableSelect2, { target: { value: "1" } });
    expect(within(dataRegion2).getByText("COMPLETE_ROW_1")).toBeInTheDocument();
    expect(within(dataRegion2).queryByText(/Truncated/)).not.toBeInTheDocument();
    unmount2();

    // Case 3: Unbound table (no task_id, complete rows) must NOT falsely inherit sibling truncation
    const unboundBase = buildMultiArtifactAnalysis(false);
    const unboundAnalysis: SavedAnalysis = {
      ...unboundBase,
      id: "sa-r3-unbound",
      snapshot: {
        ...unboundBase.snapshot!,
        response: {
          ...unboundBase.snapshot!.response,
          response_package: {
            artifacts: [
              {
                type: "table",
                title: "UNBOUND_COMPLETE",
                columns: ["region", "revenue"],
                rows: [{ region: "UNBOUND_ROW_1", revenue: "10.00" }],
                total_row_count: 1,
              },
            ],
          },
        },
      },
    };
    mocks.analysisId = "sa-r3-unbound";
    mocks.fetchSavedAnalysis.mockResolvedValueOnce(unboundAnalysis);

    const { unmount: unmount3 } = render(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );

    const dataRegion3 = await screen.findByRole("region", { name: "Data & charts" });
    expect(within(dataRegion3).getByText("UNBOUND_ROW_1")).toBeInTheDocument();
    expect(within(dataRegion3).queryByText(/Truncated/)).not.toBeInTheDocument();
    unmount3();

    // Case 4 (Round 2): SQL-limited 10/10 TOP_TEN must preserve SQL LIMIT 10 both WITH and WITHOUT export_artifacts
    const buildTopTenAnalysis = (withExportDescriptor: boolean): SavedAnalysis => ({
      ...fullAnalysis,
      id: withExportDescriptor ? "sa-r3-topten-desc" : "sa-r3-topten-nodesc",
      export_artifacts: withExportDescriptor
        ? [
            {
              artifact_key: "task-top10:att-1",
              task_id: "task-top10",
              title: "TOP_TEN",
              columns: ["region", "revenue"],
              row_count: 10,
              total_row_count: 10,
              truncated: false,
            },
          ]
        : [],
      snapshot: {
        ...fullAnalysis.snapshot!,
        response: {
          ...fullAnalysis.snapshot!.response,
          verification: {
            ...fullAnalysis.snapshot!.response.verification!,
            artifact_lineage: [
              {
                artifact_key: "task-top10:att-1",
                task_id: "task-top10",
                attempt_id: "att-1",
                sql_hash: "h-top10",
                status: "SUCCESS",
                lineage_valid: true,
                returned_row_count: 10,
                ui_projected_row_count: 10,
                is_sql_limited: true,
                sql_limit_value: 10,
                is_truncated_at_cap: false,
              },
            ],
          },
          response_package: {
            artifacts: [
              {
                type: "table",
                task_id: "task-top10",
                title: "TOP_TEN",
                columns: ["region", "revenue"],
                rows: Array.from({ length: 10 }, (_, idx) => ({
                  region: `TOP_ROW_${idx + 1}`,
                  revenue: `${100 - idx}.00`,
                })),
                total_row_count: 10,
              },
            ],
          },
        },
      },
    });

    for (const withDesc of [true, false]) {
      mocks.analysisId = withDesc ? "sa-r3-topten-desc" : "sa-r3-topten-nodesc";
      mocks.fetchSavedAnalysis.mockResolvedValueOnce(buildTopTenAnalysis(withDesc));

      const { unmount: unmountTopTen } = render(
        <LanguageProvider initialLocale="en">
          <AnalysisDetailPage />
        </LanguageProvider>
      );

      const topDataRegion = await screen.findByRole("region", { name: "Data & charts" });
      expect(within(topDataRegion).getByText("TOP_ROW_1")).toBeInTheDocument();
      expect(within(topDataRegion).getByText(/SQL LIMIT 10/)).toBeInTheDocument();
      expect(within(topDataRegion).queryByText(/Truncated/)).not.toBeInTheDocument();

      const evidenceRegion = screen.getByRole("region", { name: "Evidence & source" });
      expect(within(evidenceRegion).getByText(/SQL LIMIT 10/)).toBeInTheDocument();
      unmountTopTen();
    }

    // Case 5 (Round 2): Ambiguous multiple SUCCESS lineages under the same task_id with no unique export descriptor must not guess
    const ambiguousLineageBase = buildTopTenAnalysis(false);
    const ambiguousAnalysis: SavedAnalysis = {
      ...ambiguousLineageBase,
      id: "sa-r3-ambiguous",
      snapshot: {
        ...ambiguousLineageBase.snapshot!,
        response: {
          ...ambiguousLineageBase.snapshot!.response,
          verification: {
            ...ambiguousLineageBase.snapshot!.response.verification!,
            artifact_lineage: [
              {
                artifact_key: "task-top10:att-1",
                task_id: "task-top10",
                attempt_id: "att-1",
                sql_hash: "h-1",
                status: "SUCCESS",
                lineage_valid: true,
                returned_row_count: 10,
                ui_projected_row_count: 10,
                is_sql_limited: true,
                sql_limit_value: 10,
                is_truncated_at_cap: false,
              },
              {
                artifact_key: "task-top10:att-2",
                task_id: "task-top10",
                attempt_id: "att-2",
                sql_hash: "h-2",
                status: "SUCCESS",
                lineage_valid: true,
                returned_row_count: 10,
                ui_projected_row_count: 10,
                is_sql_limited: false,
                is_truncated_at_cap: false,
              },
            ],
          },
        },
      },
    };
    mocks.analysisId = "sa-r3-ambiguous";
    mocks.fetchSavedAnalysis.mockResolvedValueOnce(ambiguousAnalysis);

    render(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );
    const ambDataRegion = await screen.findByRole("region", { name: "Data & charts" });
    expect(within(ambDataRegion).getByText("TOP_ROW_1")).toBeInTheDocument();
    expect(within(ambDataRegion).queryByText(/SQL LIMIT 10/)).not.toBeInTheDocument();
    expect(within(ambDataRegion).queryByText(/Truncated/)).not.toBeInTheDocument();
  });

  it("R5: renders chart data fallback table for legacy recharts_config payloads on screen and print", async () => {
    const legacyChartAnalysis: SavedAnalysis = {
      ...fullAnalysis,
      id: "sa-r5-legacy-chart",
      snapshot: {
        ...fullAnalysis.snapshot!,
        response: {
          ...fullAnalysis.snapshot!.response,
          recharts_config: {
            chart_type: "bar",
            title: "Legacy Regional Revenue",
            x_axis: "region",
            series: [{ key: "revenue", label: "Revenue (USD)" }],
            data: [
              { region: "ASIA", revenue: "100.50" },
              { region: "EUROPE", revenue: "250.75" },
            ],
          },
          response_package: {
            artifacts: [],
            executed_queries: ["SELECT region, revenue FROM legacy_summary"],
          },
        },
      },
    };
    mocks.analysisId = "sa-r5-legacy-chart";
    mocks.fetchSavedAnalysis.mockResolvedValue(legacyChartAnalysis);

    const { unmount } = render(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );

    const chartTab = await screen.findByRole("tab", { name: "Chart" });
    fireEvent.click(chartTab);

    const fallbackSummary = screen.getByText("Chart data table");
    const detailsEl = fallbackSummary.closest("details");
    expect(detailsEl).not.toBeNull();
    expect(within(detailsEl!).getByText("ASIA")).toBeInTheDocument();
    expect(within(detailsEl!).getByText("100.50")).toBeInTheDocument();
    expect(within(detailsEl!).getByText("Revenue (USD)")).toBeInTheDocument();

    // Standalone beforeprint must open the fallback table for print/PDF
    act(() => {
      window.dispatchEvent(new Event("beforeprint"));
    });
    expect(detailsEl).toHaveAttribute("open");
    act(() => {
      window.dispatchEvent(new Event("afterprint"));
    });
    unmount();

    // Empty recharts_config.data=[] WITH non-empty response.data must NOT render a bogus Chart tab or fallback table on screen or print
    const emptyLegacyChartAnalysis: SavedAnalysis = {
      ...fullAnalysis,
      id: "sa-r5-empty-legacy",
      snapshot: {
        ...fullAnalysis.snapshot!,
        response: {
          ...fullAnalysis.snapshot!.response,
          recharts_config: {
            type: "bar",
            x_axis: "name",
            series: ["amount"],
            data: [],
          },
          data: [{ name: "RESPONSE_DATA_ROW", amount: 200 }],
          response_package: {
            artifacts: [],
            executed_queries: [{ task_id: "task-1", sql: "SELECT 1" }],
          },
        },
      },
    };
    mocks.analysisId = "sa-r5-empty-legacy";
    mocks.fetchSavedAnalysis.mockResolvedValueOnce(emptyLegacyChartAnalysis);

    const { unmount: unmountEmptyCfg } = render(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );
    await screen.findByRole("region", { name: "Data & charts" });
    expect(screen.queryByRole("tab", { name: "Chart" })).not.toBeInTheDocument();
    expect(screen.queryByText("Chart data table")).not.toBeInTheDocument();

    act(() => {
      window.dispatchEvent(new Event("beforeprint"));
    });
    expect(screen.queryByText("Chart data table")).not.toBeInTheDocument();
    act(() => {
      window.dispatchEvent(new Event("afterprint"));
    });
    unmountEmptyCfg();

    // Omitted recharts_config.data with response.data must render consistently across Chart and Chart data table
    const omittedLegacyDataAnalysis: SavedAnalysis = {
      ...fullAnalysis,
      id: "sa-r5-omitted-legacy-data",
      snapshot: {
        ...fullAnalysis.snapshot!,
        response: {
          ...fullAnalysis.snapshot!.response,
          recharts_config: {
            type: "bar",
            x_axis: "name",
            series: [{ key: "amount", label: "Amount (USD)" }],
          },
          data: [{ name: "RESPONSE_DATA_ROW", amount: 200 }],
          columns: ["name", "amount"],
          response_package: {
            artifacts: [],
            executed_queries: [{ task_id: "task-1", sql: "SELECT name, amount FROM summary" }],
          },
        },
      },
    };
    mocks.analysisId = "sa-r5-omitted-legacy-data";
    mocks.fetchSavedAnalysis.mockResolvedValueOnce(omittedLegacyDataAnalysis);

    render(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );
    const chartTabOmitted = await screen.findByRole("tab", { name: "Chart" });
    fireEvent.click(chartTabOmitted);
    const omittedDetails = screen.getByText("Chart data table").closest("details");
    expect(omittedDetails).not.toBeNull();
    expect(within(omittedDetails!).getByText("RESPONSE_DATA_ROW")).toBeInTheDocument();
    expect(within(omittedDetails!).getByText("Amount (USD)")).toBeInTheDocument();

    act(() => {
      window.dispatchEvent(new Event("beforeprint"));
    });
    expect(omittedDetails).toHaveAttribute("open");
    act(() => {
      window.dispatchEvent(new Event("afterprint"));
    });
  });

  it("R6: standalone native beforeprint commits all print rows, chart, and SQL synchronously without clicking Print", async () => {
    const manyRowsAnalysis: SavedAnalysis = {
      ...fullAnalysis,
      id: "sa-r6-native-print",
      snapshot: {
        ...fullAnalysis.snapshot!,
        response: {
          ...fullAnalysis.snapshot!.response,
          response_package: {
            artifacts: [
              {
                type: "table",
                task_id: "task-1",
                title: "Sixteen regions",
                columns: ["region", "revenue"],
                rows: Array.from({ length: 16 }, (_, idx) => ({
                  region: `Region ${idx + 1}`,
                  revenue: `${(idx + 1) * 100}.00`,
                })),
                total_row_count: 16,
              },
              {
                type: "chart",
                task_id: "task-1",
                chart_type: "bar",
                title: "Sixteen regions chart",
                x_key: "region",
                y_keys: ["revenue"],
                data: [
                  { region: "Region 1", revenue: "100.00" },
                  { region: "Region 2", revenue: "200.00" },
                ],
              },
            ],
            executed_queries: [{ task_id: "task-1", sql: "SELECT region, revenue FROM regional_summary" }],
          },
        },
      },
    };
    mocks.analysisId = "sa-r6-native-print";
    mocks.fetchSavedAnalysis.mockResolvedValue(manyRowsAnalysis);

    render(
      <LanguageProvider initialLocale="en">
        <AnalysisDetailPage />
      </LanguageProvider>
    );

    await screen.findByText("Region 1");
    expect(screen.queryByText("Region 16")).not.toBeInTheDocument();

    // Native Ctrl+P dispatches beforeprint WITHOUT clicking Print / Save PDF button
    act(() => {
      window.dispatchEvent(new Event("beforeprint"));
    });

    // Must be committed IMMEDIATELY and synchronously (no waitFor)
    expect(screen.getByText("Region 16")).toBeInTheDocument();
    expect(screen.getByText("Chart data table").closest("details")).toHaveAttribute("open");
    expect(screen.getByText("regional_summary")).toBeInTheDocument();

    // afterprint synchronously restores interactive view
    act(() => {
      window.dispatchEvent(new Event("afterprint"));
    });
    expect(screen.queryByText("Region 16")).not.toBeInTheDocument();
  });
});
