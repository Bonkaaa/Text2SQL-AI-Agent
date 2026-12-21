"""Gói định tuyến API (API Routers)."""

from src.api.routes.analyses import router as analyses_router
from src.api.routes.audit import router as audit_router
from src.api.routes.auth import router as auth_router
from src.api.routes.conversations import router as conversations_router
from src.api.routes.dashboard import router as dashboard_router
from src.api.routes.query import router as query_router
from src.api.routes.saved_queries import router as saved_queries_router

__all__ = [
    "analyses_router",
    "audit_router",
    "auth_router",
    "conversations_router",
    "dashboard_router",
    "query_router",
    "saved_queries_router",
]
