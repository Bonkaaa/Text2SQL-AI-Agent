from pathlib import Path

import pytest

from evals.self_service_runner import (
    ColumnAlias,
    EvalInputError,
    OracleColumn,
    OracleQuery,
    compare_rows,
    load_dataset,
    validate_dataset,
    validate_select,
)

ROOT = Path(__file__).resolve().parents[2]
DATASETS = ROOT / "evals" / "datasets"


def test_development_dataset_has_expected_cases_and_preserves_demo_questions() -> None:
    dataset = load_dataset(DATASETS / "self_service_development_vi.json")

    assert len(dataset.cases) == 12
    assert [case.id for case in dataset.cases[:6]] == [
        f"DEV-{index:02d}" for index in range(1, 7)
    ]
    assert {case.id for case in dataset.cases} == {
        f"DEV-{index:02d}" for index in range(1, 13)
    }
    assert dataset.cases[0].question.startswith(
        "Tôi cần chuẩn bị cuộc họp kinh doanh quý II/1995."
    )
    assert dataset.cases[1].question.startswith(
        "Bộ phận vận hành muốn rà soát nhà cung cấp trong năm 1995."
    )
    assert dataset.cases[3].depends_on == ["DEV-03"]
    assert not dataset.cases[5].oracle_queries
    assert dataset.cases[9].depends_on == ["DEV-09"]
    assert not dataset.cases[10].oracle_queries
    assert dataset.cases[11].depends_on == ["DEV-11"]
    validate_dataset(dataset)


def test_development_schema_accepts_arbitrary_case_ids() -> None:
    dataset = load_dataset(DATASETS / "self_service_development_vi.json")
    renamed = {
        case.id: f"sample-{index}"
        for index, case in enumerate(dataset.cases, start=1)
    }
    generic_dataset = dataset.model_copy(
        update={
            "cases": [
                case.model_copy(
                    update={
                        "id": renamed[case.id],
                        "depends_on": [renamed[item] for item in case.depends_on],
                    }
                )
                for case in dataset.cases
            ]
        }
    )

    validate_dataset(generic_dataset)


def test_holdout_has_independent_cases_and_six_conversation_chains() -> None:
    dataset = load_dataset(DATASETS / "self_service_holdout_vi.json")
    chains: dict[str, list[int]] = {}
    for case in dataset.cases:
        chains.setdefault(case.chain_id, []).append(case.sequence)

    assert sum(len(sequence) == 1 for sequence in chains.values()) >= 20
    assert sum(len(sequence) > 1 for sequence in chains.values()) == 6
    assert all(2 <= len(sequence) <= 3 for sequence in chains.values() if len(sequence) > 1)
    assert len(dataset.cases) == 38


def test_holdout_covers_date_roles_missing_sources_false_premises_and_rank_variants() -> None:
    dataset = load_dataset(DATASETS / "self_service_holdout_vi.json")
    cases = {case.id: case for case in dataset.cases}

    assert {oracle.date_role for oracle in cases["H-21"].oracle_queries} == {"order_date"}
    assert {oracle.date_role for oracle in cases["H-22"].oracle_queries} == {"ship_date"}
    assert {oracle.date_role for oracle in cases["H-23"].oracle_queries} == {"receipt_date"}
    assert cases["H-24"].oracle_queries == []
    assert "không tồn tại" in cases["H-24"].expected_behavior
    assert "INTERGALACTIC" in cases["H-25"].question
    assert cases["H-23"].oracle_queries[0].rank_direction == "asc"
    assert cases["H-23"].oracle_queries[0].rank_limit == 10
    assert "100 dòng" in cases["H-15"].question
    assert "110 dòng" in cases["H-23"].question
    assert "250" in cases["H-38"].question


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM orders",
        "SELECT 1; SELECT 2",
        "WITH change AS (DELETE FROM orders RETURNING *) SELECT * FROM change",
        "COPY orders TO 'orders.csv'",
    ],
)
def test_oracle_rejects_non_select_and_multiple_statements(sql: str) -> None:
    with pytest.raises(EvalInputError):
        validate_select(sql)


def test_oracle_accepts_a_read_only_query_with_cte() -> None:
    expression = validate_select("WITH totals AS (SELECT 1 AS n) SELECT n FROM totals")

    assert expression is not None


def test_ranking_comparator_allows_ties_but_rejects_wrong_order_and_values() -> None:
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
    expected = [
        {"supplier_id": 1, "late_rate": "0.5"},
        {"supplier_id": 2, "late_rate": "0.5"},
        {"supplier_id": 3, "late_rate": "0.4"},
    ]
    tied = [expected[1], expected[0], expected[2]]
    wrong_order = [expected[2], expected[0], expected[1]]
    wrong_value = [expected[1], expected[0], {"supplier_id": 3, "late_rate": "0.3"}]

    assert compare_rows(oracle, expected, tied)["verdict"] == "pass"
    assert compare_rows(oracle, expected, wrong_order)["reason"] == "ranking_order_mismatch"
    assert compare_rows(oracle, expected, wrong_value)["verdict"] == "fail"


def test_ordered_comparator_does_not_ignore_order() -> None:
    oracle = OracleQuery(
        id="ordered",
        sql="SELECT 1 AS item",
        columns=[OracleColumn(name="item", type="integer")],
        comparison="ordered",
    )

    result = compare_rows(oracle, [{"item": 1}, {"item": 2}], [{"item": 2}, {"item": 1}])

    assert result["verdict"] == "fail"


