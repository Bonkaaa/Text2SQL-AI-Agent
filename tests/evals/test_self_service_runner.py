import hashlib
import json
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import duckdb
import pytest

from evals.self_service_runner import (
    SCORER_VERSION,
    ColumnAlias,
    DerivedRatio,
    EvalCase,
    EvalDataset,
    EvalInputError,
    OracleColumn,
    OracleQuery,
    _event_apply,
    _matching_rows,
    _oracle_execution_spec,
    _oracle_rows,
    _oracle_spec_sha256,
    _protected_storage_snapshot,
    _provider_event_type,
    _read_complete_events,
    _require_success_status,
    _response_date_roles,
    _response_sql_provenance,
    _run_oracles,
    _run_worker_chain,
    _safe_text,
    _score_numeric_observations,
    _select_date_role_oracles,
    _split_worker_case_ids,
    _sql_date_roles,
    _validate_worker_storage,
    _worker_cli,
    _worker_env,
    compare_rows,
    json_value,
    load_dataset,
    rescore_runs,
    sanitize,
    selected_cases,
    sha256_file,
)

ROOT = Path(__file__).resolve().parents[2]


def _period_projection_fixture(scale: int = 2) -> tuple[OracleQuery, str, list[dict[str, str]]]:
    oracle = OracleQuery(
        id="calendar_series",
        sql="""SELECT CASE WHEN o_orderdate < DATE '2044-02-01' THEN 'alpha' ELSE 'beta' END AS bucket,
        SUM(l_extendedprice * (1 - l_discount)) AS amount
        FROM orders JOIN lineitem ON o_orderkey = l_orderkey
        WHERE o_orderdate >= DATE '2044-01-01' AND o_orderdate < DATE '2044-03-01'
        GROUP BY bucket ORDER BY bucket""",
        columns=[OracleColumn(name="bucket", type="string"), OracleColumn(name="amount", type="decimal", scale=scale)],
    )
    actual_sql = """SELECT CASE WHEN o.o_orderdate >= DATE '2044-01-01' AND o.o_orderdate < DATE '2044-02-01'
        THEN 'baseline' WHEN o.o_orderdate >= DATE '2044-02-01' AND o.o_orderdate < DATE '2044-03-01'
        THEN 'focal' ELSE 'outside' END AS time_label,
        SUM(l.l_extendedprice * (1 - l.l_discount)) AS value
        FROM lineitem l JOIN orders o ON l.l_orderkey = o.o_orderkey
        WHERE (o.o_orderdate >= DATE '2044-01-01' AND o.o_orderdate < DATE '2044-02-01')
        OR (o.o_orderdate >= DATE '2044-02-01' AND o.o_orderdate < DATE '2044-03-01')
        GROUP BY time_label ORDER BY time_label"""
    return oracle, actual_sql, [{"time_label": "baseline", "value": "10.25"}, {"time_label": "focal", "value": "20.50"}]


def test_period_projection_uses_sql_intervals_and_preserves_original_artifact() -> None:
    from evals.self_service_runner import _select_artifact_for_oracle

    oracle, sql, rows = _period_projection_fixture()
    response = {"artifacts": [{"task_id": "p", "sql": sql, "data": rows, "row_count": 2}]}
    before = json.dumps(response, sort_keys=True)
    selected = _select_artifact_for_oracle(response, oracle)["selected"]
    assert selected is not None
    expected = [{"bucket": "alpha", "amount": "10.25"}, {"bucket": "beta", "amount": "20.50"}]
    assert compare_rows(oracle, expected, selected["rows"])["verdict"] == "pass"
    assert selected["coverage"]["period_projection"]["mode"] == "case_date_label_projection"
    assert json.dumps(response, sort_keys=True) == before


@pytest.mark.parametrize("mutation", ["date_role", "metric", "period", "extra_filter", "missing_sql", "hash"])
def test_period_projection_never_infers_mapping_from_labels_or_values(mutation: str) -> None:
    from evals.self_service_runner import _select_artifact_for_oracle

    oracle, sql, rows = _period_projection_fixture()
    artifact = {"task_id": "p", "sql": sql, "data": rows, "row_count": 2}
    if mutation == "date_role":
        artifact["sql"] = sql.replace("o.o_orderdate", "l.l_shipdate")
    elif mutation == "metric":
        artifact["sql"] = sql.replace("SUM(l.l_extendedprice * (1 - l.l_discount))", "SUM(l.l_quantity)")
    elif mutation == "period":
        artifact["sql"] = sql.replace("2044-02-01", "2044-02-02")
    elif mutation == "extra_filter":
        artifact["sql"] = sql.replace("GROUP BY time_label", "AND o.o_orderstatus = 'O' GROUP BY time_label")
    elif mutation == "missing_sql":
        artifact.pop("sql")
    else:
        artifact["sql_sha256"] = "different-source-hash"
    assert _select_artifact_for_oracle({"artifacts": [artifact]}, oracle)["selected"] is None


def test_period_projection_wide_totals_never_rolls_up_grouped_or_rounded_values() -> None:
    from evals.self_service_runner import _select_artifact_for_oracle

    oracle, _, _ = _period_projection_fixture()
    sql = """SELECT ROUND(SUM(CASE WHEN o_orderdate < DATE '2044-02-01' THEN l_extendedprice * (1-l_discount) ELSE 0 END),2) AS left_value,
        ROUND(SUM(CASE WHEN o_orderdate >= DATE '2044-02-01' THEN l_extendedprice * (1-l_discount) ELSE 0 END),2) AS right_value
        FROM orders JOIN lineitem ON o_orderkey=l_orderkey
        WHERE o_orderdate >= DATE '2044-01-01' AND o_orderdate < DATE '2044-03-01'"""
    artifact = {"task_id": "w", "sql": sql, "data": [{"left_value": "10.25", "right_value": "20.50"}], "row_count": 1}
    selected = _select_artifact_for_oracle({"artifacts": [artifact]}, oracle)["selected"]
    assert selected is not None
    assert selected["rows"] == [{"bucket": "alpha", "amount": "10.25"}, {"bucket": "beta", "amount": "20.50"}]
    assert selected["coverage"]["period_projection"]["source_rows"] == 1
    assert selected["coverage"]["period_projection"]["projected_rows"] == 2
    # Declared four-digit precision cannot be recovered from SQL rounded to two digits.
    precise, _, _ = _period_projection_fixture(scale=4)
    assert _select_artifact_for_oracle({"artifacts": [artifact]}, precise)["selected"] is None
    grouped = {**artifact, "sql": sql + " GROUP BY c_mktsegment"}
    assert _select_artifact_for_oracle({"artifacts": [grouped]}, oracle)["selected"] is None


def test_period_projection_preserves_conflicts_and_preview_disqualification() -> None:
    from evals.self_service_runner import _select_artifact_for_oracle

    oracle, sql, rows = _period_projection_fixture()
    artifact = {"task_id": "p", "sql": sql, "data": rows, "row_count": 2}
    bad_rows = [{"time_label": "baseline", "value": "20.50"}, {"time_label": "focal", "value": "10.25"}]
    conflict = _select_artifact_for_oracle({"artifacts": [artifact, {**artifact, "data": bad_rows}]}, oracle)
    assert conflict["error"]["reason"] == "multiple_conflicting_artifacts"
    case = EvalCase(id="period-check", question="Compare calendar periods", persona="Analyst", chain_id="x", sequence=1,
                    expected_behavior="Compare the full periods", oracle_queries=[oracle])
    expected = [{"bucket": "alpha", "amount": "10.25"}, {"bucket": "beta", "amount": "20.50"}]
    observations = [{"case_id": case.id, "response": {"artifacts": [{**artifact, "is_preview": True}]}}]
    _score_numeric_observations([case], observations, [{"case_id": case.id, "oracle_id": oracle.id, "rows": expected}])
    verdict = observations[0]["numeric_verdicts"][0]
    assert verdict["verdict"] == "needs_review"
    assert verdict["reason"] == "truncated_or_preview_artifact"


def test_chat_first_wrapper_accepts_registered_node_id() -> None:
    from scripts.run_chat_first_backend import GROUPS, select_test_nodes

    node_id = next(item for item in GROUPS["api"] if "::" in item)

    assert select_test_nodes("api", (node_id,)) == [node_id]



def test_followup_selection_includes_its_prerequisite() -> None:
    dataset = load_dataset(ROOT / "evals/datasets/self_service_development_vi.json")

    selected = selected_cases(dataset, ["DEV-04"])

    assert [case.id for case in selected] == ["DEV-03", "DEV-04"]


def test_followup_selection_orders_renamed_cases_by_chain_sequence() -> None:
    dataset = load_dataset(ROOT / "evals/datasets/self_service_development_vi.json")
    renamed = {
        case.id: f"sample-{index}" for index, case in enumerate(dataset.cases, start=1)
    }
    cases = [
        case.model_copy(
            update={
                "id": renamed[case.id],
                "depends_on": [renamed[item] for item in case.depends_on],
            }
        )
        for case in reversed(dataset.cases)
    ]
    reordered = dataset.model_copy(update={"cases": cases})

    selected = selected_cases(reordered, [renamed["DEV-04"]])

    assert [case.id for case in selected] == [renamed["DEV-03"], renamed["DEV-04"]]


def test_worker_case_id_parser_expands_comma_separated_values() -> None:
    assert _split_worker_case_ids(["DEV-03,DEV-04", "DEV-06"]) == [
        "DEV-03",
        "DEV-04",
        "DEV-06",
    ]


def test_matching_rows_accepts_declared_aliases_and_empty_results() -> None:
    oracle = OracleQuery(
        id="revenue",
        sql="SELECT 1 AS revenue",
        columns=[
            OracleColumn(
                name="net_revenue", type="decimal", scale=2, aliases=["revenue"]
            )
        ],
        comparison="ordered",
    )

    actual = _matching_rows(
        {"response_package": {"artifacts": [{"rows": [{"revenue": "1.25"}]}]}},
        oracle,
    )
    empty = _matching_rows(
        {"response_package": {"artifacts": [{"columns": ["revenue"], "rows": []}]}},
        oracle,
    )

    assert actual == [{"revenue": "1.25"}]
    assert empty == []


@pytest.mark.parametrize("invalid_value", ["N/A", "12.5%", {"formatted": "1.25"}])
def test_numeric_scoring_reports_malformed_actual_values(invalid_value: object) -> None:
    oracle = OracleQuery(
        id="revenue",
        sql="SELECT 1 AS revenue",
        columns=[OracleColumn(name="revenue", type="decimal", scale=2)],
    )
    case = EvalCase(
        id="sample-1",
        question="What is revenue?",
        persona="Analyst",
        chain_id="chain-1",
        sequence=1,
        expected_behavior="Answer with revenue",
        oracle_queries=[oracle],
    )
    observations = [
        {
            "case_id": case.id,
            "response": {
                "response_package": {
                    "artifacts": [{"sql": oracle.sql, "data": [{"revenue": invalid_value}]}]
                }
            },
        }
    ]

    _score_numeric_observations(
        [case],
        observations,
        [{"case_id": case.id, "oracle_id": oracle.id, "rows": [{"revenue": "1.25"}]}],
    )

    assert observations[0]["numeric_verdicts"] == [
        {
            "oracle_id": "revenue",
            "verdict": "fail",
            "reason": "actual_value_invalid",
        }
    ]


def test_response_sql_provenance_omits_hash_linked_to_multiple_tasks() -> None:
    sql = "SELECT 1"

    by_sql_hash, trace_id = _response_sql_provenance(
        {
            "tasks": [
                {"task_id": "task-1", "sql": sql},
                {"task_id": "task-2", "sql": sql},
            ]
        }
    )

    assert hashlib.sha256(sql.encode()).hexdigest() not in by_sql_hash
    assert trace_id is None


