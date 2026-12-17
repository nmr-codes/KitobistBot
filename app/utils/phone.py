from __future__ import annotations

import re

from app.exceptions import InvalidPhoneNumberError

# Valid Uzbek operator & regional codes (mobile + fixed)
_UZ_PREFIXES = (
    "20",
    "33",
    "50",
    "55",
    "61",
    "62",
    "65",
    "66",
    "67",
    "69",
    "70",
    "71",
    "72",
    "73",
    "74",
    "75",
    "76",
    "77",
    "78",
    "79",
    "88",
    "90",
    "91",
    "93",
    "94",
    "95",
    "97",
    "98",
    "99",
)
_UZ_PHONE_RE = re.compile(rf"^998(?:{'|'.join(_UZ_PREFIXES)})\d{{7}}$")


def normalize_uz_phone(raw_phone: str) -> str:
    """Normalize and validate an Uzbek phone number to '+998XXXXXXXXX'.

    Accepts:
    - 9-digit local format: 931234567
    - 12-digit international format: 998931234567
    - Formats with spaces, dashes, parentheses, or leading '+'
    """
    if not raw_phone or not isinstance(raw_phone, str):
        raise InvalidPhoneNumberError("Empty phone number")

    cleaned = re.sub(r"[\s\-().+]", "", raw_phone.strip())

    if not cleaned.isdigit():
        raise InvalidPhoneNumberError("Phone number must contain only digits")

    if len(cleaned) == 9:
        cleaned = f"998{cleaned}"
    elif len(cleaned) != 12:
        raise InvalidPhoneNumberError("Phone number must be 9 or 12 digits")

    if not _UZ_PHONE_RE.match(cleaned):
        raise InvalidPhoneNumberError("Invalid Uzbek phone number prefix or format")

    return f"+{cleaned}"
