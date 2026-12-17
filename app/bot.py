from __future__ import annotations

import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.base import BaseStorage
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.types import ErrorEvent
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.database.fsm_storage import PostgresFSMStorage
from app.handlers import build_admin_router, build_user_router
from app.middlewares.database import DatabaseMiddleware

logger = logging.getLogger(__name__)


def create_bot(settings: Settings) -> Bot:
    """Create configured aiogram Bot instance."""
    return Bot(
        token=settings.bot_token.get_secret_value(),
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


def create_fsm_storage(
    settings: Settings,
    session_factory: async_sessionmaker[AsyncSession],
) -> BaseStorage:
    """Use Redis FSM storage when configured, otherwise PostgreSQL-backed storage."""
    if settings.redis_url:
        logger.info("Using Redis FSM storage")
        return RedisStorage.from_url(settings.redis_url)
    logger.info("Using PostgreSQL FSM storage")
    return PostgresFSMStorage(session_factory)


def create_dispatcher(
    settings: Settings,
    session_factory: async_sessionmaker[AsyncSession],
) -> Dispatcher:
    """Create and configure aiogram Dispatcher with middlewares and routers."""
    storage = create_fsm_storage(settings, session_factory)
    dp = Dispatcher(storage=storage)

    dp.update.outer_middleware(DatabaseMiddleware(session_factory, settings))

    dp.include_router(build_admin_router())
    dp.include_router(build_user_router())

    @dp.error()
    async def on_error(event: ErrorEvent) -> None:
        logger.exception("Unhandled error processing update: %s", event.exception)

    return dp