def test_worker_environment_discards_inherited_storage_and_credentials(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv("DATABASE_URL", "sqlite:///sensitive-user-db")
    monkeypatch.setenv("OPENAI_API_KEY", "inherited-provider-key")
    monkeypatch.setenv("LANGCHAIN_TRACING_V2", "true")
    work = tmp_path.resolve()

    environment = _worker_env(
        work, {"LLM_PROVIDER": "gemini", "GEMINI_API_KEY": "approved"}
    )

    assert (
        Path(environment["DATABASE_URL"].split("///", 1)[1])
        .resolve()
        .is_relative_to(work)
    )
    assert environment["GEMINI_API_KEY"] == "approved"
    assert "OPENAI_API_KEY" not in environment
    assert environment["LANGCHAIN_TRACING_V2"] == "false"
    assert environment["ENABLE_DEMO_AUTH"] == "false"


def test_worker_storage_paths_are_checked_before_app_startup(tmp_path: Path) -> None:
    work = tmp_path.resolve()
    settings = SimpleNamespace(
        database_url=f"sqlite+aiosqlite:///{(work / 'app.db').as_posix()}",
        checkpoints_db_path=str(work / "checkpoints.sqlite"),
        pending_approvals_db_path=str(work / "pending.sqlite"),
        duckdb_path=str(work / "warehouse.duckdb"),
        trace_output_dir=str(work / "trace"),
    )

    _validate_worker_storage(settings, work)

    settings.duckdb_path = str(tmp_path.parent / "checkout.duckdb")
    with pytest.raises(RuntimeError, match="duckdb_path escapes worker root"):
        _validate_worker_storage(settings, work)


def test_nested_secrets_are_redacted_before_artifacts() -> None:
    payload = {
        "authorization": "Bearer abc",
        "nested": {"password": "secret", "message": "key=exposed"},
    }

    safe = sanitize(payload, ["exposed"])

    assert safe == {
        "authorization": "[REDACTED]",
        "nested": {"password": "[REDACTED]", "message": "key=[REDACTED]"},
    }


@pytest.mark.parametrize(
    "secret", ["sk-12345678901234567890", "AIza1234567890123456789012345"]
)
def test_secret_patterns_without_prefix_groups_are_redacted(secret: str) -> None:
    assert secret not in _safe_text(f"provider error: {secret}", [])


@pytest.mark.parametrize("status_code", [400, 429])
def test_http_client_rejects_client_and_provider_rate_limit_errors(
    status_code: int,
) -> None:
    with pytest.raises(RuntimeError, match=f"ask_http_{status_code}"):
        _require_success_status(status_code, "ask")


def test_http_client_accepts_successful_empty_response_status() -> None:
    _require_success_status(204, "reload")


def test_provider_event_classification_does_not_treat_library_warning_as_failure() -> (
    None
):
    warning = "Direct use of automatic function calling is not recommended."

    assert _provider_event_type(30, warning, False) == "provider_warning"
    assert (
        _provider_event_type(30, "429 rate limit exceeded", False) == "provider_error"
    )
    assert (
        _provider_event_type(40, "LLM failed, activating fallback", False) == "fallback"
    )


def test_event_reader_keeps_partial_json_until_newline(tmp_path: Path) -> None:
    path = tmp_path / "events.jsonl"
    path.write_bytes(b'{"event":"provider_event"')

    assert _read_complete_events(path, 0) == ([], 0)

    with path.open("ab") as stream:
        stream.write(b',"case_id":"DEV-01"}\n')
    lines, offset = _read_complete_events(path, 0)

    assert lines == ['{"event":"provider_event","case_id":"DEV-01"}']
    assert offset == path.stat().st_size


def test_provider_fallback_event_is_retained_on_case_observation() -> None:
    observations = [{"case_id": "DEV-01", "sql_attempts": [], "cost_probes": []}]

    _event_apply(
        {
            "event": "provider_event",
            "case_id": "DEV-01",
            "payload": {
                "stage": "planner",
                "event_type": "fallback",
                "message": "fallback",
            },
        },
        observations,
        [],
    )

    assert observations[0]["provider_events"][0]["event_type"] == "fallback"
    assert (
        observations[0]["provider_events"][0]["event_record_type"] == "provider_event"
    )
    assert observations[0]["provider_events"][0]["stage"] == "planner"


def test_query_provenance_matches_artifact_sql_and_exposes_trace_id() -> None:
    sql = "SELECT 1 AS result"
    task_ids, trace_id = _response_sql_provenance(
        {
            "artifacts": [{"task_id": "task_1", "sql": sql}],
            "metadata": {"trace_id": "trace_123"},
        }
    )

    assert task_ids == {hashlib.sha256(sql.encode()).hexdigest(): "task_1"}
    assert trace_id == "trace_123"


def test_dev02_selects_one_oracle_from_sql_and_disclosed_date_role() -> None:
    dataset = load_dataset(ROOT / "evals/datasets/self_service_development_vi.json")
    case = next(case for case in dataset.cases if case.id == "DEV-02")
    observation = {
        "response": {"final_answer": "Tôi lọc theo ngày nhận hàng (receipt_date)."},
        "sql_attempts": [
            {
                "event_type": "sql_dispatch",
                "sql": "SELECT COUNT(*) FROM lineitem WHERE l_receiptdate >= DATE '1995-01-01'",
            }
        ],
    }

    selected, reason = _select_date_role_oracles(observation, case.oracle_queries)

    assert reason is None
    assert selected is not None and [oracle.date_role for oracle in selected] == [
        "receipt_date"
    ]
    assert observation["selected_date_role"] == "receipt_date"
    assert _sql_date_roles(observation["sql_attempts"][0]["sql"]) == {"receipt_date"}


def test_cases_with_multiple_oracles_for_one_role_keep_all_oracles() -> None:
    dataset = load_dataset(ROOT / "evals/datasets/self_service_development_vi.json")
    case = next(case for case in dataset.cases if case.id == "DEV-01")

    selected, reason = _select_date_role_oracles({}, case.oracle_queries)

    assert reason is None
    assert selected == case.oracle_queries


def test_dev02_requires_matching_disclosed_date_role() -> None:
    dataset = load_dataset(ROOT / "evals/datasets/self_service_development_vi.json")
    case = next(case for case in dataset.cases if case.id == "DEV-02")
    observation = {
        "response": {"final_answer": "Tôi đã lọc theo ngày đặt hàng (order_date)."},
        "sql_attempts": [
            {
                "event_type": "sql_dispatch",
                "sql": "SELECT * FROM lineitem WHERE l_receiptdate >= DATE '1995-01-01'",
            }
        ],
    }

    selected, reason = _select_date_role_oracles(observation, case.oracle_queries)

    assert selected is None
    assert reason == "sql_and_disclosed_date_roles_conflict"


def test_date_role_follows_date_filter_not_late_delivery_condition() -> None:
    sql = """SELECT COUNT(*) FROM lineitem JOIN orders ON o_orderkey=l_orderkey
    WHERE o_orderdate >= DATE '1995-01-01'
      AND l_receiptdate > l_commitdate"""

    assert _sql_date_roles(sql) == {"order_date"}


def test_oracle_derives_rate_from_exact_integer_counts() -> None:
    oracle = OracleQuery(
        id="ratio",
        sql="SELECT 1 AS late_lines, 3 AS total_lines",
        columns=[
            OracleColumn(name="late_lines", type="integer"),
            OracleColumn(name="total_lines", type="integer"),
            OracleColumn(name="late_rate", type="decimal", scale=6),
        ],
        derived_ratios=[
            {
                "name": "late_rate",
                "numerator": "late_lines",
                "denominator": "total_lines",
                "scale": 6,
            }
        ],
    )

    with duckdb.connect(":memory:") as connection:
        result = _oracle_rows(connection, oracle)

    assert result == [
        {"late_lines": 1, "total_lines": 3, "late_rate": Decimal("0.333333")}
    ]


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT 'not-a-number' AS amount",
        "SELECT 1.25::DOUBLE AS amount",
    ],
)
def test_oracle_result_values_must_match_declared_types(sql: str) -> None:
    oracle = OracleQuery(
        id="invalid_amount",
        sql=sql,
        columns=[OracleColumn(name="amount", type="decimal")],
    )

    with (
        duckdb.connect(":memory:") as connection,
        pytest.raises(EvalInputError, match="declared type decimal"),
    ):
        _oracle_rows(connection, oracle)


def test_rank_order_uses_unrounded_values_even_when_declared_scale_ties() -> None:
    oracle = OracleQuery(
        id="ranking",
        sql="SELECT 1 AS supplier_id, 0.5 AS late_rate",
        columns=[
            OracleColumn(name="supplier_id", type="integer"),
            OracleColumn(name="late_rate", type="decimal", scale=2),
        ],
        comparison="unordered",
        key_columns=["supplier_id"],
        rank_by="late_rate",
    )

    result = compare_rows(
        oracle,
        [
            {"supplier_id": 1, "late_rate": "0.504"},
            {"supplier_id": 2, "late_rate": "0.501"},
        ],
        [
            {"supplier_id": 2, "late_rate": "0.501"},
            {"supplier_id": 1, "late_rate": "0.504"},
        ],
    )

    assert result["reason"] == "ranking_order_mismatch"


def test_rank_order_uses_oracle_precision_when_response_values_are_rounded() -> None:
    oracle = OracleQuery(
        id="ranking",
        sql="SELECT 1 AS supplier_id, 0.5 AS late_rate",
        columns=[
            OracleColumn(name="supplier_id", type="integer"),
            OracleColumn(name="late_rate", type="decimal", scale=2),
        ],
        comparison="unordered",
        key_columns=["supplier_id"],
        rank_by="late_rate",
    )

    result = compare_rows(
        oracle,
        [
            {"supplier_id": 1, "late_rate": "0.504"},
            {"supplier_id": 2, "late_rate": "0.501"},
        ],
        [
            {"supplier_id": 2, "late_rate": "0.50"},
            {"supplier_id": 1, "late_rate": "0.50"},
        ],
    )

    assert result["reason"] == "ranking_order_mismatch"


def test_late_rate_ranking_uses_counts_when_displayed_rates_tie() -> None:
    oracle = OracleQuery(
        id="ranking",
        sql="SELECT 1 AS supplier_id, 1 AS late_lines, 3 AS total_lines, 0.333333 AS late_rate",
        columns=[
            OracleColumn(name="supplier_id", type="integer"),
            OracleColumn(name="late_lines", type="integer"),
            OracleColumn(name="total_lines", type="integer"),
            OracleColumn(name="late_rate", type="decimal", scale=6),
        ],
        comparison="unordered",
        key_columns=["supplier_id"],
        rank_by="late_rate",
        derived_ratios=[
            {
                "name": "late_rate",
                "numerator": "late_lines",
                "denominator": "total_lines",
                "scale": 6,
            }
        ],
    )
    expected = [
        {"supplier_id": 1, "late_lines": 1, "total_lines": 3, "late_rate": "0.333333"},
        {
            "supplier_id": 2,
            "late_lines": 333333,
            "total_lines": 1000000,
            "late_rate": "0.333333",
        },
    ]

    result = compare_rows(oracle, expected, list(reversed(expected)))

    assert result["reason"] == "ranking_order_mismatch"


def test_storage_snapshot_ignores_only_current_run_directory(
    tmp_path: Path, monkeypatch
) -> None:
    data_root = tmp_path / "data"
    output_root = tmp_path / "outputs"
    run_dir = output_root / "current-run"
    run_dir.mkdir(parents=True)
    (data_root / "protected.txt").parent.mkdir(parents=True)
    (data_root / "protected.txt").write_text("unchanged", encoding="utf-8")
    (run_dir / "manifest.json").write_text("first", encoding="utf-8")
    monkeypatch.setattr("evals.self_service_runner.ROOT", tmp_path)

    first = _protected_storage_snapshot(run_dir)
    (run_dir / "manifest.json").write_text("updated", encoding="utf-8")
    second = _protected_storage_snapshot(run_dir)
    (data_root / "protected.txt").write_text("changed", encoding="utf-8")
    third = _protected_storage_snapshot(run_dir)

    assert first == second
    assert second != third


def test_worker_chain_cleans_process_and_temp_root_after_monitor_failure(
    tmp_path: Path, monkeypatch
) -> None:
    dataset = load_dataset(ROOT / "evals/datasets/self_service_development_vi.json")
    source = tmp_path / "source.duckdb"
    source.write_bytes(b"golden test source")
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    observations = [{"case_id": "DEV-03", "sql_attempts": [], "cost_probes": []}]
    worker_state: dict[str, object] = {}

    class FakeProcess:
        returncode: int | None = None

        def poll(self) -> int | None:
            return self.returncode

        def terminate(self) -> None:
            self.returncode = -15

        def wait(self, timeout: int | None = None) -> int:
            return self.returncode or 0

        def kill(self) -> None:
            self.returncode = -9

    def fake_popen(*args: object, **kwargs: object) -> FakeProcess:
        worker_state["cwd"] = kwargs["cwd"]
        process = FakeProcess()
        worker_state["process"] = process
        return process

    def fail_monitor(*args: object, **kwargs: object) -> tuple[int, str | None]:
        raise OSError("event monitor failed")

    monkeypatch.setattr("evals.self_service_runner.subprocess.Popen", fake_popen)
    monkeypatch.setattr("evals.self_service_runner._monitor_worker", fail_monitor)
    summary: dict[str, object] = {"errors": []}
    code, timed_out, intact, cleaned = _run_worker_chain(
        ROOT / "evals/datasets/self_service_development_vi.json",
        [next(case for case in dataset.cases if case.id == "DEV-03")],
        source,
        run_dir,
        60,
        180,
        2,
        {},
        [],
        {"warehouse_sha256": sha256_file(source)},
        observations,
        {},
        summary,
    )

    assert code == 1 and timed_out is None and not intact and cleaned
    assert isinstance(worker_state["process"], FakeProcess)
    assert worker_state["process"].poll() is not None
    assert not Path(worker_state["cwd"]).exists()
    assert any(
        error["stage"] == "worker_monitor_or_setup" for error in summary["errors"]
    )


