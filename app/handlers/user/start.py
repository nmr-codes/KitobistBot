from __future__ import annotations

from aiogram import Bot, Router
from aiogram.filters import CommandObject, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.keyboards import (
    main_menu_keyboard,
    phone_request_keyboard,
    quick_actions_keyboard,
    subscription_keyboard,
)
from app.repositories.channel_repository import ChannelRepository
from app.services.subscription_service import SubscriptionService
from app.services.user_service import UserService
from app.states.user import RegistrationStates
from app.utils.formatting import (
    BANNED_USER_TEXT,
    PHONE_REQUEST_TEXT,
    SUBSCRIPTION_API_ERROR_ALERT,
    SUBSCRIPTION_PROMPT_TEXT,
    build_full_name,
    format_registration_success_message,
)

router = Router(name="user_start")


@router.message(CommandStart())
async def cmd_start(
    message: Message,
    command: CommandObject,
    bot: Bot,
    state: FSMContext,
    user_service: UserService,
    subscription_service: SubscriptionService,
    channel_repo: ChannelRepository,
) -> None:
    if message.from_user is None or message.chat.type != "private":
        return

    tg_user = message.from_user
    full_name = build_full_name(tg_user.first_name, tg_user.last_name)

    user = await user_service.handle_start(
        user_id=tg_user.id,
        full_name=full_name,
        username=tg_user.username,
        start_args=command.args,
    )

    if user.is_banned:
        await message.answer(BANNED_USER_TEXT)
        return

    sub_result = await subscription_service.check_user_subscriptions(bot, tg_user.id)
    if not sub_result.is_subscribed:
        if sub_result.api_error and not sub_result.missing_channels:
            await message.answer(SUBSCRIPTION_API_ERROR_ALERT)
            return
        all_active = await channel_repo.get_active_channels()
        channels_to_show = all_active or sub_result.missing_channels
        await message.answer(
            SUBSCRIPTION_PROMPT_TEXT,
            reply_markup=subscription_keyboard(channels_to_show),
        )
        return

    if not user.is_registered:
        await state.set_state(RegistrationStates.waiting_for_phone)
        await message.answer(
            PHONE_REQUEST_TEXT,
            reply_markup=phone_request_keyboard(),
        )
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
