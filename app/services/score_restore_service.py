from __future__ import annotations

from app.repositories.user_repository import UserRepository

LEGACY_RESTORE_REASON = "legacy_bot_score_restore"

# Scores from the previous bot to restore once a matching user completes onboarding.
LEGACY_RESTORE_SCORES: dict[int, int] = {
    8593329995: 80,
    7523573793: 64,
    6241239361: 63,
    2023546585: 34,
    7144826314: 30,
    8412107465: 29,
    7226561362: 28,
    8952377599: 24,
    8951933659: 11,
    7872701430: 10,
    8012868371: 10,
    6463183506: 9,
    8638363696: 9,
    8520313480: 8,
    7553964166: 8,
    8516992395: 6,
    8357101230: 6,
    8147563619: 6,
    8920659922: 5,
    8616921651: 5,
    9299300270: 5,
    8267723104: 5,
    8498837906: 4,
    7950329396: 4,
    8359227916: 4,
}


async def restore_legacy_score_if_eligible(
    user_repo: UserRepository,
    user_id: int,
) -> int:
    """Restore points from the previous bot once after onboarding completes.

    Returns the number of restored points, or 0 if not eligible / already restored.
    """
    points = LEGACY_RESTORE_SCORES.get(user_id, 0)
    if points <= 0:
        return 0

    already_restored = await user_repo.has_score_adjustment_with_reason(
        user_id=user_id,
        reason=LEGACY_RESTORE_REASON,
    )
    if already_restored:
        return 0

    await user_repo.add_score_adjustment(
        user_id=user_id,
        admin_id=0,
        amount=points,
        reason=LEGACY_RESTORE_REASON,
    )
    await user_repo.reconcile_user_score(user_id)
    return points
