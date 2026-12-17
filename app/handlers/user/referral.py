from __future__ import annotations

from aiogram import Bot, F, Router
from aiogram.types import CallbackQuery, Message

from app.keyboards import BTN_MY_LINK, share_referral_keyboard
from app.services.settings_service import SettingsService
from app.utils.formatting import (
    build_referral_link,
    build_share_url,
    format_promo_caption,
)

router = Router(name="user_referral")


async def _send_referral_post(
    target_message: Message,
    user_id: int,
    bot: Bot,
    settings_service: SettingsService,
) -> None:
    me = await bot.get_me()
    bot_username = me.username or ""
    promo = await settings_service.get_promo_content()

    caption = format_promo_caption(promo.caption, bot_username, user_id)
    referral_link = build_referral_link(bot_username, user_id)
    share_url = build_share_url(
        referral_link,
        "😍 Kitobsevarlar uchun ajoyib konkurs! Do'stlaringizni taklif qiling va qimmatbaho kitoblarni yutib oling!",
    )
    markup = share_referral_keyboard(share_url)

    if promo.media_id and promo.media_type == "photo":
        await target_message.answer_photo(
            photo=promo.media_id,
            caption=caption,
            reply_markup=markup,
        )
    elif promo.media_id and promo.media_type == "video":
        await target_message.answer_video(
            video=promo.media_id,
            caption=caption,
            reply_markup=markup,
        )
    else:
        await target_message.answer(
            caption,
            reply_markup=markup,
            disable_web_page_preview=True,
        )


@router.message(F.text == BTN_MY_LINK)
async def on_my_link_message(
    message: Message,
    bot: Bot,
    settings_service: SettingsService,
) -> None:
    if message.from_user is None:
        return
    await _send_referral_post(message, message.from_user.id, bot, settings_service)


@router.callback_query(F.data == "my_link")
async def on_my_link_callback(
    callback: CallbackQuery,
    bot: Bot,
    settings_service: SettingsService,
) -> None:
    if callback.from_user is None or callback.message is None:
        return
    await callback.answer()
    await _send_referral_post(callback.message, callback.from_user.id, bot, settings_service)
