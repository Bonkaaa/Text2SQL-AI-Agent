import React from "react";
import { describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen } from "@testing-library/react";
import { LanguageProvider } from "@/context/LanguageContext";
import { VerificationSummary } from "../VerificationSummary";

describe("VerificationSummary", () => {
  it("never infers verified from responseStatus=COMPLETED when verification proof is absent (legacy)", () => {
    render(
      <LanguageProvider initialLocale="en">
        <VerificationSummary
          verification={null}
          responseStatus="COMPLETED"
          responseType="answer"
        />
      </LanguageProvider>
    );

    expect(screen.getByText("Unverified legacy result")).toBeInTheDocument();
    expect(screen.queryByText("Verified")).not.toBeInTheDocument();
    expect(
      screen.getByText(
        "This turn predates deterministic verification proof and is not marked as verified."
      )
    ).toBeInTheDocument();
  });

  it("shows verified badge only when verification.overall_verdict is verified", () => {
    render(
      <LanguageProvider initialLocale="en">
        <VerificationSummary
          responseStatus="COMPLETED"
          verification={{
            schema_version: 1,
            overall_verdict: "verified",
            response_type: "answer",
            requirement_verdicts: [
              {
                requirement_id: "req-1",
                kind: "metric",
                summary: "Total net revenue in 1995",
                required: true,
                verdict: "satisfied",
                reason: "Matched verified fact f1.",
                evidence_refs: ["art-1"],
                fact_refs: ["f1"],
              },
            ],
            facts: [
              {
                fact_id: "f1",
                task_id: "t1",
                artifact_key: "art-1",
                sql_hash: "h1",
                verdict: "verified",
              },
            ],
          }}
        />
      </LanguageProvider>
    );

    expect(screen.getByText("Verified")).toBeInTheDocument();
    expect(screen.getByText("Total net revenue in 1995")).toBeInTheDocument();
    expect(screen.getByText("Satisfied")).toBeInTheDocument();
  });

  it("renders partial state with answered vs missing requirements, truncation, limitations, next checks, and evidence callback", () => {
    const onInspectEvidence = vi.fn();

    render(
      <LanguageProvider initialLocale="vi">
        <VerificationSummary
          responseStatus="PARTIAL"
          responseType="partial"
          isPartial={true}
          onInspectEvidence={onInspectEvidence}
          verification={{
            schema_version: 1,
            overall_verdict: "partial",
            response_type: "partial",
            requirement_verdicts: [
              {
                requirement_id: "req-ok",
                kind: "metric",
                summary: "Doanh thu thuần theo khu vực",
                required: true,
                verdict: "satisfied",
                reason: "Đã đối chiếu artifact task_1.",
                evidence_refs: ["ev-1"],
                fact_refs: ["fact-1"],
              },
              {
                requirement_id: "req-miss",
                kind: "comparison",
                summary: "So sánh cùng kỳ năm trước tại châu Á",
                required: true,
                verdict: "missing",
                reason: "Hết ngân sách truy vấn trước khi chạy kỳ đối chiếu.",
                evidence_refs: [],
                fact_refs: [],
              },
            ],
            artifact_lineage: [
              {
                artifact_key: "art-1",
                task_id: "task-1",
                sql_hash: "hash-1",
                status: "SUCCESS",
                lineage_valid: true,
                returned_row_count: 1000,
                ui_projected_row_count: 100,
                is_sql_limited: true,
                is_truncated_at_cap: true,
              },
            ],
            limitations: ["Thiếu phân rã theo phân khúc thị trường cho quý 4."],
            missing_sources: ["supplier_SLA_log"],
            next_checks: ["Chạy lượt tiếp theo riêng cho kỳ đối chiếu 1994."],
          }}
        />
      </LanguageProvider>
    );

    expect(screen.getByText("Trả lời một phần")).toBeInTheDocument();
    expect(screen.getByText("Phần đã trả lời (1)")).toBeInTheDocument();
    expect(screen.getByText("Phần thiếu hoặc chưa kiểm chứng (1)")).toBeInTheDocument();
    expect(screen.getByText("Doanh thu thuần theo khu vực")).toBeInTheDocument();
    expect(screen.getByText("So sánh cùng kỳ năm trước tại châu Á")).toBeInTheDocument();
    expect(screen.getByText("Còn thiếu")).toBeInTheDocument();
    expect(
      screen.getByText("Số dòng hiển thị bị cắt ngắn hoặc giới hạn bởi truy vấn SQL.")
    ).toBeInTheDocument();
    expect(
      screen.getByText("Thiếu phân rã theo phân khúc thị trường cho quý 4.")
    ).toBeInTheDocument();
    expect(screen.getByText(/supplier_SLA_log/)).toBeInTheDocument();
    expect(
      screen.getByText("Chạy lượt tiếp theo riêng cho kỳ đối chiếu 1994.")
    ).toBeInTheDocument();

    const evidenceButtons = screen.getAllByRole("button", { name: "Xem bằng chứng" });
    expect(evidenceButtons).toHaveLength(2);
    fireEvent.click(evidenceButtons[1]);
    expect(onInspectEvidence).toHaveBeenCalledWith({
      requirementId: "req-ok",
      factId: "fact-1",
      evidenceRefs: ["ev-1"],
    });
  });

  it("renders contradicted premise check, insufficient_data, no_data, restricted, and disabled evidence state", () => {
    const { rerender } = render(
      <LanguageProvider initialLocale="en">
        <VerificationSummary
          evidenceDisabledReason="Awaiting workspace evidence drawer."
          verification={{
            overall_verdict: "contradicted",
            premise_check: {
              has_user_premise: true,
              premise_claim: "Revenue grew in Europe in 1995",
              premise_confirmed: false,
              explanation: "Net revenue decreased by 4.2% vs baseline.",
            },
            limitations: ["Observed direction differs from premise."],
          }}
        />
      </LanguageProvider>
    );

    expect(screen.getByText("Premise contradicted")).toBeInTheDocument();
    expect(screen.getByText(/Premise not confirmed/)).toBeInTheDocument();
    expect(screen.getByText("Revenue grew in Europe in 1995")).toBeInTheDocument();
    const disabledBtn = screen.getByRole("button", { name: "Inspect evidence" });
    expect(disabledBtn).toBeDisabled();
    expect(disabledBtn).toHaveAttribute("title", "Awaiting workspace evidence drawer.");

    rerender(
      <LanguageProvider initialLocale="en">
        <VerificationSummary responseType="insufficient_data" verification={{ overall_verdict: "insufficient_data" }} />
      </LanguageProvider>
    );
    expect(screen.getByText("Insufficient data")).toBeInTheDocument();

    rerender(
      <LanguageProvider initialLocale="en">
        <VerificationSummary verification={{ overall_verdict: "no_data", no_data_valid: true }} />
      </LanguageProvider>
    );
    expect(screen.getByText("No matching data")).toBeInTheDocument();

    rerender(
      <LanguageProvider initialLocale="en">
        <VerificationSummary
          restricted={true}
          metadata={{ projection_restricted: true, projection_reason: "ANALYST_PII_DENIED" }}
          verification={{ overall_verdict: "verified", limitations: ["DO-NOT-LEAK"] }}
        />
      </LanguageProvider>
    );
    expect(screen.getByText("Restricted by role")).toBeInTheDocument();
    expect(screen.getByText("ANALYST_PII_DENIED")).toBeInTheDocument();
    expect(screen.queryByText("DO-NOT-LEAK")).not.toBeInTheDocument();
    expect(screen.queryByText("Verified")).not.toBeInTheDocument();
  });
});
