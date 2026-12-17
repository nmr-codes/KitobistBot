from __future__ import annotations

from dataclasses import dataclass

from app.exceptions import ValidationError
from app.repositories.settings_repository import SettingsRepository
from app.utils.formatting import (
    DEFAULT_PRIZES_CAPTION,
    DEFAULT_PROMO_CAPTION,
    DEFAULT_RULES_TEXT,
)

KEY_PROMO_MEDIA_ID = "promo_media_id"
KEY_PROMO_MEDIA_TYPE = "promo_media_type"
KEY_PROMO_CAPTION = "promo_caption"

KEY_PRIZES_MEDIA_ID = "prizes_media_id"
KEY_PRIZES_MEDIA_TYPE = "prizes_media_type"
KEY_PRIZES_CAPTION = "prizes_caption"

KEY_RULES_TEXT = "rules_text"

MAX_MEDIA_CAPTION_LENGTH = 1024
MAX_TEXT_MESSAGE_LENGTH = 4096


@dataclass(slots=True)
class MediaContent:
    media_id: str | None
    media_type: str | None  # "photo" | "video" | None
    caption: str


class SettingsService:
    """Manages dynamic contest content stored in bot_settings."""

    def __init__(self, settings_repo: SettingsRepository) -> None:
        self.settings_repo = settings_repo

    async def get_promo_content(self) -> MediaContent:
        values = await self.settings_repo.get_many(
            [KEY_PROMO_MEDIA_ID, KEY_PROMO_MEDIA_TYPE, KEY_PROMO_CAPTION]
        )
        return MediaContent(
            media_id=values.get(KEY_PROMO_MEDIA_ID),
            media_type=values.get(KEY_PROMO_MEDIA_TYPE),
            caption=values.get(KEY_PROMO_CAPTION, DEFAULT_PROMO_CAPTION),
        )

    async def get_prizes_content(self) -> MediaContent:
        values = await self.settings_repo.get_many(
            [KEY_PRIZES_MEDIA_ID, KEY_PRIZES_MEDIA_TYPE, KEY_PRIZES_CAPTION]
        )
        return MediaContent(
            media_id=values.get(KEY_PRIZES_MEDIA_ID),
            media_type=values.get(KEY_PRIZES_MEDIA_TYPE),
            caption=values.get(KEY_PRIZES_CAPTION, DEFAULT_PRIZES_CAPTION),
        )

    async def get_rules_text(self) -> str:
        return await self.settings_repo.get_value(KEY_RULES_TEXT, DEFAULT_RULES_TEXT) or DEFAULT_RULES_TEXT

    async def set_promo_media(self, file_id: str, media_type: str) -> None:
        if media_type not in {"photo", "video"}:
            raise ValidationError("Media type must be 'photo' or 'video'")
        await self.settings_repo.set_value(KEY_PROMO_MEDIA_ID, file_id)
        await self.settings_repo.set_value(KEY_PROMO_MEDIA_TYPE, media_type)

    async def set_promo_caption(self, caption: str) -> None:
        if len(caption) > MAX_MEDIA_CAPTION_LENGTH:
            raise ValidationError(
                f"Caption exceeds Telegram limit ({MAX_MEDIA_CAPTION_LENGTH} chars)"
            )
        await self.settings_repo.set_value(KEY_PROMO_CAPTION, caption)

    async def set_prizes_media(self, file_id: str, media_type: str) -> None:
        if media_type not in {"photo", "video"}:
            raise ValidationError("Media type must be 'photo' or 'video'")
        await self.settings_repo.set_value(KEY_PRIZES_MEDIA_ID, file_id)
        await self.settings_repo.set_value(KEY_PRIZES_MEDIA_TYPE, media_type)

    async def set_prizes_caption(self, caption: str) -> None:
        if len(caption) > MAX_MEDIA_CAPTION_LENGTH:
            raise ValidationError(
                f"Caption exceeds Telegram limit ({MAX_MEDIA_CAPTION_LENGTH} chars)"
            )
        await self.settings_repo.set_value(KEY_PRIZES_CAPTION, caption)

    async def set_rules_text(self, text: str) -> None:
        if len(text) > MAX_TEXT_MESSAGE_LENGTH:
            raise ValidationError(
                f"Text exceeds Telegram limit ({MAX_TEXT_MESSAGE_LENGTH} chars)"
            )
        await self.settings_repo.set_value(KEY_RULES_TEXT, text)
