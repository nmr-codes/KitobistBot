from __future__ import annotations

from datetime import datetime, timezone

from app.database.models.user import User
from app.exceptions import UserNotFoundError, ValidationError
from app.repositories.user_repository import UserRepository
from app.services.referral_service import ReferralResult, ReferralService
from app.services.score_restore_service import restore_legacy_score_if_eligible
from app.utils.phone import normalize_uz_phone
from app.utils.security import parse_start_referrer_id


class UserService:
    """Handles user onboarding, registration, and administrative user management."""

    def __init__(self, user_repo: UserRepository) -> None:
        self.user_repo = user_repo

    async def handle_start(
        self,
        *,
        user_id: int,
        full_name: str,
        username: str | None,
        start_args: str | None = None,
    ) -> User:
        referrer_id = parse_start_referrer_id(start_args, user_id)
        user, _ = await self.user_repo.upsert_on_start(
            user_id=user_id,
            full_name=full_name,
            username=username,
            referred_by=referrer_id,
        )
        return user

    async def get_user(self, user_id: int) -> User | None:
        return await self.user_repo.get_by_id(user_id)

    async def complete_registration(
        self,
        *,
        user_id: int,
        raw_phone: str,
        referral_service: ReferralService,
    ) -> tuple[User, ReferralResult]:
        """Validate phone number, mark user registered, and credit referral once."""
        normalized_phone = normalize_uz_phone(raw_phone)

        user = await self.user_repo.get_by_id(user_id, for_update=True)
        if user is None:
            raise UserNotFoundError(f"User {user_id} not found")

        if user.is_registered:
            return user, ReferralResult(
                credited=False,
                referrer_id=user.referred_by,
                status="already_registered",
                invited_user_name=user.full_name,
            )

        user.phone_number = normalized_phone
        user.registered_at = datetime.now(timezone.utc)
        await self.user_repo.session.flush()

        referral_result = await referral_service.qualify_and_credit(user)
        if not user.is_banned:
            referral_result.restored_points = await restore_legacy_score_if_eligible(
                self.user_repo, user.id
            )
        return user, referral_result

    async def set_ban_status(
        self,
        *,
        admin_id: int,
        target_user_id: int,
        is_banned: bool,
        reason: str = "",
    ) -> User:
        user = await self.user_repo.get_by_id(target_user_id, for_update=True)
        if user is None:
            raise UserNotFoundError(f"User {target_user_id} not found")

        user.is_banned = is_banned
        await self.user_repo.add_audit_log(
            admin_id=admin_id,
            action="ban_user" if is_banned else "unban_user",
            target_user_id=target_user_id,
            details=reason or None,
        )
        await self.user_repo.session.flush()
        return user

    async def adjust_score(
        self,
        *,
        admin_id: int,
        target_user_id: int,
        amount: int,
        reason: str,
    ) -> User:
        if amount == 0:
            raise ValidationError("Score adjustment amount cannot be zero")
        clean_reason = reason.strip()
        if not clean_reason:
            raise ValidationError("Score adjustment reason is required")

        user = await self.user_repo.get_by_id(target_user_id, for_update=True)
        if user is None:
            raise UserNotFoundError(f"User {target_user_id} not found")

        await self.user_repo.add_score_adjustment(
            user_id=target_user_id,
            admin_id=admin_id,
            amount=amount,
            reason=clean_reason,
        )
        reconciled = await self.user_repo.reconcile_user_score(target_user_id)
        await self.user_repo.add_audit_log(
            admin_id=admin_id,
            action="adjust_score",
            target_user_id=target_user_id,
            details=f"amount={amount:+d}; new_score={reconciled}; reason={clean_reason}",
        )
        await self.user_repo.session.flush()
        return user

    async def reconcile_score(self, target_user_id: int) -> int:
        return await self.user_repo.reconcile_user_score(target_user_id)
