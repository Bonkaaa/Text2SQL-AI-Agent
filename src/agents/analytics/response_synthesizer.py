"""One-Shot Response Synthesizer & Data Hydrator (Phase 3 / Component 3.2).

Tiếp nhận câu hỏi, mục tiêu phân tích và các QueryArtifacts để sinh ra ResponsePackage
hoàn chỉnh thông qua cơ chế 2 nhịp:
1. Nhịp 1: Gọi Tier 2 LLM sinh SynthesisDecision (direct_answer, detailed_insight, selected_artifacts specs).
2. Nhịp 2: Deterministic Data Hydration rót trực tiếp mảng dữ liệu thật 100% vào các specs.
"""

from __future__ import annotations

import logging
from collections import Counter, defaultdict, deque
from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel

from src.agents.analytics.artifact_context import format_artifact_context
from src.agents.analytics.query_budget import BudgetExhaustedError, sha256_sql
from src.agents.prompts import ANALYTICS_PRESENTATION_PROMPT
from src.config import get_settings
from src.models.artifacts import (
    ArtifactItem,
    ArtifactSpec,
    CalloutArtifact,
    ChartArtifact,
    EvidenceEvaluation,
    KpiArtifact,
    QueryArtifact,
    ResponsePackage,
    SynthesisDecision,
    TableArtifact,
)
from src.services import get_chat_model
from src.utils.numeric_values import (
    parse_typed_number,
    project_rows_for_legacy_json,
)
from src.utils.schema_context import get_dimensions, get_semantic_metrics

logger = logging.getLogger(__name__)


def _column_display_label(column: str, catalog: dict[str, str], suggestion: str) -> str:
    """Accept labels only when the column identifier establishes their meaning."""
    key = column.lower()
    if key in catalog:
        return catalog[key]
    matches = [name for name in catalog if key == "total_" + name]
    if matches:
        label = catalog[max(matches, key=len)]
        if suggestion.strip().casefold() == label.casefold():
            return suggestion.strip()
        return label
    return column.replace("_", " ")


def _catalog_column_labels() -> dict[str, str]:
    return {
        **{key: value.vietnamese_name for key, value in get_semantic_metrics().items()},
        **{key: value.vietnamese_name for key, value in get_dimensions().items()},
    }


def _contribution_ordered_rows(
    source: QueryArtifact, facts: dict[str, Any]
) -> list[dict[str, Any]]:
    """Order a complete table using verified contribution ranks for this attempt."""
    rows = [dict(row) for row in source.data]
    if not source.attempt_id:
        return rows
    ranks: dict[tuple[str, str], int] = {}
    for fact in facts.values():
        item = fact if isinstance(fact, dict) else fact.model_dump(mode="json")
        entity = item.get("entity_key") or {}
        if (
            item.get("metric_or_measure") != "group_contribution"
            or item.get("verdict") != "verified"
            or item.get("task_id") != source.task_id
            or item.get("attempt_id") != source.attempt_id
            or item.get("sql_hash") != sha256_sql(source.sql)
            or not isinstance(item.get("rank"), int)
            or not isinstance(entity.get("dimension"), str)
        ):
            continue
        key = (entity["dimension"], str(entity.get("value")))
        if key in ranks:
            return rows
        ranks[key] = item["rank"]
    if not ranks:
        return rows
    order: list[int] = []
    for row in rows:
        matches = [rank for (column, value), rank in ranks.items() if column in row and str(row[column]) == value]
        if len(matches) != 1:
            return rows
        order.append(matches[0])
    if len(set(order)) != len(rows) or len(ranks) != len(rows):
        return rows
    return [row for _, row in sorted(zip(order, rows, strict=True), key=lambda pair: pair[0])]


def _verification_data(verification: Any) -> dict[str, Any]:
    if isinstance(verification, dict):
        return {
            **verification,
            **{
                key: [item.model_dump(mode="json") if hasattr(item, "model_dump") else item
                      for item in verification.get(key, []) or []]
                for key in ("artifact_lineage", "facts")
            },
        }
    if hasattr(verification, "model_dump"):
        return verification.model_dump(mode="json")
    return {}