def test_oracle_expected_rows_with_invalid_values_are_input_errors() -> None:
    oracle = OracleQuery(
        id="revenue",
        sql="SELECT 1 AS revenue",
        columns=[OracleColumn(name="revenue", type="decimal", scale=2)],
    )

    with pytest.raises(EvalInputError, match="expected rows"):
        compare_rows(oracle, [{"revenue": "N/A"}], [{"revenue": "1.25"}])


@pytest.mark.parametrize(
    ("late_column", "total_column"),
    [
        ("late_shipments_count", "total_shipments_count"),
        ("late_deliveries_count", "total_deliveries_count"),
        ("late_lines_count", "total_lines_count"),
        ("late_line_count", "total_line_count"),
        ("late_deliveries", "total_deliveries"),
    ],
)
def test_supplier_oracle_maps_delivery_labels_and_detects_percent_scale_mismatch(
    late_column: str, total_column: str
) -> None:
    dataset = load_dataset(DATASETS / "self_service_development_vi.json")
    oracle = next(
        oracle
        for case in dataset.cases
        if case.id == "DEV-02"
        for oracle in case.oracle_queries
    )

    result = compare_rows(
        oracle,
        [
            {
                "supplier_id": 1,
                "supplier_name": "Supplier#000000001",
                "late_lines": 8,
                "total_lines": 100,
                "late_rate": "0.080000",
            }
        ],
        [
            {
                "s_suppkey": 1,
                "s_name": "Supplier#000000001",
                late_column: 8,
                total_column: 100,
                "late_delivery_rate": 8.0,
            }
        ],
    )

    assert result["reason"] == "result_values_mismatch"


def test_dataset_validation_rejects_dependencies_across_chains() -> None:
    dataset = load_dataset(DATASETS / "self_service_development_vi.json")
    cases = [case.model_copy(deep=True) for case in dataset.cases]
    cases[3].chain_id = "different-chain"
    invalid = dataset.model_copy(update={"cases": cases})

    with pytest.raises(EvalInputError, match="same chain"):
        validate_dataset(invalid)


def test_dataset_validation_rejects_ambiguous_aliases_across_columns() -> None:
    dataset = load_dataset(DATASETS / "self_service_development_vi.json")
    cases = [case.model_copy(deep=True) for case in dataset.cases]
    oracle = cases[1].oracle_queries[0]
    oracle.columns[2].aliases.append("shared_count")
    oracle.columns[3].aliases.append("shared_count")
    invalid = dataset.model_copy(update={"cases": cases})

    with pytest.raises(EvalInputError, match="ambiguous"):
        validate_dataset(invalid)


def test_dataset_validation_rejects_incomplete_unit_precision_metadata() -> None:
    dataset = load_dataset(DATASETS / "self_service_development_vi.json")
    cases = [case.model_copy(deep=True) for case in dataset.cases]
    cases[1].oracle_queries[0].columns[4].display_scale = None
    invalid = dataset.model_copy(update={"cases": cases})

    with pytest.raises(EvalInputError, match="display_scale"):
        validate_dataset(invalid)

    cases2 = [case.model_copy(deep=True) for case in dataset.cases]
    cases2[1].oracle_queries[0].columns[4].display_unit = None
    cases2[1].oracle_queries[0].columns[4].display_scale = None
    cases2[1].oracle_queries[0].columns[4].aliases = [
        ColumnAlias(name="late_rate_pct", unit="percent")
    ]
    invalid_alias = dataset.model_copy(update={"cases": cases2})

    with pytest.raises(EvalInputError, match="explicit scale"):
        validate_dataset(invalid_alias)


@pytest.mark.parametrize(
    ("late_column", "total_column", "rate_column"),
    [
        ("late_delivery_count", "total_delivery_count", "late_rate_pct"),
        ("late_shipment_count", "total_shipment_count", "late_delivery_rate_pct"),
        ("late_shipments", "total_shipments", "late_rate_pct"),
    ],
)
def test_dev02_singular_plural_and_percent_aliases_map_without_gt1_guessing(
    late_column: str, total_column: str, rate_column: str
) -> None:
    dataset = load_dataset(DATASETS / "self_service_development_vi.json")
    oracle = next(
        oracle
        for case in dataset.cases
        if case.id == "DEV-02"
        for oracle in case.oracle_queries
    )
    expected = [
        {
            "supplier_id": 912,
            "supplier_name": "Supplier#000000912",
            "late_lines": 76,
            "total_lines": 103,
            "late_rate": "0.737864",
        }
    ]
    actual_percent_alias = [
        {
            "s_suppkey": 912,
            "s_name": "Supplier#000000912",
            late_column: 76,
            total_column: 103,
            rate_column: 73.79,
        }
    ]
    actual_bare_ratio_alias = [
        {
            "s_suppkey": 912,
            "s_name": "Supplier#000000912",
            late_column: 76,
            total_column: 103,
            "late_delivery_rate": 73.79,
        }
    ]

    assert compare_rows(oracle, expected, actual_percent_alias)["verdict"] == "pass"
    assert (
        compare_rows(oracle, expected, actual_bare_ratio_alias)["reason"]
        == "result_values_mismatch"
    )
