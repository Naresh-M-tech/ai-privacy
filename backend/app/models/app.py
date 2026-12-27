"""App and version models."""

import uuid
from datetime import datetime, timezone
from typing import Optional, List

from sqlalchemy import String, Boolean, DateTime, ForeignKey, Text, Integer, Float, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.types import GUID, JSONType


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class App(Base):
    __tablename__ = "apps"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    package_name: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    app_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    developer: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    version_code: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    version_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_installed: Mapped[bool] = mapped_column(Boolean, default=False)
    privacy_policy_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    data_collected: Mapped[Optional[list]] = mapped_column(JSONType(), nullable=True)
    data_shared: Mapped[Optional[list]] = mapped_column(JSONType(), nullable=True)
    trackers_detected: Mapped[Optional[list]] = mapped_column(JSONType(), nullable=True)
    ai_training_disclosed: Mapped[bool] = mapped_column(Boolean, default=False)
    risk_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    updated_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), onupdate=utc_now)

    versions: Mapped[List["AppVersion"]] = relationship(back_populates="app", cascade="all, delete-orphan")
    permissions: Mapped[List["Permission"]] = relationship(back_populates="app", cascade="all, delete-orphan")
    sdk_evidence: Mapped[List["AppSDKEvidence"]] = relationship(back_populates="app", cascade="all, delete-orphan")
    policies: Mapped[List["PrivacyPolicy"]] = relationship(back_populates="app", cascade="all, delete-orphan")
    findings: Mapped[List["Finding"]] = relationship(back_populates="app", cascade="all, delete-orphan")
    risk_assessments: Mapped[List["RiskAssessment"]] = relationship(back_populates="app", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_apps_category", "category"),
    )


class AppVersion(Base):
    __tablename__ = "app_versions"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    app_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("apps.id", ondelete="CASCADE"), nullable=False)
    version_code: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    version_name: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    release_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    app: Mapped["App"] = relationship(back_populates="versions")

    __table_args__ = (Index("ix_app_versions_app_id", "app_id"),)
