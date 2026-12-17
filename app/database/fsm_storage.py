from __future__ import annotations

from typing import Any

from aiogram.fsm.state import State
from aiogram.fsm.storage.base import BaseStorage, StateType, StorageKey
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.database.models.fsm_state import FSMState


class PostgresFSMStorage(BaseStorage):
    """PostgreSQL-backed FSM storage for aiogram 3 when Redis is not configured."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self._session_factory = session_factory

    @staticmethod
    def _make_key(key: StorageKey) -> str:
        return f"{key.bot_id}:{key.chat_id}:{key.user_id}:{key.destiny}"

    async def set_state(self, key: StorageKey, state: StateType = None) -> None:
        state_str = state.state if isinstance(state, State) else state
        storage_key = self._make_key(key)
        async with self._session_factory() as session:
            async with session.begin():
                stmt = (
                    pg_insert(FSMState)
                    .values(key=storage_key, state=state_str, data={})
                    .on_conflict_do_update(
                        index_elements=[FSMState.key],
                        set_={"state": state_str},
                    )
                )
                await session.execute(stmt)

    async def get_state(self, key: StorageKey) -> str | None:
        storage_key = self._make_key(key)
        async with self._session_factory() as session:
            result = await session.execute(
                select(FSMState.state).where(FSMState.key == storage_key)
            )
            return result.scalar_one_or_none()

    async def set_data(self, key: StorageKey, data: dict[str, Any]) -> None:
        storage_key = self._make_key(key)
        async with self._session_factory() as session:
            async with session.begin():
                stmt = (
                    pg_insert(FSMState)
                    .values(key=storage_key, state=None, data=dict(data))
                    .on_conflict_do_update(
                        index_elements=[FSMState.key],
                        set_={"data": dict(data)},
                    )
                )
                await session.execute(stmt)

    async def get_data(self, key: StorageKey) -> dict[str, Any]:
        storage_key = self._make_key(key)
        async with self._session_factory() as session:
            result = await session.execute(
                select(FSMState.data).where(FSMState.key == storage_key)
            )
            data = result.scalar_one_or_none()
            return dict(data) if data else {}

    async def close(self) -> None:
        # Engine lifecycle is managed by the application entrypoint.
        return None

    async def clear_state(self, key: StorageKey) -> None:
        storage_key = self._make_key(key)
        async with self._session_factory() as session:
            async with session.begin():
                await session.execute(delete(FSMState).where(FSMState.key == storage_key))
