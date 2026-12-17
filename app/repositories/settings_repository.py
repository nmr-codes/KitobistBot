from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.bot_setting import BotSetting


class SettingsRepository:
    """Data-access layer for dynamic bot_settings key-value pairs."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_value(self, key: str, default: str | None = None) -> str | None:
        stmt = select(BotSetting.value).where(BotSetting.key == key)
        result = await self.session.execute(stmt)
        val = result.scalar_one_or_none()
        return val if val is not None else default

    async def get_many(self, keys: list[str]) -> dict[str, str]:
        stmt = select(BotSetting).where(BotSetting.key.in_(keys))
        result = await self.session.execute(stmt)
        return {row.key: row.value for row in result.scalars().all()}

    async def set_value(self, key: str, value: str) -> None:
        stmt = (
            pg_insert(BotSetting)
            .values(key=key, value=value)
            .on_conflict_do_update(
                index_elements=[BotSetting.key],
                set_={"value": value},
            )
        )
        await self.session.execute(stmt)

    async def delete_value(self, key: str) -> None:
        await self.session.execute(delete(BotSetting).where(BotSetting.key == key))
