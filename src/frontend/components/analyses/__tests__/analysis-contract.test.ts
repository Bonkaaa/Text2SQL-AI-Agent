import { describe, expect, it } from "vitest";
import {
  buildSnapshotRenderModel,
  extractScopedKpis,
  findQueryArtifactForEvidence,
  normalizeVerification,
} from "../analysis-contract";
import { SavedAnalysisTurnResponse } from "@/types/api";

describe("analysis-contract extractScopedKpis", () => {
  it("links a verified delta only to its focal fact and matching provenance", () => {
    const common = { verdict: "verified", task_id: "task", artifact_key: "art", attempt_id: "attempt",
      sql_hash: "sql", context_hash: "ctx", source_fingerprint: "source" };
    const response: SavedAnalysisTurnResponse = {
      status: "COMPLETED",
      verification: { artifact_lineage: [{ ...common, status: "SUCCESS", lineage_valid: true }], facts: [
        { ...common, fact_id: "baseline", metric_or_measure: "baseline_total", display_value: "100" },
        { ...common, fact_id: "focal", metric_or_measure: "focal_total", display_value: "120" },
        { ...common, fact_id: "other", metric_or_measure: "focal_total", display_value: "90" },
        { ...common, fact_id: "delta", metric_or_measure: "total_delta",
          canonical_value: "20", display_value: "20", derivation_inputs: ["baseline", "focal"] },
        { ...common, fact_id: "wrong", metric_or_measure: "total_delta", sql_hash: "other",
          canonical_value: "99", display_value: "99", derivation_inputs: ["other"] },
      ] },
    };
    const kpis = extractScopedKpis(response);
    expect(kpis.find(item => item.id === "focal")?.deltaText).toBe("+20");
    expect(kpis.find(item => item.id === "other")?.deltaText).toBeNull();
  });
  it.each(["missing_baseline", "wrong_task", "missing_lineage", "group_delta", "missing_hash"])(
    "hides a delta with %s provenance", (caseName) => {
      const common = { verdict: "verified", task_id: "task", attempt_id: "attempt",
        artifact_key: "art", sql_hash: "hash", context_hash: "ctx", source_fingerprint: "src" };
      const focal = { ...common, fact_id: "f", metric_or_measure: "focal_total", display_value: "120" };
      const baseline = { ...common, fact_id: "b", metric_or_measure: "baseline_total", display_value: "100" };
      const delta = { ...common, fact_id: "d", metric_or_measure: "total_delta", canonical_value: "20",
        display_value: "20", derivation_inputs: ["b", "f"] };
      const response: SavedAnalysisTurnResponse = { status: "COMPLETED", verification: {
        facts: [focal, ...(caseName === "missing_baseline" ? [] : [baseline]),
          { ...delta, ...(caseName === "wrong_task" ? { task_id: "other" } : {}),
            ...(caseName === "group_delta" ? { metric_or_measure: "group_delta" } : {}) }
        ],
        artifact_lineage: caseName === "missing_lineage" ? [] :
          [{ ...common, status: "SUCCESS", lineage_valid: true }],
      } };
      if (caseName === "missing_hash") {
        delete (focal as Partial<typeof focal>).sql_hash;
      }
      expect(extractScopedKpis(response).find(item => item.id === "f")?.deltaText).toBeNull();
    }
  );
  it("R1: preserves entity_key labels for grouped facts with identical metric and period across single/multi dimensions and reversed order", () => {
    const response: SavedAnalysisTurnResponse = {
      status: "COMPLETED",
      verification: {
        schema_version: 1,
        overall_verdict: "verified",
        facts: [
          {
            fact_id: "f_europe",
            metric_or_measure: "net_revenue",
            entity_key: { r_name: "EUROPE" },
            display_value: "90.00",
            canonical_value: "90.00",
            period_label: "Q1 1995",
            task_id: "task_1",
            artifact_key: "art_1",
            sql_hash: "hash_1",
            verdict: "verified",
          },
          {
            fact_id: "f_asia",
            metric_or_measure: "net_revenue",
            entity_key: { r_name: "ASIA" },
            display_value: "100.00",
            canonical_value: "100.00",
            period_label: "Q1 1995",
            task_id: "task_1",
            artifact_key: "art_1",
            sql_hash: "hash_1",
            verdict: "verified",
          },
          {
            fact_id: "f_multi",
            metric_or_measure: "net_revenue",
            entity_key: { r_name: "AMERICA", c_mktsegment: "AUTOMOBILE" },
            display_value: "75.123400",
            canonical_value: "75.123400",
            period_label: "Q1 1995",
            task_id: "task_1",
            artifact_key: "art_1",
            attempt_id: "att_2",
            sql_hash: "hash_1",
            verdict: "verified",
          },
        ],
      },
    };

    const kpis = extractScopedKpis(response);
    expect(kpis).toHaveLength(3);

    expect(kpis[0]).toMatchObject({
      id: "f_europe",
      title: "net_revenue",
      entityLabel: "EUROPE",
      entityEntries: [{ dimension: "r_name", value: "EUROPE" }],
      displayValue: "90.00",
      canonicalValue: "90.00",
      periodLabel: "Q1 1995",
      factId: "f_europe",
      taskId: "task_1",
      artifactKey: "art_1",
    });

    expect(kpis[1]).toMatchObject({
      id: "f_asia",
      title: "net_revenue",
      entityLabel: "ASIA",
      entityEntries: [{ dimension: "r_name", value: "ASIA" }],
      displayValue: "100.00",
      canonicalValue: "100.00",
      periodLabel: "Q1 1995",
    });

    expect(kpis[2]).toMatchObject({
      id: "f_multi",
      title: "net_revenue",
      entityLabel: "c_mktsegment: AUTOMOBILE · r_name: AMERICA",
      entityEntries: [
        { dimension: "c_mktsegment", value: "AUTOMOBILE" },
        { dimension: "r_name", value: "AMERICA" },
      ],
      displayValue: "75.123400",
      canonicalValue: "75.123400",
      attemptId: "att_2",
    });
  });

  it("R2: deduplicates KPI mirrored in response_package and output_artifacts, keeps distinct KPIs sharing task_id, and supports legacy output_artifacts", () => {
    const mirrored: SavedAnalysisTurnResponse = {
      status: "COMPLETED",
      response_package: {
        artifacts: [
          {
            type: "kpi",
            task_id: "task_shared",
            title: "Net Revenue",
            value: "123456789012345.678900",
            unit: "USD",
          },
        ],
      },
      output_artifacts: [
        {
          type: "kpi",
          task_id: "task_shared",
          title: "Net Revenue",
          value: "123456789012345.678900",
          unit: "USD",
        },
      ],
    };

    const mirroredKpis = extractScopedKpis(mirrored);
    expect(mirroredKpis).toHaveLength(1);
    expect(mirroredKpis[0].canonicalValue).toBe("123456789012345.678900");
    expect(mirroredKpis[0].taskId).toBe("task_shared");

    const multiSameTask: SavedAnalysisTurnResponse = {
      status: "COMPLETED",
      response_package: {
        artifacts: [
          { type: "kpi", task_id: "task_1", title: "Net Revenue", value: "500.00", unit: "USD" },
          { type: "kpi", task_id: "task_1", title: "Order Count", value: "42", unit: "orders" },
        ],
      },
    };

    const sameTaskKpis = extractScopedKpis(multiSameTask);
    expect(sameTaskKpis).toHaveLength(2);
    expect(sameTaskKpis[0].id).not.toBe(sameTaskKpis[1].id);
    expect(sameTaskKpis.map((item) => item.title)).toEqual(["Net Revenue", "Order Count"]);

    const legacyOutputOnly: SavedAnalysisTurnResponse = {
      status: "COMPLETED",
      output_artifacts: [
        { type: "kpi", task_id: "task_legacy", title: "Legacy KPI", value: "98.765400", unit: "%" },
      ],
    };

    const legacyKpis = extractScopedKpis(legacyOutputOnly);
    expect(legacyKpis).toHaveLength(1);
    expect(legacyKpis[0]).toMatchObject({
      title: "Legacy KPI",
      displayValue: "98.765400",
      canonicalValue: "98.765400",
      unit: "%",
      taskId: "task_legacy",
    });
  });
});

