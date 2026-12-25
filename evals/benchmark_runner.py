"""Spider-like Benchmark Runner cho Hệ thống Text-to-SQL AI Agent (Phase 4 - Verification & Eval).

Đo lường các chỉ số cốt lõi theo tiêu chuẩn benchmark học thuật và đồ án:
1. VSR (Valid SQL Rate): Tỷ lệ câu SQL sinh ra hợp lệ và thực thi thành công trên database.
2. EX (Execution Accuracy): Tỷ lệ câu SQL sinh ra cho kết quả thực thi khớp với Ground-Truth SQL.
3. Self-Correction Rate: Tỷ lệ câu truy vấn tự sửa lỗi thành công.
4. Average Latency: Thời gian trung bình xử lý mỗi câu hỏi (ms).

Cách chạy:
    python -m evals.benchmark_runner --dataset evals/datasets/benchmark_vi.json
    python -m evals.benchmark_runner --dataset evals/datasets/benchmark_vi.json --limit 5
"""

import argparse
import asyncio
import json
import logging
import math
import os
import sys
import time
import uuid
from collections.abc import Awaitable, Callable
from contextlib import ExitStack
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import duckdb

# Đảm bảo import được src khi chạy script trực tiếp
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from evals.benchmark_evidence import (
    BoundAgentResponse,
    EvidenceTurn,
    file_sha256,
    response_turn,
    score_action,
)
from evals.benchmark_scoring import (
    SCORER_VERSION,
    check_read_only_sql,
    checked_rows,
    compare_evidence_rows,
    copied_warehouse,
)
from evals.benchmark_sql50 import (
    RULES,
    prepare_sql50_items,
    score_sql50_candidate,
    scoring_oracle,
)
from evals.self_service_contracts import OracleQuery
from evals.self_service_runner import _collect_artifact_candidates
from evals.sql_equivalence import project_rows, prove_equivalence
from src.models.rbac import UserContext, UserRole

logger = logging.getLogger(__name__)

DEFAULT_DB_PATH: str = "data/tpch.duckdb"
DEFAULT_OUTPUT_REPORT_PATH: str = "evals/reports/benchmark_report.json"


@dataclass
class QueryEvalResult:
    """Kết quả đánh giá cho một câu hỏi benchmark."""

    query_id: str
    question: str
    difficulty: str
    category: str
    ground_truth_sql: str
    generated_sql: str | None = None
    is_valid_sql: bool = False
    is_execution_match: bool = False
    error_message: str | None = None
    execution_time_ms: float = 0.0
    actual_rows: int = 0
    expected_rows: int = 0
    run_id: str | None = None
    session_id: str | None = None
    role: str = "Analyst"
    mode: str = "unknown"
    turns: list[dict[str, Any]] = field(default_factory=list)
    first_turn_verdict: str = "not_assessed"
    end_to_end_verdict: str = "not_observed"


@dataclass
class BenchmarkSummary:
    """Báo cáo tổng kết toàn bộ phiên benchmark."""

    total_queries: int = 0
    valid_sql_count: int = 0
    execution_match_count: int = 0
    error_count: int = 0
    vsr: float = 0.0  # Valid SQL Rate (%)
    ex: float = 0.0  # Execution Accuracy (%)
    avg_latency_ms: float = 0.0
    benchmark_mode: str = "baseline_ground_truth_verification"
    execution_engine: str = "duckdb_in_process"
    database: str = "TPC-H SF=0.01 (8 tables)"
    details: list[dict[str, Any]] = field(default_factory=list)
    run_id: str | None = None
    dataset_sha256: str | None = None
    scorer_version: str = SCORER_VERSION


def normalize_value(val: Any) -> Any:
    """Chuẩn hóa giá trị để so sánh độc lập kiểu dữ liệu."""
    if val is None:
        return None
    if isinstance(val, (date, datetime)):
        return val.isoformat()
    if isinstance(val, (float, Decimal)):
        f_val = float(val)
        if math.isnan(f_val):
            return "NaN"
        return round(f_val, 2)
    if isinstance(val, (int, str, bool)):
        return val
    return str(val)


