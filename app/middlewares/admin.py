from __future__ import annotations

import logging
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject

from app.config import Settings
from app.utils.security import is_admin

logger = logging.getLogger(__name__)


class AdminMiddleware(BaseMiddleware):
    """Enforces server-side admin authorization for all admin router updates."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        settings: Settings = data["settings"]
        from_user = getattr(event, "from_user", None)
        user_id = from_user.id if from_user else None

        if not is_admin(user_id, settings.admin_ids):
            logger.warning("Unauthorized admin access attempt by user_id=%s", user_id)
            if isinstance(event, CallbackQuery):
                await event.answer("⛔ Sizda admin huquqi mavjud emas!", show_alert=True)
            elif isinstance(event, Message):
                await event.answer("⛔ Sizda ushbu bo'limga kirish huquqi yo'q.")
            return None

        return await handler(event, data)
