from __future__ import annotations

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import BufferedInputFile, CallbackQuery, Message

from app.exceptions import UserNotFoundError, ValidationError
from app.keyboards.admin import admin_back_keyboard, admin_user_manage_keyboard
from app.repositories.user_repository import UserRepository
from app.services.export_service import ExportService
from app.services.user_service import UserService
from app.states.admin import UserManageStates
from app.utils.formatting import escape_html

router = Router(name="admin_users")


def _format_user_card(user) -> str:
    reg_str = (
        user.registered_at.strftime("%Y-%m-%d %H:%M UTC")
        if user.registered_at
        else "Ro'yxatdan o'tmagan"
    )
    status_str = "🚫 Bloklangan" if user.is_banned else "✅ Faol"
    username_str = f"@{escape_html(user.username)}" if user.username else "—"
    return (
        f"👤 <b>Foydalanuvchi ma'lumotlari</b>\n\n"
        f"🆔 ID: <code>{user.id}</code>\n"
        f"📛 Ism: {escape_html(user.full_name)}\n"
        f"🔗 Username: {username_str}\n"
        f"📞 Telefon: <code>{escape_html(user.phone_number or '—')}</code>\n"
        f"⭐ Ball (Referallar): <b>{user.referral_count}</b>\n"
        f"🤝 Taklif qilgan: <code>{user.referred_by or '—'}</code>\n"
        f"📌 Holat: {status_str}\n"
        f"📅 Ro'yxatdan o'tgan: {reg_str}"
    )


@router.callback_query(F.data == "admin:users")
async def cb_users_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.set_state(UserManageStates.waiting_for_user_id)
    if callback.message is not None:
        await callback.message.edit_text(
            "👤 <b>Foydalanuvchini boshqarish</b>\n\n"
            "Foydalanuvchining Telegram ID raqamini yuboring:",
            reply_markup=admin_back_keyboard("admin:dashboard"),
        )


@router.message(UserManageStates.waiting_for_user_id, F.text)
async def msg_user_lookup(
    message: Message,
    state: FSMContext,
    user_service: UserService,
) -> None:
    raw = (message.text or "").strip()
    if not raw.isdigit():
        await message.answer("❌ Telegram ID faqat raqamlardan iborat bo'lishi kerak.")
        return

    user = await user_service.get_user(int(raw))
    if user is None:
        await message.answer("❌ Bunday Telegram ID li foydalanuvchi topilmadi.")
        return

    await state.clear()
    await message.answer(
        _format_user_card(user),
        reply_markup=admin_user_manage_keyboard(user),
    )


@router.callback_query(F.data.startswith("admin:usr_ban:"))
async def cb_user_ban_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    target_id = int((callback.data or "").split(":")[-1])
    await callback.answer()
    await state.set_state(UserManageStates.waiting_for_ban_reason)
    await state.update_data(target_user_id=target_id)
    if callback.message is not None:
        await callback.message.edit_text(
            f"🚫 <code>{target_id}</code> ni bloklash sababini yozing:",
            reply_markup=admin_back_keyboard("admin:users"),
        )


@router.message(UserManageStates.waiting_for_ban_reason, F.text)
async def msg_user_ban_reason(
    message: Message,
    state: FSMContext,
    user_service: UserService,
) -> None:
    if message.from_user is None:
        return
    data = await state.get_data()
    target_id = data["target_user_id"]
    reason = (message.text or "").strip() or "Admin tomonidan bloklandi"

    try:
        user = await user_service.set_ban_status(
            admin_id=message.from_user.id,
            target_user_id=target_id,
            is_banned=True,
            reason=reason,
        )
    except UserNotFoundError:
        await state.clear()
        await message.answer("❌ Foydalanuvchi topilmadi.")
        return

    await state.clear()
    await message.answer(
        "🚫 Foydalanuvchi bloklandi.\n\n" + _format_user_card(user),
        reply_markup=admin_user_manage_keyboard(user),
    )


@router.callback_query(F.data.startswith("admin:usr_unban:"))
async def cb_user_unban(
    callback: CallbackQuery,
    user_service: UserService,
) -> None:
    if callback.from_user is None:
        return
    target_id = int((callback.data or "").split(":")[-1])
    try:
        user = await user_service.set_ban_status(
            admin_id=callback.from_user.id,
            target_user_id=target_id,
            is_banned=False,
            reason="Admin tomonidan blokdan chiqarildi",
        )
    except UserNotFoundError:
        await callback.answer("Foydalanuvchi topilmadi", show_alert=True)
        return

    await callback.answer("Blokdan chiqarildi")
    if callback.message is not None:
        await callback.message.edit_text(
            _format_user_card(user),
            reply_markup=admin_user_manage_keyboard(user),
        )


