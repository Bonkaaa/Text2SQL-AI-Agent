"""Independent synthetic data checks. No warehouse or provider is used."""

import csv
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from typing import Any

import duckdb
import pytest

from src.agents.analytics.intent import (
    build_default_resolver_catalog,
    resolve_analysis_intent,
)
from src.agents.analytics.verification import verify_sql_pre_execution
from src.models.analysis import AnalysisIntentDraft, MetricDraft, PeriodDraft
from src.models.rbac import UserContext, UserRole
from src.utils.ast_sanitizer import sanitize_and_validate_sql
from src.utils.rbac_enforcer import enforce_rbac_policy


def _register_fixture(
    connection: duckdb.DuckDBPyConnection,
    directory: Path,
    name: str,
    rows: list[dict[str, Any]],
) -> None:
    path = directory / f"{name}.csv"
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    connection.read_csv(str(path), header=True).create_view(name)


def _select(connection: duckdb.DuckDBPyConnection, sql: str) -> list[tuple[Any, ...]]:
    validation = sanitize_and_validate_sql(
        sql,
        enforce_limit=False,
        restrict_external_functions=True,
        reject_row_references=True,
    )
    assert validation.is_valid, validation.error_type
    access = enforce_rbac_policy(
        validation.tables_used,
        validation.columns_used,
        UserContext(user_id="fixture", session_id="fixture", role=UserRole.ANALYST),
        has_star=validation.has_star,
    )
    assert access.is_allowed, access.error_type
    return connection.execute(validation.sanitized_sql).fetchall()


@pytest.fixture
def fixture_connection() -> Any:
    with duckdb.connect(":memory:") as connection:
        yield connection


def test_derived_join_cannot_multiply_equal_order_amounts(
    tmp_path: Path, fixture_connection: duckdb.DuckDBPyConnection,
) -> None:
    _register_fixture(fixture_connection, tmp_path, "orders", [
        {"o_orderkey": 1, "o_totalprice": 100}, {"o_orderkey": 2, "o_totalprice": 100},
    ])
    _register_fixture(fixture_connection, tmp_path, "lineitem", [
        {"l_orderkey": 1, "l_linenumber": 1}, {"l_orderkey": 1, "l_linenumber": 2},
        {"l_orderkey": 2, "l_linenumber": 1},
    ])
    ctx = resolve_analysis_intent(
        "Tổng giá trị đơn hàng trên dữ liệu hiện có",
        AnalysisIntentDraft(metrics=[MetricDraft(metric_ref="order_total_amount")],
                            period=PeriodDraft(kind="all_available")),
        catalog=build_default_resolver_catalog(),
    ).context
    assert ctx is not None
    multiplied = """SELECT SUM(o.o_totalprice) AS order_total_amount FROM orders o
                    JOIN (SELECT l_orderkey FROM lineitem) x ON o.o_orderkey = x.l_orderkey"""
    grouped = """SELECT SUM(o.o_totalprice) AS order_total_amount FROM orders o
                 LEFT JOIN (SELECT l_orderkey, COUNT(*) AS n FROM lineitem GROUP BY l_orderkey) x
                   ON o.o_orderkey = x.l_orderkey"""
    expected = sum((100, 100))
    assert _select(fixture_connection, multiplied)[0][0] != expected
    assert _select(fixture_connection, grouped)[0][0] == expected
    assert not verify_sql_pre_execution(multiplied, ctx).is_accepted
    assert verify_sql_pre_execution(grouped, ctx).is_accepted