def _valid_artifacts(
    artifacts: list[QueryArtifact], verification: Any = None
) -> list[QueryArtifact]:
    """Select successful, current artifacts with matching verification lineage."""
    lineage = _verification_data(verification).get("artifact_lineage", []) or []
    valid = {
        (item["artifact_key"], item["task_id"], item.get("attempt_id"), item["sql_hash"])
        for item in lineage if item.get("lineage_valid") and item.get("status") == "SUCCESS"
    }
    return [
        art for index, art in enumerate(artifacts)
        if art.status == "SUCCESS" and not art.invalidation_reason
        and (verification is None or (
            f"{art.task_id}:{art.attempt_id or index}", art.task_id, art.attempt_id, sha256_sql(art.sql)
        ) in valid)
    ]


def _restrict_verification(verification: Any, artifacts: list[QueryArtifact]) -> Any:
    if verification is None:
        return None
    data = _verification_data(verification)
    selected = {id(art) for art in _valid_artifacts(artifacts, verification)}
    identities = {
        (f"{art.task_id}:{art.attempt_id or index}", art.task_id, art.attempt_id, sha256_sql(art.sql))
        for index, art in enumerate(artifacts) if id(art) in selected
    }
    lineage = []
    for item in data.get("artifact_lineage", []) or []:
        identity = (item.get("artifact_key"), item.get("task_id"), item.get("attempt_id"), item.get("sql_hash"))
        if item.get("lineage_valid") and identity not in identities:
            item = {**item, "lineage_valid": False, "lineage_reason": "artifact_no_longer_current"}
        lineage.append(item)
    restricted = {**data, "artifact_lineage": lineage}
    verified = _verification_fact_map(restricted)
    valid_lineage = {
        (item.get("artifact_key"), item.get("task_id"), item.get("attempt_id"), item.get("sql_hash"))
        for item in lineage if item.get("lineage_valid") and item.get("status") == "SUCCESS"
    }
    facts = data.get("facts", []) or []
    counts = Counter(f.get("fact_id") for f in facts)
    retained = [f for f in facts if (
        counts[f.get("fact_id")] == 1 and (
            f.get("fact_id") in verified or (
                f.get("verdict") != "verified"
                and (f.get("artifact_key"), f.get("task_id"), f.get("attempt_id"), f.get("sql_hash"))
                in valid_lineage and all(ref in verified for ref in f.get("derivation_inputs", []) or [])
            )
        )
    )]
    restricted["facts"] = retained
    if len(retained) != len(facts) or any(
        old.get("lineage_valid") and not new.get("lineage_valid")
        for old, new in zip(data.get("artifact_lineage", []) or [], lineage, strict=True)
    ):
        restricted.update(
            totals_reconciled=False, contributions_reconciled=False, no_data_valid=False,
            premise_check=None, requirement_verdicts=[], overall_verdict="unverifiable", response_type="partial",
        )
    return restricted


