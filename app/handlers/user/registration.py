from __future__ import annotations

import logging

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.exceptions import InvalidPhoneNumberError
from app.keyboards import main_menu_keyboard, quick_actions_keyboard
from app.services.referral_service import ReferralService
from app.services.user_service import UserService
from app.states.user import RegistrationStates
from app.utils.formatting import (
    FOREIGN_CONTACT_TEXT,
    INVALID_PHONE_TEXT,
    build_full_name,
    format_referrer_notification,
    format_registration_success_message,
)

logger = logging.getLogger(__name__)

router = Router(name="user_registration")


async def _process_phone_submission(
    *,
    message: Message,
    raw_phone: str,
    bot: Bot,
    state: FSMContext,
    user_service: UserService,
    referral_service: ReferralService,
) -> None:
    if message.from_user is None:
        return

    tg_user = message.from_user
    existing = await user_service.get_user(tg_user.id)
    if existing is None:
        await user_service.handle_start(
            user_id=tg_user.id,
            full_name=build_full_name(tg_user.first_name, tg_user.last_name),
            username=tg_user.username,
        )

    try:
        user, referral_result = await user_service.complete_registration(
            user_id=tg_user.id,
            raw_phone=raw_phone,
            referral_service=referral_service,
        )
    except InvalidPhoneNumberError:
        await message.answer(INVALID_PHONE_TEXT)
        return

    await state.clear()
    await message.answer(
        format_registration_success_message(tg_user.first_name or user.full_name),
        reply_markup=main_menu_keyboard(),
    )
    await message.answer(
        "👇 Havolangizni olish yoki hisobingizni tekshirish uchun quyidagi tugmalardan foydalanishingiz mumkin:",
        reply_markup=quick_actions_keyboard(),
    )

    if referral_result.restored_points > 0:
        await message.answer(
            f"♻️ Oldingi botdagi natijangiz tiklandi! Hisobingizga <b>{referral_result.restored_points} ball</b> qaytarildi."
        )

    if referral_result.credited and referral_result.referrer_id is not None:
        try:
            await bot.send_message(
                chat_id=referral_result.referrer_id,
                text=format_referrer_notification(referral_result.invited_user_name),
            )
        except TelegramAPIError as exc:
            logger.warning(
                "Failed to notify referrer=%s for invited_user=%s: %s",
                referral_result.referrer_id,
                tg_user.id,
                exc,
            )


@router.message(RegistrationStates.waiting_for_phone, F.contact)
async def on_contact_shared(
    message: Message,
    bot: Bot,
    state: FSMContext,
    user_service: UserService,
    referral_service: ReferralService,
) -> None:
    if message.from_user is None or message.contact is None:
        return

    if (
        message.contact.user_id is not None
        and message.contact.user_id != message.from_user.id
    ):
        await message.answer(FOREIGN_CONTACT_TEXT)
        return

    await _process_phone_submission(
        message=message,
        raw_phone=message.contact.phone_number,
        bot=bot,
        state=state,
        user_service=user_service,
        referral_service=referral_service,
    )


@router.message(RegistrationStates.waiting_for_phone, F.text)
async def on_phone_text(
    message: Message,
    bot: Bot,
    state: FSMContext,
    user_service: UserService,
    referral_service: ReferralService,
) -> None:
    if message.text is None:
        return

    await _process_phone_submission(
        message=message,
        raw_phone=message.text,
        bot=bot,
        state=state,
        user_service=user_service,
        referral_service=referral_service,
    )
