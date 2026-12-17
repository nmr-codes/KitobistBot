from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from app.keyboards.admin import admin_back_keyboard, admin_exports_keyboard
from app.repositories.user_repository import UserRepository
from app.services.export_service import ExportService
from app.states.admin import UserManageStates

router = Router(name="admin_exports")


@router.callback_query(F.data == "admin:exports")
async def cb_exports_menu(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer()
    if callback.message is not None:
        await callback.message.edit_text(
            "📥 <b>Ma'lumotlarni eksport qilish</b>\n\nKerakli formatni tanlang:",
            reply_markup=admin_exports_keyboard(),
        )


@router.callback_query(F.data == "admin:exp_all_xlsx")
async def cb_export_all_xlsx(
    callback: CallbackQuery,
    user_repo: UserRepository,
) -> None:
    await callback.answer("Fayl tayyorlanmoqda...")
    users = await user_repo.get_users_for_export()
    buf = ExportService.to_xlsx(users, sheet_title="All Users")
    if callback.message is not None:
        await callback.message.answer_document(
            BufferedInputFile(buf.getvalue(), filename="users_all.xlsx"),
            caption=f"📥 Barcha foydalanuvchilar ({len(users)} ta)",
        )


@router.callback_query(F.data == "admin:exp_all_csv")
async def cb_export_all_csv(
    callback: CallbackQuery,
    user_repo: UserRepository,
) -> None:
    await callback.answer("Fayl tayyorlanmoqda...")
    users = await user_repo.get_users_for_export()
    buf = ExportService.to_csv(users)
    if callback.message is not None:
        await callback.message.answer_document(
            BufferedInputFile(buf.getvalue(), filename="users_all.csv"),
            caption=f"📄 Barcha foydalanuvchilar CSV ({len(users)} ta)",
        )


@router.callback_query(F.data == "admin:exp_top50_xlsx")
async def cb_export_top50_xlsx(
    callback: CallbackQuery,
    user_repo: UserRepository,
) -> None:
    await callback.answer("Fayl tayyorlanmoqda...")
    users = await user_repo.get_users_for_export(limit=50, only_registered=True)
    buf = ExportService.to_xlsx(users, sheet_title="TOP 50")
    if callback.message is not None:
        await callback.message.answer_document(
            BufferedInputFile(buf.getvalue(), filename="top_50.xlsx"),
            caption=f"🏆 TOP-50 ishtirokchilar ({len(users)} ta)",
        )


@router.callback_query(F.data == "admin:exp_top50_csv")
async def cb_export_top50_csv(
    callback: CallbackQuery,
    user_repo: UserRepository,
) -> None:
    await callback.answer("Fayl tayyorlanmoqda...")
    users = await user_repo.get_users_for_export(limit=50, only_registered=True)
    buf = ExportService.to_csv(users)
    if callback.message is not None:
        await callback.message.answer_document(
            BufferedInputFile(buf.getvalue(), filename="top_50.csv"),
            caption=f"🏆 TOP-50 ishtirokchilar CSV ({len(users)} ta)",
        )


@router.callback_query(F.data == "admin:exp_user_refs")
async def cb_export_user_refs_prompt(
    callback: CallbackQuery,
    state: FSMContext,
) -> None:
    await callback.answer()
    await state.set_state(UserManageStates.waiting_for_export_user_id)
    if callback.message is not None:
        await callback.message.edit_text(
            "🔍 Taklif qilingan do'stlar ro'yxatini eksport qilish uchun ishtirokchining Telegram ID raqamini yuboring:",
            reply_markup=admin_back_keyboard("admin:exports"),
        )


@router.message(UserManageStates.waiting_for_export_user_id, F.text)
async def msg_export_user_refs(
    message: Message,
    state: FSMContext,
    user_repo: UserRepository,
) -> None:
    raw = (message.text or "").strip()
    if not raw.isdigit():
        await message.answer("❌ Telegram ID faqat raqamlardan iborat bo'lishi kerak.")
        return

    target_id = int(raw)
    invited = await user_repo.get_invited_users(target_id)
    await state.clear()

    buf = ExportService.to_xlsx(invited, sheet_title=f"Refs_{target_id}")
    await message.answer_document(
        BufferedInputFile(buf.getvalue(), filename=f"referrals_{target_id}.xlsx"),
        caption=f"👥 <code>{target_id}</code> taklif qilgan foydalanuvchilar ({len(invited)} ta)",
    )
