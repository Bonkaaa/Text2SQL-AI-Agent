"""Authenticated status and recovery actions for the shared DuckDB warehouse."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from src.api.dependencies import get_current_user_context
from src.models.rbac import UserContext
from src.utils.db_connector import check_duckdb_connection, reconnect_duckdb_connector

router = APIRouter(prefix="/warehouse", tags=["Warehouse"])


class WarehouseStatusResponse(BaseModel):
    status: Literal["connected", "disconnected"]
    checked_at: str
    message: str | None = None


def _response(connected: bool) -> WarehouseStatusResponse:
    return WarehouseStatusResponse(
        status="connected" if connected else "disconnected",
        checked_at=datetime.now(UTC).isoformat(),
        message=None if connected else "Không thể kết nối tới kho dữ liệu DuckDB.",
    )


@router.get("/status", response_model=WarehouseStatusResponse)
async def warehouse_status(
    _user: Annotated[UserContext, Depends(get_current_user_context)],
) -> WarehouseStatusResponse:
    """Probe the warehouse used by analytics queries, independent of app readiness."""
    return _response(await asyncio.to_thread(check_duckdb_connection))


@router.post("/reconnect", response_model=WarehouseStatusResponse)
async def reconnect_warehouse(
    _user: Annotated[UserContext, Depends(get_current_user_context)],
) -> WarehouseStatusResponse:
    """Try a verified replacement connector; access is available to every signed-in user."""
    return _response(await asyncio.to_thread(reconnect_duckdb_connector))