def test_order_line_and_date_roles_have_independent_answers(
    tmp_path: Path,
    fixture_connection: duckdb.DuckDBPyConnection,
) -> None:
    orders = [
        {
            "o_orderkey": 1,
            "o_custkey": 1,
            "o_totalprice": 120,
            "o_orderdate": "1995-03-31",
        },
        {
            "o_orderkey": 2,
            "o_custkey": 2,
            "o_totalprice": 120,
            "o_orderdate": "1995-04-01",
        },
        {
            "o_orderkey": 3,
            "o_custkey": 1,
            "o_totalprice": 80,
            "o_orderdate": "1996-01-31",
        },
        {
            "o_orderkey": 4,
            "o_custkey": 2,
            "o_totalprice": 90,
            "o_orderdate": "1996-02-29",
        },
        {
            "o_orderkey": 5,
            "o_custkey": 1,
            "o_totalprice": 100,
            "o_orderdate": "1996-03-31",
        },
    ]
    line_values = [
        (1, 60, "1995-04-01", "1995-04-03", "1995-04-02"),
        (1, 60, "1995-04-02", "1995-04-04", "1995-04-03"),
        (2, 120, "1995-04-03", "1995-04-04", "1995-04-04"),
        (3, 80, "1996-02-01", "1996-02-03", "1996-02-02"),
        (4, 90, "1996-03-01", "1996-03-03", "1996-03-02"),
        (5, 100, "1996-04-01", "1996-04-03", "1996-04-02"),
    ]
    lines = [
        {
            "l_orderkey": key,
            "l_linenumber": i + 1,
            "l_extendedprice": price,
            "l_discount": "0.10",
            "l_shipdate": ship,
            "l_receiptdate": receipt,
            "l_commitdate": commit,
        }
        for i, (key, price, ship, receipt, commit) in enumerate(line_values)
    ]
    _register_fixture(fixture_connection, tmp_path, "orders", orders)
    _register_fixture(fixture_connection, tmp_path, "lineitem", lines)
    _register_fixture(
        fixture_connection,
        tmp_path,
        "customer",
        [
            {"c_custkey": 1, "c_mktsegment": "A"},
            {"c_custkey": 2, "c_mktsegment": "B"},
        ],
    )

    assert _select(fixture_connection, "SELECT SUM(o_totalprice) FROM orders")[0][
        0
    ] == sum(row["o_totalprice"] for row in orders)
    assert _select(fixture_connection, "SELECT SUM(DISTINCT o_totalprice) FROM orders")[
        0
    ][0] != sum(row["o_totalprice"] for row in orders)
    assert _select(
        fixture_connection,
        """
        SELECT COUNT(DISTINCT CASE WHEN l_receiptdate > l_commitdate THEN l_orderkey END)
        FROM lineitem
    """,
    )[0][0] == len(
        {r["l_orderkey"] for r in lines if r["l_receiptdate"] > r["l_commitdate"]}
    )
    assert _select(
        fixture_connection,
        """
        SELECT COUNT(CASE WHEN l_receiptdate > l_commitdate THEN 1 END) FROM lineitem
    """,
    )[0][0] != len(
        {r["l_orderkey"] for r in lines if r["l_receiptdate"] > r["l_commitdate"]}
    )

    for column, value_key in (
        ("o_orderdate", "o_orderdate"),
        ("l_shipdate", "l_shipdate"),
        ("l_receiptdate", "l_receiptdate"),
    ):
        dates = {o["o_orderkey"]: o["o_orderdate"] for o in orders}
        expected = sum(
            Decimal(str(row["l_extendedprice"])) * Decimal("0.9")
            for row in lines
            if "1995-04-01"
            <= (
                dates[row["l_orderkey"]]
                if value_key == "o_orderdate"
                else row[value_key]
            )
            < "1995-05-01"
        )
        sql = f"""
            SELECT SUM(l_extendedprice * (1 - l_discount))
            FROM lineitem JOIN orders ON l_orderkey = o_orderkey
            WHERE {column} >= '1995-04-01' AND {column} < '1995-05-01'
        """
        assert float(_select(fixture_connection, sql)[0][0]) == pytest.approx(
            float(expected)
        )

    by_segment: dict[str, list[dict[str, Any]]] = defaultdict(list)
    segments = {1: "A", 2: "B"}
    for row in lines:
        order = next(o for o in orders if o["o_orderkey"] == row["l_orderkey"])
        by_segment[segments[order["o_custkey"]]].append(row)
    actual = dict(
        _select(
            fixture_connection,
            """
        SELECT c_mktsegment, SUM(l_extendedprice * (1 - l_discount))
          / COUNT(DISTINCT l_orderkey)
        FROM lineitem JOIN orders ON l_orderkey = o_orderkey
        JOIN customer ON o_custkey = c_custkey GROUP BY c_mktsegment
    """,
        )
    )
    for segment, rows in by_segment.items():
        expected = sum(r["l_extendedprice"] * 0.9 for r in rows) / len(
            {r["l_orderkey"] for r in rows}
        )
        assert float(actual[segment]) == pytest.approx(expected)