def test_worker_cli_keeps_runner_level_worker_patch_points(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: dict[str, object] = {}

    async def fake_worker(*args: object) -> int:
        calls["worker_args"] = args
        return 17

    def fake_split(values: list[str]) -> list[str]:
        calls["raw_case_ids"] = values
        return ["case-one", "case-two"]

    monkeypatch.setattr("evals.self_service_runner._worker_run", fake_worker)
    monkeypatch.setattr("evals.self_service_runner._split_worker_case_ids", fake_split)
    worker_root = tmp_path / "isolated-worker"
    event_path = tmp_path / "events" / "worker.jsonl"
    args = SimpleNamespace(
        worker_root=worker_root,
        events=event_path,
        case_ids=["case-one,case-two"],
        dataset=tmp_path / "dataset.json",
        startup_timeout=10,
        case_timeout=20,
        shutdown_timeout=3,
    )

    assert _worker_cli(args) == 17
    assert calls["raw_case_ids"] == ["case-one,case-two"]
    worker_args = calls["worker_args"]
    assert isinstance(worker_args, tuple)
    assert worker_args[:3] == (args.dataset, ["case-one", "case-two"], worker_root.resolve())
    assert worker_args[3] == event_path.resolve()
    assert event_path.is_file()


def test_oracle_decimal_artifact_keeps_canonical_decimal_text() -> None:
    assert json_value(Decimal("1.2300")) == {
        "$type": "decimal",
        "value": "1.2300",
    }


def test_file_hash_uses_sha256(tmp_path: Path) -> None:
    path = tmp_path / "source.db"
    path.write_bytes(b"warehouse")

    assert sha256_file(path) == hashlib.sha256(b"warehouse").hexdigest()


@pytest.mark.parametrize(
    ("response", "expected_source"),
    [
        (
            {
                "final_answer": "Nhà cung cấp dẫn đầu đạt 73,79%.",
                "response_package": {
                    "direct_answer": "Phạm vi lọc theo ngày đặt hàng (order_date) năm 1995.",
                },
            },
            "direct_answer",
        ),
        (
            {
                "final_answer": "Nhà cung cấp dẫn đầu đạt 73,79%.",
                "response_package": {
                    "detailed_insight": [
                        "Tỷ lệ giao trễ cao nhất là 73,79%.",
                        "Quy chuẩn đánh giá lọc các đơn hàng theo ngày đặt hàng năm 1995.",
                    ],
                },
            },
            "detailed_insight",
        ),
        (
            {
                "final_answer": "Nhà cung cấp dẫn đầu đạt 73,79%.",
                "response_package": {
                    "artifacts": [
                        {
                            "type": "callout",
                            "variant": "info",
                            "message": "Giả định: phạm vi năm 1995 được lọc theo ngày đặt hàng.",
                        }
                    ],
                },
            },
            "callout",
        ),
    ],
)
def test_date_role_disclosure_reads_user_visible_narrative_and_callouts(
    response: dict[str, object], expected_source: str
) -> None:
    dataset = load_dataset(ROOT / "evals/datasets/self_service_development_vi.json")
    case = next(case for case in dataset.cases if case.id == "DEV-02")
    observation = {
        "response": response,
        "sql_attempts": [
            {
                "event_type": "sql_dispatch",
                "sql": "SELECT COUNT(*) FROM orders WHERE o_orderdate >= DATE '1995-01-01'",
            }
        ],
    }

    selected, reason = _select_date_role_oracles(observation, case.oracle_queries)

    assert reason is None
    assert selected is not None and [o.date_role for o in selected] == ["order_date"]
    assert observation["date_role_evidence"]["disclosed_sources"] == {
        "order_date": [expected_source]
    }


def test_date_role_disclosure_ignores_question_sql_data_and_error_callout() -> None:
    dataset = load_dataset(ROOT / "evals/datasets/self_service_development_vi.json")
    case = next(case for case in dataset.cases if case.id == "DEV-02")
    response = {
        "question": "Hãy lọc theo ngày đặt hàng (o_orderdate) năm 1995.",
        "sql": "SELECT o_orderdate FROM orders WHERE o_orderdate >= DATE '1995-01-01'",
        "final_answer": "Supplier#000000912 có tỷ lệ giao trễ 73,79%.",
        "columns": ["o_orderdate", "late_rate"],
        "data": [{"o_orderdate": "ngày đặt hàng", "late_rate": "0.737864"}],
        "artifacts": [
            {
                "task_id": "task_1",
                "sql": "SELECT o_orderdate FROM orders WHERE o_orderdate >= DATE '1995-01-01'",
                "data": [{"note": "order_date"}],
            }
        ],
        "response_package": {
            "direct_answer": "Supplier#000000912 có tỷ lệ giao trễ 73,79%.",
            "executed_queries": [
                {
                    "task_id": "task_1",
                    "sql": "SELECT * FROM orders WHERE o_orderdate >= DATE '1995-01-01'",
                }
            ],
            "artifacts": [
                {
                    "type": "evidence",
                    "task_id": "task_1",
                    "claim": "order_date",
                    "supporting_sql": "SELECT * FROM orders WHERE o_orderdate >= DATE '1995-01-01'",
                    "sample_values": [{"o_orderdate": "1995-01-01"}],
                },
                {
                    "type": "table",
                    "title": "order_date table",
                    "columns": ["o_orderdate"],
                    "rows": [{"o_orderdate": "ngày đặt hàng"}],
                },
                {
                    "type": "callout",
                    "variant": "error",
                    "message": "Debug error on o_orderdate",
                },
            ],
        },
    }
    observation = {
        "case_id": case.id,
        "response": response,
        "sql_attempts": [
            {
                "event_type": "sql_dispatch",
                "sql": "SELECT COUNT(*) FROM orders WHERE o_orderdate >= DATE '1995-01-01'",
            }
        ],
    }

    assert _response_date_roles(response) == set()
    _score_numeric_observations([case], [observation], [])
    assert observation["numeric_verdicts"][0]["verdict"] == "needs_review"
    assert (
        observation["numeric_verdicts"][0]["reason"]
        == "disclosed_date_role_missing_or_conflicting"
    )


def test_conflicting_date_role_disclosure_across_prose_keeps_needs_review() -> None:
    dataset = load_dataset(ROOT / "evals/datasets/self_service_development_vi.json")
    case = next(case for case in dataset.cases if case.id == "DEV-02")
    observation = {
        "case_id": case.id,
        "response": {
            "final_answer": "Kết quả năm 1995 được lọc theo ngày đặt hàng.",
            "response_package": {
                "detailed_insight": [
                    "Phạm vi năm 1995 được tính theo ngày nhận hàng (receipt_date)."
                ],
            },
        },
        "sql_attempts": [
            {
                "event_type": "sql_dispatch",
                "sql": "SELECT COUNT(*) FROM orders WHERE o_orderdate >= DATE '1995-01-01'",
            }
        ],
    }

    _score_numeric_observations([case], [observation], [])

    assert observation["numeric_verdicts"][0]["verdict"] == "needs_review"
    assert (
        observation["numeric_verdicts"][0]["reason"]
        == "disclosed_date_role_missing_or_conflicting"
    )
    assert observation["date_role_evidence"]["disclosed_roles"] == [
        "order_date",
        "receipt_date",
    ]


def _ratio_ranking_oracle(*, declare_display_percent: bool = True) -> OracleQuery:
    return OracleQuery(
        id="late_rate_ranking",
        sql="SELECT 1 AS supplier_id, 76 AS late_lines, 103 AS total_lines",
        columns=[
            OracleColumn(name="supplier_id", type="integer", aliases=["s_suppkey"]),
            OracleColumn(
                name="late_lines",
                type="integer",
                aliases=["late_delivery_count", "late_deliveries"],
            ),
            OracleColumn(
                name="total_lines",
                type="integer",
                aliases=["total_delivery_count", "total_deliveries"],
            ),
            OracleColumn(
                name="late_rate",
                type="decimal",
                scale=6,
                unit="ratio",
                display_unit="percent" if declare_display_percent else None,
                display_scale=2 if declare_display_percent else None,
                aliases=[
                    "late_delivery_rate",
                    *(
                        [ColumnAlias(name="late_rate_pct", unit="percent", scale=2)]
                        if declare_display_percent
                        else []
                    ),
                ],
            ),
        ],
        comparison="unordered",
        key_columns=["supplier_id"],
        rank_by="late_rate",
        rank_direction="desc",
        derived_ratios=[
            {
                "name": "late_rate",
                "numerator": "late_lines",
                "denominator": "total_lines",
                "scale": 6,
            }
        ],
    )


def test_ratio_0737864_vs_7379_percent_uses_declared_metadata_not_gt1_guessing() -> None:
    oracle = _ratio_ranking_oracle(declare_display_percent=True)
    expected = [
        {
            "supplier_id": 912,
            "late_lines": 76,
            "total_lines": 103,
            "late_rate": "0.737864",
        }
    ]

    # Equivalent representations with explicit metadata PASS
    assert (
        compare_rows(
            oracle,
            expected,
            [
                {
                    "s_suppkey": 912,
                    "late_delivery_count": 76,
                    "total_delivery_count": 103,
                    "late_rate": "73.79%",
                }
            ],
        )["verdict"]
        == "pass"
    )
    assert (
        compare_rows(
            oracle,
            expected,
            [
                {
                    "s_suppkey": 912,
                    "late_delivery_count": 76,
                    "total_delivery_count": 103,
                    "late_rate_pct": 73.79,
                }
            ],
        )["verdict"]
        == "pass"
    )
    assert (
        compare_rows(
            oracle,
            expected,
            [
                {
                    "s_suppkey": 912,
                    "late_delivery_count": 76,
                    "total_delivery_count": 103,
                    "late_delivery_rate": 73.79,
                }
            ],
            column_units={"late_delivery_rate": "percentage"},
        )["verdict"]
        == "pass"
    )

    # Bare 73.79 without percent metadata MUST NOT be guessed as percent (> 1)
    bare_gt1 = compare_rows(
        oracle,
        expected,
        [
            {
                "s_suppkey": 912,
                "late_delivery_count": 76,
                "total_delivery_count": 103,
                "late_delivery_rate": 73.79,
            }
        ],
    )
    assert bare_gt1["verdict"] == "fail"
    assert bare_gt1["reason"] == "result_values_mismatch"

    # Off-by-0.01% value FAILS at declared display_scale=2
    wrong_pct = compare_rows(
        oracle,
        expected,
        [
            {
                "s_suppkey": 912,
                "late_delivery_count": 76,
                "total_delivery_count": 103,
                "late_rate": "73.78%",
            }
        ],
    )
    assert wrong_pct["verdict"] == "fail"
    assert wrong_pct["reason"] == "result_values_mismatch"

    # Ratio value placed under percent alias FAILS
    wrong_unit = compare_rows(
        oracle,
        expected,
        [
            {
                "s_suppkey": 912,
                "late_delivery_count": 76,
                "total_delivery_count": 103,
                "late_rate_pct": 0.737864,
            }
        ],
    )
    assert wrong_unit["verdict"] == "fail"
    assert wrong_unit["reason"] == "result_values_mismatch"

    # Percent value when oracle has no declared percent display_unit FAILS
    ratio_only_oracle = _ratio_ranking_oracle(declare_display_percent=False)
    undeclared_pct = compare_rows(
        ratio_only_oracle,
        expected,
        [
            {
                "s_suppkey": 912,
                "late_delivery_count": 76,
                "total_delivery_count": 103,
                "late_rate": "73.79%",
            }
        ],
    )
    assert undeclared_pct["verdict"] == "fail"
    assert undeclared_pct["reason"] == "unit_mismatch"


def test_wrong_numerator_or_denominator_fails_even_with_matching_displayed_percent() -> None:
    oracle = _ratio_ranking_oracle(declare_display_percent=True)
    expected = [
        {
            "supplier_id": 912,
            "late_lines": 76,
            "total_lines": 103,
            "late_rate": "0.737864",
        }
    ]
    # 152 / 206 has the exact same ratio 0.737864 (73.79%) but wrong counts
    scaled_counts = compare_rows(
        oracle,
        expected,
        [
            {
                "s_suppkey": 912,
                "late_delivery_count": 152,
                "total_delivery_count": 206,
                "late_rate_pct": 73.79,
            }
        ],
    )
    assert scaled_counts["verdict"] == "fail"
    assert scaled_counts["reason"] == "result_values_mismatch"


def test_wrong_ranking_fails_when_displayed_percent_ties_after_rounding() -> None:
    oracle = _ratio_ranking_oracle(declare_display_percent=True)
    # 107/145 = 0.737931... -> 73.79% ; 76/103 = 0.737864... -> 73.79%
    expected = [
        {
            "supplier_id": 101,
            "late_lines": 107,
            "total_lines": 145,
            "late_rate": "0.737931",
        },
        {
            "supplier_id": 912,
            "late_lines": 76,
            "total_lines": 103,
            "late_rate": "0.737864",
        },
    ]
    correct_order = [
        {
            "s_suppkey": 101,
            "late_delivery_count": 107,
            "total_delivery_count": 145,
            "late_rate_pct": 73.79,
        },
        {
            "s_suppkey": 912,
            "late_delivery_count": 76,
            "total_delivery_count": 103,
            "late_rate_pct": 73.79,
        },
    ]
    reversed_order = list(reversed(correct_order))

    assert compare_rows(oracle, expected, correct_order)["verdict"] == "pass"
    wrong_rank = compare_rows(oracle, expected, reversed_order)
    assert wrong_rank["verdict"] == "fail"
    assert wrong_rank["reason"] == "ranking_order_mismatch"

    # Matching only the top supplier must NOT pass the full table
    top_only = compare_rows(oracle, expected, [correct_order[0]])
    assert top_only["verdict"] == "fail"
    assert top_only["reason"] == "result_values_mismatch"


def test_ambiguous_aliases_and_unmapped_columns_report_explicit_reasons() -> None:
    oracle = _ratio_ranking_oracle(declare_display_percent=True)
    expected = [
        {
            "supplier_id": 912,
            "late_lines": 76,
            "total_lines": 103,
            "late_rate": "0.737864",
        }
    ]

    # Row containing two aliases for the same oracle column is ambiguous
    ambiguous_row = [
        {
            "s_suppkey": 912,
            "late_delivery_count": 76,
            "late_deliveries": 76,
            "total_delivery_count": 103,
            "late_rate_pct": 73.79,
        }
    ]
    ambiguous_result = compare_rows(oracle, expected, ambiguous_row)
    assert ambiguous_result["verdict"] == "not_assessed"
    assert ambiguous_result["reason"] == "ambiguous_column_alias"
    assert ambiguous_result["details"]["ambiguous_columns"] == {
        "late_lines": ["late_deliveries", "late_delivery_count"]
    }

    # Oracle with cross-column alias collision is also reported explicitly
    colliding_oracle = OracleQuery(
        id="colliding",
        sql="SELECT 1 AS a, 2 AS b",
        columns=[
            OracleColumn(name="a", type="integer", aliases=["shared"]),
            OracleColumn(name="b", type="integer", aliases=["shared"]),
        ],
    )
    collision_result = compare_rows(
        colliding_oracle, [{"a": 1, "b": 2}], [{"shared": 1}]
    )
    assert collision_result["verdict"] == "not_assessed"
    assert collision_result["reason"] == "ambiguous_column_alias"
    assert collision_result["details"]["ambiguous_aliases"] == ["shared"]

    # Unmapped column is explicitly explained in _score_numeric_observations
    case = EvalCase(
        id="sample-unmapped",
        question="Late rate?",
        persona="Analyst",
        chain_id="chain-unmapped",
        sequence=1,
        expected_behavior="Return late rate",
        oracle_queries=[oracle],
    )
    observation = {
        "case_id": case.id,
        "response": {
            "artifacts": [
                {
                    "task_id": "task_1",
                    "row_count": 1,
                    "data": [
                        {
                            "s_suppkey": 912,
                            "mystery_late_col": 76,
                            "total_delivery_count": 103,
                            "late_rate_pct": 73.79,
                        }
                    ],
                }
            ]
        },
    }
    _score_numeric_observations(
        [case],
        [observation],
        [{"case_id": case.id, "oracle_id": oracle.id, "rows": expected}],
    )
    verdict = observation["numeric_verdicts"][0]
    assert verdict["verdict"] == "not_assessed"
    assert verdict["reason"] == "result_columns_not_mappable"
    assert verdict["details"]["unmapped_columns"] == ["late_lines"]


def test_full_artifact_preferred_over_preview_and_prose_truncation_claim_ignored() -> None:
    oracle = _ratio_ranking_oracle(declare_display_percent=True)
    expected = [
        {
            "supplier_id": 101,
            "late_lines": 107,
            "total_lines": 145,
            "late_rate": "0.737931",
        },
        {
            "supplier_id": 912,
            "late_lines": 76,
            "total_lines": 103,
            "late_rate": "0.737864",
        },
    ]
    full_rows = [
        {
            "s_suppkey": 101,
            "late_delivery_count": 107,
            "total_delivery_count": 145,
            "late_rate_pct": 73.79,
        },
        {
            "s_suppkey": 912,
            "late_delivery_count": 76,
            "total_delivery_count": 103,
            "late_rate_pct": 73.79,
        },
    ]
    case = EvalCase(
        id="sample-coverage",
        question="Late rate?",
        persona="Analyst",
        chain_id="chain-coverage",
        sequence=1,
        expected_behavior="Return full artifact",
        oracle_queries=[oracle],
    )
    observation = {
        "case_id": case.id,
        "response": {
            "final_answer": "Kết quả bị cắt bớt (truncated=true, bỏ qua 204 hàng).",
            "artifacts": [
                {
                    "artifact_id": "art-full",
                    "task_id": "task_1",
                    "sql": "SELECT s_suppkey FROM supplier LIMIT 1000",
                    "row_count": 2,
                    "data": full_rows,
                }
            ],
            "response_package": {
                "detailed_insight": [
                    "Báo cáo chỉ hiển thị mẫu (truncated=true, bỏ qua 204 hàng)."
                ],
                "artifacts": [
                    {
                        "type": "table",
                        "task_id": "task_1",
                        "title": "UI preview slice",
                        "columns": list(full_rows[0].keys()),
                        "rows": [full_rows[0]],
                        "total_row_count": 2,
                    },
                    {
                        "type": "evidence",
                        "task_id": "task_1",
                        "claim": "Top supplier",
                        "supporting_sql": "SELECT 1",
                        "sample_values": [full_rows[0]],
                    },
                    {
                        "type": "callout",
                        "variant": "warning",
                        "message": "Dữ liệu hiển thị bị cắt (truncated=true, bỏ qua 204 hàng).",
                    },
                ],
            },
        },
    }

    _score_numeric_observations(
        [case],
        [observation],
        [{"case_id": case.id, "oracle_id": oracle.id, "rows": expected}],
    )

    # The placeholder SQL in this coverage fixture does not establish the oracle scope.
    assert observation["numeric_verdicts"][0]["verdict"] != "pass"
    coverage = observation["artifact_coverage"][0]
    assert coverage["selected"]["source_kind"] == "full_artifact"
    assert coverage["selected"]["returned_rows"] == 2
    assert coverage["selected"]["reported_row_count"] == 2
    assert coverage["selected"]["sql_limit"] == 1000
    assert coverage["selected"]["truncated"] is False
    assert coverage["selected"]["coverage_status"] == "complete_artifact"
    ui_views = [v for v in coverage["views_observed"] if v["source_kind"] == "ui_table"]
    assert len(ui_views) == 1 and ui_views[0]["truncated"] is True
    assert ui_views[0]["truncation_reason"] == "row_count_exceeds_returned_rows"


def test_truncated_preview_and_sql_limit_prevent_false_full_coverage_pass() -> None:
    oracle = _ratio_ranking_oracle(declare_display_percent=True)
    expected = [
        {
            "supplier_id": 912,
            "late_lines": 76,
            "total_lines": 103,
            "late_rate": "0.737864",
        }
    ]
    single_row = [
        {
            "s_suppkey": 912,
            "late_delivery_count": 76,
            "total_delivery_count": 103,
            "late_rate_pct": 73.79,
        }
    ]
    case = EvalCase(
        id="sample-trunc",
        question="Late rate?",
        persona="Analyst",
        chain_id="chain-trunc",
        sequence=1,
        expected_behavior="Return full result",
        oracle_queries=[oracle],
    )

    # Preview-only artifact cannot get a full-coverage PASS
    preview_obs = {
        "case_id": case.id,
        "response": {
            "final_answer": "Đầy đủ toàn bộ dữ liệu.",
            "model_preview": {
                "scope": "returned_query_results_only",
                "included_rows": 1,
                "omitted_rows": 204,
                "truncated": True,
                "rows": single_row,
            },
        },
    }
    _score_numeric_observations(
        [case],
        [preview_obs],
        [{"case_id": case.id, "oracle_id": oracle.id, "rows": expected}],
    )
    assert preview_obs["numeric_verdicts"][0]["reason"] == "executed_sql_scope_evidence_missing"
    assert preview_obs["artifact_coverage"][0]["selected"]["truncation_reason"] == "preview_subset"

    # Full artifact hitting SQL LIMIT 1 is detected as truncated regardless of prose
    limit_obs = {
        "case_id": case.id,
        "response": {
            "final_answer": "Kết quả đầy đủ không bị cắt.",
            "artifacts": [
                {
                    "task_id": "task_1",
                    "sql": "SELECT s_suppkey FROM supplier LIMIT 1",
                    "row_count": 1,
                    "data": single_row,
                }
            ],
        },
    }
    _score_numeric_observations(
        [case],
        [limit_obs],
        [{"case_id": case.id, "oracle_id": oracle.id, "rows": expected}],
    )
    assert limit_obs["numeric_verdicts"][0]["verdict"] != "pass"
    assert limit_obs["artifact_coverage"][0]["selected"]["truncation_reason"] == "hit_sql_limit"


def test_rescore_preserves_raw_artifacts_and_writes_provenance_to_new_output(
    tmp_path: Path,
) -> None:
    dataset_path = ROOT / "evals/datasets/self_service_development_vi.json"
    dataset = load_dataset(dataset_path)
    source_run_dir = tmp_path / "frozen-baseline-run"
    source_run_dir.mkdir()
    (source_run_dir / "manifest.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "run_id": "20261204T000000Z-baseline",
                "dataset_sha256": "old-dataset-hash",
                "app_source_sha256": "app-hash-123",
                "warehouse_sha256": dataset.expected_source_sha256,
            }
        ),
        encoding="utf-8",
    )
    dev02_case = next(case for case in dataset.cases if case.id == "DEV-02")
    dev02_saved_results = []
    for oracle in dev02_case.oracle_queries:
        spec = _oracle_execution_spec(oracle)
        dev02_saved_results.append(
            {
                "case_id": "DEV-02",
                "oracle_id": oracle.id,
                "sql": oracle.sql,
                "date_role": oracle.date_role,
                "columns": [column.model_dump(mode="json") for column in oracle.columns],
                "oracle_spec": spec,
                "oracle_spec_sha256": _oracle_spec_sha256(spec),
                "row_count": 1,
                "rows": [
                    {
                        "supplier_id": 912,
                        "supplier_name": "Supplier#000000912",
                        "late_lines": 76,
                        "total_lines": 103,
                        "late_rate": {"$type": "decimal", "value": "0.737864"},
                    }
                ],
            }
        )
    (source_run_dir / "oracle-results.json").write_text(
        json.dumps(
            {
                "source_sha256": dataset.expected_source_sha256,
                "row_counts": dataset.row_counts,
                "results": dev02_saved_results,
            }
        ),
        encoding="utf-8",
    )
    (source_run_dir / "observations.json").write_text(
        json.dumps(
            [
                {
                    "case_id": "DEV-02",
                    "numeric_verdicts": [
                        {
                            "verdict": "needs_review",
                            "reason": "disclosed_date_role_missing_or_conflicting",
                        }
                    ],
                    "sql_attempts": [
                        {
                            "event_type": "sql_dispatch",
                            "sql": "SELECT s_suppkey FROM orders WHERE o_orderdate >= DATE '1995-01-01' LIMIT 1000",
                        }
                    ],
                    "response": {
                        "final_answer": "Supplier#000000912 đạt 73,79%.",
                        "artifacts": [
                            {
                                "task_id": "task_1",
                                "sql": "SELECT s_suppkey FROM orders WHERE o_orderdate >= DATE '1995-01-01' LIMIT 1000",
                                "row_count": 1,
                                "data": [
                                    {
                                        "s_suppkey": 912,
                                        "s_name": "Supplier#000000912",
                                        "late_delivery_count": 76,
                                        "total_delivery_count": 103,
                                        "late_rate_pct": 73.79,
                                    }
                                ],
                            }
                        ],
                        "response_package": {
                            "detailed_insight": [
                                "Lọc các đơn hàng theo ngày đặt hàng năm 1995."
                            ]
                        },
                    },
                }
            ]
        ),
        encoding="utf-8",
    )
    (source_run_dir / "summary.json").write_text(
        json.dumps({"run_id": "20261204T000000Z-baseline", "oracle_status": "passed"}),
        encoding="utf-8",
    )

    before_hashes = {
        name: sha256_file(source_run_dir / name)
        for name in ("manifest.json", "observations.json", "oracle-results.json", "summary.json")
    }

    with pytest.raises(EvalInputError, match="must not overwrite"):
        rescore_runs(dataset_path, [source_run_dir], source_run_dir)

    out_dir = tmp_path / "rescore-outputs"
    rescore_dir = rescore_runs(
        dataset_path,
        [source_run_dir],
        out_dir,
        run_label="t0-calibration-check",
        case_ids=["DEV-02"],
    )

    after_hashes = {
        name: sha256_file(source_run_dir / name)
        for name in ("manifest.json", "observations.json", "oracle-results.json", "summary.json")
    }
    assert after_hashes == before_hashes

    manifest = json.loads((rescore_dir / "rescore-manifest.json").read_text(encoding="utf-8"))
    summary = json.loads((rescore_dir / "rescore-summary.json").read_text(encoding="utf-8"))
    assert manifest["scorer_version"] == SCORER_VERSION
    assert manifest["scorer_sha256"] == sha256_file(ROOT / "evals/self_service_runner.py")
    assert manifest["dataset_schema_version"] == 2
    assert manifest["dataset_sha256"] == sha256_file(dataset_path)
    assert manifest["input_run_ids"] == ["20261204T000000Z-baseline"]
    assert manifest["raw_artifacts_modified"] is False
    assert summary["changes_count"] == 1
    assert summary["runs"][0]["cases"][0]["rescored_numeric_verdicts"][0]["verdict"] != "pass"


