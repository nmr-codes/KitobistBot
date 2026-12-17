from __future__ import annotations

import re

from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramAPIError
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message, MessageOriginChannel

from app.keyboards.admin import (
    admin_back_keyboard,
    admin_channel_detail_keyboard,
    admin_channels_keyboard,
)
from app.repositories.channel_repository import ChannelRepository
from app.repositories.user_repository import UserRepository
from app.states.admin import ChannelAddStates, ChannelEditStates
from app.utils.formatting import escape_html

router = Router(name="admin_channels")

_USERNAME_LINK_RE = re.compile(
    r"^(?:https?://)?(?:t\.me|telegram\.me)/([A-Za-z0-9_]{4,})/?$"
)


def parse_channel_identifier(raw: str) -> tuple[str | int | None, str | None]:
    """Parse a channel @username, t.me/username link, or numeric -100... ID.

    Returns (lookup_target, default_invite_link).
    """
    text = raw.strip()
    if not text:
        return None, None

    if text.startswith("@") and len(text) > 1:
        username = text[1:].strip()
        if re.fullmatch(r"[A-Za-z0-9_]{4,}", username):
            return f"@{username}", f"https://t.me/{username}"
        return None, None

    match = _USERNAME_LINK_RE.match(text)
    if match:
        username = match.group(1)
        if username.lower() in {"joinchat", "c"} or username.startswith("+"):
            return None, None
        return f"@{username}", f"https://t.me/{username}"

    try:
        numeric_id = int(text)
    except ValueError:
        return None, None

    if numeric_id < 0:
        return numeric_id, None

    return None, None


async def verify_bot_is_channel_admin(bot: Bot, chat_id: int) -> bool:
    """Return True only if the bot is an administrator or creator of the channel."""
    try:
        me = await bot.get_me()
        member = await bot.get_chat_member(chat_id=chat_id, user_id=me.id)
    except TelegramAPIError:
        return False
    return getattr(member, "status", None) in {"administrator", "creator"}


async def _render_channels_list(
    callback: CallbackQuery, channel_repo: ChannelRepository
) -> None:
    channels = await channel_repo.get_all_channels()
    text = (
        "📢 <b>Majburiy kanallar boshqaruvi</b>\n\n"
        "⚠️ Eslatma: Bot barcha majburiy kanallarda <b>Administrator</b> bo'lishi shart."
    )
    if callback.message is not None:
        await callback.message.edit_text(
            text,
            reply_markup=admin_channels_keyboard(channels),
        )


@router.callback_query(F.data == "admin:channels")
async def cb_channels(
    callback: CallbackQuery,
    state: FSMContext,
    channel_repo: ChannelRepository,
) -> None:
    await state.clear()
    await callback.answer()
    await _render_channels_list(callback, channel_repo)


@router.callback_query(F.data == "admin:ch_add")
async def cb_channel_add(callback: CallbackQuery, state: FSMContext) -> None:
    await callback.answer()
    await state.set_state(ChannelAddStates.waiting_for_channel_ref)
    if callback.message is not None:
        await callback.message.edit_text(
            "➕ <b>Yangi kanal qo'shish</b>\n\n"
            "Kanalning <code>@username</code> ini yoki havolasini yuboring "
            "(masalan: <code>@kitobist</code> yoki <code>https://t.me/kitobist</code>).\n\n"
            "<i>Maxfiy (private) kanallar uchun kanaldan biror xabarni shu yerga forward qiling "
            "yoki kanal ID sini (<code>-100...</code>) yuboring.</i>",
            reply_markup=admin_back_keyboard("admin:channels"),
        )