def test_monthly_series_keeps_missing_periods_distinct_from_zero(
    tmp_path: Path,
    fixture_connection: duckdb.DuckDBPyConnection,
) -> None:
    rows = [
        {
            "l_orderkey": 1,
            "l_extendedprice": 100,
            "l_discount": "0.10",
            "l_receiptdate": "1996-01-31",
        },
        {
            "l_orderkey": 2,
            "l_extendedprice": 200,
            "l_discount": "0.10",
            "l_receiptdate": "1996-03-01",
        },
        {
            "l_orderkey": 2,
            "l_extendedprice": 50,
            "l_discount": "0.20",
            "l_receiptdate": "1996-03-31",
        },
    ]
    _register_fixture(fixture_connection, tmp_path, "lineitem", rows)
    actual = _select(
        fixture_connection,
        """
        SELECT EXTRACT(month FROM l_receiptdate), SUM(l_extendedprice * (1 - l_discount)),
               COUNT(DISTINCT l_orderkey),
               SUM(l_extendedprice * (1 - l_discount)) / COUNT(DISTINCT l_orderkey)
        FROM lineitem WHERE l_receiptdate >= '1996-01-01' AND l_receiptdate < '1996-04-01'
        GROUP BY 1 ORDER BY 1
    """,
    )
    assert [(int(m), float(rev), n, float(aov)) for m, rev, n, aov in actual] == [
        (1, 90, 1, 90),
        (3, 220, 1, 220),
    ]
    assert {int(row[0]) for row in actual} != {1, 2, 3}


def test_ranked_rates_apply_floor_before_sort_and_preserve_ties(
    tmp_path: Path,
    fixture_connection: duckdb.DuckDBPyConnection,
) -> None:
    counts = {
        "A": (99, 98),
        "B": (100, 60),
        "C": (120, 72),
        "D": (200, 80),
        "E": (101, 60),
    }
    rows = [
        {
            "l_shipmode": mode,
            "l_receiptdate": "1996-03-02" if i < late else "1996-03-01",
            "l_commitdate": "1996-03-01",
        }
        for mode, (total, late) in counts.items()
        for i in range(total)
    ]
    _register_fixture(fixture_connection, tmp_path, "lineitem", rows)
    result = _select(
        fixture_connection,
        """
        SELECT l_shipmode, COUNT(CASE WHEN l_receiptdate > l_commitdate THEN 1 END) AS late,
               COUNT(*) AS total,
               COUNT(CASE WHEN l_receiptdate > l_commitdate THEN 1 END) * 1.0 / COUNT(*) AS rate
        FROM lineitem WHERE l_receiptdate >= '1996-03-01' AND l_receiptdate < '1996-04-01'
        GROUP BY l_shipmode HAVING COUNT(*) >= 100 ORDER BY rate DESC, l_shipmode
    """,
    )
    expected = sorted(
        (
            (mode, late, total, late / total)
            for mode, (total, late) in counts.items()
            if total >= 100
        ),
        key=lambda row: (-row[3], row[0]),
    )
    assert [(mode, late, total) for mode, late, total, _ in result] == [
        (mode, late, total) for mode, late, total, _ in expected
    ]
    assert [float(row[3]) for row in result] == pytest.approx(
        [row[3] for row in expected]
    )
    assert result[0][0] == "B" and result[-1][0] == "D"
    assert Counter(row[3] for row in result).most_common(1)[0][1] == 2