@pytest.mark.parametrize("complete_first", [True, False])
def test_duplicate_full_artifacts_with_conflicting_coverage_stay_needs_review_in_both_orderings(
    complete_first: bool,
) -> None:
    oracle = _ratio_ranking_oracle(declare_display_percent=True)
    expected = [
        {
            "supplier_id": 912,
            "late_lines": 76,
            "total_lines": 103,
            "late_rate": "0.737864",
        }
    ]
    rows = [
        {
            "s_suppkey": 912,
            "late_delivery_count": 76,
            "total_delivery_count": 103,
            "late_rate_pct": 73.79,
        }
    ]
    complete_artifact = {
        "artifact_id": "art-complete",
        "task_id": "task_1",
        "sql": "SELECT s_suppkey FROM supplier LIMIT 1000",
        "row_count": 1,
        "omitted_rows": 0,
        "truncated": False,
        "data": rows,
    }
    truncated_artifact = {
        "artifact_id": "art-truncated",
        "task_id": "task_1",
        "sql": "SELECT s_suppkey FROM supplier LIMIT 1000",
        "row_count": 10,
        "omitted_rows": 9,
        "truncated": True,
        "data": rows,
    }
    ordered = (
        [complete_artifact, truncated_artifact]
        if complete_first
        else [truncated_artifact, complete_artifact]
    )
    case = EvalCase(
        id="sample-cov-conflict",
        question="Late rate?",
        persona="Analyst",
        chain_id="chain-cov-conflict",
        sequence=1,
        expected_behavior="Return consistent full artifact",
        oracle_queries=[oracle],
    )
    observation = {
        "case_id": case.id,
        "response": {
            "artifacts": ordered,
        },
    }

    _score_numeric_observations(
        [case],
        [observation],
        [{"case_id": case.id, "oracle_id": oracle.id, "rows": expected}],
    )

    verdict = observation["numeric_verdicts"][0]
    assert verdict["verdict"] == "needs_review"
    assert verdict["reason"] == "multiple_conflicting_artifacts"
    assert verdict["details"]["coverage_conflict"] is True
    assert verdict["details"]["coverage_statuses"] == [
        "complete_artifact",
        "truncated",
    ]


