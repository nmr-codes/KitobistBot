from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.database.models.channel import Channel


def subscription_keyboard(channels: list[Channel]) -> InlineKeyboardMarkup:
    """Inline keyboard with mandatory channel links and subscription check button."""
    rows: list[list[InlineKeyboardButton]] = [
        [InlineKeyboardButton(text=f"📢 {ch.title}", url=ch.invite_link)]
        for ch in channels
    ]
    rows.append(
        [
            InlineKeyboardButton(
                text="✅ Obunani tekshirish",
                callback_data="check_subscription",
            )
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def quick_actions_keyboard() -> InlineKeyboardMarkup:
    """Inline quick-action buttons shown after registration."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🔗 Mening shaxsiy linkim",
                    callback_data="my_link",
                )
            ],
            [
                InlineKeyboardButton(
                    text="📄 Mening hisobim",
                    callback_data="my_account",
                )
            ],
            [
                InlineKeyboardButton(
                    text="📚 Qo'llanma",
                    callback_data="guide",
                )
            ],
        ]
    )


def share_referral_keyboard(share_url: str) -> InlineKeyboardMarkup:
    """Inline share button for personal referral post."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="🚀 Do'stlarga ulashish", url=share_url)]
        ]
    )
