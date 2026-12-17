from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from app.keyboards import BTN_RULES
from app.services.settings_service import SettingsService

router = Router(name="user_rules")


@router.message(F.text == BTN_RULES)
async def on_rules_message(message: Message, settings_service: SettingsService) -> None:
    rules_text = await settings_service.get_rules_text()
    await message.answer(rules_text)


@router.callback_query(F.data == "guide")
async def on_guide_callback(callback: CallbackQuery, settings_service: SettingsService) -> None:
    if callback.message is None:
        return
    await callback.answer()
    rules_text = await settings_service.get_rules_text()
    await callback.message.answer(rules_text)
