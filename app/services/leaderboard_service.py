from __future__ import annotations

from app.database.models.user import User
from app.repositories.user_repository import UserRepository
from app.utils.formatting import escape_html

MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}


class LeaderboardService:
    """Formats and retrieves the real-time TOP-20 contest leaderboard."""

    def __init__(self, user_repo: UserRepository) -> None:
        self.user_repo = user_repo

    @staticmethod
    def format_entry(rank: int, user: User) -> str:
        raw_name = user.full_name.strip()
        if len(raw_name) > 40:
            raw_name = raw_name[:39] + "…"
        safe_name = escape_html(raw_name)
        if user.username:
            display = f"{safe_name} (@{escape_html(user.username)})"
        else:
            display = safe_name

        prefix = MEDALS.get(rank, f"{rank}.")
        return f"{prefix} {display} — {user.referral_count} ta taklif"

    async def build_leaderboard_text(self, requesting_user_id: int) -> str:
        top_users = await self.user_repo.get_leaderboard(limit=20)
        requesting_user = await self.user_repo.get_by_id(requesting_user_id)
        user_score = requesting_user.referral_count if requesting_user else 0

        lines = ["📊 <b>Eng ko'p do'stlarini taklif qilgan faollar (TOP-20):</b>\n"]
        if not top_users:
            lines.append("Hozircha ishtirokchilar mavjud emas.")
        else:
            for idx, participant in enumerate(top_users, start=1):
                lines.append(self.format_entry(idx, participant))

        lines.append(f"\n⭐ <b>Sizning ko'rsatkichingiz: {user_score} ta taklif</b>")
        return "\n".join(lines)
