from __future__ import annotations

from aiogram import F, Router
from aiogram.types import Message

from app.keyboards import BTN_PRIZES
from app.services.settings_service import SettingsService

router = Router(name="user_prizes")


@router.message(F.text == BTN_PRIZES)
async def on_prizes(message: Message, settings_service: SettingsService) -> None:
    prizes = await settings_service.get_prizes_content()
    if prizes.media_id and prizes.media_type == "photo":
        await message.answer_photo(photo=prizes.media_id, caption=prizes.caption)
    elif prizes.media_id and prizes.media_type == "video":
        await message.answer_video(video=prizes.media_id, caption=prizes.caption)
    else:
        await message.answer(prizes.caption)