def compare_query_results(
    actual: list[tuple[Any, ...]],
    expected: list[tuple[Any, ...]],
) -> bool:
    """So sánh kết quả thực thi của 2 câu truy vấn SQL (Execution Equivalence).

    So sánh không phân biệt thứ tự dòng nếu không có ORDER BY chặt chẽ,
    và chuẩn hóa số thực (floating point tolerance).
    """
    if len(actual) != len(expected):
        return False

    norm_actual = [tuple(normalize_value(v) for v in row) for row in actual]
    norm_expected = [tuple(normalize_value(v) for v in row) for row in expected]

    # Nếu thứ tự đã khớp hoàn toàn
    if norm_actual == norm_expected:
        return True

    # Thử so sánh dạng multiset / sorted set
    try:
        return sorted([str(r) for r in norm_actual]) == sorted(
            [str(r) for r in norm_expected]
        )
    except Exception:  # noqa: BLE001
        return False


def execute_sql(
    con: duckdb.DuckDBPyConnection, sql: str, role: UserRole = UserRole.ANALYST
) -> list[tuple[Any, ...]]:
    """Thực thi an toàn một câu SQL và trả về danh sách tuples."""
    check_read_only_sql(sql, role)
    return con.execute(sql).fetchall()


AgentClient = Callable[..., Awaitable[dict[str, Any] | BoundAgentResponse]]


def _record_executed_artifact(
    turn: EvidenceTurn, response: dict[str, Any], role: UserRole
) -> None:
    """Accept one unambiguous executed artifact for this response, never a draft."""
    candidates = _collect_artifact_candidates(response, observation=response)
    unique: dict[tuple[str, str, str], dict[str, Any]] = {}
    successful_attempts: set[str] = set()
    for candidate in candidates:
        sql = candidate.get("sql")
        if candidate["source_kind"] not in {
            "full_artifact",
            "sql_result",
        } or not isinstance(sql, str):
            continue
        if (
            candidate["source_kind"] == "full_artifact"
            and candidate.get("execution_status") != "SUCCESS"
        ):
            continue
        if not candidate.get("binding_valid"):
            turn.reason = "artifact_provenance_conflict"
            return
        identity = candidate.get("identity") or {}
        if any(
            identity.get(field) and str(identity[field]) != str(expected)
        for field, expected in (
            ("run_id", turn.run_id),
            ("session_id", turn.response_session_id or turn.session_id),
        )
            if expected is not None
        ):
            turn.reason = "artifact_provenance_conflict"
            return
        if candidate["coverage"].get("attempt_id"):
            successful_attempts.add(str(candidate["coverage"]["attempt_id"]))
        try:
            check_read_only_sql(sql, role)
        except ValueError:
            continue
        lineage = candidate.get("lineage_key") or (None, None)
        key = (
            str(lineage[0] or "unknown"),
            sql,
            json.dumps(candidate["rows"], sort_keys=True, default=str),
        )
        unique[key] = candidate
    if (
        len(unique) != 1
        or len(successful_attempts) > 1
        or response.get("executed_query_count") == 0
    ):
        turn.reason = "no_unique_executed_artifact"
        return
    (_, sql, _), candidate = next(iter(unique.items()))
    if candidate["coverage"].get("truncated") or candidate["coverage"].get(
        "is_preview"
    ):
        turn.reason = "incomplete_artifact"
        return
    turn.executed_sql = sql
    turn.execution_source = candidate["source_kind"]
    turn.result_rows = candidate["rows"]
    turn.result_columns = candidate["columns"]
    turn.result_artifact = str(candidate.get("lineage_key") or "response")


def _verified_scope(
    sql: str, oracle_sql: str, scope: dict[str, Any]
) -> dict[str, Any] | None:
    """Bind the declared scope only after a schema-bound relational proof."""
    proof = prove_equivalence(sql, oracle_sql)
    return scope if proof["status"] == "proven" else None


