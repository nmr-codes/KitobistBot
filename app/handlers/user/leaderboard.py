from __future__ import annotations

from aiogram import F, Router
from aiogram.types import Message

from app.keyboards import BTN_LEADERBOARD
from app.services.leaderboard_service import LeaderboardService

router = Router(name="user_leaderboard")


@router.message(F.text == BTN_LEADERBOARD)
async def on_leaderboard(
    message: Message,
    leaderboard_service: LeaderboardService,
) -> None:
    if message.from_user is None:
        return
    text = await leaderboard_service.build_leaderboard_text(message.from_user.id)
    await message.answer(text)
