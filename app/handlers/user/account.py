from __future__ import annotations

from aiogram import F, Router
from aiogram.types import CallbackQuery, Message

from app.keyboards import BTN_MY_ACCOUNT
from app.services.user_service import UserService
from app.utils.formatting import format_account_message

router = Router(name="user_account")


@router.message(F.text == BTN_MY_ACCOUNT)
async def on_my_account_message(message: Message, user_service: UserService) -> None:
    if message.from_user is None:
        return
    user = await user_service.get_user(message.from_user.id)
    count = user.referral_count if user else 0
    await message.answer(format_account_message(count))


@router.callback_query(F.data == "my_account")
async def on_my_account_callback(callback: CallbackQuery, user_service: UserService) -> None:
    if callback.from_user is None or callback.message is None:
        return
    await callback.answer()
    user = await user_service.get_user(callback.from_user.id)
    count = user.referral_count if user else 0
    await callback.message.answer(format_account_message(count))