def _project_visible(
    sql: str, oracle: OracleQuery, rows: list[dict[str, Any]],
    columns: list[str] | None, role: UserRole, optional: set[str] | None = None,
) -> list[dict[str, Any]] | None:
    proof = prove_equivalence(sql, oracle.sql, role=role, optional_columns=optional)
    names = columns if columns is not None else (list(rows[0]) if rows else [])
    return project_rows(proof, sql, oracle.sql, rows, names, [c.name for c in oracle.columns])


def _write_report(path: Path, summary: BenchmarkSummary) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as stream:
        json.dump(asdict(summary), stream, ensure_ascii=False, indent=2)


def _start_journal(output: Path, run_id: str) -> Path:
    journal = output.with_suffix(output.suffix + ".jsonl")
    if output.exists():
        raise FileExistsError(output)
    journal.parent.mkdir(parents=True, exist_ok=True)
    with journal.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps({"event": "run_started", "run_id": run_id}) + "\n")
    return journal


def _append_journal(path: Path, result: QueryEvalResult) -> None:
    with path.open("a", encoding="utf-8") as stream:
        stream.write(
            json.dumps(
                {"event": "case_finished", "result": asdict(result)},
                ensure_ascii=False,
                default=str,
            )
            + "\n"
        )
        stream.flush()
        os.fsync(stream.fileno())