def _verification_fact_map(verification: Any) -> dict[str, Any]:
    if verification is None:
        return {}
    data = _verification_data(verification)
    lineage = {
        (item["artifact_key"], item["task_id"], item.get("attempt_id"), item["sql_hash"])
        for item in data.get("artifact_lineage", []) or []
        if item.get("lineage_valid") and item.get("status") == "SUCCESS"
    }
    raw = data.get("facts", []) or []
    counts = Counter(f.get("fact_id") for f in raw)
    candidates = {}
    for fact in raw:
        fid = fact.get("fact_id")
        identity = (fact.get("artifact_key"), fact.get("task_id"), fact.get("attempt_id"), fact.get("sql_hash"))
        if fid and counts[fid] == 1 and fact.get("verdict") == "verified" and identity in lineage:
            candidates[fid] = fact

    # Resolve dependencies in topological order. Missing inputs and cycles never
    # enter the verified set, including when the derived fact's own source is current.
    remaining: dict[str, set[str]] = {}
    dependents: dict[str, set[str]] = defaultdict(set)
    ready: deque[str] = deque()
    for fid, fact in candidates.items():
        inputs = fact.get("derivation_inputs") or []
        if not inputs and fact.get("proof_method") in {
            "verified_order_value_decomposition", "verified_late_line_contribution", "verified_period_comparison",
        }:
            continue
        if not isinstance(inputs, list) or any(not isinstance(ref, str) for ref in inputs):
            continue
        deps = set(inputs)
        if not deps <= candidates.keys():
            continue
        remaining[fid] = deps
        if not deps:
            ready.append(fid)
        for ref in deps:
            dependents[ref].add(fid)
    result = {}
    while ready:
        fid = ready.popleft()
        result[fid] = candidates[fid]
        for child in dependents[fid]:
            remaining[child].discard(fid)
            if not remaining[child]:
                ready.append(child)
    return result


def _valid_derived_table(
    table: TableArtifact, artifacts: list[QueryArtifact], verification: Any
) -> bool:
    proof = table.derivation_proof or {}
    source = next((
        art for art in artifacts if art.task_id == proof.get("source_task_id")
        and art.status == "SUCCESS" and not art.invalidation_reason
        and art.attempt_id == proof.get("source_attempt_id")
        and sha256_sql(art.sql) == proof.get("source_sql_hash")
    ), None)
    if verification is None:
        return source is not None
    facts = _verification_fact_map(verification)
    refs = proof.get("source_fact_ids") or []
    return bool(source and refs and all(
        ref in facts and facts[ref].get("task_id") == source.task_id
        and facts[ref].get("attempt_id") == source.attempt_id
        and facts[ref].get("sql_hash") == sha256_sql(source.sql)
        for ref in refs
    ))


