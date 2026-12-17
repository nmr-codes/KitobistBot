from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.keyboards.admin import admin_dashboard_keyboard

router = Router(name="admin_dashboard")

DASHBOARD_TEXT = (
    "🛠 <b>Admin Panel</b>\n\n"
    "Kerakli bo'limni tanlang:"
)


@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(DASHBOARD_TEXT, reply_markup=admin_dashboard_keyboard())


@router.callback_query(F.data == "admin:dashboard")
async def cb_admin_dashboard(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer()
    if callback.message is not None:
        await callback.message.edit_text(
            DASHBOARD_TEXT,
            reply_markup=admin_dashboard_keyboard(),
        )
