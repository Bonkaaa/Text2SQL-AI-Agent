from sqlalchemy import create_engine, inspect

from src.database.session import upgrade_sql_run_schema


def test_sql_run_schema_upgrade_backfills_and_is_repeatable() -> None:
    with create_engine("sqlite://").begin() as conn:
        conn.exec_driver_sql(
            "CREATE TABLE sql_runs (id TEXT PRIMARY KEY, sql TEXT NOT NULL)"
        )
        conn.exec_driver_sql("INSERT INTO sql_runs VALUES ('old', 'SELECT 1')")

        upgrade_sql_run_schema(conn)
        upgrade_sql_run_schema(conn)

        columns = {column["name"] for column in inspect(conn).get_columns("sql_runs")}
        assert "submitted_sql" in columns
        assert "source_identity_json" in columns
        assert conn.exec_driver_sql(
            "SELECT sql, submitted_sql FROM sql_runs WHERE id = 'old'"
        ).one() == ("SELECT 1", "SELECT 1")
