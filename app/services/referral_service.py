from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from app.database.models.user import User
from app.repositories.user_repository import UserRepository


@dataclass(slots=True)
class ReferralResult:
    """Outcome of processing a referral qualification."""

    credited: bool
    referrer_id: int | None
    status: str
    invited_user_name: str
    restored_points: int = 0


class ReferralService:
    """Handles referral qualification, idempotent crediting, and anti-cheat rules."""

    def __init__(self, user_repo: UserRepository) -> None:
        self.user_repo = user_repo

    async def qualify_and_credit(self, invited_user: User) -> ReferralResult:
        """Atomically verify eligibility and credit +1 point to the referrer.

        Must be called within an active database transaction after the invited
        user has passed channel subscription and phone registration.
        """
        if invited_user.referred_by is None:
            return ReferralResult(
                credited=False,
                referrer_id=None,
                status="no_referrer",
                invited_user_name=invited_user.full_name,
            )

        if invited_user.referred_by == invited_user.id:
            return ReferralResult(
                credited=False,
                referrer_id=None,
                status="self_referral",
                invited_user_name=invited_user.full_name,
            )

        # Lock invited_user row first to serialize concurrent qualification attempts
        locked_invited = await self.user_repo.get_by_id(
            invited_user.id, for_update=True
        )
        if locked_invited is not None:
            invited_user = locked_invited

        if invited_user.referral_counted:
            return ReferralResult(
                credited=False,
                referrer_id=invited_user.referred_by,
                status="already_counted",
                invited_user_name=invited_user.full_name,
            )

        existing_event = await self.user_repo.get_referral_event_by_invited(invited_user.id)
        if existing_event is not None:
            invited_user.referral_counted = True
            await self.user_repo.session.flush()
            return ReferralResult(
                credited=False,
                referrer_id=existing_event.referrer_id,
                status="duplicate_event",
                invited_user_name=invited_user.full_name,
            )

        now = datetime.now(timezone.utc)

        if invited_user.is_banned:
            await self.user_repo.create_referral_event(
                referrer_id=invited_user.referred_by,
                invited_user_id=invited_user.id,
                status="rejected_banned_invited",
                qualified_at=now,
            )
            invited_user.referral_counted = True
            await self.user_repo.session.flush()
            return ReferralResult(
                credited=False,
                referrer_id=invited_user.referred_by,
                status="rejected_banned_invited",
                invited_user_name=invited_user.full_name,
            )

        referrer = await self.user_repo.get_by_id(
            invited_user.referred_by, for_update=True
        )
        if referrer is None:
            invited_user.referral_counted = True
            await self.user_repo.session.flush()
            return ReferralResult(
                credited=False,
                referrer_id=None,
                status="missing_referrer",
                invited_user_name=invited_user.full_name,
            )

        if referrer.is_banned:
            await self.user_repo.create_referral_event(
                referrer_id=referrer.id,
                invited_user_id=invited_user.id,
                status="rejected_banned_referrer",
                qualified_at=now,
            )
            invited_user.referral_counted = True
            await self.user_repo.session.flush()
            return ReferralResult(
                credited=False,
                referrer_id=referrer.id,
                status="rejected_banned_referrer",
                invited_user_name=invited_user.full_name,
            )

        await self.user_repo.create_referral_event(
            referrer_id=referrer.id,
            invited_user_id=invited_user.id,
            status="credited",
            qualified_at=now,
        )
        referrer.referral_count += 1
        invited_user.referral_counted = True
        await self.user_repo.session.flush()

        return ReferralResult(
            credited=True,
            referrer_id=referrer.id,
            status="credited",
            invited_user_name=invited_user.full_name,
        )
