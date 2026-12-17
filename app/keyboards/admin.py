from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.database.models.channel import Channel
from app.database.models.user import User


def admin_dashboard_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📊 Statistika", callback_data="admin:stats"),
                InlineKeyboardButton(text="📢 Kanallar", callback_data="admin:channels"),
            ],
            [
                InlineKeyboardButton(text="📨 Xabar yuborish", callback_data="admin:broadcast"),
                InlineKeyboardButton(text="📥 Eksport", callback_data="admin:exports"),
            ],
            [
                InlineKeyboardButton(text="⚙️ Kontent", callback_data="admin:content"),
                InlineKeyboardButton(text="👤 Foydalanuvchilar", callback_data="admin:users"),
            ],
        ]
    )


def admin_back_keyboard(target: str = "admin:dashboard") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="⬅️ Orqaga", callback_data=target)]
        ]
    )


def admin_channels_keyboard(channels: list[Channel]) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    for ch in channels:
        status_icon = "✅" if ch.is_active else "⏸"
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"{status_icon} {ch.title} ({ch.channel_id})",
                    callback_data=f"admin:ch_view:{ch.id}",
                )
            ]
        )
    rows.append([InlineKeyboardButton(text="➕ Kanal qo'shish", callback_data="admin:ch_add")])
    rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="admin:dashboard")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_channel_detail_keyboard(channel: Channel) -> InlineKeyboardMarkup:
    toggle_text = "⏸ Nofaol qilish" if channel.is_active else "✅ Faollashtirish"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✏️ Nomini o'zgartirish",
                    callback_data=f"admin:ch_edit_title:{channel.id}",
                ),
                InlineKeyboardButton(
                    text="🔗 Havolani o'zgartirish",
                    callback_data=f"admin:ch_edit_link:{channel.id}",
                ),
            ],
            [
                InlineKeyboardButton(
                    text=toggle_text,
                    callback_data=f"admin:ch_toggle:{channel.id}",
                ),
                InlineKeyboardButton(
                    text="🗑 O'chirish",
                    callback_data=f"admin:ch_delete:{channel.id}",
                ),
            ],
            [InlineKeyboardButton(text="⬅️ Kanallar", callback_data="admin:channels")],
        ]
    )


def admin_broadcast_confirm_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Yuborishni boshlash", callback_data="admin:bc_confirm"),
                InlineKeyboardButton(text="❌ Bekor qilish", callback_data="admin:bc_cancel"),
            ]
        ]
    )


def admin_exports_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📥 Barcha foydalanuvchilar (.xlsx)", callback_data="admin:exp_all_xlsx"),
            ],
            [
                InlineKeyboardButton(text="📄 Barcha foydalanuvchilar (.csv)", callback_data="admin:exp_all_csv"),
            ],
            [
                InlineKeyboardButton(text="🏆 TOP-50 (.xlsx)", callback_data="admin:exp_top50_xlsx"),
                InlineKeyboardButton(text="🏆 TOP-50 (.csv)", callback_data="admin:exp_top50_csv"),
            ],
            [
                InlineKeyboardButton(text="🔍 Ishtirokchi referallari (.xlsx)", callback_data="admin:exp_user_refs"),
            ],
            [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="admin:dashboard")],
        ]
    )


def admin_content_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🖼 Sovg'a rasmi/videosi", callback_data="admin:cnt_prizes_media"),
                InlineKeyboardButton(text="📝 Sovg'a matni", callback_data="admin:cnt_prizes_caption"),
            ],
            [
                InlineKeyboardButton(text="🖼 Referal rasmi/videosi", callback_data="admin:cnt_promo_media"),
                InlineKeyboardButton(text="📝 Referal matni", callback_data="admin:cnt_promo_caption"),
            ],
            [
                InlineKeyboardButton(text="📜 Shartlar matni", callback_data="admin:cnt_rules_text"),
            ],
            [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="admin:dashboard")],
        ]
    )


def admin_user_manage_keyboard(user: User) -> InlineKeyboardMarkup:
    ban_btn = (
        InlineKeyboardButton(text="✅ Blokdan chiqarish", callback_data=f"admin:usr_unban:{user.id}")
        if user.is_banned
        else InlineKeyboardButton(text="🚫 Bloklash", callback_data=f"admin:usr_ban:{user.id}")
    )
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                ban_btn,
                InlineKeyboardButton(text="⚖️ Ballni tahrirlash", callback_data=f"admin:usr_score:{user.id}"),
            ],
            [
                InlineKeyboardButton(text="👥 Takliflari (Excel)", callback_data=f"admin:usr_refs_xlsx:{user.id}"),
                InlineKeyboardButton(text="📜 Ball tarixi", callback_data=f"admin:usr_history:{user.id}"),
            ],
            [
                InlineKeyboardButton(text="🔄 Ballni qayta hisoblash", callback_data=f"admin:usr_reconcile:{user.id}"),
            ],
            [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="admin:dashboard")],
        ]
    )
