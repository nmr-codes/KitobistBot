from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.admin_audit_log import AdminAuditLog
from app.database.models.referral_event import ReferralEvent
from app.database.models.score_adjustment import ScoreAdjustment
from app.database.models.user import User


class UserRepository:
    """Data-access layer for users, referrals, and audit records."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_id(self, user_id: int, *, for_update: bool = False) -> User | None:
        stmt = select(User).where(User.id == user_id)
        if for_update:
            stmt = stmt.with_for_update()
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def upsert_on_start(
        self,
        *,
        user_id: int,
        full_name: str,
        username: str | None,
        referred_by: int | None = None,
    ) -> tuple[User, bool]:
        """Create user on first /start or update profile on subsequent visits.

        First-touch attribution: `referred_by` is only set on initial insert and
        never overwritten on conflict.
        Returns (user, created).
        """
        existing = await self.get_by_id(user_id)
        if existing is not None:
            existing.full_name = full_name
            existing.username = username
            await self.session.flush()
            return existing, False

        valid_referrer_id: int | None = None
        if referred_by is not None and referred_by != user_id:
            referrer = await self.get_by_id(referred_by)
            if referrer is not None:
                valid_referrer_id = referrer.id

        stmt = (
            pg_insert(User)
            .values(
                id=user_id,
                full_name=full_name,
                username=username,
                referred_by=valid_referrer_id,
            )
            .on_conflict_do_update(
                index_elements=[User.id],
                set_={
                    "full_name": full_name,
                    "username": username,
                },
            )
        )
        await self.session.execute(stmt)
        user = await self.get_by_id(user_id)
        assert user is not None
        return user, True

    async def get_leaderboard(self, limit: int = 20) -> list[User]:
        stmt = (
            select(User)
            .where(User.is_banned.is_(False), User.registered_at.is_not(None))
            .order_by(User.referral_count.desc(), User.registered_at.asc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_users_for_export(
        self, *, limit: int | None = None, only_registered: bool = False
    ) -> list[User]:
        stmt = select(User)
        if only_registered:
            stmt = stmt.where(User.registered_at.is_not(None), User.is_banned.is_(False))
        stmt = stmt.order_by(User.referral_count.desc(), User.registered_at.asc(), User.id.asc())
        if limit is not None:
            stmt = stmt.limit(limit)
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_invited_users(self, referrer_id: int) -> list[User]:
        stmt = (
            select(User)
            .where(User.referred_by == referrer_id)
            .order_by(User.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_all_user_ids(self) -> list[int]:
        stmt = select(User.id).order_by(User.id.asc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_stats(self) -> dict[str, int]:
        today_start = datetime.now(timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        )

        total_users = (
            await self.session.execute(select(func.count(User.id)))
        ).scalar_one()
        registered_users = (
            await self.session.execute(
                select(func.count(User.id)).where(User.registered_at.is_not(None))
            )
        ).scalar_one()
        new_today = (
            await self.session.execute(
                select(func.count(User.id)).where(User.created_at >= today_start)
            )
        ).scalar_one()
        total_referrals = (
            await self.session.execute(
                select(func.count(ReferralEvent.id)).where(ReferralEvent.status == "credited")
            )
        ).scalar_one()

        return {
            "total_users": int(total_users or 0),
            "registered_users": int(registered_users or 0),
            "new_today": int(new_today or 0),
            "total_referrals": int(total_referrals or 0),
        }

    async def get_referral_event_by_invited(self, invited_user_id: int) -> ReferralEvent | None:
        stmt = select(ReferralEvent).where(ReferralEvent.invited_user_id == invited_user_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_referral_event(
        self,
        *,
        referrer_id: int,
        invited_user_id: int,
        status: str,
        qualified_at: datetime | None,
    ) -> ReferralEvent:
        event = ReferralEvent(
            referrer_id=referrer_id,
            invited_user_id=invited_user_id,
            status=status,
            qualified_at=qualified_at,
        )
        self.session.add(event)
        await self.session.flush()
        return event

    async def compute_reconciled_score(self, user_id: int) -> int:
        """Compute authoritative score from referral_events + score_adjustments."""
        credited_count = (
            await self.session.execute(
                select(func.count(ReferralEvent.id)).where(
                    ReferralEvent.referrer_id == user_id,
                    ReferralEvent.status == "credited",
                )
            )
        ).scalar_one()

        adjustment_sum = (
            await self.session.execute(
                select(func.coalesce(func.sum(ScoreAdjustment.amount), 0)).where(
                    ScoreAdjustment.user_id == user_id
                )
            )
        ).scalar_one()

        return max(0, int(credited_count or 0) + int(adjustment_sum or 0))

    async def reconcile_user_score(self, user_id: int) -> int:
        user = await self.get_by_id(user_id, for_update=True)
        if user is None:
            return 0
        authoritative = await self.compute_reconciled_score(user_id)
        user.referral_count = authoritative
        await self.session.flush()
        return authoritative

    async def add_score_adjustment(
        self,
        *,
        user_id: int,
        admin_id: int,
        amount: int,
        reason: str,
    ) -> ScoreAdjustment:
        adjustment = ScoreAdjustment(
            user_id=user_id,
            admin_id=admin_id,
            amount=amount,
            reason=reason,
        )
        self.session.add(adjustment)
        await self.session.flush()
        return adjustment

    async def get_score_adjustments(self, user_id: int, limit: int = 20) -> list[ScoreAdjustment]:
        stmt = (
            select(ScoreAdjustment)
            .where(ScoreAdjustment.user_id == user_id)
            .order_by(ScoreAdjustment.created_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def has_score_adjustment_with_reason(self, *, user_id: int, reason: str) -> bool:
        stmt = select(ScoreAdjustment.id).where(
            ScoreAdjustment.user_id == user_id,
            ScoreAdjustment.reason == reason,
        ).limit(1)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none() is not None

    async def add_audit_log(
        self,
        *,
        admin_id: int,
        action: str,
        target_user_id: int | None = None,
        details: str | None = None,
    ) -> AdminAuditLog:
        log = AdminAuditLog(
            admin_id=admin_id,
            action=action,
            target_user_id=target_user_id,
            details=details,
        )
        self.session.add(log)
        await self.session.flush()
        return log