@router.message(ChannelAddStates.waiting_for_channel_ref)
async def msg_channel_ref(
    message: Message,
    bot: Bot,
    state: FSMContext,
    channel_repo: ChannelRepository,
) -> None:
    lookup_target: str | int | None = None
    default_link: str | None = None

    if isinstance(message.forward_origin, MessageOriginChannel):
        lookup_target = message.forward_origin.chat.id
        if message.forward_origin.chat.username:
            default_link = f"https://t.me/{message.forward_origin.chat.username}"
    elif message.forward_from_chat is not None and message.forward_from_chat.type == "channel":
        lookup_target = message.forward_from_chat.id
        if message.forward_from_chat.username:
            default_link = f"https://t.me/{message.forward_from_chat.username}"
    elif message.text:
        lookup_target, default_link = parse_channel_identifier(message.text)

    if lookup_target is None:
        await message.answer(
            "❌ Noto'g'ri format.\n"
            "Kanalning <code>@username</code> ini (masalan: <code>@kitobist</code>), "
            "havolasini (<code>https://t.me/kitobist</code>) yuboring "
            "yoki maxfiy kanaldan xabar forward qiling."
        )
        return

    try:
        chat = await bot.get_chat(lookup_target)
    except TelegramAPIError:
        await message.answer(
            "❌ Kanal topilmadi yoki bot kanalga kira olmadi.\n"
            "Bot kanalga <b>Administrator</b> sifatida qo'shilganligini tekshiring va qayta urinib ko'ring."
        )
        return

    if chat.type != "channel":
        await message.answer("❌ Bu chat kanal emas. Iltimos, Telegram kanal yuboring.")
        return

    if not await verify_bot_is_channel_admin(bot, chat.id):
        await message.answer(
            "❌ Bot ushbu kanalda <b>Administrator</b> emas!\n"
            "Iltimos, avval botni kanalga Administrator sifatida qo'shing va qayta urinib ko'ring."
        )
        return

    existing = await channel_repo.get_by_channel_id(chat.id)
    if existing is not None:
        await message.answer("⚠️ Bu kanal allaqachon ro'yxatda mavjud.")
        return

    if default_link is None and chat.username:
        default_link = f"https://t.me/{chat.username}"

    suggested_title = chat.title or str(chat.id)
    await state.update_data(
        channel_id=chat.id,
        default_link=default_link,
    )
    await state.set_state(ChannelAddStates.waiting_for_title)
    await message.answer(
        f"✅ Kanal aniqlandi: <b>{escape_html(suggested_title)}</b> (<code>{chat.id}</code>)\n\n"
        "Tugma uchun ko'rinadigan nomni yuboring:"
    )


@router.message(ChannelAddStates.waiting_for_title, F.text)
async def msg_channel_title(
    message: Message,
    state: FSMContext,
    channel_repo: ChannelRepository,
    user_repo: UserRepository,
) -> None:
    title = (message.text or "").strip()
    if not title or len(title) > 255:
        await message.answer("❌ Kanal nomi 1–255 belgi oralig'ida bo'lishi kerak.")
        return

    data = await state.get_data()
    default_link = data.get("default_link")

    if default_link:
        channel = await channel_repo.create_channel(
            channel_id=data["channel_id"],
            title=title,
            invite_link=default_link,
        )
        if message.from_user is not None:
            await user_repo.add_audit_log(
                admin_id=message.from_user.id,
                action="add_channel",
                details=f"channel_id={channel.channel_id}; title={channel.title}",
            )
        await state.clear()
        channels = await channel_repo.get_all_channels()
        await message.answer(
            f"✅ Kanal qo'shildi: <b>{escape_html(channel.title)}</b>\n"
            f"🔗 Havola: {escape_html(channel.invite_link)}",
            reply_markup=admin_channels_keyboard(channels),
            disable_web_page_preview=True,
        )
        return

    await state.update_data(title=title)
    await state.set_state(ChannelAddStates.waiting_for_invite_link)
    await message.answer(
        "Maxfiy kanal uchun taklif havolasini (invite link) yuboring "
        "(masalan: <code>https://t.me/+AbCdEfG...</code>):"
    )


@router.message(ChannelAddStates.waiting_for_invite_link, F.text)
async def msg_channel_link(
    message: Message,
    state: FSMContext,
    channel_repo: ChannelRepository,
    user_repo: UserRepository,
) -> None:
    link = (message.text or "").strip()
    if not (link.startswith("https://t.me/") or link.startswith("http://") or link.startswith("https://")):
        await message.answer("❌ Havola <code>https://t.me/...</code> bilan boshlanishi kerak.")
        return

    data = await state.get_data()
    channel = await channel_repo.create_channel(
        channel_id=data["channel_id"],
        title=data["title"],
        invite_link=link,
    )
    if message.from_user is not None:
        await user_repo.add_audit_log(
            admin_id=message.from_user.id,
            action="add_channel",
            details=f"channel_id={channel.channel_id}; title={channel.title}",
        )
    await state.clear()

    channels = await channel_repo.get_all_channels()
    await message.answer(
        f"✅ Kanal qo'shildi: <b>{escape_html(channel.title)}</b>",
        reply_markup=admin_channels_keyboard(channels),
    )


@router.callback_query(F.data.startswith("admin:ch_view:"))
async def cb_channel_view(
    callback: CallbackQuery,
    state: FSMContext,
    channel_repo: ChannelRepository,
) -> None:
    await state.clear()
    await callback.answer()
    ch_id = int((callback.data or "").split(":")[-1])
    channel = await channel_repo.get_by_id(ch_id)
    if channel is None:
        await _render_channels_list(callback, channel_repo)
        return

    status_text = "✅ Faol" if channel.is_active else "⏸ Nofaol"
    text = (
        f"📢 <b>{escape_html(channel.title)}</b>\n\n"
        f"🆔 ID: <code>{channel.channel_id}</code>\n"
        f"🔗 Havola: {escape_html(channel.invite_link)}\n"
        f"📌 Holat: {status_text}"
    )
    if callback.message is not None:
        await callback.message.edit_text(
            text,
            reply_markup=admin_channel_detail_keyboard(channel),
            disable_web_page_preview=True,
        )


