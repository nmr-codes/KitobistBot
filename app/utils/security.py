from __future__ import annotations

from typing import Iterable


def is_admin(user_id: int | None, admin_ids: Iterable[int]) -> bool:
    """Server-side check for administrator privileges."""
    if user_id is None:
        return False
    return user_id in set(admin_ids)


def parse_start_referrer_id(start_args: str | None, current_user_id: int) -> int | None:
    """Parse and validate a /start deep-link referrer ID.

    Returns None for empty, non-numeric, negative, zero, or self-referral payloads.
    """
    if not start_args:
        return None
    raw = start_args.strip()
    if not raw.isdigit():
        return None
    referrer_id = int(raw)
    if referrer_id <= 0 or referrer_id == current_user_id:
        return None
    return referrer_id
