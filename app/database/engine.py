from __future__ import annotations

import ssl
from typing import Any

from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.pool import NullPool

from app.config import Settings


def build_connect_args(settings: Settings) -> dict[str, Any]:
    """Build asyncpg connection arguments for Supabase direct or pooled connections."""
    connect_args: dict[str, Any] = {}

    if settings.db_ssl_mode != "disable":
        if settings.db_ssl_mode == "require":
            # Supabase pooler/direct SSL without requiring local CA bundle
            ssl_ctx = ssl.create_default_context()
            ssl_ctx.check_hostname = False
            ssl_ctx.verify_mode = ssl.CERT_NONE
            connect_args["ssl"] = ssl_ctx
        elif settings.db_ssl_mode == "prefer":
            connect_args["ssl"] = "prefer"
        else:
            connect_args["ssl"] = ssl.create_default_context()

    if settings.is_pooler:
        # PgBouncer transaction pooling does not support prepared statements
        connect_args["statement_cache_size"] = 0
        connect_args["prepared_statement_cache_size"] = 0

    return connect_args


def create_engine(settings: Settings) -> AsyncEngine:
    """Create the asynchronous SQLAlchemy engine."""
    connect_args = build_connect_args(settings)

    engine_kwargs: dict[str, Any] = {
        "echo": settings.db_echo,
        "connect_args": connect_args,
        "pool_pre_ping": True,
    }

    if settings.is_pooler:
        # Let Supabase PgBouncer manage connection pooling
        engine_kwargs["poolclass"] = NullPool
    else:
        engine_kwargs["pool_size"] = settings.db_pool_size
        engine_kwargs["max_overflow"] = settings.db_max_overflow
        engine_kwargs["pool_recycle"] = 1800

    return create_async_engine(settings.database_url, **engine_kwargs)
