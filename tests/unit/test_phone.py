from __future__ import annotations

import pytest

from app.exceptions import InvalidPhoneNumberError
from app.utils.phone import normalize_uz_phone


class TestPhoneNormalization:
    def test_valid_9_digit_number(self) -> None:
        assert normalize_uz_phone("931234567") == "+998931234567"

    def test_valid_12_digit_number(self) -> None:
        assert normalize_uz_phone("998931234567") == "+998931234567"

    def test_number_with_plus_998(self) -> None:
        assert normalize_uz_phone("+998901234567") == "+998901234567"

    def test_number_with_spaces_and_dashes(self) -> None:
        assert normalize_uz_phone("+998 (93) 123-45-67") == "+998931234567"
        assert normalize_uz_phone("93 123 45 67") == "+998931234567"

    @pytest.mark.parametrize(
        "raw",
        [
            "",
            "12345",
            "93123456",        # 8 digits
            "9989312345678",   # 13 digits
            "123456789",       # invalid prefix 12
            "001234567",       # invalid prefix 00
            "+79991234567",    # non-UZ country code
            "93abc4567",       # non-digits
        ],
    )
    def test_invalid_numbers_raise(self, raw: str) -> None:
        with pytest.raises(InvalidPhoneNumberError):
            normalize_uz_phone(raw)