def test_period_factors_and_late_line_contributions_match_independent_arithmetic(
    tmp_path: Path,
    fixture_connection: duckdb.DuckDBPyConnection,
) -> None:
    rows = [
        {
            "l_orderkey": 1,
            "l_extendedprice": 70,
            "l_discount": "0.10",
            "l_shipmode": "A",
            "l_receiptdate": "1997-05-02",
            "l_commitdate": "1997-05-01",
        },
        {
            "l_orderkey": 1,
            "l_extendedprice": 30,
            "l_discount": "0.10",
            "l_shipmode": "A",
            "l_receiptdate": "1997-05-03",
            "l_commitdate": "1997-05-03",
        },
        {
            "l_orderkey": 2,
            "l_extendedprice": 100,
            "l_discount": "0.10",
            "l_shipmode": "B",
            "l_receiptdate": "1997-05-04",
            "l_commitdate": "1997-05-05",
        },
        {
            "l_orderkey": 3,
            "l_extendedprice": 40,
            "l_discount": "0.10",
            "l_shipmode": "A",
            "l_receiptdate": "1997-06-02",
            "l_commitdate": "1997-06-01",
        },
        {
            "l_orderkey": 4,
            "l_extendedprice": 60,
            "l_discount": "0.10",
            "l_shipmode": "A",
            "l_receiptdate": "1997-06-03",
            "l_commitdate": "1997-06-01",
        },
        {
            "l_orderkey": 5,
            "l_extendedprice": 100,
            "l_discount": "0.10",
            "l_shipmode": "B",
            "l_receiptdate": "1997-06-04",
            "l_commitdate": "1997-06-05",
        },
    ]
    _register_fixture(fixture_connection, tmp_path, "lineitem", rows)
    factors = []
    for start, end in (("1997-05-01", "1997-06-01"), ("1997-06-01", "1997-07-01")):
        selected = [r for r in rows if start <= r["l_receiptdate"] < end]
        revenue = sum(
            Decimal(r["l_extendedprice"]) * (1 - Decimal(r["l_discount"]))
            for r in selected
        )
        count = len({r["l_orderkey"] for r in selected})
        sql = f"""SELECT SUM(l_extendedprice * (1 - l_discount)), COUNT(DISTINCT l_orderkey)
                  FROM lineitem WHERE l_receiptdate >= DATE '{start}' AND l_receiptdate < DATE '{end}'"""
        actual_revenue, actual_count = _select(fixture_connection, sql)[0]
        assert (
            float(actual_revenue) == pytest.approx(float(revenue))
            and actual_count == count
        )
        grouped = _select(
            fixture_connection,
            f"""SELECT l_shipmode, COUNT(*),
            COUNT(CASE WHEN l_receiptdate > l_commitdate THEN 1 END) FROM lineitem
            WHERE l_receiptdate >= DATE '{start}' AND l_receiptdate < DATE '{end}' GROUP BY l_shipmode""",
        )
        assert {mode: (total, late) for mode, total, late in grouped} == {
            mode: (
                sum(r["l_shipmode"] == mode for r in selected),
                sum(
                    r["l_shipmode"] == mode and r["l_receiptdate"] > r["l_commitdate"]
                    for r in selected
                ),
            )
            for mode in {r["l_shipmode"] for r in selected}
        }
        factors.append((revenue, Decimal(count), revenue / count))
    (r0, n0, a0), (r1, n1, a1) = factors
    count_effect = (n1 - n0) * (a0 + a1) / 2
    value_effect = (a1 - a0) * (n0 + n1) / 2
    assert count_effect + value_effect == r1 - r0