def test_identical_mirrored_full_artifacts_deduplicate_without_scope_proof() -> None:
    oracle = _ratio_ranking_oracle(declare_display_percent=True)
    expected = [
        {
            "supplier_id": 912,
            "late_lines": 76,
            "total_lines": 103,
            "late_rate": "0.737864",
        }
    ]
    rows = [
        {
            "s_suppkey": 912,
            "late_delivery_count": 76,
            "total_delivery_count": 103,
            "late_rate_pct": 73.79,
        }
    ]
    artifact = {
        "artifact_id": "art-1",
        "task_id": "task_1",
        "sql": "SELECT s_suppkey FROM supplier LIMIT 1000",
        "row_count": 1,
        "data": rows,
    }
    case = EvalCase(
        id="sample-mirror",
        question="Late rate?",
        persona="Analyst",
        chain_id="chain-mirror",
        sequence=1,
        expected_behavior="Return mirrored full artifact",
        oracle_queries=[oracle],
    )
    observation = {
        "case_id": case.id,
        "response": {
            "artifacts": [artifact],
            "tasks": [{"task_id": "task_1", "query_artifact": dict(artifact)}],
        },
    }

    _score_numeric_observations(
        [case],
        [observation],
        [{"case_id": case.id, "oracle_id": oracle.id, "rows": expected}],
    )

    assert observation["numeric_verdicts"][0]["verdict"] != "pass"
    assert observation["artifact_coverage"][0]["selected"]["source_kind"] == "full_artifact"


def test_duplicate_full_artifacts_with_same_lineage_and_different_rows_stay_needs_review() -> None:
    oracle = _ratio_ranking_oracle(declare_display_percent=True)
    expected = [
        {
            "supplier_id": 912,
            "late_lines": 76,
            "total_lines": 103,
            "late_rate": "0.737864",
        }
    ]
    matching_artifact = {
        "artifact_id": "art-1",
        "task_id": "task_1",
        "sql": "SELECT s_suppkey FROM supplier LIMIT 1000",
        "row_count": 1,
        "data": [
            {
                "s_suppkey": 912,
                "late_delivery_count": 76,
                "total_delivery_count": 103,
                "late_rate_pct": 73.79,
            }
        ],
    }
    conflicting_artifact = {
        "artifact_id": "art-2",
        "task_id": "task_1",
        "sql": "SELECT s_suppkey FROM supplier LIMIT 1000",
        "row_count": 1,
        "data": [
            {
                "s_suppkey": 912,
                "late_delivery_count": 75,
                "total_delivery_count": 103,
                "late_rate_pct": 72.82,
            }
        ],
    }
    case = EvalCase(
        id="sample-row-conflict",
        question="Late rate?",
        persona="Analyst",
        chain_id="chain-row-conflict",
        sequence=1,
        expected_behavior="Return consistent full artifact",
        oracle_queries=[oracle],
    )
    observation = {
        "case_id": case.id,
        "response": {
            "artifacts": [matching_artifact, conflicting_artifact],
        },
    }

    _score_numeric_observations(
        [case],
        [observation],
        [{"case_id": case.id, "oracle_id": oracle.id, "rows": expected}],
    )

    verdict = observation["numeric_verdicts"][0]
    assert verdict["verdict"] == "needs_review"
    assert verdict["reason"] == "multiple_conflicting_artifacts"
    assert verdict["details"]["coverage_conflict"] is False
    assert verdict["details"]["conflicting_artifact_count"] == 2


@pytest.mark.parametrize(
    ("prose", "sql", "expected_reason"),
    [
        (
            "Không lọc theo ngày nhận hàng.",
            "SELECT COUNT(*) FROM lineitem WHERE l_receiptdate >= DATE '1995-01-01'",
            "sql_and_disclosed_date_roles_conflict",
        ),
        (
            "Không dùng ngày nhận hàng (l_receiptdate) cho phạm vi năm 1995.",
            "SELECT COUNT(*) FROM lineitem WHERE l_receiptdate >= DATE '1995-01-01'",
            "sql_and_disclosed_date_roles_conflict",
        ),
        (
            "Not filtered by receipt_date.",
            "SELECT COUNT(*) FROM lineitem WHERE l_receiptdate >= DATE '1995-01-01'",
            "sql_and_disclosed_date_roles_conflict",
        ),
        (
            "Không lọc theo ngày nhận hàng.",
            "SELECT COUNT(*) FROM orders WHERE o_orderdate >= DATE '1995-01-01'",
            "disclosed_date_role_missing_or_conflicting",
        ),
        (
            "Lọc theo ngày nhận hàng. Không lọc theo ngày nhận hàng.",
            "SELECT COUNT(*) FROM lineitem WHERE l_receiptdate >= DATE '1995-01-01'",
            "disclosed_date_role_missing_or_conflicting",
        ),
    ],
)
def test_negated_date_role_mention_is_not_treated_as_positive_disclosure(
    prose: str, sql: str, expected_reason: str
) -> None:
    dataset = load_dataset(ROOT / "evals/datasets/self_service_development_vi.json")
    case = next(case for case in dataset.cases if case.id == "DEV-02")
    observation = {
        "case_id": case.id,
        "response": {"final_answer": prose},
        "sql_attempts": [{"event_type": "sql_dispatch", "sql": sql}],
    }

    assert _response_date_roles(observation["response"]) == set()
    _score_numeric_observations([case], [observation], [])

    assert observation["numeric_verdicts"][0]["verdict"] == "needs_review"
    assert observation["numeric_verdicts"][0]["reason"] == expected_reason
    assert "receipt_date" in observation["date_role_evidence"]["negated_roles"]


def test_positive_disclosure_with_explicitly_excluded_other_role_selects_positive_role() -> None:
    dataset = load_dataset(ROOT / "evals/datasets/self_service_development_vi.json")
    case = next(case for case in dataset.cases if case.id == "DEV-02")
    observation = {
        "response": {
            "final_answer": "Phạm vi năm 1995 lọc theo ngày đặt hàng (order_date), không lọc theo ngày nhận hàng."
        },
        "sql_attempts": [
            {
                "event_type": "sql_dispatch",
                "sql": "SELECT COUNT(*) FROM orders WHERE o_orderdate >= DATE '1995-01-01'",
            }
        ],
    }

    selected, reason = _select_date_role_oracles(observation, case.oracle_queries)

    assert reason is None
    assert selected is not None and [o.date_role for o in selected] == ["order_date"]
    assert observation["date_role_evidence"]["disclosed_roles"] == ["order_date"]
    assert observation["date_role_evidence"]["negated_roles"] == ["receipt_date"]


@pytest.mark.parametrize(
    "prose",
    [
        "Trễ = ngày nhận hàng sau ngày cam kết.",
        "Quy ước giao trễ là ngày nhận hàng sau ngày cam kết (l_receiptdate > l_commitdate).",
        "Tỷ lệ giao trễ tính dựa trên ngày nhận hàng sau ngày cam kết.",
        "Bảng kết quả trình bày cột ngày nhận hàng của các nhà cung cấp.",
        "Late delivery is defined as receipt_date after commit_date.",
    ],
)
def test_descriptive_or_comparison_date_mention_without_scope_binding_keeps_needs_review(
    prose: str,
) -> None:
    dataset = load_dataset(ROOT / "evals/datasets/self_service_development_vi.json")
    case = next(case for case in dataset.cases if case.id == "DEV-02")
    observation = {
        "case_id": case.id,
        "response": {
            "final_answer": prose,
            "artifacts": [
                {
                    "task_id": "task_1",
                    "sql": "SELECT s_suppkey FROM lineitem WHERE l_receiptdate >= DATE '1995-01-01' LIMIT 1000",
                    "row_count": 1,
                    "data": [
                        {
                            "s_suppkey": 912,
                            "s_name": "Supplier#000000912",
                            "late_delivery_count": 76,
                            "total_delivery_count": 103,
                            "late_rate_pct": 73.79,
                        }
                    ],
                }
            ],
        },
        "sql_attempts": [
            {
                "event_type": "sql_dispatch",
                "sql": "SELECT COUNT(*) FROM lineitem WHERE l_receiptdate >= DATE '1995-01-01'",
            }
        ],
    }

    assert _response_date_roles(observation["response"]) == set()
    _score_numeric_observations(
        [case],
        [observation],
        [
            {
                "case_id": case.id,
                "oracle_id": "supplier_late_rate_receipt_date",
                "rows": [
                    {
                        "supplier_id": 912,
                        "supplier_name": "Supplier#000000912",
                        "late_lines": 76,
                        "total_lines": 103,
                        "late_rate": "0.737864",
                    }
                ],
            }
        ],
    )

    assert observation["numeric_verdicts"][0]["verdict"] == "needs_review"
    assert (
        observation["numeric_verdicts"][0]["reason"]
        == "disclosed_date_role_missing_or_conflicting"
    )


def test_disclosed_scope_does_not_replace_sql_evidence() -> None:
    dataset = load_dataset(ROOT / "evals/datasets/self_service_development_vi.json")
    case = next(case for case in dataset.cases if case.id == "DEV-02")
    observation = {
        "case_id": case.id,
        "response": {
            "final_answer": "Trễ = ngày nhận hàng sau ngày cam kết. Phạm vi năm 1995 được lọc theo ngày đặt hàng (order_date).",
            "artifacts": [
                {
                    "task_id": "task_1",
                    "sql": "SELECT s_suppkey FROM orders WHERE o_orderdate >= DATE '1995-01-01' LIMIT 1000",
                    "row_count": 1,
                    "data": [
                        {
                            "s_suppkey": 912,
                            "s_name": "Supplier#000000912",
                            "late_delivery_count": 76,
                            "total_delivery_count": 103,
                            "late_rate_pct": 73.79,
                        }
                    ],
                }
            ],
        },
        "sql_attempts": [
            {
                "event_type": "sql_dispatch",
                "sql": "SELECT COUNT(*) FROM orders WHERE o_orderdate >= DATE '1995-01-01'",
            }
        ],
    }

    assert _response_date_roles(observation["response"]) == {"order_date"}
    _score_numeric_observations(
        [case],
        [observation],
        [
            {
                "case_id": case.id,
                "oracle_id": "supplier_late_rate_order_date",
                "rows": [
                    {
                        "supplier_id": 912,
                        "supplier_name": "Supplier#000000912",
                        "late_lines": 76,
                        "total_lines": 103,
                        "late_rate": "0.737864",
                    }
                ],
            }
        ],
    )

    assert observation["selected_date_role"] == "order_date"
    assert observation["numeric_verdicts"][0]["verdict"] != "pass"


def test_top_k_coverage_does_not_prove_sql_scope() -> None:
    oracle = _ratio_ranking_oracle(declare_display_percent=True).model_copy(
        update={"rank_limit": 2}
    )
    expected = [
        {
            "supplier_id": 101,
            "late_lines": 107,
            "total_lines": 145,
            "late_rate": "0.737931",
        },
        {
            "supplier_id": 912,
            "late_lines": 76,
            "total_lines": 103,
            "late_rate": "0.737864",
        },
    ]
    top2_rows = [
        {
            "s_suppkey": 101,
            "late_delivery_count": 107,
            "total_delivery_count": 145,
            "late_rate_pct": 73.79,
        },
        {
            "s_suppkey": 912,
            "late_delivery_count": 76,
            "total_delivery_count": 103,
            "late_rate_pct": 73.79,
        },
    ]
    case = EvalCase(
        id="sample-topk-pass",
        question="Top 2 suppliers by late rate?",
        persona="Analyst",
        chain_id="chain-topk-pass",
        sequence=1,
        expected_behavior="Return complete top 2 rows",
        oracle_queries=[oracle],
    )
    observation = {
        "case_id": case.id,
        "response": {
            "artifacts": [
                {
                    "task_id": "task_1",
                    "sql": "SELECT s_suppkey FROM supplier ORDER BY late_rate_pct DESC LIMIT 2",
                    "row_count": 2,
                    "data": top2_rows,
                }
            ]
        },
    }

    _score_numeric_observations(
        [case],
        [observation],
        [{"case_id": case.id, "oracle_id": oracle.id, "rows": expected}],
    )

    assert observation["numeric_verdicts"][0]["verdict"] != "pass"
    selected_cov = observation["artifact_coverage"][0]["selected"]
    assert selected_cov["sql_limit"] == 2
    assert selected_cov["truncated"] is False
    assert selected_cov["truncation_reason"] is None
    assert selected_cov["coverage_status"] == "complete_artifact"


