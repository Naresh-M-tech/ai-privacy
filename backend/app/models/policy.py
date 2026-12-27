"""Privacy policy, statements, and data category models."""

import uuid
from datetime import datetime, timezone
from typing import Optional, List

from sqlalchemy import String, Boolean, DateTime, ForeignKey, Index, Text, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.types import GUID


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class PrivacyPolicy(Base):
    __tablename__ = "privacy_policies"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    app_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("apps.id", ondelete="CASCADE"), nullable=False)
    source_url: Mapped[str] = mapped_column(Text, nullable=False)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    content_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    raw_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    normalized_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    version: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_ai_processing_disclosed: Mapped[bool] = mapped_column(Boolean, default=False)
    crawl_status: Mapped[str] = mapped_column(String(50), default="pending")
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    app: Mapped["App"] = relationship(back_populates="policies")
    statements: Mapped[List["PolicyStatement"]] = relationship(back_populates="policy", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_privacy_policies_app_id", "app_id"),
        Index("ix_privacy_policies_crawl_status", "crawl_status"),
    )


class PolicyStatement(Base):
    __tablename__ = "policy_statements"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    policy_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("privacy_policies.id", ondelete="CASCADE"), nullable=False)
    statement_type: Mapped[str] = mapped_column(String(50), nullable=False)
    statement_text: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    extracted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    source_reference: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    policy: Mapped["PrivacyPolicy"] = relationship(back_populates="statements")

    __table_args__ = (
        Index("ix_policy_statements_policy_id", "policy_id"),
        Index("ix_policy_statements_statement_type", "statement_type"),
    )


class DataCategory(Base):
    __tablename__ = "data_categories"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_sensitive: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
