from __future__ import annotations

import logging
from dataclasses import dataclass

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

from app.database.models.channel import Channel
from app.repositories.channel_repository import ChannelRepository

logger = logging.getLogger(__name__)

VALID_MEMBER_STATUSES = frozenset({"member", "administrator", "creator"})


@dataclass(slots=True)
class SubscriptionCheckResult:
    """Result of verifying a user's membership across mandatory channels."""

    is_subscribed: bool
    missing_channels: list[Channel]
    api_error: bool = False
    error_details: str | None = None


class SubscriptionService:
    """Verifies Telegram channel subscriptions using Bot.getChatMember."""

    def __init__(self, channel_repo: ChannelRepository) -> None:
        self.channel_repo = channel_repo

    async def check_user_subscriptions(
        self, bot: Bot, user_id: int
    ) -> SubscriptionCheckResult:
        channels = await self.channel_repo.get_active_channels()
        if not channels:
            return SubscriptionCheckResult(is_subscribed=True, missing_channels=[])

        missing: list[Channel] = []
        api_error = False
        error_details: str | None = None

        for channel in channels:
            try:
                member = await bot.get_chat_member(
                    chat_id=channel.channel_id,
                    user_id=user_id,
                )
            except TelegramAPIError as exc:
                logger.warning(
                    "Telegram API error checking channel=%s user=%s: %s",
                    channel.channel_id,
                    user_id,
                    exc,
                )
                api_error = True
                error_details = str(exc)
                continue

            status = getattr(member, "status", None)
            if status in VALID_MEMBER_STATUSES:
                continue
            if status == "restricted" and getattr(member, "is_member", False):
                continue

            missing.append(channel)

        if missing:
            return SubscriptionCheckResult(
                is_subscribed=False,
                missing_channels=missing,
                api_error=api_error,
                error_details=error_details,
            )

        if api_error:
            return SubscriptionCheckResult(
                is_subscribed=False,
                missing_channels=[],
                api_error=True,
                error_details=error_details,
            )

        return SubscriptionCheckResult(is_subscribed=True, missing_channels=[])