def test_smaller_sql_limit_or_incomplete_top_k_artifact_stays_truncated() -> None:
    oracle = _ratio_ranking_oracle(declare_display_percent=True).model_copy(
        update={"rank_limit": 3}
    )
    two_expected = [
        {
            "supplier_id": 101,
            "late_lines": 107,
            "total_lines": 145,
            "late_rate": "0.737931",
        },
        {
            "supplier_id": 912,
            "late_lines": 76,
            "total_lines": 103,
            "late_rate": "0.737864",
        },
    ]
    two_rows = [
        {
            "s_suppkey": 101,
            "late_delivery_count": 107,
            "total_delivery_count": 145,
            "late_rate_pct": 73.79,
        },
        {
            "s_suppkey": 912,
            "late_delivery_count": 76,
            "total_delivery_count": 103,
            "late_rate_pct": 73.79,
        },
    ]
    case = EvalCase(
        id="sample-topk-trunc",
        question="Top 3 suppliers by late rate?",
        persona="Analyst",
        chain_id="chain-topk-trunc",
        sequence=1,
        expected_behavior="Return complete top 3 rows",
        oracle_queries=[oracle],
    )

    # Smaller-than-required LIMIT 2 (< rank_limit=3) hitting 2 rows stays truncated/needs_review
    smaller_limit_obs = {
        "case_id": case.id,
        "response": {
            "artifacts": [
                {
                    "task_id": "task_1",
                    "sql": "SELECT s_suppkey FROM supplier ORDER BY late_rate_pct DESC LIMIT 2",
                    "row_count": 2,
                    "data": two_rows,
                }
            ]
        },
    }
    _score_numeric_observations(
        [case],
        [smaller_limit_obs],
        [{"case_id": case.id, "oracle_id": oracle.id, "rows": two_expected}],
    )
    assert smaller_limit_obs["numeric_verdicts"][0]["verdict"] != "pass"
    assert smaller_limit_obs["artifact_coverage"][0]["selected"]["truncation_reason"] == "hit_sql_limit"

    # Matching LIMIT 3 but omitting a row (row_count=3, returned=2) stays truncated
    omitted_obs = {
        "case_id": case.id,
        "response": {
            "artifacts": [
                {
                    "task_id": "task_1",
                    "sql": "SELECT s_suppkey FROM supplier ORDER BY late_rate_pct DESC LIMIT 3",
                    "row_count": 3,
                    "omitted_rows": 1,
                    "data": two_rows,
                }
            ]
        },
    }
    _score_numeric_observations(
        [case],
        [omitted_obs],
        [{"case_id": case.id, "oracle_id": oracle.id, "rows": two_expected}],
    )
    assert omitted_obs["numeric_verdicts"][0]["verdict"] != "pass"
    assert omitted_obs["artifact_coverage"][0]["selected"]["truncated"] is True
    assert (
        omitted_obs["artifact_coverage"][0]["selected"]["truncation_reason"]
        == "row_count_exceeds_returned_rows"
    )

    # Matching LIMIT 3 on a model_preview cannot PASS as full coverage
    preview_obs = {
        "case_id": case.id,
        "response": {
            "model_preview": {
                "sql": "SELECT s_suppkey FROM supplier ORDER BY late_rate_pct DESC LIMIT 3",
                "is_preview": True,
                "row_count": 2,
                "rows": two_rows,
            }
        },
    }
    _score_numeric_observations(
        [case],
        [preview_obs],
        [{"case_id": case.id, "oracle_id": oracle.id, "rows": two_expected}],
    )
    assert preview_obs["numeric_verdicts"][0]["verdict"] != "pass"
    assert preview_obs["artifact_coverage"][0]["selected"]["is_preview"] is True


def test_rescore_rejects_stale_oracle_sql_or_scoring_settings_and_reuses_unchanged(
    tmp_path: Path,
) -> None:
    base_dataset = load_dataset(ROOT / "evals/datasets/self_service_development_vi.json")
    dev02 = next(case for case in base_dataset.cases if case.id == "DEV-02")
    order_oracle = next(
        oracle
        for oracle in dev02.oracle_queries
        if oracle.id == "supplier_late_rate_order_date"
    )

    def write_synthetic_dataset(path: Path, updated_oracle: OracleQuery) -> None:
        patched = base_dataset.model_copy(
            update={
                "cases": [
                    dev02.model_copy(
                        update={"oracle_queries": [updated_oracle], "depends_on": []}
                    )
                ]
            }
        )
        path.write_text(patched.model_dump_json(indent=2), encoding="utf-8")

    def write_source_run(run_dir: Path, *, include_spec: bool) -> None:
        run_dir.mkdir()
        (run_dir / "manifest.json").write_text(
            json.dumps(
                {
                    "schema_version": 2,
                    "run_id": f"run-{run_dir.name}",
                    "dataset_sha256": "old-hash",
                    "app_source_sha256": "app-hash",
                    "warehouse_sha256": base_dataset.expected_source_sha256,
                }
            ),
            encoding="utf-8",
        )
        spec = _oracle_execution_spec(order_oracle)
        saved_entry: dict[str, object] = {
            "case_id": "DEV-02",
            "oracle_id": order_oracle.id,
            "sql": order_oracle.sql,
            "date_role": order_oracle.date_role,
            "columns": [
                {
                    "name": col.name,
                    "type": col.type,
                    "scale": col.scale,
                    "aliases": [],
                }
                for col in order_oracle.columns
            ],
            "row_count": 1,
            "rows": [
                {
                    "supplier_id": 912,
                    "supplier_name": "Supplier#000000912",
                    "late_lines": 76,
                    "total_lines": 103,
                    "late_rate": {"$type": "decimal", "value": "0.737864"},
                }
            ],
        }
        if include_spec:
            saved_entry["oracle_spec"] = spec
            saved_entry["oracle_spec_sha256"] = _oracle_spec_sha256(spec)
        (run_dir / "oracle-results.json").write_text(
            json.dumps(
                {
                    "source_sha256": base_dataset.expected_source_sha256,
                    "row_counts": base_dataset.row_counts,
                    "results": [saved_entry],
                }
            ),
            encoding="utf-8",
        )
        (run_dir / "observations.json").write_text(
            json.dumps(
                [
                    {
                        "case_id": "DEV-02",
                        "numeric_verdicts": [],
                        "sql_attempts": [
                            {
                                "event_type": "sql_dispatch",
                                "sql": "SELECT s_suppkey FROM orders WHERE o_orderdate >= DATE '1995-01-01' LIMIT 1000",
                            }
                        ],
                        "response": {
                            "final_answer": "Phạm vi lọc theo ngày đặt hàng năm 1995.",
                            "artifacts": [
                                {
                                    "task_id": "task_1",
                                    "sql": "SELECT s_suppkey FROM orders WHERE o_orderdate >= DATE '1995-01-01' LIMIT 1000",
                                    "row_count": 1,
                                    "data": [
                                        {
                                            "s_suppkey": 912,
                                            "s_name": "Supplier#000000912",
                                            "late_delivery_count": 76,
                                            "total_delivery_count": 103,
                                            "late_rate_pct": 73.79,
                                        }
                                    ],
                                }
                            ],
                        },
                    }
                ]
            ),
            encoding="utf-8",
        )
        (run_dir / "summary.json").write_text(
            json.dumps({"run_id": f"run-{run_dir.name}", "oracle_status": "passed"}),
            encoding="utf-8",
        )

    full_source = tmp_path / "full-spec-run"
    write_source_run(full_source, include_spec=True)

    # 1. Truly unchanged dataset stays full_spec; adding unambiguous plain alias records compatible_calibration
    exact_ds = tmp_path / "exact-unchanged.json"
    write_synthetic_dataset(exact_ds, order_oracle)
    exact_dir = rescore_runs(exact_ds, [full_source], tmp_path / "out-exact")
    exact_manifest = json.loads((exact_dir / "rescore-manifest.json").read_text(encoding="utf-8"))
    assert exact_manifest["source_runs"][0]["oracle_validation_mode"] == "full_spec"
    assert exact_manifest["source_runs"][0]["calibration_changes"] == []

    alias_cols = [col.model_copy(deep=True) for col in order_oracle.columns]
    alias_cols[2].aliases.append("extra_late_alias")
    unchanged_ds = tmp_path / "unchanged.json"
    write_synthetic_dataset(unchanged_ds, order_oracle.model_copy(update={"columns": alias_cols}))
    ok_dir = rescore_runs(unchanged_ds, [full_source], tmp_path / "out-ok")
    ok_manifest = json.loads((ok_dir / "rescore-manifest.json").read_text(encoding="utf-8"))
    assert ok_manifest["source_runs"][0]["oracle_validation_mode"] == "compatible_calibration"
    assert ok_manifest["source_runs"][0]["calibration_changes"] == [
        {
            "case_id": "DEV-02",
            "oracle_id": order_oracle.id,
            "column": "late_lines",
            "field": "alias_added",
            "alias": "extra_late_alias",
        }
    ]

    # 2. Changed SQL under same oracle_id is rejected without writing output
    changed_sql_ds = tmp_path / "changed-sql.json"
    write_synthetic_dataset(
        changed_sql_ds,
        order_oracle.model_copy(
            update={"sql": order_oracle.sql.replace("HAVING COUNT(*) >= 100", "HAVING COUNT(*) >= 50")}
        ),
    )
    rejected_out = tmp_path / "out-rejected"
    with pytest.raises(EvalInputError, match="SQL is missing or differs"):
        rescore_runs(changed_sql_ds, [full_source], rejected_out)
    assert not rejected_out.exists()

    # 3. Changed scoring settings (rank_limit, rank_direction, comparison, column scale) are rejected
    mutated_oracles = [
        order_oracle.model_copy(update={"rank_limit": 5}),
        order_oracle.model_copy(update={"rank_direction": "asc"}),
        order_oracle.model_copy(update={"comparison": "ordered"}),
        order_oracle.model_copy(
            update={
                "columns": [
                    col.model_copy(update={"scale": 4}) if col.name == "late_rate" else col
                    for col in order_oracle.columns
                ]
            }
        ),
    ]
    for index, mutated in enumerate(mutated_oracles):
        mutated_ds = tmp_path / f"mutated-{index}.json"
        write_synthetic_dataset(mutated_ds, mutated)
        with pytest.raises(EvalInputError, match="oracle_spec"):
            rescore_runs(mutated_ds, [full_source], tmp_path / f"out-mut-{index}")

    # 4. Legacy run (no oracle_spec) with unchanged SQL/schema & rank_limit=None remains reusable,
    #    but adding rank_limit or changing SQL is rejected
    legacy_source = tmp_path / "legacy-run"
    write_source_run(legacy_source, include_spec=False)
    legacy_ok_dir = rescore_runs(unchanged_ds, [legacy_source], tmp_path / "out-legacy-ok")
    legacy_manifest = json.loads(
        (legacy_ok_dir / "rescore-manifest.json").read_text(encoding="utf-8")
    )
    assert legacy_manifest["source_runs"][0]["oracle_validation_mode"] == "legacy_sql_schema_verified"
    assert legacy_manifest["source_runs"][0]["calibration_changes"]

    legacy_topk_ds = tmp_path / "legacy-topk.json"
    write_synthetic_dataset(legacy_topk_ds, order_oracle.model_copy(update={"rank_limit": 10}))
    with pytest.raises(EvalInputError, match="rank_limit"):
        rescore_runs(legacy_topk_ds, [legacy_source], tmp_path / "out-legacy-topk")


@pytest.mark.parametrize("stale_first", [True, False])
def test_rescore_rejects_duplicate_oracle_result_keys_in_both_orderings(
    tmp_path: Path, stale_first: bool
) -> None:
    base_dataset = load_dataset(ROOT / "evals/datasets/self_service_development_vi.json")
    dev02 = next(case for case in base_dataset.cases if case.id == "DEV-02")
    order_oracle = next(
        oracle
        for oracle in dev02.oracle_queries
        if oracle.id == "supplier_late_rate_order_date"
    )
    dataset_path = tmp_path / "dataset.json"
    dataset_path.write_text(
        base_dataset.model_copy(
            update={
                "cases": [
                    dev02.model_copy(
                        update={"oracle_queries": [order_oracle], "depends_on": []}
                    )
                ]
            }
        ).model_dump_json(indent=2),
        encoding="utf-8",
    )

    spec = _oracle_execution_spec(order_oracle)
    current_entry = {
        "case_id": "DEV-02",
        "oracle_id": order_oracle.id,
        "sql": order_oracle.sql,
        "date_role": order_oracle.date_role,
        "columns": [col.model_dump(mode="json") for col in order_oracle.columns],
        "oracle_spec": spec,
        "oracle_spec_sha256": _oracle_spec_sha256(spec),
        "row_count": 1,
        "rows": [
            {
                "supplier_id": 912,
                "supplier_name": "Supplier#000000912",
                "late_lines": 76,
                "total_lines": 103,
                "late_rate": {"$type": "decimal", "value": "0.737864"},
            }
        ],
    }
    stale_oracle = order_oracle.model_copy(
        update={"sql": order_oracle.sql.replace("HAVING COUNT(*) >= 100", "HAVING COUNT(*) >= 50")}
    )
    stale_spec = _oracle_execution_spec(stale_oracle)
    stale_entry = {
        **current_entry,
        "sql": stale_oracle.sql,
        "oracle_spec": stale_spec,
        "oracle_spec_sha256": _oracle_spec_sha256(stale_spec),
        "rows": [
            {
                "supplier_id": 912,
                "supplier_name": "Supplier#000000912",
                "late_lines": 1,
                "total_lines": 2,
                "late_rate": {"$type": "decimal", "value": "0.500000"},
            }
        ],
    }
    ordered_entries = (
        [stale_entry, current_entry] if stale_first else [current_entry, stale_entry]
    )

    source_run_dir = tmp_path / f"dup-run-{'stale-first' if stale_first else 'current-first'}"
    source_run_dir.mkdir()
    (source_run_dir / "manifest.json").write_text(
        json.dumps(
            {
                "schema_version": 2,
                "run_id": source_run_dir.name,
                "dataset_sha256": "old-hash",
                "app_source_sha256": "app-hash",
                "warehouse_sha256": base_dataset.expected_source_sha256,
            }
        ),
        encoding="utf-8",
    )
    (source_run_dir / "oracle-results.json").write_text(
        json.dumps(
            {
                "source_sha256": base_dataset.expected_source_sha256,
                "row_counts": base_dataset.row_counts,
                "results": ordered_entries,
            }
        ),
        encoding="utf-8",
    )
    (source_run_dir / "observations.json").write_text(
        json.dumps(
            [
                {
                    "case_id": "DEV-02",
                    "numeric_verdicts": [],
                    "sql_attempts": [
                        {
                            "event_type": "sql_dispatch",
                            "sql": "SELECT s_suppkey FROM orders WHERE o_orderdate >= DATE '1995-01-01' LIMIT 1000",
                        }
                    ],
                    "response": {
                        "final_answer": "Phạm vi lọc theo ngày đặt hàng năm 1995.",
                        "artifacts": [
                            {
                                "task_id": "task_1",
                                "sql": "SELECT s_suppkey FROM orders WHERE o_orderdate >= DATE '1995-01-01' LIMIT 1000",
                                "row_count": 1,
                                "data": [
                                    {
                                        "s_suppkey": 912,
                                        "s_name": "Supplier#000000912",
                                        "late_delivery_count": 76,
                                        "total_delivery_count": 103,
                                        "late_rate_pct": 73.79,
                                    }
                                ],
                            }
                        ],
                    },
                }
            ]
        ),
        encoding="utf-8",
    )
    (source_run_dir / "summary.json").write_text(
        json.dumps({"run_id": source_run_dir.name, "oracle_status": "passed"}),
        encoding="utf-8",
    )

    before_hashes = {
        name: sha256_file(source_run_dir / name)
        for name in ("manifest.json", "observations.json", "oracle-results.json", "summary.json")
    }
    out_dir = tmp_path / "rejected-dup-out"
    with pytest.raises(EvalInputError, match="duplicate"):
        rescore_runs(dataset_path, [source_run_dir], out_dir)

    assert not out_dir.exists()
    after_hashes = {
        name: sha256_file(source_run_dir / name)
        for name in ("manifest.json", "observations.json", "oracle-results.json", "summary.json")
    }
    assert after_hashes == before_hashes


