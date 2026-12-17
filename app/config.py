from __future__ import annotations

from typing import Annotated, Any, Literal
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    bot_token: SecretStr = Field(..., description="Telegram Bot API token")
    admin_ids: Annotated[list[int], NoDecode] = Field(
        default_factory=list, description="Authorized admin Telegram IDs"
    )

    database_url: str = Field(..., description="PostgreSQL connection string")
    db_ssl_mode: Literal["require", "verify-ca", "verify-full", "prefer", "disable"] = "require"
    db_pooler_mode: bool = False
    db_pool_size: int = Field(default=10, ge=1, le=100)
    db_max_overflow: int = Field(default=20, ge=0, le=100)
    db_echo: bool = False

    redis_url: str | None = Field(default=None, description="Optional Redis URL for FSM and cache")

    broadcast_rate_limit: int = Field(default=25, ge=1, le=30)
    subscription_check_cache_ttl: int = Field(default=0, ge=0)
    log_level: str = "INFO"

    @field_validator("admin_ids", mode="before")
    @classmethod
    def parse_admin_ids(cls, value: Any) -> list[int]:
        """Parse comma-separated, JSON-like, or integer admin IDs."""
        if value is None or value == "":
            return []
        if isinstance(value, int):
            return [value]
        if isinstance(value, (list, tuple, set)):
            return [int(item) for item in value]
        if isinstance(value, str):
            cleaned = value.strip().strip("[]")
            if not cleaned:
                return []
            return [int(part.strip()) for part in cleaned.split(",") if part.strip()]
        raise ValueError("Invalid ADMIN_IDS format")

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, value: str) -> str:
        """Ensure asyncpg driver scheme is used and strip unsupported query params."""
        if not isinstance(value, str) or not value.strip():
            raise ValueError("DATABASE_URL must be a non-empty string")
        url = value.strip()
        if url.startswith("postgres://"):
            url = "postgresql+asyncpg://" + url[len("postgres://") :]
        elif url.startswith("postgresql://"):
            url = "postgresql+asyncpg://" + url[len("postgresql://") :]

        parsed = urlparse(url)
        if parsed.query:
            # asyncpg rejects sslmode/pgbouncer in URL query params
            filtered_qs = [
                (k, v)
                for k, v in parse_qsl(parsed.query, keep_blank_values=True)
                if k.lower() not in {"sslmode", "pgbouncer"}
            ]
            url = urlunparse(parsed._replace(query=urlencode(filtered_qs)))
        return url

    @field_validator("redis_url", mode="before")
    @classmethod
    def empty_str_to_none(cls, value: str | None) -> str | None:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @property
    def admin_id_set(self) -> frozenset[int]:
        return frozenset(self.admin_ids)

    @property
    def is_pooler(self) -> bool:
        """Detect Supabase transaction pooler (port 6543) or explicit pooler mode."""
        return self.db_pooler_mode or ":6543/" in self.database_url


def get_settings() -> Settings:
    """Instantiate settings from the current environment."""
    return Settings()
