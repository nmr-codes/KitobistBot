from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timezone

from aiogram import Bot
from aiogram.exceptions import (
    TelegramAPIError,
    TelegramBadRequest,
    TelegramForbiddenError,
    TelegramRetryAfter,
)
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.database.models.broadcast import BroadcastLog
from app.repositories.user_repository import UserRepository

logger = logging.getLogger(__name__)


@dataclass(slots=True)
class BroadcastReport:
    total: int
    sent: int
    blocked: int
    failed: int


class BroadcastService:
    """Rate-limited broadcast engine with FloodWait and error handling."""

    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        rate_limit_per_sec: int = 25,
    ) -> None:
        self.session_factory = session_factory
        self.delay_seconds = 1.0 / max(1, min(rate_limit_per_sec, 30))

    async def send_broadcast(
        self,
        *,
        bot: Bot,
        admin_id: int,
        from_chat_id: int,
        message_id: int,
        content_type: str,
        as_forward: bool = False,
    ) -> BroadcastReport:
        """Broadcast a message to all users in the database."""
        async with self.session_factory() as session:
            user_repo = UserRepository(session)
            user_ids = await user_repo.get_all_user_ids()
            log = BroadcastLog(
                admin_id=admin_id,
                content_type=content_type,
                total_recipients=len(user_ids),
                status="running",
            )
            session.add(log)
            await session.commit()
            log_id = log.id

        sent = 0
        blocked = 0
        failed = 0

        for target_id in user_ids:
            success, status = await self._send_single(
                bot=bot,
                target_id=target_id,
                from_chat_id=from_chat_id,
                message_id=message_id,
                as_forward=as_forward,
            )
            if success:
                sent += 1
            elif status == "blocked":
                blocked += 1
            else:
                failed += 1

            await asyncio.sleep(self.delay_seconds)

        async with self.session_factory() as session:
            async with session.begin():
                db_log = await session.get(BroadcastLog, log_id)
                if db_log is not None:
                    db_log.sent_count = sent
                    db_log.blocked_count = blocked
                    db_log.failed_count = failed
                    db_log.status = "completed"
                    db_log.completed_at = datetime.now(timezone.utc)

        return BroadcastReport(
            total=len(user_ids),
            sent=sent,
            blocked=blocked,
            failed=failed,
        )

    async def _send_single(
        self,
        *,
        bot: Bot,
        target_id: int,
        from_chat_id: int,
        message_id: int,
        as_forward: bool,
    ) -> tuple[bool, str]:
        for attempt in range(2):
            try:
                if as_forward:
                    await bot.forward_message(
                        chat_id=target_id,
                        from_chat_id=from_chat_id,
                        message_id=message_id,
                    )
                else:
                    await bot.copy_message(
                        chat_id=target_id,
                        from_chat_id=from_chat_id,
                        message_id=message_id,
                    )
                return True, "sent"
            except TelegramRetryAfter as exc:
                if attempt == 0:
                    await asyncio.sleep(exc.retry_after + 0.5)
                    continue
                logger.warning("FloodWait persisted for user %s: %s", target_id, exc)
                return False, "failed"
            except TelegramForbiddenError:
                return False, "blocked"
            except TelegramBadRequest as exc:
                msg = str(exc).lower()
                if "chat not found" in msg or "deactivated" in msg:
                    return False, "blocked"
                logger.warning("Broadcast bad request for user %s: %s", target_id, exc)
                return False, "failed"
            except TelegramAPIError as exc:
                logger.warning("Broadcast API error for user %s: %s", target_id, exc)
                return False, "failed"
        return False, "failed"
