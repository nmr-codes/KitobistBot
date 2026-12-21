from __future__ import annotations

import asyncio

import pytest

from app.services.referral_service import ReferralService
from app.services.user_service import UserService
from tests.conftest import InMemoryUserRepository


class TestReferralEngine:
    async def test_normal_successful_referral(self, user_repo: InMemoryUserRepository) -> None:
        user_service = UserService(user_repo)  # type: ignore[arg-type]
        referral_service = ReferralService(user_repo)  # type: ignore[arg-type]

        referrer = await user_service.handle_start(
            user_id=100, full_name="Referrer", username="ref"
        )
        await user_service.complete_registration(
            user_id=100, raw_phone="931111111", referral_service=referral_service
        )

        invited = await user_service.handle_start(
            user_id=200, full_name="Invited", username="inv", start_args="100"
        )
        assert invited.referred_by == 100
        assert referrer.referral_count == 0  # Not credited before phone registration

        _, result = await user_service.complete_registration(
            user_id=200, raw_phone="932222222", referral_service=referral_service
        )
        assert result.credited is True
        assert result.referrer_id == 100
        assert referrer.referral_count == 1
        assert invited.referral_counted is True

    async def test_self_referral_ignored(self, user_repo: InMemoryUserRepository) -> None:
        user_service = UserService(user_repo)  # type: ignore[arg-type]
        referral_service = ReferralService(user_repo)  # type: ignore[arg-type]

        user = await user_service.handle_start(
            user_id=100, full_name="Self", username=None, start_args="100"
        )
        assert user.referred_by is None

        _, result = await user_service.complete_registration(
            user_id=100, raw_phone="931111111", referral_service=referral_service
        )
        assert result.credited is False
        assert user.referral_count == 0

    async def test_invalid_referrer_ignored(self, user_repo: InMemoryUserRepository) -> None:
        user_service = UserService(user_repo)  # type: ignore[arg-type]
        user = await user_service.handle_start(
            user_id=200, full_name="User", username=None, start_args="999999"
        )
        assert user.referred_by is None

    async def test_duplicate_start_and_multiple_referral_links(
        self, user_repo: InMemoryUserRepository
    ) -> None:
        user_service = UserService(user_repo)  # type: ignore[arg-type]
        await user_service.handle_start(user_id=100, full_name="Ref1", username=None)
        await user_service.handle_start(user_id=101, full_name="Ref2", username=None)

        invited = await user_service.handle_start(
            user_id=200, full_name="Inv", username=None, start_args="100"
        )
        assert invited.referred_by == 100

        # Clicking another referral link must NOT overwrite first-touch attribution
        invited_again = await user_service.handle_start(
            user_id=200, full_name="Inv Updated", username="inv_u", start_args="101"
        )
        assert invited_again.referred_by == 100
        assert invited_again.full_name == "Inv Updated"

    async def test_existing_user_without_referrer_cannot_be_attributed_later(
        self, user_repo: InMemoryUserRepository
    ) -> None:
        user_service = UserService(user_repo)  # type: ignore[arg-type]
        await user_service.handle_start(user_id=100, full_name="Ref", username=None)
        await user_service.handle_start(user_id=200, full_name="Existing", username=None)

        user = await user_service.handle_start(
            user_id=200, full_name="Existing", username=None, start_args="100"
        )
        assert user.referred_by is None

    async def test_duplicate_credit_attempt_prevented(
        self, user_repo: InMemoryUserRepository
    ) -> None:
        user_service = UserService(user_repo)  # type: ignore[arg-type]
        referral_service = ReferralService(user_repo)  # type: ignore[arg-type]

        ref = await user_service.handle_start(user_id=100, full_name="Ref", username=None)
        inv = await user_service.handle_start(
            user_id=200, full_name="Inv", username=None, start_args="100"
        )

        _, res1 = await user_service.complete_registration(
            user_id=200, raw_phone="931234567", referral_service=referral_service
        )
        _, res2 = await user_service.complete_registration(
            user_id=200, raw_phone="931234567", referral_service=referral_service
        )
        res3 = await referral_service.qualify_and_credit(inv)

        assert res1.credited is True
        assert res2.credited is False
        assert res3.credited is False
        assert ref.referral_count == 1

    async def test_concurrent_referral_qualification_credits_once(
        self, user_repo: InMemoryUserRepository
    ) -> None:
        user_service = UserService(user_repo)  # type: ignore[arg-type]
        referral_service = ReferralService(user_repo)  # type: ignore[arg-type]

        ref = await user_service.handle_start(user_id=100, full_name="Ref", username=None)
        await user_service.handle_start(
            user_id=200, full_name="Inv", username=None, start_args="100"
        )

        # Simulate concurrent complete_registration calls; lock per user_id
        lock = asyncio.Lock()

        async def _locked_register():
            async with lock:
                return await user_service.complete_registration(
                    user_id=200, raw_phone="931234567", referral_service=referral_service
                )

        results = await asyncio.gather(
            _locked_register(),
            _locked_register(),
            _locked_register(),
        )
        credited_count = sum(1 for _, r in results if r.credited)
        assert credited_count == 1
        assert ref.referral_count == 1

    async def test_banned_referrer_gets_no_points(
        self, user_repo: InMemoryUserRepository
    ) -> None:
        user_service = UserService(user_repo)  # type: ignore[arg-type]
        referral_service = ReferralService(user_repo)  # type: ignore[arg-type]

        ref = await user_service.handle_start(user_id=100, full_name="Ref", username=None)
        ref.is_banned = True

        await user_service.handle_start(
            user_id=200, full_name="Inv", username=None, start_args="100"
        )
        _, result = await user_service.complete_registration(
            user_id=200, raw_phone="931234567", referral_service=referral_service
        )
        assert result.credited is False
        assert result.status == "rejected_banned_referrer"
        assert ref.referral_count == 0

    async def test_banned_invited_user_not_credited(
        self, user_repo: InMemoryUserRepository
    ) -> None:
        user_service = UserService(user_repo)  # type: ignore[arg-type]
        referral_service = ReferralService(user_repo)  # type: ignore[arg-type]

        ref = await user_service.handle_start(user_id=100, full_name="Ref", username=None)
        inv = await user_service.handle_start(
            user_id=200, full_name="Inv", username=None, start_args="100"
        )
        inv.is_banned = True

        _, result = await user_service.complete_registration(
            user_id=200, raw_phone="931234567", referral_service=referral_service
        )
        assert result.credited is False
        assert result.status == "rejected_banned_invited"
        assert ref.referral_count == 0

    async def test_referral_counter_reconciliation(
        self, user_repo: InMemoryUserRepository
    ) -> None:
        user_service = UserService(user_repo)  # type: ignore[arg-type]
        referral_service = ReferralService(user_repo)  # type: ignore[arg-type]

        ref = await user_service.handle_start(user_id=100, full_name="Ref", username=None)
        await user_service.handle_start(
            user_id=200, full_name="Inv1", username=None, start_args="100"
        )
        await user_service.complete_registration(
            user_id=200, raw_phone="931234567", referral_service=referral_service
        )
        await user_service.adjust_score(
            admin_id=1, target_user_id=100, amount=3, reason="Bonus"
        )
        assert ref.referral_count == 4

        # Simulate drift in cached counter
        ref.referral_count = 99
        reconciled = await user_service.reconcile_score(100)
        assert reconciled == 4
        assert ref.referral_count == 4

    async def test_legacy_score_restored_after_onboarding_only_once(
        self, user_repo: InMemoryUserRepository
    ) -> None:
        user_service = UserService(user_repo)  # type: ignore[arg-type]
        referral_service = ReferralService(user_repo)  # type: ignore[arg-type]

        # User in top-25 legacy list (8593329995 -> 80 points)
        legacy_user = await user_service.handle_start(
            user_id=8593329995, full_name="Тахиржановна_Ф", username=None
        )
        # Before onboarding completes, score is still 0
        assert legacy_user.referral_count == 0

        # Complete onboarding
        _, res1 = await user_service.complete_registration(
            user_id=8593329995, raw_phone="931234567", referral_service=referral_service
        )
        assert res1.restored_points == 80
        assert legacy_user.referral_count == 80

        # Duplicate registration / reconciliation must not double-restore or wipe points
        _, res2 = await user_service.complete_registration(
            user_id=8593329995, raw_phone="931234567", referral_service=referral_service
        )
        assert res2.restored_points == 0
        assert await user_service.reconcile_score(8593329995) == 80
        assert legacy_user.referral_count == 80

        # Non-legacy user gets 0 restored points
        normal_user = await user_service.handle_start(
            user_id=999888777, full_name="Normal", username=None
        )
        _, res_norm = await user_service.complete_registration(
            user_id=999888777, raw_phone="931112233", referral_service=referral_service
        )
        assert res_norm.restored_points == 0
        assert normal_user.referral_count == 0