@router.callback_query(F.data.startswith("admin:usr_score:"))
async def cb_user_score_prompt(callback: CallbackQuery, state: FSMContext) -> None:
    target_id = int((callback.data or "").split(":")[-1])
    await callback.answer()
    await state.set_state(UserManageStates.waiting_for_score_amount)
    await state.update_data(target_user_id=target_id)
    if callback.message is not None:
        await callback.message.edit_text(
            f"⚖️ <code>{target_id}</code> uchun ball o'zgarishini kiriting "
            "(masalan: <code>+5</code> yoki <code>-3</code>):",
            reply_markup=admin_back_keyboard("admin:users"),
        )


@router.message(UserManageStates.waiting_for_score_amount, F.text)
async def msg_user_score_amount(message: Message, state: FSMContext) -> None:
    raw = (message.text or "").strip()
    try:
        amount = int(raw)
    except ValueError:
        await message.answer("❌ Butun son kiriting (masalan: <code>+5</code> yoki <code>-3</code>).")
        return

    if amount == 0:
        await message.answer("❌ Miqdor 0 bo'lishi mumkin emas.")
        return

    await state.update_data(score_amount=amount)
    await state.set_state(UserManageStates.waiting_for_score_reason)
    await message.answer("Ball o'zgartirish sababini yozing:")


@router.message(UserManageStates.waiting_for_score_reason, F.text)
async def msg_user_score_reason(
    message: Message,
    state: FSMContext,
    user_service: UserService,
) -> None:
    if message.from_user is None:
        return
    data = await state.get_data()
    target_id = data["target_user_id"]
    amount = data["score_amount"]
    reason = (message.text or "").strip()

    try:
        user = await user_service.adjust_score(
            admin_id=message.from_user.id,
            target_user_id=target_id,
            amount=amount,
            reason=reason,
        )
    except (UserNotFoundError, ValidationError) as exc:
        await message.answer(f"❌ Xatolik: {exc}")
        return

    await state.clear()
    await message.answer(
        f"✅ Ball muvaffaqiyatli o'zgartirildi ({amount:+d}).\n\n" + _format_user_card(user),
        reply_markup=admin_user_manage_keyboard(user),
    )


@router.callback_query(F.data.startswith("admin:usr_history:"))
async def cb_user_history(
    callback: CallbackQuery,
    user_repo: UserRepository,
) -> None:
    target_id = int((callback.data or "").split(":")[-1])
    await callback.answer()
    adjustments = await user_repo.get_score_adjustments(target_id, limit=15)

    lines = [f"📜 <b><code>{target_id}</code> ball o'zgarish tarixi:</b>\n"]
    if not adjustments:
        lines.append("Qo'lda kiritilgan o'zgarishlar yo'q.")
    else:
        for adj in adjustments:
            dt = adj.created_at.strftime("%Y-%m-%d %H:%M")
            lines.append(
                f"• <b>{adj.amount:+d}</b> | Admin: <code>{adj.admin_id}</code> | {dt}\n"
                f"  Sabab: {escape_html(adj.reason)}"
            )

    if callback.message is not None:
        await callback.message.answer("\n".join(lines))


@router.callback_query(F.data.startswith("admin:usr_refs_xlsx:"))
async def cb_user_refs_xlsx(
    callback: CallbackQuery,
    user_repo: UserRepository,
) -> None:
    target_id = int((callback.data or "").split(":")[-1])
    await callback.answer("Fayl tayyorlanmoqda...")
    invited = await user_repo.get_invited_users(target_id)
    buf = ExportService.to_xlsx(invited, sheet_title=f"Refs_{target_id}")
    if callback.message is not None:
        await callback.message.answer_document(
            BufferedInputFile(buf.getvalue(), filename=f"referrals_{target_id}.xlsx"),
            caption=f"👥 <code>{target_id}</code> taklif qilgan foydalanuvchilar ({len(invited)} ta)",
        )


@router.callback_query(F.data.startswith("admin:usr_reconcile:"))
async def cb_user_reconcile(
    callback: CallbackQuery,
    user_service: UserService,
) -> None:
    target_id = int((callback.data or "").split(":")[-1])
    new_score = await user_service.reconcile_score(target_id)
    user = await user_service.get_user(target_id)
    await callback.answer(f"Qayta hisoblandi: {new_score}", show_alert=True)
    if user is not None and isinstance(callback.message, Message):
        try:
            await callback.message.edit_text(
                _format_user_card(user),
                reply_markup=admin_user_manage_keyboard(user),
            )
        except TelegramBadRequest:
            pass
