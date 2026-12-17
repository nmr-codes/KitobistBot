from __future__ import annotations

import csv
import io

from openpyxl import Workbook

from app.database.models.user import User


class ExportService:
    """Generates in-memory Excel (.xlsx) and CSV (.csv) exports."""

    HEADERS = [
        "Telegram ID",
        "Full Name",
        "Username",
        "Phone Number",
        "Referral Count",
        "Registration Date",
    ]

    @staticmethod
    def _user_row(user: User) -> list[str | int]:
        reg_date = (
            user.registered_at.strftime("%Y-%m-%d %H:%M:%S UTC")
            if user.registered_at
            else "Ro'yxatdan o'tmagan"
        )
        return [
            user.id,
            user.full_name,
            f"@{user.username}" if user.username else "",
            user.phone_number or "",
            user.referral_count,
            reg_date,
        ]

    @classmethod
    def to_xlsx(cls, users: list[User], sheet_title: str = "Users") -> io.BytesIO:
        wb = Workbook()
        ws = wb.active
        ws.title = sheet_title[:31]
        ws.append(cls.HEADERS)
        for user in users:
            ws.append(cls._user_row(user))

        buffer = io.BytesIO()
        wb.save(buffer)
        buffer.seek(0)
        return buffer

    @classmethod
    def to_csv(cls, users: list[User]) -> io.BytesIO:
        text_buffer = io.StringIO()
        writer = csv.writer(text_buffer)
        writer.writerow(cls.HEADERS)
        for user in users:
            writer.writerow(cls._user_row(user))

        byte_buffer = io.BytesIO(text_buffer.getvalue().encode("utf-8-sig"))
        byte_buffer.seek(0)
        return byte_buffer
