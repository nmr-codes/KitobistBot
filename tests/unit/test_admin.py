from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import AsyncMock

from aiogram.exceptions import TelegramForbiddenError
from aiogram.methods import CopyMessage

from app.database.models.user import User
from app.services.export_service import ExportService
from app.services.user_service import UserService
from app.utils.security import is_admin, parse_start_referrer_id
from tests.conftest import InMemoryChannelRepository, InMemoryUserRepository


class TestAdminAndSecurity:
    def test_admin_authorization(self) -> None:
        admins = [111, 222]
        assert is_admin(111, admins) is True
        assert is_admin(333, admins) is False
        assert is_admin(None, admins) is False

    def test_settings_parses_multiple_admin_ids(self, monkeypatch) -> None:
        from app.config import Settings

        monkeypatch.setenv("BOT_TOKEN", "123:abc")
        monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@localhost:5432/db")
        monkeypatch.setenv("ADMIN_IDS", "111, 222,333")
        s = Settings(_env_file=None)
        assert s.admin_ids == [111, 222, 333]

        monkeypatch.setenv("ADMIN_IDS", "[444, 555]")
        s2 = Settings(_env_file=None)
        assert s2.admin_ids == [444, 555]

    def test_parse_start_referrer_id(self) -> None:
        assert parse_start_referrer_id("12345", 999) == 12345
        assert parse_start_referrer_id("12345", 12345) is None
        assert parse_start_referrer_id("abc", 999) is None
        assert parse_start_referrer_id("-5", 999) is None
        assert parse_start_referrer_id(None, 999) is None

    async def test_channel_create_and_delete(self) -> None:
        repo = InMemoryChannelRepository()
        ch = await repo.create_channel(
            channel_id=-100123456, title="Kitobist", invite_link="https://t.me/kitobist"
        )
        assert len(await repo.get_active_channels()) == 1
        assert await repo.delete_channel(ch.id) is True
        assert len(await repo.get_active_channels()) == 0

    async def test_score_adjustments_and_audit_history(
        self, user_repo: InMemoryUserRepository
    ) -> None:
        service = UserService(user_repo)  # type: ignore[arg-type]
        await service.handle_start(user_id=500, full_name="Participant", username="part")

        await service.adjust_score(
            admin_id=1, target_user_id=500, amount=5, reason="Contest bonus"
        )
        await service.adjust_score(
            admin_id=1, target_user_id=500, amount=-2, reason="Invalid referral removal"
        )

        user = await service.get_user(500)
        assert user is not None
        assert user.referral_count == 3

        history = await user_repo.get_score_adjustments(500)
        assert len(history) == 2
        assert len(user_repo.audit_logs) == 2

    def test_export_xlsx_and_csv(self) -> None:
        users = [
            User(
                id=1,
                full_name="Ali",
                username="ali",
                phone_number="+998901234567",
                referral_count=5,
                registered_at=datetime(2026, 12, 17, 10, 0, tzinfo=timezone.utc),
            )
        ]
        xlsx_buf = ExportService.to_xlsx(users)
        csv_buf = ExportService.to_csv(users)
        assert len(xlsx_buf.getvalue()) > 0
        csv_text = csv_buf.getvalue().decode("utf-8-sig")
        assert "Telegram ID,Full Name,Username,Phone Number,Referral Count,Registration Date" in csv_text
        assert "1,Ali,@ali,+998901234567,5,2026-12-17 10:00:00 UTC" in csv_text

    async def test_broadcast_single_handles_blocked_user(self) -> None:
        from app.services.broadcast_service import BroadcastService

        service = BroadcastService(session_factory=AsyncMock(), rate_limit_per_sec=25)
        bot = AsyncMock()
        bot.copy_message.side_effect = TelegramForbiddenError(
            method=CopyMessage(chat_id=42, from_chat_id=1, message_id=10),
            message="Forbidden: bot was blocked by the user",
        )
        ok, status = await service._send_single(
            bot=bot, target_id=42, from_chat_id=1, message_id=10, as_forward=False
        )
        assert ok is False
        assert status == "blocked"

    def test_parse_channel_identifier(self) -> None:
        from app.handlers.admin.channels import parse_channel_identifier

        assert parse_channel_identifier("@kitobist") == ("@kitobist", "https://t.me/kitobist")
        assert parse_channel_identifier("https://t.me/kitobist") == (
            "@kitobist",
            "https://t.me/kitobist",
        )
        assert parse_channel_identifier("t.me/yusuf_academy/") == (
            "@yusuf_academy",
            "https://t.me/yusuf_academy",
        )
        assert parse_channel_identifier("-1001234567890") == (-1001234567890, None)
        assert parse_channel_identifier("https://t.me/+AbCdEfG") == (None, None)
        assert parse_channel_identifier("not a channel") == (None, None)

    async def test_verify_bot_is_channel_admin(self) -> None:
        from types import SimpleNamespace
        from aiogram.methods import GetChatMember
        from app.handlers.admin.channels import verify_bot_is_channel_admin

        bot = AsyncMock()
        bot.get_me.return_value = SimpleNamespace(id=999)

        bot.get_chat_member.return_value = SimpleNamespace(status="administrator")
        assert await verify_bot_is_channel_admin(bot, -1001) is True

        bot.get_chat_member.return_value = SimpleNamespace(status="member")
        assert await verify_bot_is_channel_admin(bot, -1001) is False

        bot.get_chat_member.side_effect = TelegramForbiddenError(
            method=GetChatMember(chat_id=-1001, user_id=999),
            message="Forbidden",
        )
        assert await verify_bot_is_channel_admin(bot, -1001) is False