@router.callback_query(F.data.startswith("admin:ch_toggle:"))
async def cb_channel_toggle(
    callback: CallbackQuery,
    state: FSMContext,
    channel_repo: ChannelRepository,
    user_repo: UserRepository,
) -> None:
    ch_id = int((callback.data or "").split(":")[-1])
    channel = await channel_repo.get_by_id(ch_id)
    if channel is None:
        await callback.answer("Kanal topilmadi", show_alert=True)
        return

    updated = await channel_repo.update_channel(ch_id, is_active=not channel.is_active)
    if callback.from_user is not None and updated is not None:
        await user_repo.add_audit_log(
            admin_id=callback.from_user.id,
            action="toggle_channel",
            details=f"channel_id={updated.channel_id}; is_active={updated.is_active}",
        )
    await callback.answer("Yangilandi")
    await cb_channel_view(callback, state, channel_repo)


@router.callback_query(F.data.startswith("admin:ch_delete:"))
async def cb_channel_delete(
    callback: CallbackQuery,
    channel_repo: ChannelRepository,
    user_repo: UserRepository,
) -> None:
    ch_id = int((callback.data or "").split(":")[-1])
    channel = await channel_repo.get_by_id(ch_id)
    if channel is not None:
        await channel_repo.delete_channel(ch_id)
        if callback.from_user is not None:
            await user_repo.add_audit_log(
                admin_id=callback.from_user.id,
                action="delete_channel",
                details=f"channel_id={channel.channel_id}; title={channel.title}",
            )
    await callback.answer("Kanal o'chirildi")
    await _render_channels_list(callback, channel_repo)


@router.callback_query(F.data.startswith("admin:ch_edit_title:"))
async def cb_channel_edit_title(callback: CallbackQuery, state: FSMContext) -> None:
    ch_id = int((callback.data or "").split(":")[-1])
    await callback.answer()
    await state.set_state(ChannelEditStates.waiting_for_title)
    await state.update_data(edit_channel_id=ch_id)
    if callback.message is not None:
        await callback.message.edit_text(
            "✏️ Kanalning yangi nomini yuboring:",
            reply_markup=admin_back_keyboard(f"admin:ch_view:{ch_id}"),
        )


@router.message(ChannelEditStates.waiting_for_title, F.text)
async def msg_channel_edit_title(
    message: Message,
    state: FSMContext,
    channel_repo: ChannelRepository,
) -> None:
    title = (message.text or "").strip()
    if not title or len(title) > 255:
        await message.answer("❌ Kanal nomi 1–255 belgi oralig'ida bo'lishi kerak.")
        return

    data = await state.get_data()
    ch_id = data["edit_channel_id"]
    channel = await channel_repo.update_channel(ch_id, title=title)
    await state.clear()
    if channel is None:
        await message.answer("Kanal topilmadi.")
        return
    await message.answer(
        f"✅ Kanal nomi yangilandi: <b>{escape_html(channel.title)}</b>",
        reply_markup=admin_channel_detail_keyboard(channel),
    )


@router.callback_query(F.data.startswith("admin:ch_edit_link:"))
async def cb_channel_edit_link(callback: CallbackQuery, state: FSMContext) -> None:
    ch_id = int((callback.data or "").split(":")[-1])
    await callback.answer()
    await state.set_state(ChannelEditStates.waiting_for_invite_link)
    await state.update_data(edit_channel_id=ch_id)
    if callback.message is not None:
        await callback.message.edit_text(
            "🔗 Kanalning yangi havolasini yuboring:",
            reply_markup=admin_back_keyboard(f"admin:ch_view:{ch_id}"),
        )


@router.message(ChannelEditStates.waiting_for_invite_link, F.text)
async def msg_channel_edit_link(
    message: Message,
    state: FSMContext,
    channel_repo: ChannelRepository,
) -> None:
    link = (message.text or "").strip()
    if not (link.startswith("https://t.me/") or link.startswith("http://") or link.startswith("https://")):
        await message.answer("❌ Havola <code>https://t.me/...</code> bilan boshlanishi kerak.")
        return

    data = await state.get_data()
    ch_id = data["edit_channel_id"]
    channel = await channel_repo.update_channel(ch_id, invite_link=link)
    await state.clear()
    if channel is None:
        await message.answer("Kanal topilmadi.")
        return
    await message.answer(
        "✅ Kanal havolasi yangilandi.",
        reply_markup=admin_channel_detail_keyboard(channel),
    )
