from __future__ import annotations

from aiogram.types import KeyboardButton, ReplyKeyboardMarkup

BTN_MY_LINK = "🔗 Mening shaxsiy linkim"
BTN_PRIZES = "🎁 Sovg'alar"
BTN_MY_ACCOUNT = "📄 Mening hisobim"
BTN_RULES = "💡 Shartlar"
BTN_LEADERBOARD = "📊 Reyting"
BTN_SHARE_PHONE = "📲 Raqamni ulashish"


def phone_request_keyboard() -> ReplyKeyboardMarkup:
    """Reply keyboard prompting the user to share their Telegram contact."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=BTN_SHARE_PHONE, request_contact=True)]],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    """Persistent Main Menu reply keyboard for registered participants."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_MY_LINK)],
            [KeyboardButton(text=BTN_PRIZES), KeyboardButton(text=BTN_MY_ACCOUNT)],
            [KeyboardButton(text=BTN_RULES), KeyboardButton(text=BTN_LEADERBOARD)],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )
