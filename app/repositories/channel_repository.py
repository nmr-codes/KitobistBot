from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models.channel import Channel


class ChannelRepository:
    """Data-access layer for mandatory Telegram channels."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_active_channels(self) -> list[Channel]:
        stmt = (
            select(Channel)
            .where(Channel.is_active.is_(True))
            .order_by(Channel.id.asc())
        )
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_all_channels(self) -> list[Channel]:
        stmt = select(Channel).order_by(Channel.id.asc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_id(self, id_: int) -> Channel | None:
        stmt = select(Channel).where(Channel.id == id_)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_channel_id(self, channel_id: int) -> Channel | None:
        stmt = select(Channel).where(Channel.channel_id == channel_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_channel(
        self, *, channel_id: int, title: str, invite_link: str
    ) -> Channel:
        channel = Channel(
            channel_id=channel_id,
            title=title,
            invite_link=invite_link,
            is_active=True,
        )
        self.session.add(channel)
        await self.session.flush()
        return channel

    async def update_channel(
        self,
        id_: int,
        *,
        title: str | None = None,
        invite_link: str | None = None,
        is_active: bool | None = None,
    ) -> Channel | None:
        channel = await self.get_by_id(id_)
        if channel is None:
            return None
        if title is not None:
            channel.title = title
        if invite_link is not None:
            channel.invite_link = invite_link
        if is_active is not None:
            channel.is_active = is_active
        await self.session.flush()
        return channel

    async def delete_channel(self, id_: int) -> bool:
        stmt = delete(Channel).where(Channel.id == id_)
        result = await self.session.execute(stmt)
        return (result.rowcount or 0) > 0