def test_rescore_provenance_policy_and_recompute_on_generic_cases(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base_dataset = load_dataset(ROOT / "evals/datasets/self_service_development_vi.json")
    temp_db = tmp_path / "synthetic.duckdb"
    with duckdb.connect(str(temp_db)) as conn:
        conn.execute(
            "CREATE TABLE partsupp (ps_suppkey INTEGER NOT NULL, ps_availqty INTEGER NOT NULL, ps_partkey INTEGER NOT NULL, PRIMARY KEY (ps_partkey, ps_suppkey))"
        )
        conn.execute(
            "INSERT INTO partsupp VALUES (10, 8, 10), (20, 4, 10)"
        )
    db_hash = sha256_file(temp_db)

    oracle_alpha = OracleQuery(
        id="rate_oracle",
        sql="SELECT ps_suppkey AS supplier_id, ps_availqty AS late_lines, ps_partkey AS total_lines FROM partsupp WHERE ps_partkey >= 5 ORDER BY ps_suppkey",
        columns=[
            OracleColumn(name="supplier_id", type="integer", aliases=["s_id"]),
            OracleColumn(name="late_lines", type="integer"),
            OracleColumn(name="total_lines", type="integer"),
            OracleColumn(
                name="late_rate",
                type="decimal",
                scale=4,
                aliases=["rate"],
            ),
        ],
        comparison="unordered",
        key_columns=["supplier_id"],
        rank_by="late_rate",
        rank_direction="desc",
        derived_ratios=[
            DerivedRatio(
                name="late_rate",
                numerator="late_lines",
                denominator="total_lines",
                scale=4,
                unit="ratio",
            )
        ],
    )
    oracle_beta = OracleQuery(
        id="count_oracle",
        sql="SELECT COUNT(*) AS row_total, 0.5 AS direct_share FROM partsupp",
        columns=[
            OracleColumn(name="row_total", type="integer"),
            OracleColumn(name="direct_share", type="decimal", scale=2),
        ],
        comparison="ordered",
    )

    def make_dataset(path: Path, *, first_oracle: OracleQuery, second_oracle: OracleQuery = oracle_beta) -> None:
        case_a = EvalCase(
            id="CASE-ALPHA",
            question="Generic rate query?",
            persona="Analyst",
            chain_id="chain-alpha",
            sequence=1,
            expected_behavior="Return ordered rows",
            oracle_queries=[first_oracle],
        )
        case_b = EvalCase(
            id="CASE-BETA",
            question="Generic count query?",
            persona="Stakeholder",
            chain_id="chain-beta",
            sequence=1,
            expected_behavior="Return total",
            oracle_queries=[second_oracle],
        )
        ds = base_dataset.model_copy(
            update={
                "expected_source_sha256": db_hash,
                "cases": [case_a, case_b],
            }
        )
        path.write_text(ds.model_dump_json(indent=2), encoding="utf-8")

    def write_run(run_dir: Path, *, include_spec: bool = True, oracle_status: str = "passed", omit_second: bool = False) -> None:
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "manifest.json").write_text(
            json.dumps(
                {
                    "schema_version": 2,
                    "run_id": f"run-{run_dir.name}",
                    "dataset_sha256": "ds-v1",
                    "app_source_sha256": "app-v1",
                    "warehouse_sha256": db_hash,
                }
            ),
            encoding="utf-8",
        )
        (run_dir / "summary.json").write_text(
            json.dumps({"run_id": f"run-{run_dir.name}", "oracle_status": oracle_status}),
            encoding="utf-8",
        )
        spec_a = _oracle_execution_spec(oracle_alpha)
        spec_b = _oracle_execution_spec(oracle_beta)
        entry_a: dict[str, object] = {
            "case_id": "CASE-ALPHA",
            "oracle_id": oracle_alpha.id,
            "sql": oracle_alpha.sql,
            "date_role": oracle_alpha.date_role,
            "columns": [col.model_dump(mode="json") for col in oracle_alpha.columns],
            "row_count": 2,
            "rows": [
                {
                    "supplier_id": 10,
                    "late_lines": 8,
                    "total_lines": 10,
                    "late_rate": {"$type": "decimal", "value": "0.8000"},
                },
                {
                    "supplier_id": 20,
                    "late_lines": 4,
                    "total_lines": 10,
                    "late_rate": {"$type": "decimal", "value": "0.4000"},
                },
            ],
        }
        entry_b: dict[str, object] = {
            "case_id": "CASE-BETA",
            "oracle_id": oracle_beta.id,
            "sql": oracle_beta.sql,
            "date_role": oracle_beta.date_role,
            "columns": [col.model_dump(mode="json") for col in oracle_beta.columns],
            "row_count": 1,
            "rows": [
                {
                    "row_total": 2,
                    "direct_share": {"$type": "decimal", "value": "0.50"},
                }
            ],
        }
        if include_spec:
            entry_a["oracle_spec"] = spec_a
            entry_a["oracle_spec_sha256"] = _oracle_spec_sha256(spec_a)
            entry_b["oracle_spec"] = spec_b
            entry_b["oracle_spec_sha256"] = _oracle_spec_sha256(spec_b)
        results = [entry_a] if omit_second else [entry_a, entry_b]
        (run_dir / "oracle-results.json").write_text(
            json.dumps(
                {
                    "source_sha256": db_hash,
                    "row_counts": base_dataset.row_counts,
                    "results": results,
                }
            ),
            encoding="utf-8",
        )
        (run_dir / "observations.json").write_text(
            json.dumps(
                [
                    {
                        "case_id": "CASE-ALPHA",
                        "numeric_verdicts": [],
                        "response": {
                            "artifacts": [
                                {
                                    "task_id": "t1",
                                    "sql": oracle_alpha.sql,
                                    "row_count": 2,
                                    "data": [
                                        {
                                            "s_id": 10,
                                            "late_lines": 8,
                                            "total_lines": 10,
                                            "rate_pct": 80.0,
                                        },
                                        {
                                            "s_id": 20,
                                            "late_lines": 4,
                                            "total_lines": 10,
                                            "rate_pct": 40.0,
                                        },
                                    ],
                                }
                            ]
                        },
                    },
                    {
                        "case_id": "CASE-BETA",
                        "numeric_verdicts": [],
                        "response": {
                            "artifacts": [
                                {
                                    "task_id": "t2",
                                    "sql": oracle_beta.sql,
                                    "row_count": 1,
                                    "data": [{"row_total": 2, "direct_share": "0.50"}],
                                }
                            ]
                        },
                    },
                ]
            ),
            encoding="utf-8",
        )

    modern_run = tmp_path / "modern-run"
    write_run(modern_run, include_spec=True)

    # 1. Compatible calibration: declare unit + display_unit/display_scale + new typed ColumnAlias
    cal_cols = [col.model_copy(deep=True) for col in oracle_alpha.columns]
    cal_cols[3] = OracleColumn(
        name="late_rate",
        type="decimal",
        scale=4,
        unit="ratio",
        display_unit="percent",
        display_scale=2,
        aliases=[
            "rate",
            ColumnAlias(name="rate_pct", unit="percent", scale=2),
        ],
    )
    cal_ds = tmp_path / "calibrated.json"
    make_dataset(cal_ds, first_oracle=oracle_alpha.model_copy(update={"columns": cal_cols}))
    cal_out = rescore_runs(cal_ds, [modern_run], tmp_path / "out-cal")
    cal_manifest = json.loads((cal_out / "rescore-manifest.json").read_text(encoding="utf-8"))
    cal_summary = json.loads((cal_out / "rescore-summary.json").read_text(encoding="utf-8"))
    assert cal_manifest["source_runs"][0]["oracle_validation_mode"] == "compatible_calibration"
    assert len(cal_manifest["source_runs"][0]["calibration_changes"]) == 4
    assert cal_summary["runs"][0]["cases"][0]["rescored_numeric_verdicts"][0]["verdict"] == "pass"

    # 2. Mutating a typed ColumnAlias scale/unit or changing unit without matching DerivedRatio is rejected
    bad_alias_cols = [col.model_copy(deep=True) for col in cal_cols]
    bad_alias_cols[3].aliases = ["rate", ColumnAlias(name="rate_pct", unit="percent", scale=1)]
    bad_alias_ds = tmp_path / "bad-alias.json"
    make_dataset(bad_alias_ds, first_oracle=oracle_alpha.model_copy(update={"columns": bad_alias_cols}))
    # Save a run WITH rate_pct scale=2, then attempt rescore with rate_pct scale=1
    calibrated_run = tmp_path / "calibrated-run"
    oracle_alpha_cal = oracle_alpha.model_copy(update={"columns": cal_cols})
    oracle_alpha_cal_spec = _oracle_execution_spec(oracle_alpha_cal)
    write_run(calibrated_run, include_spec=True)
    cal_oracle_json = json.loads((calibrated_run / "oracle-results.json").read_text(encoding="utf-8"))
    cal_oracle_json["results"][0]["columns"] = [c.model_dump(mode="json") for c in cal_cols]
    cal_oracle_json["results"][0]["oracle_spec"] = oracle_alpha_cal_spec
    cal_oracle_json["results"][0]["oracle_spec_sha256"] = _oracle_spec_sha256(oracle_alpha_cal_spec)
    (calibrated_run / "oracle-results.json").write_text(json.dumps(cal_oracle_json), encoding="utf-8")
    with pytest.raises(EvalInputError, match="typed_aliases"):
        rescore_runs(bad_alias_ds, [calibrated_run], tmp_path / "out-bad-alias")

    bad_unit_beta = oracle_beta.model_copy(
        update={
            "columns": [
                OracleColumn(name="row_total", type="integer"),
                OracleColumn(name="direct_share", type="decimal", scale=2, unit="percent"),
            ]
        }
    )
    bad_unit_ds = tmp_path / "bad-unit.json"
    make_dataset(bad_unit_ds, first_oracle=oracle_alpha, second_oracle=bad_unit_beta)
    with pytest.raises(EvalInputError, match="unit differs"):
        rescore_runs(bad_unit_ds, [modern_run], tmp_path / "out-bad-unit")

    # 3. Changing derived_ratios scale/unit/numerator or key_columns/max_result_rows is rejected
    bad_specs = [
        oracle_alpha.model_copy(
            update={
                "derived_ratios": [
                    DerivedRatio(
                        name="late_rate",
                        numerator="late_lines",
                        denominator="total_lines",
                        scale=2,
                        unit="ratio",
                    )
                ]
            }
        ),
        oracle_alpha.model_copy(update={"key_columns": ["late_lines"]}),
        oracle_alpha.model_copy(update={"max_result_rows": 100}),
    ]
    for idx, mutated in enumerate(bad_specs):
        ds_p = tmp_path / f"bad-spec-{idx}.json"
        make_dataset(ds_p, first_oracle=mutated)
        with pytest.raises(EvalInputError, match="oracle_spec"):
            rescore_runs(ds_p, [modern_run], tmp_path / f"out-bad-spec-{idx}")

    # 4. Legacy run rejects changed derived_ratio scale, missing oracle entry, and failed oracle_status
    legacy_run = tmp_path / "legacy-run"
    write_run(legacy_run, include_spec=False)
    bad_legacy_ds = tmp_path / "bad-legacy-ratio.json"
    make_dataset(bad_legacy_ds, first_oracle=bad_specs[0])
    with pytest.raises(EvalInputError, match="derived ratio"):
        rescore_runs(bad_legacy_ds, [legacy_run], tmp_path / "out-bad-legacy-ratio")

    missing_oracle_run = tmp_path / "missing-oracle-run"
    write_run(missing_oracle_run, include_spec=True, omit_second=True)
    with pytest.raises(EvalInputError, match="missing saved oracle"):
        rescore_runs(cal_ds, [missing_oracle_run], tmp_path / "out-missing-oracle")

    failed_status_run = tmp_path / "failed-status-run"
    write_run(failed_status_run, include_spec=True, oracle_status="failed")
    with pytest.raises(EvalInputError, match="oracle_status"):
        rescore_runs(cal_ds, [failed_status_run], tmp_path / "out-failed-status")

    # 5. Changed SQL under same oracle_id: rejected without recompute, caught as mismatch with recompute_oracles=True
    changed_sql_oracle = oracle_alpha.model_copy(
        update={
            "sql": "SELECT ps_suppkey AS supplier_id, ps_availqty AS late_lines, ps_partkey AS total_lines FROM partsupp WHERE ps_suppkey = 10 ORDER BY ps_suppkey",
            "columns": cal_cols,
        }
    )
    changed_sql_ds = tmp_path / "changed-sql-recompute.json"
    make_dataset(changed_sql_ds, first_oracle=changed_sql_oracle)
    with pytest.raises(EvalInputError, match="SQL is missing or differs"):
        rescore_runs(changed_sql_ds, [modern_run], tmp_path / "out-reject-sql")

    monkeypatch.setattr(
        "evals.self_service_runner._source_snapshot",
        lambda ds, src: (sha256_file(src), dict(ds.row_counts)),
    )
    before_hashes = {
        name: sha256_file(modern_run / name)
        for name in ("manifest.json", "observations.json", "oracle-results.json", "summary.json")
    }
    recomputed_dir = rescore_runs(
        changed_sql_ds,
        [modern_run],
        tmp_path / "out-recomputed",
        recompute_oracles=True,
        db_path=temp_db,
    )
    assert {
        name: sha256_file(modern_run / name)
        for name in ("manifest.json", "observations.json", "oracle-results.json", "summary.json")
    } == before_hashes
    rec_manifest = json.loads((recomputed_dir / "rescore-manifest.json").read_text(encoding="utf-8"))
    rec_summary = json.loads((recomputed_dir / "rescore-summary.json").read_text(encoding="utf-8"))
    assert rec_manifest["recomputed_oracles"] is True
    assert rec_manifest["source_runs"][0]["oracle_validation_mode"] == "recomputed_from_warehouse"
    assert rec_manifest["source_runs"][0]["oracle_spec_changes"][0]["sql_changed"] is True
    alpha_summary = next(
        item for item in rec_summary["runs"][0]["cases"] if item["case_id"] == "CASE-ALPHA"
    )
    assert alpha_summary["rescored_numeric_verdicts"][0]["verdict"] == "fail"
    assert alpha_summary["rescored_numeric_verdicts"][0]["reason"] == "semantic_mismatch:relation"