class ResponseSynthesizer:
    """Bộ tổng hợp phản hồi phân tích linh hoạt với cơ chế Composable ResponsePackage."""

    def __init__(self, model: BaseChatModel | None = None) -> None:
        """Khởi tạo ResponseSynthesizer.

        Args:
            model: ChatModel chỉ định (mặc định lấy Tier 2 từ cấu hình hệ thống).
        """
        self._model = model
        self._last_fact_refs: list[str] = []
        self._last_next_checks: list[str] = []

    def _get_model(self) -> BaseChatModel:
        """Lấy instance ChatModel đang kích hoạt."""
        if self._model is not None:
            return self._model
        settings = get_settings()
        return get_chat_model(settings.tier2_model)

    def _format_artifacts_context(self, artifacts: list[QueryArtifact]) -> str:
        """Định dạng context tóm tắt các QueryArtifact để nạp vào prompt cho LLM."""
        return format_artifact_context(artifacts)

    def _hydrate_artifacts(
        self,
        specs: list[ArtifactSpec],
        artifacts: list[QueryArtifact],
        verification: Any = None,
    ) -> list[ArtifactItem]:
        """Bơm (hydrate) mảng dữ liệu thực thi chính xác 100% từ QueryArtifact hoặc VerifiedFacts."""
        valid_artifacts = _valid_artifacts(artifacts, verification)
        task_map = {a.task_id: a for a in valid_artifacts}
        successful_artifacts = [a for a in valid_artifacts if a.data]
        default_artifact = successful_artifacts[0] if successful_artifacts else None
        fact_map = _verification_fact_map(_restrict_verification(verification, artifacts))

        hydrated_items: list[ArtifactItem] = []

        for spec in specs:
            if spec.artifact_type == "kpi" and spec.fact_id:
                fact = fact_map.get(spec.fact_id)
                if fact is None or (spec.target_task_id and fact.get("task_id") != spec.target_task_id):
                    continue
            if (
                spec.artifact_type == "kpi"
                and spec.fact_id
                and spec.fact_id in fact_map
            ):
                fobj = fact_map[spec.fact_id]
                fact_task_id = (
                    fobj.get("task_id") if isinstance(fobj, dict) else fobj.task_id
                )
                is_undef = (
                    fobj.get("is_undefined")
                    if isinstance(fobj, dict)
                    else getattr(fobj, "is_undefined", False)
                )
                val = (
                    (
                        fobj.get("display_value")
                        if is_undef
                        else (fobj.get("canonical_value") or fobj.get("display_value"))
                    )
                    if isinstance(fobj, dict)
                    else (
                        fobj.display_value
                        if is_undef
                        else (fobj.canonical_value or fobj.display_value)
                    )
                )
                funit = (
                    fobj.get("unit")
                    if isinstance(fobj, dict)
                    else getattr(fobj, "unit", None)
                )
                hydrated_items.append(
                    KpiArtifact(
                        task_id=str(fact_task_id) if fact_task_id else None,
                        fact_id=spec.fact_id,
                        title=spec.kpi_title or "Chỉ số đã đối soát",
                        value=val if val is not None else "không xác định",
                        unit=spec.kpi_unit or (None if funit == "currency" else funit),
                    )
                )
                continue

            if spec.target_task_id:
                source = task_map.get(spec.target_task_id)
                if source is None:
                    logger.warning(
                        "Bỏ qua ArtifactSpec: task '%s' không tồn tại trong danh sách task thành công.",
                        spec.target_task_id,
                    )
                    continue
            else:
                source = default_artifact

            if source is None or not source.data:
                continue

            cols = source.columns or (
                list(source.data[0].keys()) if source.data else []
            )
            col_lookup = {c.lower(): c for c in cols}

            if spec.artifact_type == "kpi":
                # Eliminated K01 fallback: require unambiguous 1-row result when fact_id is absent
                if len(source.data) != 1:
                    logger.warning(
                        "Bỏ qua KpiArtifact không có fact_id từ task '%s' có %d dòng (cấm lấy dòng đầu).",
                        source.task_id,
                        len(source.data),
                    )
                    continue
                single_row = source.data[0]
                metric_col = (
                    col_lookup.get(spec.kpi_metric_column.lower())
                    if spec.kpi_metric_column
                    else None
                )
                if metric_col and metric_col in single_row:
                    val = single_row[metric_col]
                else:
                    numeric_candidates = [
                        (col_key, v)
                        for col_key, v in single_row.items()
                        if parse_typed_number(
                            v,
                            source.column_types.get(col_key)
                            if source.column_types
                            else None,
                        )
                        is not None
                    ]
                    if len(numeric_candidates) == 1:
                        val = numeric_candidates[0][1]
                    else:
                        continue

                if val is not None:
                    hydrated_items.append(
                        KpiArtifact(
                            task_id=source.task_id,
                            title=spec.kpi_title or "Chỉ số quan trọng",
                            value=val,
                            unit=spec.kpi_unit,
                        )
                    )

            elif spec.artifact_type == "chart":
                # Phân giải x_key và y_keys qua col_lookup
                x_key = (
                    col_lookup.get(spec.x_axis_column.lower())
                    if spec.x_axis_column
                    else None
                ) or (cols[0] if cols else "x")

                resolved_y: list[str] = []
                if spec.y_axis_columns:
                    for y in spec.y_axis_columns:
                        matched = col_lookup.get(y.lower())
                        if matched and matched not in resolved_y:
                            resolved_y.append(matched)

                if not resolved_y:
                    resolved_y = [cols[1]] if len(cols) > 1 else [cols[0]]

                hydrated_items.append(
                    ChartArtifact(
                        task_id=source.task_id,
                        chart_type=spec.chart_type or "bar",
                        title=spec.chart_title or "Biểu đồ phân tích số liệu",
                        x_key=x_key,
                        y_keys=resolved_y,
                        series_labels=spec.series_labels or {},
                        data=project_rows_for_legacy_json(
                            _contribution_ordered_rows(source, fact_map), source.column_types
                        ),
                    )
                )

            elif spec.artifact_type == "table":
                resolved_cols: list[str] = []
                if spec.display_columns:
                    for c in spec.display_columns:
                        matched = col_lookup.get(c.lower())
                        if matched is None:
                            continue
                        if matched not in resolved_cols:
                            resolved_cols.append(matched)
                display_cols = resolved_cols or cols
                catalog_labels = _catalog_column_labels()
                suggested = spec.column_labels or {}
                labels = {
                    col: _column_display_label(col, catalog_labels, str(suggested.get(col, "")))
                    for col in display_cols
                }

                hydrated_items.append(
                    TableArtifact(
                        task_id=source.task_id,
                        title=spec.table_title or "Bảng dữ liệu chi tiết",
                        columns=display_cols,
                        column_labels=labels,
                        rows=_contribution_ordered_rows(source, fact_map),
                        total_row_count=len(source.data),
                        data_schema_version=source.data_schema_version,
                        data_encoding=source.data_encoding,
                        column_types=dict(source.column_types),
                    )
                )

            elif spec.artifact_type == "callout":
                hydrated_items.append(
                    CalloutArtifact(
                        variant=spec.callout_variant or "info",
                        message=spec.callout_message or "",
                    )
                )

        return hydrated_items

    def _determine_layout(self, items: list[ArtifactItem]) -> str:
        """Xác định bố cục hiển thị đề xuất cho Frontend dựa trên danh sách artifacts."""
        if len(items) >= 3:
            return "dashboard_grid"
        if len(items) == 1 and isinstance(items[0], KpiArtifact):
            return "focus"
        return "stacked"

    def _create_fallback_package(
        self,
        question: str,
        artifacts: list[QueryArtifact],
        session_id: str,
        error_reason: str | None = None,
        verification: Any = None,
    ) -> ResponsePackage:
        """Tạo gói phản hồi dự phòng an toàn (Fail-Safe Fallback) khi LLM gặp sự cố."""
        logger.warning(
            "Kích hoạt gói phản hồi dự phòng (Fallback ResponsePackage) cho câu hỏi: %s",
            question,
        )
        valid_artifacts = _valid_artifacts(artifacts, verification)
        successful_artifacts = [a for a in valid_artifacts if a.data]
        items: list[ArtifactItem] = []

        if successful_artifacts:
            art = successful_artifacts[0]
            columns = art.columns or list(art.data[0].keys())
            catalog_labels = _catalog_column_labels()
            items.append(
                TableArtifact(
                    task_id=art.task_id,
                    title=f"Kết quả truy vấn: {question}",
                    columns=columns,
                    column_labels={col: _column_display_label(col, catalog_labels, "") for col in columns},
                    rows=_contribution_ordered_rows(art, _verification_fact_map(verification)),
                    total_row_count=len(art.data),
                    data_schema_version=art.data_schema_version,
                    data_encoding=art.data_encoding,
                    column_types=dict(art.column_types),
                )
            )
            direct_answer = f"Đã hoàn thành truy vấn dữ liệu cho câu hỏi '{question}' với {len(art.data)} bản ghi."
        else:
            items.append(
                CalloutArtifact(
                    variant="error",
                    message=error_reason or "Không thể truy vấn hoặc tổng hợp dữ liệu.",
                )
            )
            direct_answer = (
                f"Rất tiếc, quá trình xử lý câu hỏi '{question}' không thành công."
            )

        return ResponsePackage(
            session_id=session_id,
            status="PARTIAL" if successful_artifacts else "FAILED",
            direct_answer=direct_answer,
            detailed_insight=[],
            layout="stacked",
            artifacts=items,
            executed_queries=[
                {"task_id": a.task_id, "sql": a.sql}
                for a in valid_artifacts
            ],
            total_execution_time_ms=sum(a.execution_time_ms for a in artifacts),
        )

    def _build_findings_context(
        self,
        successful_artifacts: list[QueryArtifact],
        evaluation: EvidenceEvaluation | None,
        verification: Any = None,
    ) -> str:
        parts: list[str] = []
        if evaluation is not None:
            parts.append(evaluation.model_dump_json())
        else:
            parts.append(f"Có {len(successful_artifacts)} truy vấn thành công.")
        if verification is not None:
            v_dict = (
                verification.model_dump(mode="json")
                if hasattr(verification, "model_dump")
                else verification
            )
            if isinstance(v_dict, dict):
                raw_facts = list(_verification_fact_map(verification).values())
                derived = [
                    f for f in raw_facts
                    if f.get("verdict") == "verified" and f.get("proof_method") in {
                        "verified_order_value_decomposition", "verified_late_line_contribution",
                        "verified_period_comparison",
                    }
                ]
                derived_ids = {f.get("fact_id") for f in derived}
                ordered_facts = derived + [f for f in raw_facts if f.get("fact_id") not in derived_ids]
                facts_compact = [
                    {
                        "fact_id": f.get("fact_id"),
                        "measure": f.get("metric_or_measure"),
                        "period": f.get("period_label"),
                        "entity": f.get("entity_key"),
                        "display_value": f.get("display_value"),
                        "rank": f.get("rank"),
                        "is_tied_rank": f.get("is_tied_rank"),
                        "numerator": f.get("numerator"),
                        "denominator": f.get("denominator"),
                        "is_undefined": f.get("is_undefined"),
                        "unit": f.get("unit"),
                        "proof_method": f.get("proof_method"),
                        "verdict": f.get("verdict"),
                    }
                    for f in ordered_facts[:max(25, len(derived))]
                ]
                if facts_compact:
                    parts.append("VERIFIED FACTS CATALOG: " + str(facts_compact))
                if v_dict.get("premise_check"):
                    parts.append("PREMISE CHECK: " + str(v_dict["premise_check"]))
                if v_dict.get("missing_sources"):
                    parts.append(
                        "MISSING WAREHOUSE SOURCES: " + str(v_dict["missing_sources"])
                    )
                if v_dict.get("limitations"):
                    parts.append("LIMITATIONS: " + str(v_dict["limitations"]))
        return "\n".join(parts)

    async def _synthesize(
        self,
        question: str,
        artifacts: list[QueryArtifact],
        analysis_goal: str | None = None,
        session_id: str = "default",
        evaluation: EvidenceEvaluation | None = None,
        verification: Any = None,
        derived_tables: list[TableArtifact] | None = None,
    ) -> ResponsePackage:
        """Thực hiện tổng hợp phản hồi nghiệp vụ hoàn chỉnh theo mô hình Composable Output Package."""
        self._last_fact_refs = []
        self._last_next_checks = []
        if not artifacts:
            return ResponsePackage(
                session_id=session_id,
                status="FAILED",
                direct_answer="Chưa có kết quả truy vấn để trả lời câu hỏi.",
                detailed_insight=[],
                layout="focus",
                artifacts=[
                    CalloutArtifact(
                        variant="error",
                        message="Chưa thu thập được kết quả truy vấn hợp lệ.",
                    )
                ],
                executed_queries=[],
                total_execution_time_ms=0.0,
            )

        original_artifacts = artifacts
        successful_artifacts = _valid_artifacts(artifacts, verification)
        verification = _restrict_verification(verification, artifacts)
        artifacts = [a for a in artifacts if a.status != "SUCCESS"] + successful_artifacts
        artifacts_with_data = [a for a in successful_artifacts if a.data]

        if not successful_artifacts:
            error_details = [
                f"- Task {a.task_id}: {a.error_message}"
                for a in artifacts
                if a.error_message
            ]
            error_summary = (
                "\n".join(error_details)
                if error_details
                else "Các truy vấn cơ sở dữ liệu đều không trả về kết quả hợp lệ."
            )
            return ResponsePackage(
                session_id=session_id,
                status="FAILED",
                direct_answer=f"Quá trình phân tích cho câu hỏi '{question}' thất bại do các truy vấn dữ liệu đều không thành công.",
                detailed_insight=[],
                layout="focus",
                artifacts=[
                    CalloutArtifact(
                        variant="error",
                        message=error_summary,
                    )
                ],
                executed_queries=[
                    {"task_id": a.task_id, "sql": a.sql} for a in successful_artifacts
                ],
                total_execution_time_ms=sum(a.execution_time_ms for a in artifacts),
            )

        if not artifacts_with_data:
            return ResponsePackage(
                session_id=session_id,
                status="COMPLETED",
                direct_answer=f"Truy vấn cho câu hỏi '{question}' đã thực thi thành công nhưng không tìm thấy dữ liệu phù hợp trong cơ sở dữ liệu TPC-H.",
                detailed_insight=[],
                layout="focus",
                artifacts=[
                    CalloutArtifact(
                        variant="no_data",
                        message="Không tìm thấy bản ghi nào khớp với điều kiện truy vấn.",
                    )
                ],
                executed_queries=[
                    {"task_id": a.task_id, "sql": a.sql} for a in successful_artifacts
                ],
                total_execution_time_ms=sum(a.execution_time_ms for a in artifacts),
            )

        # ======================================================================
        # 2. NHỊP 1: LLM SPEC DECISION (Single Hop ~1s)
        # ======================================================================
        artifacts_context = self._format_artifacts_context(successful_artifacts)
        findings_summary = self._build_findings_context(
            successful_artifacts, evaluation, verification
        )
        messages = ANALYTICS_PRESENTATION_PROMPT.format_messages(
            question=question,
            goal=analysis_goal or question,
            findings_summary=findings_summary,
            artifacts_context=artifacts_context,
        )

        try:
            model = self._get_model()
            structured_llm = model.with_structured_output(SynthesisDecision)
            decision = await structured_llm.ainvoke(messages)
            if not isinstance(decision, SynthesisDecision):
                raise TypeError("Invalid SynthesisDecision from model")
        except BudgetExhaustedError:
            raise
        except Exception as exc:
            logger.exception(
                "Lỗi khi gọi LLM cho ResponseSynthesizer. Kích hoạt fallback dự phòng."
            )
            return self._create_fallback_package(
                question, original_artifacts, session_id, error_reason=str(exc), verification=verification
            )

        self._last_fact_refs = list(getattr(decision, "fact_refs", []) or [])
        self._last_next_checks = list(getattr(decision, "next_checks", []) or [])

        # ======================================================================
        # 3. NHỊP 2: DETERMINISTIC DATA HYDRATION (Code thuần < 2ms)
        # ======================================================================
        hydrated_items = self._hydrate_artifacts(
            decision.selected_artifacts, original_artifacts, verification=verification
        )
        for dt in derived_tables or []:
            if _valid_derived_table(dt, successful_artifacts, verification):
                hydrated_items.append(dt)

        # Preserve each executed task's full table even if the model selects
        # a table for only one of several tasks or omits required columns.
        fact_map = _verification_fact_map(verification)
        catalog_labels = _catalog_column_labels()
        for art in artifacts_with_data:
            columns = art.columns or list(art.data[0].keys())
            kpi_columns = {
                spec.kpi_metric_column for spec in decision.selected_artifacts
                if spec.artifact_type == "kpi" and spec.target_task_id == art.task_id
                and spec.kpi_metric_column
            }
            if (
                len(art.data) == 1 and set(columns).issubset(kpi_columns)
                and any(isinstance(it, KpiArtifact) and it.task_id == art.task_id for it in hydrated_items)
            ):
                continue
            if any(
                isinstance(it, TableArtifact)
                and it.task_id == art.task_id
                and set(columns).issubset(it.columns)
                for it in hydrated_items
            ):
                continue
            hydrated_items.append(
                TableArtifact(
                    task_id=art.task_id,
                    title="Bảng số liệu chi tiết",
                    columns=columns,
                    column_labels={col: _column_display_label(col, catalog_labels, "") for col in columns},
                    rows=_contribution_ordered_rows(art, fact_map),
                    total_row_count=len(art.data),
                    data_schema_version=art.data_schema_version,
                    data_encoding=art.data_encoding,
                    column_types=dict(art.column_types),
                )
            )

        layout = self._determine_layout(hydrated_items)

        return ResponsePackage(
            session_id=session_id,
            status="COMPLETED",
            direct_answer=decision.direct_answer,
            detailed_insight=decision.detailed_insight,
            layout=layout,  # type: ignore[arg-type]
            artifacts=hydrated_items,
            executed_queries=[
                {"task_id": a.task_id, "sql": a.sql}
                for a in artifacts
                if a.status == "SUCCESS"
            ],
            total_execution_time_ms=sum(a.execution_time_ms for a in artifacts),
        )

    async def synthesize(
        self,
        question: str,
        artifacts: list[QueryArtifact],
        analysis_goal: str | None = None,
        session_id: str = "default",
        evaluation: EvidenceEvaluation | None = None,
        verification: Any = None,
        derived_tables: list[TableArtifact] | None = None,
        analysis_context: Any = None,
    ) -> ResponsePackage:
        """Build the response and enforce completeness independently of model prose."""
        package = await self._synthesize(
            question,
            artifacts,
            analysis_goal,
            session_id,
            evaluation,
            verification=verification,
            derived_tables=derived_tables,
        )
        valid_artifacts = _valid_artifacts(artifacts, verification)
        if not valid_artifacts:
            package.status = "FAILED"
        elif (len(valid_artifacts) < sum(a.status == "SUCCESS" for a in artifacts)
              or (evaluation is not None and not evaluation.has_enough_evidence)) or (
            evaluation is None and any(a.status != "SUCCESS" for a in artifacts)
        ):
            package.status = "PARTIAL"
        if package.status == "PARTIAL":
            reasons = {
                "BUDGET_EXHAUSTED": "Đã hết ngân sách nhiệm vụ phân tích.",
                "EVALUATION_ERROR": "Chưa đánh giá được mức độ đầy đủ của bằng chứng.",
                "NO_NEXT_TASK": "Chưa có nhiệm vụ bổ sung hợp lệ để tiếp tục phân tích.",
                "CONTINUE": "Phân tích chưa hoàn tất các nhiệm vụ bổ sung.",
            }
            reason = reasons.get(
                evaluation.stop_reason if evaluation else None,
                "Chưa thể tổng hợp đầy đủ yêu cầu từ các kết quả hiện có.",
            )
            missing = " ".join(evaluation.missing_information) if evaluation else ""
            warning = "Kết quả một phần. " + reason + (" " + missing if missing else "")
            package.artifacts.insert(
                0, CalloutArtifact(variant="warning", message=warning)
            )
            package.direct_answer = warning + "\n\n" + package.direct_answer
        return package

    async def asynthesize(
        self,
        question: str,
        artifacts: list[QueryArtifact],
        analysis_goal: str | None = None,
        session_id: str = "default",
        plan: Any = None,
        evaluation: EvidenceEvaluation | None = None,
        verification: Any = None,
        derived_tables: list[TableArtifact] | None = None,
        analysis_context: Any = None,
        **kwargs: Any,
    ) -> ResponsePackage:
        """Alias bất đồng bộ tương thích với LangChain naming convention."""
        goal = analysis_goal or (plan.goal if plan and hasattr(plan, "goal") else None)
        return await self.synthesize(
            question=question,
            artifacts=artifacts,
            analysis_goal=goal,
            session_id=session_id,
            evaluation=evaluation,
            verification=verification,
            derived_tables=derived_tables,
            analysis_context=analysis_context,
        )


__all__ = ["ResponseSynthesizer"]
