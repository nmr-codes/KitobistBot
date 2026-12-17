from __future__ import annotations

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.exceptions import ValidationError
from app.keyboards.admin import admin_back_keyboard, admin_content_keyboard
from app.repositories.user_repository import UserRepository
from app.services.settings_service import SettingsService
from app.states.admin import ContentEditStates

router = Router(name="admin_content")

CONTENT_PROMPTS = {
    "prizes_media": "🖼 <b>Sovg'alar</b> bo'limi uchun yangi rasm yoki video yuboring:",
    "prizes_caption": "📝 <b>Sovg'alar</b> bo'limi uchun yangi HTML matn (caption, max 1024 belgi) yuboring:",
    "promo_media": "🖼 <b>Referal post</b> uchun yangi rasm yoki video yuboring:",
    "promo_caption": (
        "📝 <b>Referal post</b> uchun yangi HTML matn (caption, max 1024 belgi) yuboring.\n"
        "Havola o'rni uchun <code>{referral_link}</code> dan foydalanishingiz mumkin:"
    ),
    "rules_text": "📜 <b>Shartlar</b> bo'limi uchun yangi HTML matn (max 4096 belgi) yuboring:",
}


@router.callback_query(F.data == "admin:content")
async def cb_content_menu(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.answer()
    if callback.message is not None:
        await callback.message.edit_text(
            "⚙️ <b>Kontentni tahrirlash</b>\n\nO'zgartirmoqchi bo'lgan bo'limni tanlang:",
            reply_markup=admin_content_keyboard(),
        )


@router.callback_query(F.data.startswith("admin:cnt_"))
async def cb_content_select(callback: CallbackQuery, state: FSMContext) -> None:
    target = (callback.data or "").replace("admin:cnt_", "", 1)
    prompt = CONTENT_PROMPTS.get(target)
    if prompt is None:
        await callback.answer("Noma'lum bo'lim", show_alert=True)
        return

    await callback.answer()
    await state.set_state(ContentEditStates.waiting_for_value)
    await state.update_data(content_target=target)
    if callback.message is not None:
        await callback.message.edit_text(
            prompt,
            reply_markup=admin_back_keyboard("admin:content"),
        )


@router.message(ContentEditStates.waiting_for_value)
async def msg_content_update(
    message: Message,
    state: FSMContext,
    settings_service: SettingsService,
    user_repo: UserRepository,
) -> None:
    data = await state.get_data()
    target = data.get("content_target")

    try:
        if target in {"prizes_media", "promo_media"}:
            if message.photo:
                file_id = message.photo[-1].file_id
                media_type = "photo"
            elif message.video:
                file_id = message.video.file_id
                media_type = "video"
            else:
                await message.answer("❌ Iltimos, rasm yoki video yuboring.")
                return

            if target == "prizes_media":
                await settings_service.set_prizes_media(file_id, media_type)
            else:
                await settings_service.set_promo_media(file_id, media_type)

        elif target in {"prizes_caption", "promo_caption", "rules_text"}:
            if not message.text:
                await message.answer("❌ Iltimos, matn yuboring.")
                return
            # Preserve raw HTML tags when typed directly without Telegram rich entities
            text_val = message.html_text if message.entities else message.text
            if target == "prizes_caption":
                await settings_service.set_prizes_caption(text_val)
            elif target == "promo_caption":
                await settings_service.set_promo_caption(text_val)
            else:
                await settings_service.set_rules_text(text_val)
        else:
            await state.clear()
            await message.answer("❌ Noto'g'ri bo'lim.")
            return
    except ValidationError as exc:
        await message.answer(f"❌ Xatolik: {exc}")
        return

    if message.from_user is not None:
        await user_repo.add_audit_log(
            admin_id=message.from_user.id,
            action="update_content",
            details=f"target={target}",
        )

    await state.clear()
    await message.answer(
        "✅ Kontent muvaffaqiyatli yangilandi!",
        reply_markup=admin_content_keyboard(),
    )
