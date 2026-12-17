from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery

from app.keyboards.admin import admin_back_keyboard
from app.repositories.user_repository import UserRepository
from app.services.leaderboard_service import LeaderboardService

router = Router(name="admin_statistics")


@router.callback_query(F.data == "admin:stats")
async def cb_admin_stats(
    callback: CallbackQuery,
    user_repo: UserRepository,
) -> None:
    await callback.answer()
    stats = await user_repo.get_stats()
    top_10 = await user_repo.get_leaderboard(limit=10)

    lines = [
        "📊 <b>Bot statistikasi</b>\n",
        f"👥 Jami foydalanuvchilar: <b>{stats['total_users']}</b>",
        f"✅ To'liq ro'yxatdan o'tganlar: <b>{stats['registered_users']}</b>",
        f"🆕 Bugun qo'shilganlar: <b>{stats['new_today']}</b>",
        f"🔗 Jami hisoblangan referallar: <b>{stats['total_referrals']}</b>\n",
        "🏆 <b>TOP-10 ishtirokchilar:</b>",
    ]

    if not top_10:
        lines.append("Hozircha ishtirokchilar yo'q.")
    else:
        for idx, participant in enumerate(top_10, start=1):
            lines.append(LeaderboardService.format_entry(idx, participant))

    if callback.message is not None:
        await callback.message.edit_text(
            "\n".join(lines),
            reply_markup=admin_back_keyboard("admin:dashboard"),
        )
