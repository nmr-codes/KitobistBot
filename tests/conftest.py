from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any

import pytest

from app.database.models.admin_audit_log import AdminAuditLog
from app.database.models.channel import Channel
from app.database.models.referral_event import ReferralEvent
from app.database.models.score_adjustment import ScoreAdjustment
from app.database.models.user import User


class FakeSession:
    """Minimal async session stub supporting flush and lock simulation."""

    def __init__(self) -> None:
        self.added: list[Any] = []
        self._lock = asyncio.Lock()

    def add(self, obj: Any) -> None:
        self.added.append(obj)

    async def flush(self) -> None:
        return None


class InMemoryUserRepository:
    """In-memory UserRepository test double enforcing DB constraints."""

    def __init__(self) -> None:
        self.session = FakeSession()
        self.users: dict[int, User] = {}
        self.referral_events: dict[int, ReferralEvent] = {}  # keyed by invited_user_id
        self.score_adjustments: list[ScoreAdjustment] = []
        self.audit_logs: list[AdminAuditLog] = []
        self._user_locks: dict[int, asyncio.Lock] = {}

    def _lock_for(self, user_id: int) -> asyncio.Lock:
        if user_id not in self._user_locks:
            self._user_locks[user_id] = asyncio.Lock()
        return self._user_locks[user_id]

    async def get_by_id(self, user_id: int, *, for_update: bool = False) -> User | None:
        if for_update:
            await asyncio.sleep(0)
        return self.users.get(user_id)

    async def upsert_on_start(
        self,
        *,
        user_id: int,
        full_name: str,
        username: str | None,
        referred_by: int | None = None,
    ) -> tuple[User, bool]:
        existing = self.users.get(user_id)
        if existing is not None:
            existing.full_name = full_name
            existing.username = username
            return existing, False

        valid_referrer_id = None
        if referred_by is not None and referred_by != user_id and referred_by in self.users:
            valid_referrer_id = referred_by

        user = User(
            id=user_id,
            full_name=full_name,
            username=username,
            referred_by=valid_referrer_id,
            referral_counted=False,
            referral_count=0,
            is_banned=False,
            created_at=datetime.now(timezone.utc),
            registered_at=None,
        )
        self.users[user_id] = user
        return user, True

    async def get_leaderboard(self, limit: int = 20) -> list[User]:
        eligible = [
            u
            for u in self.users.values()
            if not u.is_banned and u.registered_at is not None
        ]
        eligible.sort(key=lambda u: (-u.referral_count, u.registered_at))
        return eligible[:limit]

    async def get_referral_event_by_invited(
        self, invited_user_id: int
    ) -> ReferralEvent | None:
        return self.referral_events.get(invited_user_id)

    async def create_referral_event(
        self,
        *,
        referrer_id: int,
        invited_user_id: int,
        status: str,
        qualified_at: datetime | None,
    ) -> ReferralEvent:
        if invited_user_id in self.referral_events:
            raise ValueError("Duplicate invited_user_id in referral_events")
        event = ReferralEvent(
            id=len(self.referral_events) + 1,
            referrer_id=referrer_id,
            invited_user_id=invited_user_id,
            status=status,
            qualified_at=qualified_at,
            created_at=datetime.now(timezone.utc),
        )
        self.referral_events[invited_user_id] = event
        return event

    async def compute_reconciled_score(self, user_id: int) -> int:
        credited = sum(
            1
            for ev in self.referral_events.values()
            if ev.referrer_id == user_id and ev.status == "credited"
        )
        adj = sum(a.amount for a in self.score_adjustments if a.user_id == user_id)
        return max(0, credited + adj)

    async def reconcile_user_score(self, user_id: int) -> int:
        user = self.users.get(user_id)
        if user is None:
            return 0
        score = await self.compute_reconciled_score(user_id)
        user.referral_count = score
        return score

    async def add_score_adjustment(
        self,
        *,
        user_id: int,
        admin_id: int,
        amount: int,
        reason: str,
    ) -> ScoreAdjustment:
        adj = ScoreAdjustment(
            id=len(self.score_adjustments) + 1,
            user_id=user_id,
            admin_id=admin_id,
            amount=amount,
            reason=reason,
            created_at=datetime.now(timezone.utc),
        )
        self.score_adjustments.append(adj)
        return adj

    async def get_score_adjustments(
        self, user_id: int, limit: int = 20
    ) -> list[ScoreAdjustment]:
        items = [a for a in self.score_adjustments if a.user_id == user_id]
        items.sort(key=lambda a: a.created_at, reverse=True)
        return items[:limit]

    async def has_score_adjustment_with_reason(self, *, user_id: int, reason: str) -> bool:
        return any(
            a.user_id == user_id and a.reason == reason for a in self.score_adjustments
        )

    async def add_audit_log(
        self,
        *,
        admin_id: int,
        action: str,
        target_user_id: int | None = None,
        details: str | None = None,
    ) -> AdminAuditLog:
        log = AdminAuditLog(
            id=len(self.audit_logs) + 1,
            admin_id=admin_id,
            action=action,
            target_user_id=target_user_id,
            details=details,
            created_at=datetime.now(timezone.utc),
        )
        self.audit_logs.append(log)
        return log


class InMemoryChannelRepository:
    """In-memory ChannelRepository test double."""

    def __init__(self, channels: list[Channel] | None = None) -> None:
        self.channels: list[Channel] = channels or []
        self._next_id = len(self.channels) + 1

    async def get_active_channels(self) -> list[Channel]:
        return [c for c in self.channels if c.is_active]

    async def get_all_channels(self) -> list[Channel]:
        return list(self.channels)

    async def get_by_id(self, id_: int) -> Channel | None:
        return next((c for c in self.channels if c.id == id_), None)

    async def get_by_channel_id(self, channel_id: int) -> Channel | None:
        return next((c for c in self.channels if c.channel_id == channel_id), None)

    async def create_channel(
        self, *, channel_id: int, title: str, invite_link: str
    ) -> Channel:
        ch = Channel(
            id=self._next_id,
            channel_id=channel_id,
            title=title,
            invite_link=invite_link,
            is_active=True,
        )
        self._next_id += 1
        self.channels.append(ch)
        return ch

    async def delete_channel(self, id_: int) -> bool:
        before = len(self.channels)
        self.channels = [c for c in self.channels if c.id != id_]
        return len(self.channels) < before


@pytest.fixture
def user_repo() -> InMemoryUserRepository:
    return InMemoryUserRepository()