describe("buildSnapshotRenderModel", () => {
  it("uses canonical response-package artifacts instead of duplicating their legacy mirrors", () => {
    const response: SavedAnalysisTurnResponse = {
      status: "COMPLETED",
      response_package: {
        artifacts: [
          {
            type: "table",
            task_id: "task_1",
            title: "Revenue",
            columns: ["revenue"],
            rows: [{ revenue: "10.00" }],
          },
        ],
      },
      output_artifacts: [
        {
          type: "table",
          task_id: "task_1",
          title: "Revenue",
          columns: ["revenue"],
          rows: [{ revenue: "999.00" }],
        },
      ],
    };

    const model = buildSnapshotRenderModel(response, "Saved report");
    expect(model.tables).toHaveLength(1);
    expect(model.tables[0].rows).toEqual([{ revenue: "10.00" }]);
  });
});

describe("exact SQL evidence references", () => {
  const artifacts = [
    {
      artifact_id: "query-attempt-1",
      task_id: "task-1",
      attempt_id: "attempt-1",
      sql_hash: "hash-1",
      sql: "SELECT 1",
      dialect: "duckdb",
      status: "SUCCESS",
    },
    {
      artifact_id: "query-attempt-2",
      task_id: "task-1",
      attempt_id: "attempt-2",
      sql_hash: "hash-2",
      sql: "SELECT 2",
      dialect: "duckdb",
      status: "SUCCESS",
    },
  ];

  it("requires the exact task, attempt, and SQL hash before resolving an artifact", () => {
    expect(findQueryArtifactForEvidence({ taskId: "task-1" }, artifacts)).toBeNull();
    expect(findQueryArtifactForEvidence({ taskId: "task-1", attemptId: "attempt-2" }, artifacts)).toBeNull();
    expect(findQueryArtifactForEvidence({
      taskId: "task-1",
      attemptId: "attempt-2",
      sqlHash: "wrong-hash",
    }, artifacts)).toBeNull();
    expect(findQueryArtifactForEvidence({
      taskId: "task-1",
      attemptId: "attempt-2",
      sqlHash: "hash-2",
      artifactKey: "query-attempt-2",
    }, artifacts)).toMatchObject({ artifact_id: "query-attempt-2", sql: "SELECT 2" });
  });

  it("uses only a verified fact bound to valid artifact lineage for primary evidence", () => {
    const result = normalizeVerification({
      verification: {
        overall_verdict: "verified",
        facts: [
          {
            fact_id: "contradicted-fact",
            task_id: "task-1",
            attempt_id: "attempt-1",
            artifact_key: "query-attempt-1",
            sql_hash: "hash-1",
            verdict: "contradicted",
          },
          {
            fact_id: "verified-fact",
            task_id: "task-1",
            attempt_id: "attempt-2",
            artifact_key: "query-attempt-2",
            sql_hash: "hash-2",
            verdict: "verified",
          },
        ],
        artifact_lineage: [{
          task_id: "task-1",
          attempt_id: "attempt-2",
          artifact_key: "query-attempt-2",
          sql_hash: "hash-2",
          status: "SUCCESS",
          lineage_valid: true,
        }],
      },
      executedQueries: [{ task_id: "task-legacy", sql: "SELECT 3" }],
    });

    expect(result.primaryEvidenceRef).toMatchObject({
      taskId: "task-1",
      factId: "verified-fact",
      attemptId: "attempt-2",
      artifactKey: "query-attempt-2",
      sqlHash: "hash-2",
    });

    const unverifiedOnly = normalizeVerification({
      verification: {
        overall_verdict: "verified",
        facts: [{
          fact_id: "contradicted-fact",
          task_id: "task-1",
          attempt_id: "attempt-1",
          artifact_key: "query-attempt-1",
          sql_hash: "hash-1",
          verdict: "contradicted",
        }],
      },
      executedQueries: [{ task_id: "task-legacy", sql: "SELECT 3" }],
    });
    expect(unverifiedOnly.primaryEvidenceRef).toBeNull();
  });
});