async def evaluate_single_query(
    item: dict[str, Any],
    con: duckdb.DuckDBPyConnection,
    mock: bool = False,
    role: UserRole = UserRole.ANALYST,
    *,
    run_id: str | None = None,
    session_id: str | None = None,
    client: AgentClient | None = None,
    dataset_version: str | None = None,
) -> QueryEvalResult:
    """Đánh giá 1 câu hỏi benchmark duy nhất."""
    query_id = item["id"]
    question = item["question"]
    difficulty = item.get("difficulty", "MEDIUM")
    category = item.get("category", "General")
    gt_sql = item.get("ground_truth_sql") or ""

    result = QueryEvalResult(
        query_id=query_id,
        question=question,
        difficulty=difficulty,
        category=category,
        ground_truth_sql=gt_sql,
    )

    run_id = run_id or uuid.uuid4().hex
    session_id = session_id or f"bench_{run_id}_{uuid.uuid4().hex}"
    result.run_id, result.session_id, result.role = run_id, session_id, role.value
    result.mode = "mock" if mock else "client"
    expected_rows: list[tuple[Any, ...]] | None = None
    if (
        gt_sql
        and item.get("expected_action", "sql_answer") == "sql_answer"
        and (mock or not item.get("_sql50_phase_b"))
    ):
        try:
            expected_rows = execute_sql(con, gt_sql, role)
            result.expected_rows = len(expected_rows)
        except (ValueError, duckdb.Error) as exc:
            result.error_message = f"Oracle unavailable: {exc}"

    # 2. Sinh câu lệnh SQL
    start_time = time.perf_counter()
    if mock:
        if expected_rows is not None:
            result.generated_sql = gt_sql
            result.is_valid_sql = result.is_execution_match = True
            result.actual_rows = len(expected_rows)
        result.execution_time_ms = 1.0
        return result
    if client is None:
        result.error_message = "An isolated agent client is required for a live run"
        return result
    answers = list(item.get("clarification_answers") or [])[:2]
    contract = item.get("scoring_contract")
    active_oracle = scoring_oracle(gt_sql, item.get("_oracle_assessment")) if item.get("_sql50_phase_b") else gt_sql
    current_question = question
    seen_questions: set[str] = set()
    for turn_number in range(1, 4):
        context = UserContext(
            user_id="benchmark_runner", session_id=session_id, role=role
        )
        try:
            received = await client(
                question=current_question, user_context=context, session_id=session_id
            )
            if isinstance(received, BoundAgentResponse):
                if (
                    received.logical_session_id != session_id
                    or not received.physical_session_id
                    or received.response.get("session_id") != received.physical_session_id
                ):
                    raise ValueError("response_session_binding_conflict")
                response = received.response
                response_session_id = received.physical_session_id
            else:
                response = received
                response_session_id = session_id
        except (TimeoutError, OSError, ValueError) as exc:
            result.error_message = f"Client failed: {type(exc).__name__}"
            break
        turn = response_turn(
            response,
            run_id=run_id,
            case_id=query_id,
            session_id=session_id,
            role=role.value,
            turn_number=turn_number,
        )
        if isinstance(received, BoundAgentResponse):
            turn.response_session_id = response_session_id
        conflict = next(
            (field for field, expected in (("session_id", response_session_id), ("run_id", run_id))
             if response.get(field) and str(response[field]) != expected),
            None,
        )
        if conflict:
            turn.verdict, turn.reason = "not_assessed", f"response_{conflict.removesuffix('_id')}_conflict"
            result.turns.append(turn.model_dump(mode="json"))
            break
        turn.dataset_version = dataset_version
        turn.expected_action = (
            item.get("expected_action", "sql_answer")
            if turn_number == 1
            else "sql_answer"
        )
        _record_executed_artifact(turn, response, role)
        artifact_conflict = turn.reason == "artifact_provenance_conflict"
        action = turn.expected_action if turn_number == 1 else "sql_answer"
        turn.verdict, turn.reason = score_action(
            turn, action or "unknown", item.get("clarification_target")
        )
        if artifact_conflict:
            turn.verdict, turn.reason = "not_assessed", "artifact_provenance_conflict"
        if (
            item.get("_sql50_phase_b")
            and action == "sql_answer"
            and turn.executed_sql
            and turn.result_rows is not None
        ):
            try:
                verdict, oracle, expected = score_sql50_candidate(
                    con,
                    query_id,
                    turn.executed_sql,
                    active_oracle,
                    turn.result_rows,
                    role,
                    actual_columns=turn.result_columns,
                )
                turn.comparison = verdict
                turn.verdict, turn.reason = (
                    verdict["verdict"],
                    verdict.get("reason") or "matched",
                )
                if turn.verdict == "pass" and oracle:
                    visible = response.get("data")
                    if response.get("status") not in {
                        "SUCCESS",
                        "COMPLETED",
                    } or not isinstance(visible, list):
                        turn.verdict, turn.reason = (
                            "not_assessed",
                            "user_visible_output_not_confirmed",
                        )
                    else:
                        projected = _project_visible(
                            turn.executed_sql, oracle, visible, response.get("columns"), role,
                            set(RULES.get(query_id, {}).get("extra", [])),
                        )
                        visible_verdict = (compare_evidence_rows(
                            oracle, expected, projected,
                            expected_columns=[c.name for c in oracle.columns],
                            actual_columns=[c.name for c in oracle.columns],
                        ) if projected is not None else {
                            "verdict": "not_assessed", "reason": "visible_projection_unproven",
                        })
                        turn.verdict, turn.reason = (
                            visible_verdict["verdict"],
                            visible_verdict.get("reason") or "matched",
                        )
            except (ValueError, duckdb.Error):
                turn.verdict, turn.reason = "not_assessed", "oracle_unavailable"
        if (
            action in {"sql_answer", "unknown", None}
            and turn.result_rows is not None
            and active_oracle
            and contract
        ):
            oracle = OracleQuery.model_validate(contract["oracle"])
            expected_scope = contract.get("scope") or {
                "grain": "required_scope_evidence"
            }
            scope = (
                _verified_scope(turn.executed_sql, active_oracle, expected_scope)
                if turn.executed_sql
                else None
            )
            try:
                proof = prove_equivalence(turn.executed_sql, active_oracle, role=role) if turn.executed_sql else None
                if proof and proof["status"] in {"mismatch", "invalid"}:
                    turn.verdict, turn.reason = "fail", proof["reason"]
                expected = checked_rows(con, active_oracle, role)
                projected = (_project_visible(turn.executed_sql, oracle, turn.result_rows,
                            turn.result_columns, role, set(contract.get("optional_columns", [])))
                            if turn.executed_sql else None)
                verdict = compare_evidence_rows(
                    oracle,
                    expected,
                    projected if projected is not None else turn.result_rows,
                    optional_columns=set(contract.get("optional_columns", [])),
                    expected_scope=expected_scope,
                    actual_scope=scope,
                    expected_columns=[c.name for c in oracle.columns],
                    actual_columns=[c.name for c in oracle.columns] if projected is not None else turn.result_columns,
                )
                if proof and proof["status"] in {"mismatch", "invalid"}:
                    verdict = {"verdict": "fail", "reason": proof["reason"]}
                turn.comparison = verdict
                turn.verdict, turn.reason = (
                    verdict["verdict"],
                    verdict.get("reason") or "matched",
                )
                if turn.verdict == "pass":
                    visible = response.get("data")
                    if response.get("status") not in {
                        "SUCCESS",
                        "COMPLETED",
                    } or not isinstance(visible, list):
                        turn.verdict, turn.reason = (
                            "not_assessed",
                            "user_visible_output_not_confirmed",
                        )
                    else:
                        projected_visible = _project_visible(turn.executed_sql, oracle, visible,
                            response.get("columns"), role, set(contract.get("optional_columns", [])))
                        visible_verdict = (compare_evidence_rows(
                            oracle, expected, projected_visible, expected_scope=expected_scope,
                            actual_scope=scope, expected_columns=[c.name for c in oracle.columns],
                            actual_columns=[c.name for c in oracle.columns],
                        ) if projected_visible is not None else {
                            "verdict": "not_assessed", "reason": "visible_projection_unproven",
                        })
                        turn.verdict, turn.reason = (
                            visible_verdict["verdict"],
                            visible_verdict.get("reason") or "matched",
                        )
            except (ValueError, duckdb.Error):
                turn.verdict, turn.reason = "not_assessed", "oracle_unavailable"
        result.turns.append(turn.model_dump(mode="json"))
        if turn.clarification_question:
            normalized = turn.clarification_question.strip().casefold()
            if normalized in seen_questions or not answers:
                break
            seen_questions.add(normalized)
            answer = answers.pop(0)
            if isinstance(answer, dict):
                contract = answer.get("scoring_contract", contract)
                active_oracle = answer.get("ground_truth_sql", active_oracle)
                answer = answer.get("answer")
            if not isinstance(answer, str) or not answer.strip():
                break
            current_question = answer
        else:
            break
    result.execution_time_ms = round((time.perf_counter() - start_time) * 1000, 2)
    if result.turns:
        first = EvidenceTurn.model_validate(result.turns[0])
        result.generated_sql = first.executed_sql or first.draft_sql
        result.is_valid_sql = first.executed_sql is not None
        result.actual_rows = len(first.result_rows or [])
        result.first_turn_verdict = first.verdict
        result.is_execution_match = (first.comparison or {}).get("verdict") == "pass"
        if len(result.turns) > 1:
            result.end_to_end_verdict = result.turns[-1]["verdict"]
    return result


