from __future__ import annotations

from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware, Bot
from aiogram.types import CallbackQuery, Message, TelegramObject

from app.keyboards.inline import subscription_keyboard
from app.services.subscription_service import SubscriptionService
from app.services.user_service import UserService
from app.utils.formatting import (
    BANNED_USER_TEXT,
    SUBSCRIPTION_API_ERROR_ALERT,
    SUBSCRIPTION_INCOMPLETE_ALERT,
    SUBSCRIPTION_PROMPT_TEXT,
)


class SubscriptionMiddleware(BaseMiddleware):
    """Checks ban status and mandatory channel subscription on user interactions."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        from_user = getattr(event, "from_user", None)
        if from_user is None:
            return await handler(event, data)

        # Ignore group/channel messages for user contest flows
        if isinstance(event, Message) and event.chat.type != "private":
            return None

        # Let /start, /admin, and check_subscription handle their own flows
        if isinstance(event, Message):
            text = event.text or ""
            if text.startswith("/start") or text.startswith("/admin"):
                return await handler(event, data)
        elif isinstance(event, CallbackQuery):
            cb_data = event.data or ""
            if cb_data == "check_subscription" or cb_data.startswith("admin:"):
                return await handler(event, data)

        user_service: UserService = data["user_service"]
        user = await user_service.get_user(from_user.id)
        if user is not None and user.is_banned:
            if isinstance(event, CallbackQuery):
                await event.answer(BANNED_USER_TEXT, show_alert=True)
            elif isinstance(event, Message):
                await event.answer(BANNED_USER_TEXT)
            return None

        bot: Bot = data["bot"]
        subscription_service: SubscriptionService = data["subscription_service"]
        sub_result = await subscription_service.check_user_subscriptions(bot, from_user.id)

        if sub_result.is_subscribed:
            return await handler(event, data)

        if sub_result.api_error and not sub_result.missing_channels:
            if isinstance(event, CallbackQuery):
                await event.answer(SUBSCRIPTION_API_ERROR_ALERT, show_alert=True)
            elif isinstance(event, Message):
                await event.answer(SUBSCRIPTION_API_ERROR_ALERT)
            return None

        if isinstance(event, CallbackQuery):
            await event.answer(SUBSCRIPTION_INCOMPLETE_ALERT, show_alert=True)
        elif isinstance(event, Message):
            await event.answer(
                SUBSCRIPTION_PROMPT_TEXT,
                reply_markup=subscription_keyboard(sub_result.missing_channels),
            )
        return None
