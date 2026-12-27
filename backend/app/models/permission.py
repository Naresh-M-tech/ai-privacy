"""Permission models."""

import uuid
from datetime import datetime, timezone
from typing import Optional, List

from sqlalchemy import String, Boolean, DateTime, ForeignKey, Index, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.types import GUID


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Permission(Base):
    __tablename__ = "permissions"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    app_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("apps.id", ondelete="CASCADE"), nullable=False)
    permission_name: Mapped[str] = mapped_column(String(255), nullable=False)
    permission_group: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_sensitive: Mapped[bool] = mapped_column(Boolean, default=False)
    is_granted: Mapped[bool] = mapped_column(Boolean, default=False)
    is_runtime: Mapped[bool] = mapped_column(Boolean, default=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    app: Mapped["App"] = relationship(back_populates="permissions")
    history: Mapped[List["AppPermissionHistory"]] = relationship(back_populates="permission", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_permissions_app_id", "app_id"),
        Index("ix_permissions_permission_name", "permission_name"),
        Index("ix_permissions_is_sensitive", "is_sensitive"),
    )


class AppPermissionHistory(Base):
    __tablename__ = "app_permission_history"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    permission_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("permissions.id", ondelete="CASCADE"), nullable=False)
    granted: Mapped[bool] = mapped_column(Boolean, default=False)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    changed_by: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    permission: Mapped["Permission"] = relationship(back_populates="history")

    __table_args__ = (Index("ix_app_permission_history_permission_id", "permission_id"),)
