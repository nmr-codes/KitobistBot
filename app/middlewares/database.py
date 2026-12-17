from __future__ import annotations

from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.repositories.channel_repository import ChannelRepository
from app.repositories.settings_repository import SettingsRepository
from app.repositories.user_repository import UserRepository
from app.services.leaderboard_service import LeaderboardService
from app.services.referral_service import ReferralService
from app.services.settings_service import SettingsService
from app.services.subscription_service import SubscriptionService
from app.services.user_service import UserService


class DatabaseMiddleware(BaseMiddleware):
    """Injects an async SQLAlchemy session, repositories, and services per update."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        settings: Settings,
    ) -> None:
        self.session_factory = session_factory
        self.settings = settings

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        data["settings"] = self.settings
        data["session_factory"] = self.session_factory

        async with self.session_factory() as session:
            async with session.begin():
                user_repo = UserRepository(session)
                channel_repo = ChannelRepository(session)
                settings_repo = SettingsRepository(session)

                data["session"] = session
                data["user_repo"] = user_repo
                data["channel_repo"] = channel_repo
                data["settings_repo"] = settings_repo
                data["user_service"] = UserService(user_repo)
                data["referral_service"] = ReferralService(user_repo)
                data["subscription_service"] = SubscriptionService(channel_repo)
                data["leaderboard_service"] = LeaderboardService(user_repo)
                data["settings_service"] = SettingsService(settings_repo)

                return await handler(event, data)
