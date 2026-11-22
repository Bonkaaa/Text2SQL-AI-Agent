"""Live column metadata for the TPC-H warehouse."""

import asyncio
from typing import Annotated

import duckdb
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from src.api.dependencies import get_current_user_context
from src.models.rbac import UserContext
from src.utils.db_connector import get_duckdb_connector
from src.utils.tpch_seeder import TPCH_TABLES

router = APIRouter(prefix="/data-dictionary", tags=["Data dictionary"])


class WarehouseColumn(BaseModel):
    name: str
    type: str
    nullable: bool
    restricted: bool


def read_dictionary(user: UserContext) -> dict[str, list[WarehouseColumn]]:
    connector = get_duckdb_connector()
    result = connector.execute_query(
        "SELECT table_name, column_name, data_type, is_nullable "
        "FROM information_schema.columns "
        "WHERE table_schema = 'main' AND table_catalog = current_database() "
        "ORDER BY table_name, ordinal_position",
        timeout_seconds=5,
    )
    if not result.success:
        raise HTTPException(503, "Không thể đọc cấu trúc DuckDB.")

    allowed_tables = set(TPCH_TABLES) & user.allowed_tables
    tables: dict[str, list[WarehouseColumn]] = {}
    for row in result.data:
        table = row["table_name"]
        if table in allowed_tables:
            name = row["column_name"]
            tables.setdefault(table, []).append(
                WarehouseColumn(name=name, type=row["data_type"], nullable=row["is_nullable"] == "YES",
                                restricted=name in user.denied_columns)
            )
    if not tables:
        raise HTTPException(503, "Không tìm thấy bảng TPC-H.")
    return tables


@router.get("")
async def get_dictionary(
    user: Annotated[UserContext, Depends(get_current_user_context)],
) -> dict[str, list[WarehouseColumn]]:
    try:
        return await asyncio.to_thread(read_dictionary, user)
    except duckdb.Error as exc:
        raise HTTPException(503, "Không thể đọc cấu trúc DuckDB.") from exc
