from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.database.models.user import User
from app.services.leaderboard_service import LeaderboardService
from tests.conftest import InMemoryUserRepository


class TestLeaderboard:
    async def test_sorting_tie_breaking_ban_exclusion_and_top20_limit(
        self, user_repo: InMemoryUserRepository
    ) -> None:
        base_time = datetime(2026, 12, 1, 10, 0, tzinfo=timezone.utc)

        # Create 25 registered users + 1 banned high-score user + 1 unregistered user
        for i in range(1, 26):
            user_repo.users[i] = User(
                id=i,
                full_name=f"User {i}",
                username=f"user{i}" if i % 2 == 0 else None,
                phone_number=f"+9989000000{i:02d}",
                referral_count=25 - i if i > 2 else 24,  # User 1 and User 2 tie at 24
                is_banned=False,
                created_at=base_time,
                registered_at=base_time + timedelta(minutes=i),
            )

        # Banned user with highest score should be excluded
        user_repo.users[999] = User(
            id=999,
            full_name="Cheater",
            username="cheater",
            phone_number="+998909999999",
            referral_count=999,
            is_banned=True,
            created_at=base_time,
            registered_at=base_time,
        )

        # HTML-unsafe name test
        user_repo.users[1].full_name = "<script>Ali & Vali</script>"

        service = LeaderboardService(user_repo)  # type: ignore[arg-type]
        text = await service.build_leaderboard_text(requesting_user_id=5)

        assert "Cheater" not in text
        assert "&lt;script&gt;Ali &amp; Vali&lt;/script&gt;" in text
        assert "🥇 &lt;script&gt;Ali &amp; Vali&lt;/script&gt; — 24 ta taklif" in text
        assert "🥈 User 2 (@user2) — 24 ta taklif" in text
        assert "20. User 20 (@user20) — 5 ta taklif" in text
        assert "21." not in text
        assert "⭐ <b>Sizning ko'rsatkichingiz: 20 ta taklif</b>" in text
