"""Tracker, SDK catalog, and app-SDK evidence models."""

import uuid
from datetime import datetime, timezone
from typing import Optional, List

from sqlalchemy import String, Float, DateTime, ForeignKey, Index, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.types import GUID, JSONType


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Tracker(Base):
    __tablename__ = "trackers"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    domain: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    company: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    evidence: Mapped[List["AppSDKEvidence"]] = relationship(back_populates="tracker")

    __table_args__ = (
        Index("ix_trackers_domain", "domain"),
    )


class SDKCatalog(Base):
    __tablename__ = "sdk_catalog"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    sdk_name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    vendor: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    purpose: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    privacy_policy_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    signature_patterns: Mapped[Optional[list]] = mapped_column(JSONType(), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class AppSDKEvidence(Base):
    __tablename__ = "app_sdk_evidence"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    app_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("apps.id", ondelete="CASCADE"), nullable=False)
    tracker_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("trackers.id", ondelete="SET NULL"), nullable=True)
    sdk_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    evidence_type: Mapped[str] = mapped_column(String(50), default="signature")
    evidence_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    detected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    app: Mapped["App"] = relationship(back_populates="sdk_evidence")
    tracker: Mapped[Optional["Tracker"]] = relationship(back_populates="evidence")

    __table_args__ = (
        Index("ix_app_sdk_evidence_app_id", "app_id"),
        Index("ix_app_sdk_evidence_tracker_id", "tracker_id"),
    )