def detect_database_provenance(con: duckdb.DuckDBPyConnection, db_path: str) -> str:
    """Xác định thông tin nguồn gốc cơ sở dữ liệu (provenance metadata)."""
    try:
        tables = [row[0].lower() for row in con.execute("SHOW TABLES").fetchall()]
        table_count = len(tables)
        tpch_tables = {
            "customer",
            "lineitem",
            "orders",
            "part",
            "partsupp",
            "supplier",
            "nation",
            "region",
        }
        location = "in-memory" if db_path == ":memory:" else f"path: {db_path}"
        if tpch_tables.issubset(set(tables)):
            try:
                cust_count = con.execute("SELECT count(*) FROM customer").fetchone()[0]
                if cust_count == 1500:
                    sf_label = "SF=0.01"
                elif cust_count == 15000:
                    sf_label = "SF=0.1"
                elif cust_count == 150000:
                    sf_label = "SF=1.0"
                elif cust_count > 0:
                    sf_est = cust_count / 150000.0
                    sf_label = f"SF~{sf_est:.6g}"
                else:
                    sf_label = "SF=unknown"
            except Exception:  # noqa: BLE001
                sf_label = "SF=unknown"

            return f"TPC-H {sf_label} ({table_count} tables, {location})"

        if table_count == 0:
            return f"DuckDB empty ({location})"
        return f"DuckDB unknown schema ({table_count} tables: {', '.join(sorted(tables))}, {location})"
    except Exception:  # noqa: BLE001
        return f"DuckDB ({db_path})"


