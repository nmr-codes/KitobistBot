from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

from aiogram.exceptions import TelegramForbiddenError
from aiogram.methods import GetChatMember

from app.database.models.channel import Channel
from app.services.subscription_service import SubscriptionService
from tests.conftest import InMemoryChannelRepository


class TestSubscriptionService:
    async def test_subscribed_to_all_channels(self) -> None:
        channels = [
            Channel(id=1, channel_id=-1001, title="Ch1", invite_link="https://t.me/c1", is_active=True),
            Channel(id=2, channel_id=-1002, title="Ch2", invite_link="https://t.me/c2", is_active=True),
        ]
        repo = InMemoryChannelRepository(channels)
        service = SubscriptionService(repo)  # type: ignore[arg-type]

        bot = AsyncMock()
        bot.get_chat_member.side_effect = [
            SimpleNamespace(status="member"),
            SimpleNamespace(status="administrator"),
        ]

        result = await service.check_user_subscriptions(bot, user_id=42)
        assert result.is_subscribed is True
        assert result.missing_channels == []
        assert result.api_error is False

    async def test_missing_one_channel(self) -> None:
        channels = [
            Channel(id=1, channel_id=-1001, title="Ch1", invite_link="https://t.me/c1", is_active=True),
            Channel(id=2, channel_id=-1002, title="Ch2", invite_link="https://t.me/c2", is_active=True),
        ]
        repo = InMemoryChannelRepository(channels)
        service = SubscriptionService(repo)  # type: ignore[arg-type]

        bot = AsyncMock()
        bot.get_chat_member.side_effect = [
            SimpleNamespace(status="member"),
            SimpleNamespace(status="left"),
        ]

        result = await service.check_user_subscriptions(bot, user_id=42)
        assert result.is_subscribed is False
        assert len(result.missing_channels) == 1
        assert result.missing_channels[0].channel_id == -1002

    async def test_missing_multiple_channels(self) -> None:
        channels = [
            Channel(id=1, channel_id=-1001, title="Ch1", invite_link="https://t.me/c1", is_active=True),
            Channel(id=2, channel_id=-1002, title="Ch2", invite_link="https://t.me/c2", is_active=True),
        ]
        repo = InMemoryChannelRepository(channels)
        service = SubscriptionService(repo)  # type: ignore[arg-type]

        bot = AsyncMock()
        bot.get_chat_member.side_effect = [
            SimpleNamespace(status="kicked"),
            SimpleNamespace(status="left"),
        ]

        result = await service.check_user_subscriptions(bot, user_id=42)
        assert result.is_subscribed is False
        assert len(result.missing_channels) == 2

    async def test_telegram_api_failure_distinguished_from_unsubscribed(self) -> None:
        channels = [
            Channel(id=1, channel_id=-1001, title="Ch1", invite_link="https://t.me/c1", is_active=True),
        ]
        repo = InMemoryChannelRepository(channels)
        service = SubscriptionService(repo)  # type: ignore[arg-type]

        bot = AsyncMock()
        bot.get_chat_member.side_effect = TelegramForbiddenError(
            method=GetChatMember(chat_id=-1001, user_id=42),
            message="Forbidden: bot is not a member of the channel chat",
        )

        result = await service.check_user_subscriptions(bot, user_id=42)
        assert result.is_subscribed is False
        assert result.api_error is True
        assert result.missing_channels == []