def test_sql_date_roles_inspects_all_where_clauses_across_ctes_and_unions() -> None:
    sql = """
    WITH first_branch AS (
        SELECT o_orderkey FROM orders WHERE o_orderdate >= DATE '1995-01-01'
    ),
    second_branch AS (
        SELECT l_orderkey FROM lineitem WHERE l_shipdate >= DATE '1995-01-01'
    )
    SELECT o_orderkey AS k FROM first_branch
    UNION ALL
    SELECT l_orderkey AS k FROM second_branch
    """
    assert _sql_date_roles(sql) == {"order_date", "ship_date"}


def test_run_oracles_high_precision_decimal_ranking_without_context_rounding(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base_dataset = load_dataset(ROOT / "evals/datasets/self_service_development_vi.json")
    temp_db = tmp_path / "high_prec_rank.duckdb"
    with duckdb.connect(str(temp_db)) as conn:
        conn.execute(
            "CREATE TABLE hp_amounts (k INTEGER, amount DECIMAL(38, 0), fine DECIMAL(38, 4), neg_amt DECIMAL(38, 0), num DECIMAL(38, 0), den DECIMAL(38, 0))"
        )
        conn.execute(
            """
            INSERT INTO hp_amounts VALUES
                (1, 1234567890123456789012345678901233, 1234567890123456789012345678901233.1233, -1234567890123456789012345678901234, 1000000000000000000000000000000001, 1000000000000000000000000000000000),
                (2, 1234567890123456789012345678901234, 1234567890123456789012345678901234.1234, -1234567890123456789012345678901233, 1000000000000000000000000000000002, 1000000000000000000000000000000000),
                (3, 1234567890123456789012345678901234, 1234567890123456789012345678901234.1235, -1234567890123456789012345678901233, 1000000000000000000000000000000002, 1000000000000000000000000000000000)
            """
        )
    db_hash = sha256_file(temp_db)
    monkeypatch.setattr(
        "evals.self_service_runner._source_snapshot",
        lambda ds, src: (sha256_file(src), dict(ds.row_counts)),
    )

    oracles = [
        OracleQuery(
            id="desc_int_tiebreak",
            sql="SELECT k, amount FROM hp_amounts ORDER BY k",
            columns=[
                OracleColumn(name="k", type="integer"),
                OracleColumn(name="amount", type="decimal", scale=0),
            ],
            key_columns=["k"],
            rank_by="amount",
            rank_direction="desc",
            rank_limit=2,
        ),
        OracleQuery(
            id="asc_int_38",
            sql="SELECT k, amount FROM hp_amounts ORDER BY k",
            columns=[
                OracleColumn(name="k", type="integer"),
                OracleColumn(name="amount", type="decimal", scale=0),
            ],
            key_columns=["k"],
            rank_by="amount",
            rank_direction="asc",
            rank_limit=1,
        ),
        OracleQuery(
            id="desc_fine_38_4",
            sql="SELECT k, fine FROM hp_amounts ORDER BY k",
            columns=[
                OracleColumn(name="k", type="integer"),
                OracleColumn(name="fine", type="decimal", scale=4),
            ],
            key_columns=["k"],
            rank_by="fine",
            rank_direction="desc",
            rank_limit=1,
        ),
        OracleQuery(
            id="desc_neg_38",
            sql="SELECT k, neg_amt FROM hp_amounts ORDER BY k",
            columns=[
                OracleColumn(name="k", type="integer"),
                OracleColumn(name="neg_amt", type="decimal", scale=0),
            ],
            key_columns=["k"],
            rank_by="neg_amt",
            rank_direction="desc",
            rank_limit=2,
        ),
        OracleQuery(
            id="desc_hp_ratio",
            sql="SELECT k, num, den FROM hp_amounts ORDER BY k",
            columns=[
                OracleColumn(name="k", type="integer"),
                OracleColumn(name="num", type="decimal", scale=0),
                OracleColumn(name="den", type="decimal", scale=0),
                OracleColumn(name="ratio_hp", type="decimal", scale=6, unit="ratio"),
            ],
            key_columns=["k"],
            rank_by="ratio_hp",
            rank_direction="desc",
            rank_limit=2,
            derived_ratios=[
                DerivedRatio(
                    name="ratio_hp",
                    numerator="num",
                    denominator="den",
                    scale=6,
                    unit="ratio",
                )
            ],
        ),
    ]
    case = EvalCase(
        id="CASE-HP-RANK",
        question="High precision rank check",
        persona="Analyst",
        chain_id="hp-rank",
        sequence=1,
        expected_behavior="Exact >28-digit rank",
        oracle_queries=oracles,
    )
    ds = EvalDataset(
        schema_version=2,
        name="hp-test",
        split="development",
        reference_date=base_dataset.reference_date,
        dialect="duckdb",
        expected_source_sha256=db_hash,
        row_counts={},
        cases=[case],
    )
    _, results, _ = _run_oracles(ds, [case], temp_db)
    by_id = {entry["oracle_id"]: [row["k"] for row in entry["rows"]] for entry in results}
    # k=2 and k=3 tie on top amount (...1234 > ...1233) and break tie ascending by k -> [2, 3]
    assert by_id["desc_int_tiebreak"] == [2, 3]
    assert by_id["asc_int_38"] == [1]
    assert by_id["desc_fine_38_4"] == [3]
    # -...1233 > -...1234 -> k=2, 3 come before k=1
    assert by_id["desc_neg_38"] == [2, 3]
    assert by_id["desc_hp_ratio"] == [2, 3]


def test_rescore_detects_plain_alias_removal_and_reassignment_in_spec_and_legacy_modes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    base_dataset = load_dataset(ROOT / "evals/datasets/self_service_development_vi.json")
    temp_db = tmp_path / "alias_guard.duckdb"
    with duckdb.connect(str(temp_db)) as conn:
        conn.execute("CREATE TABLE ab_tbl (a INTEGER, b INTEGER)")
        conn.execute("INSERT INTO ab_tbl VALUES (1, 2)")
    db_hash = sha256_file(temp_db)

    old_oracle = OracleQuery(
        id="ab_oracle",
        sql="SELECT a, b FROM ab_tbl",
        columns=[
            OracleColumn(name="a", type="integer", aliases=["x"]),
            OracleColumn(name="b", type="integer", aliases=["y"]),
        ],
        comparison="ordered",
    )

    def write_ds(path: Path, oracle: OracleQuery) -> None:
        ds = EvalDataset(
            schema_version=2,
            name="alias-guard",
            split="development",
            reference_date=base_dataset.reference_date,
            dialect="duckdb",
            expected_source_sha256=db_hash,
            row_counts=base_dataset.row_counts,
            cases=[
                EvalCase(
                    id="CASE-AB",
                    question="Return a and b",
                    persona="Analyst",
                    chain_id="chain-ab",
                    sequence=1,
                    expected_behavior="Return a=1, b=2",
                    oracle_queries=[oracle],
                )
            ],
        )
        path.write_text(ds.model_dump_json(indent=2), encoding="utf-8")

    def write_run(run_dir: Path, *, include_spec: bool) -> None:
        run_dir.mkdir(parents=True, exist_ok=True)
        (run_dir / "manifest.json").write_text(
            json.dumps(
                {
                    "schema_version": 2,
                    "run_id": f"run-{run_dir.name}",
                    "dataset_sha256": "ds-ab-v1",
                    "app_source_sha256": "app-ab-v1",
                    "warehouse_sha256": db_hash,
                }
            ),
            encoding="utf-8",
        )
        (run_dir / "summary.json").write_text(
            json.dumps({"run_id": f"run-{run_dir.name}", "oracle_status": "passed"}),
            encoding="utf-8",
        )
        entry: dict[str, object] = {
            "case_id": "CASE-AB",
            "oracle_id": "ab_oracle",
            "sql": old_oracle.sql,
            "date_role": None,
            "columns": [col.model_dump(mode="json") for col in old_oracle.columns],
            "row_count": 1,
            "rows": [{"a": 1, "b": 2}],
        }
        if include_spec:
            spec = _oracle_execution_spec(old_oracle)
            entry["oracle_spec"] = spec
            entry["oracle_spec_sha256"] = _oracle_spec_sha256(spec)
        (run_dir / "oracle-results.json").write_text(
            json.dumps(
                {
                    "source_sha256": db_hash,
                    "row_counts": base_dataset.row_counts,
                    "results": [entry],
                }
            ),
            encoding="utf-8",
        )
        (run_dir / "observations.json").write_text(
            json.dumps(
                [
                    {
                        "case_id": "CASE-AB",
                        "numeric_verdicts": [],
                        "response": {
                            "artifacts": [
                                {
                                    "task_id": "t1",
                                    "sql": "SELECT 2 AS x, 1 AS y",
                                    "row_count": 1,
                                    "data": [{"x": 2, "y": 1}],
                                }
                            ]
                        },
                    }
                ]
            ),
            encoding="utf-8",
        )

    spec_run = tmp_path / "spec-run"
    legacy_run = tmp_path / "legacy-run"
    write_run(spec_run, include_spec=True)
    write_run(legacy_run, include_spec=False)

    # 1. Swapping plain aliases (a->x, b->y to a->y, b->x) or moving/removing an alias MUST be rejected
    bad_oracles = [
        old_oracle.model_copy(
            update={
                "columns": [
                    OracleColumn(name="a", type="integer", aliases=["y"]),
                    OracleColumn(name="b", type="integer", aliases=["x"]),
                ]
            }
        ),
        old_oracle.model_copy(
            update={
                "columns": [
                    OracleColumn(name="a", type="integer", aliases=[]),
                    OracleColumn(name="b", type="integer", aliases=["y", "x"]),
                ]
            }
        ),
        old_oracle.model_copy(
            update={
                "columns": [
                    OracleColumn(name="a", type="integer", aliases=[]),
                    OracleColumn(name="b", type="integer", aliases=["y"]),
                ]
            }
        ),
    ]
    for idx, mutated in enumerate(bad_oracles):
        bad_ds = tmp_path / f"bad-alias-{idx}.json"
        write_ds(bad_ds, mutated)
        with pytest.raises(EvalInputError, match="aliases"):
            rescore_runs(bad_ds, [spec_run], tmp_path / f"out-spec-bad-{idx}")
        with pytest.raises(EvalInputError, match="alias"):
            rescore_runs(bad_ds, [legacy_run], tmp_path / f"out-legacy-bad-{idx}")

    # 2. Unambiguous additive plain alias succeeds with compatible_calibration and alias_added provenance
    add_oracle = old_oracle.model_copy(
        update={
            "columns": [
                OracleColumn(name="a", type="integer", aliases=["x", "col_a_alt"]),
                OracleColumn(name="b", type="integer", aliases=["y"]),
            ]
        }
    )
    add_ds = tmp_path / "add-alias.json"
    write_ds(add_ds, add_oracle)
    add_out = rescore_runs(add_ds, [spec_run], tmp_path / "out-add")
    add_manifest = json.loads((add_out / "rescore-manifest.json").read_text(encoding="utf-8"))
    add_summary = json.loads((add_out / "rescore-summary.json").read_text(encoding="utf-8"))
    assert add_manifest["source_runs"][0]["oracle_validation_mode"] == "compatible_calibration"
    assert add_manifest["source_runs"][0]["calibration_changes"] == [
        {
            "case_id": "CASE-AB",
            "oracle_id": "ab_oracle",
            "column": "a",
            "field": "alias_added",
            "alias": "col_a_alt",
        }
    ]
    assert add_summary["runs"][0]["cases"][0]["rescored_numeric_verdicts"][0]["verdict"] == "fail"

    # 3. With recompute_oracles=True, swapped aliases surface in oracle_spec_changes
    monkeypatch.setattr(
        "evals.self_service_runner._source_snapshot",
        lambda ds, src: (sha256_file(src), dict(ds.row_counts)),
    )
    swapped_ds = tmp_path / "swapped-recompute.json"
    write_ds(swapped_ds, bad_oracles[0])
    recomp_out = rescore_runs(
        swapped_ds,
        [spec_run],
        tmp_path / "out-recomp",
        recompute_oracles=True,
        db_path=temp_db,
    )
    recomp_manifest = json.loads((recomp_out / "rescore-manifest.json").read_text(encoding="utf-8"))
    changes = recomp_manifest["source_runs"][0]["oracle_spec_changes"]
    assert len(changes) == 1
    assert changes[0]["change"] == "modified"
    assert changes[0]["previous_oracle_spec_sha256"] != changes[0]["new_oracle_spec_sha256"]