async def run_benchmark(
    dataset_path: str,
    limit: int | None = None,
    output_path: str | None = None,
    db_path: str = DEFAULT_DB_PATH,
    mock: bool = False,
    role: UserRole = UserRole.ANALYST,
    client: AgentClient | None = None,
) -> BenchmarkSummary:
    """Chạy toàn bộ quy trình benchmark trên tập dataset."""
    path = Path(dataset_path)
    if not path.exists():
        raise FileNotFoundError(f"Dataset file không tồn tại: {dataset_path}")

    dataset = json.loads(path.read_text(encoding="utf-8"))
    dataset_hash = file_sha256(path)
    dataset = prepare_sql50_items(
        Path(__file__).resolve().parents[1], dataset, dataset_hash
    )
    if any(item.get("_sql50_phase_b") for item in dataset) and role != UserRole.ANALYST:
        raise ValueError("SQL50 Phase B expectations require Analyst")

    if limit is not None and limit > 0:
        dataset = dataset[:limit]

    total = len(dataset)
    print(f"\n🚀 BẮT ĐẦU BENCHMARK: {total} câu hỏi từ {dataset_path}")
    print(f"📦 Database: {db_path} | Mode: {'MOCK' if mock else 'REAL AGENT'}")
    print("=" * 80)

    if not mock and client is None:
        raise ValueError("An isolated agent client is required for a live run")
    with ExitStack() as resources:
        con = (
            resources.enter_context(copied_warehouse(Path(db_path)))
            if db_path != ":memory:"
            else resources.enter_context(duckdb.connect(":memory:"))
        )
        db_provenance = detect_database_provenance(con, db_path)
        summary = BenchmarkSummary(
            total_queries=total,
            benchmark_mode="baseline_ground_truth_verification"
            if mock
            else "live_model_evaluation",
            execution_engine="duckdb_in_process",
            database=db_provenance,
            dataset_sha256=dataset_hash,
        )
        total_latency = 0.0

        run_id = uuid.uuid4().hex
        summary.run_id = run_id
        journal = (
            await asyncio.to_thread(_start_journal, Path(output_path), run_id)
            if output_path
            else None
        )
        sessions: dict[str, str] = {}
        for i, item in enumerate(dataset, start=1):
            q_id = item["id"]
            q_text = item["question"]
            print(f"[{i}/{total}] Đang đánh giá {q_id}: {q_text[:50]}...", end=" ")

            chain = str(item.get("follow_up_to") or q_id)
            session_id = sessions.setdefault(
                chain, f"bench_{run_id}_{uuid.uuid4().hex}"
            )
            eval_res = await evaluate_single_query(
                item,
                con,
                mock=mock,
                role=role,
                run_id=run_id,
                session_id=session_id,
                client=client,
                dataset_version=dataset_hash,
            )
            summary.details.append(asdict(eval_res))
            if journal:
                await asyncio.to_thread(_append_journal, journal, eval_res)
            total_latency += eval_res.execution_time_ms

            if eval_res.is_valid_sql:
                summary.valid_sql_count += 1
            if eval_res.is_execution_match:
                summary.execution_match_count += 1
            if eval_res.error_message:
                summary.error_count += 1

            status_flag = (
                "✅ EX PASS"
                if eval_res.is_execution_match
                else ("⚠️ VSR ONLY" if eval_res.is_valid_sql else "❌ FAILED")
            )
            print(f"-> {status_flag} ({eval_res.execution_time_ms:.1f}ms)")

    summary.vsr = (
        round((summary.valid_sql_count / total) * 100, 2) if total > 0 else 0.0
    )
    summary.ex = (
        round((summary.execution_match_count / total) * 100, 2) if total > 0 else 0.0
    )
    summary.avg_latency_ms = round(total_latency / total, 2) if total > 0 else 0.0

    # In báo cáo tổng kết
    print("\n" + "=" * 80)
    print("📊 BÁO CÁO KẾT QUẢ BENCHMARK (TEXT-TO-SQL ACCURACY)")
    print("=" * 80)
    print(f"• Tổng số câu hỏi kiểm thử:        {summary.total_queries}")
    print(
        f"• Số câu SQL hợp lệ (Valid SQL):    {summary.valid_sql_count}/{summary.total_queries}"
    )
    print(f"• Valid SQL Rate (VSR):            {summary.vsr}%")
    print(
        f"• Số câu khớp kết quả (Exec Match):{summary.execution_match_count}/{summary.total_queries}"
    )
    print(f"• Execution Accuracy (EX):         {summary.ex}%")
    print(f"• Thời gian phản hồi trung bình:  {summary.avg_latency_ms} ms")
    print("=" * 80)

    if output_path:
        await asyncio.to_thread(_write_report, Path(output_path), summary)
        print(f"💾 Đã lưu báo cáo chi tiết vào: {output_path}")

    return summary


