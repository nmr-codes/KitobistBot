from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.keyboards.admin import (
    admin_back_keyboard,
    admin_broadcast_confirm_keyboard,
    admin_dashboard_keyboard,
)
from app.states.admin import BroadcastStates
from app.services.broadcast_service import BroadcastService

logger = logging.getLogger(__name__)

router = Router(name="admin_broadcast")


@router.callback_query(F.data == "admin:broadcast")
async def cb_broadcast_start(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.set_state(BroadcastStates.waiting_for_message)
    if callback.message is not None:
        await callback.message.edit_text(
            "📨 <b>Xabar yuborish (Broadcast)</b>\n\n"
            "Barcha foydalanuvchilarga yuboriladigan xabarni yuboring "
            "(matn, rasm, video yoki forward qilingan xabar):",
            reply_markup=admin_back_keyboard("admin:dashboard"),
        )


@router.message(BroadcastStates.waiting_for_message)
async def msg_broadcast_preview(message: Message, state: FSMContext) -> None:
    if message.photo:
        content_type = "photo"
    elif message.video:
        content_type = "video"
    elif message.forward_origin is not None:
        content_type = "forward"
    elif message.text:
        content_type = "text"
    else:
        content_type = "other"

    as_forward = message.forward_origin is not None
    await state.update_data(
        from_chat_id=message.chat.id,
        message_id=message.message_id,
        content_type=content_type,
        as_forward=as_forward,
    )
    await state.set_state(BroadcastStates.waiting_for_confirmation)

    await message.answer(
        f"❓ Ushbu xabarni (<code>{content_type}</code>) barcha foydalanuvchilarga yuborishni tasdiqlaysizmi?",
        reply_markup=admin_broadcast_confirm_keyboard(),
    )


@router.callback_query(BroadcastStates.waiting_for_confirmation, F.data == "admin:bc_cancel")
async def cb_broadcast_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer("Bekor qilindi")
    if callback.message is not None:
        await callback.message.edit_text(
            "❌ Xabar yuborish bekor qilindi.",
            reply_markup=admin_dashboard_keyboard(),
        )


@router.callback_query(BroadcastStates.waiting_for_confirmation, F.data == "admin:bc_confirm")
async def cb_broadcast_confirm(
    callback: CallbackQuery,
    bot: Bot,
    state: FSMContext,
    settings: Settings,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    if callback.from_user is None:
        return

    data = await state.get_data()
    await state.clear()
    await callback.answer("Yuborish boshlandi!")

    if callback.message is not None:
        await callback.message.edit_text("⏳ Xabar yuborilmoqda... Tugagach hisobot yuboriladi.")

    admin_id = callback.from_user.id
    service = BroadcastService(
        session_factory=session_factory,
        rate_limit_per_sec=settings.broadcast_rate_limit,
    )

    async def _run_broadcast() -> None:
        try:
            report = await service.send_broadcast(
                bot=bot,
                admin_id=admin_id,
                from_chat_id=data["from_chat_id"],
                message_id=data["message_id"],
                content_type=data["content_type"],
                as_forward=data.get("as_forward", False),
            )
            await bot.send_message(
                chat_id=admin_id,
                text=(
                    "✅ <b>Xabar yuborish yakunlandi!</b>\n\n"
                    f"👥 Jami qabul qiluvchilar: <b>{report.total}</b>\n"
                    f"📩 Muvaffaqiyatli yuborildi: <b>{report.sent}</b>\n"
                    f"🚫 Botni bloklagan / o'chirilgan: <b>{report.blocked}</b>\n"
                    f"❌ Xatolik: <b>{report.failed}</b>"
                ),
            )
        except Exception:
            logger.exception("Broadcast task failed for admin_id=%s", admin_id)
            await bot.send_message(
                chat_id=admin_id,
                text="❌ Xabar yuborish jarayonida kutilmagan xatolik yuz berdi.",
            )

    asyncio.create_task(_run_broadcast())
