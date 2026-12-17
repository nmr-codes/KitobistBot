from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin


class User(Base, TimestampMixin):
    """Telegram user participating in the referral contest."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("referred_by IS NULL OR referred_by <> id", name="no_self_referral"),
        Index(
            "ix_users_active_leaderboard",
            text("referral_count DESC"),
            text("registered_at ASC"),
            postgresql_where=text("is_banned = false AND registered_at IS NOT NULL"),
        ),
        Index("ix_users_referred_by", "referred_by"),
        Index("ix_users_created_at", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone_number: Mapped[str | None] = mapped_column(String(20), nullable=True)
    referred_by: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    referral_counted: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("false"),
        nullable=False,
    )
    referral_count: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default=text("0"),
        nullable=False,
    )
    is_banned: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("false"),
        nullable=False,
    )
    registered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    referrer: Mapped[User | None] = relationship(
        "User",
        remote_side="User.id",
        foreign_keys=[referred_by],
        lazy="select",
    )

    @property
    def is_registered(self) -> bool:
        return self.registered_at is not None and self.phone_number is not None