def main() -> None:
    """CLI entrypoint cho benchmark runner."""
    parser = argparse.ArgumentParser(
        description="Text-to-SQL Accuracy & Execution Benchmark Runner"
    )
    parser.add_argument(
        "--dataset",
        type=str,
        default="evals/datasets/benchmark_vi.json",
        help="Đường dẫn đến tệp dataset JSON chứa ground-truth SQL",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Giới hạn số lượng câu hỏi cần chạy (mặc định chạy toàn bộ)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default=DEFAULT_OUTPUT_REPORT_PATH,
        help=f"Đường dẫn tệp JSON để xuất báo cáo chi tiết (mặc định: {DEFAULT_OUTPUT_REPORT_PATH})",
    )
    parser.add_argument(
        "--db-path",
        type=str,
        default=DEFAULT_DB_PATH,
        help=f"Đường dẫn file DuckDB database (mặc định: {DEFAULT_DB_PATH})",
    )
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--mock",
        action="store_true",
        help="Chạy ở chế độ Mock kiểm thử logic đối soát Ground-Truth (không gọi LLM)",
    )
    mode.add_argument(
        "--live",
        action="store_true",
        help="Chạy qua worker cô lập, có thể gọi provider",
    )
    parser.add_argument(
        "--role",
        type=str,
        choices=["ADMIN", "ANALYST"],
        default="ANALYST",
        help="Vai trò người dùng thực thi benchmark (mặc định: ANALYST)",
    )

    args = parser.parse_args()

    role_enum = UserRole.ADMIN if args.role.upper() == "ADMIN" else UserRole.ANALYST

    async def run() -> None:
        if args.mock:
            await run_benchmark(
                dataset_path=args.dataset,
                limit=args.limit,
                output_path=args.output,
                db_path=args.db_path,
                mock=True,
                role=role_enum,
            )
            return
        if role_enum != UserRole.ANALYST:
            parser.error("Worker cô lập chỉ hỗ trợ vai trò Analyst")
        from evals.benchmark_isolated_client import isolated_client

        async with isolated_client(Path(args.db_path)) as client:
            await run_benchmark(
                dataset_path=args.dataset,
                limit=args.limit,
                output_path=args.output,
                db_path=args.db_path,
                mock=False,
                role=role_enum,
                client=client,
            )

    asyncio.run(run())


if __name__ == "__main__":
    main()
