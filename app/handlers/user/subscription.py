from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery

from app.keyboards import (
    main_menu_keyboard,
    phone_request_keyboard,
    quick_actions_keyboard,
)
from app.services.subscription_service import SubscriptionService
from app.services.user_service import UserService
from app.states.user import RegistrationStates
from app.utils.formatting import (
    BANNED_USER_TEXT,
    PHONE_REQUEST_TEXT,
    SUBSCRIPTION_API_ERROR_ALERT,
    SUBSCRIPTION_INCOMPLETE_ALERT,
    build_full_name,
    format_registration_success_message,
)

router = Router(name="user_subscription")


@router.callback_query(F.data == "check_subscription")
async def on_check_subscription(
    callback: CallbackQuery,
    bot: Bot,
    state: FSMContext,
    user_service: UserService,
    subscription_service: SubscriptionService,
) -> None:
    if callback.from_user is None:
        return

    tg_user = callback.from_user
    sub_result = await subscription_service.check_user_subscriptions(bot, tg_user.id)

    if sub_result.api_error and not sub_result.missing_channels:
        await callback.answer(SUBSCRIPTION_API_ERROR_ALERT, show_alert=True)
        return

    if not sub_result.is_subscribed:
        await callback.answer(SUBSCRIPTION_INCOMPLETE_ALERT, show_alert=True)
        return

    await callback.answer()
    if callback.message is not None:
        try:
            await callback.message.delete()
        except TelegramAPIError:
            pass

    user = await user_service.get_user(tg_user.id)
    if user is None:
        user = await user_service.handle_start(
            user_id=tg_user.id,
            full_name=build_full_name(tg_user.first_name, tg_user.last_name),
            username=tg_user.username,
        )

    if user.is_banned:
        if callback.message is not None:
            await callback.message.answer(BANNED_USER_TEXT)
        return

    target_chat = callback.message
    if target_chat is None:
        return

    if not user.is_registered:
        await state.set_state(RegistrationStates.waiting_for_phone)
        await target_chat.answer(
            PHONE_REQUEST_TEXT,
            reply_markup=phone_request_keyboard(),
        )
        return

    await state.clear()
    await target_chat.answer(
        format_registration_success_message(tg_user.first_name or user.full_name),
        reply_markup=main_menu_keyboard(),
    )
    await target_chat.answer(
        "👇 Havolangizni olish yoki hisobingizni tekshirish uchun quyidagi tugmalardan foydalanishingiz mumkin:",
        reply_markup=quick_actions_keyboard(),
    )
