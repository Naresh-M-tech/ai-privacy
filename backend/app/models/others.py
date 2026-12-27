"""Network event, behavior session, finding, risk, AI analysis, source, report, scan_history models."""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import String, Boolean, DateTime, ForeignKey, Integer, Index, Text, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.database.types import GUID, JSONType


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class NetworkEvent(Base):
    __tablename__ = "network_events"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    device_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("devices.id", ondelete="SET NULL"), nullable=True)
    session_id: Mapped[Optional[str]] = mapped_column(String(255), index=True, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    destination: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    domain: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    port: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    protocol: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    bytes_sent: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    bytes_received: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    app_attribution: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    attribution_confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    is_tracker: Mapped[bool] = mapped_column(Boolean, default=False)
    event_metadata: Mapped[Optional[dict]] = mapped_column(JSONType(), nullable=True)

    __table_args__ = (
        Index("ix_network_events_user_id", "user_id"),
        Index("ix_network_events_timestamp", "timestamp"),
        Index("ix_network_events_domain", "domain"),
    )


class BehaviorSession(Base):
    __tablename__ = "behavior_sessions"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    device_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("devices.id", ondelete="SET NULL"), nullable=True)
    session_id: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    start_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    end_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    duration_seconds: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    session_metadata: Mapped[Optional[dict]] = mapped_column(JSONType(), nullable=True)


class Finding(Base):
    __tablename__ = "findings"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    app_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("apps.id", ondelete="SET NULL"), nullable=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    source_reference: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    evidence_type: Mapped[str] = mapped_column(String(50), default="disclosed")  # verified, disclosed, inferred, unknown
    processing_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)
    model_method: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    app: Mapped[Optional["App"]] = relationship(back_populates="findings")

    __table_args__ = (
        Index("ix_findings_app_id", "app_id"),
        Index("ix_findings_category", "category"),
        Index("ix_findings_confidence", "confidence"),
    )


class RiskAssessment(Base):
    __tablename__ = "risk_assessments"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    app_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("apps.id", ondelete="CASCADE"), nullable=False)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)
    evidence_coverage: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    confidence_level: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    finding_breakdown: Mapped[Optional[dict]] = mapped_column(JSONType(), nullable=True)
    explanation: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    app: Mapped["App"] = relationship(back_populates="risk_assessments")

    __table_args__ = (
        Index("ix_risk_assessments_app_id", "app_id"),
        Index("ix_risk_assessments_score", "score"),
        Index("ix_risk_assessments_category", "category"),
        Index("ix_risk_assessments_created_at", "created_at"),
    )


class AIAnalysis(Base):
    __tablename__ = "ai_analysis"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    app_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("apps.id", ondelete="SET NULL"), nullable=True)
    analysis_type: Mapped[str] = mapped_column(String(100), nullable=False)
    result: Mapped[dict] = mapped_column(JSONType(), nullable=False)
    model_used: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    confidence: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    __table_args__ = (
        Index("ix_ai_analysis_app_id", "app_id"),
        Index("ix_ai_analysis_analysis_type", "analysis_type"),
    )


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    url: Mapped[str] = mapped_column(Text, nullable=False)
    source_type: Mapped[str] = mapped_column(String(100), nullable=False)
    credibility_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    last_crawled: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    app_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("apps.id", ondelete="SET NULL"), nullable=True)
    scan_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("device_scans.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    report_type: Mapped[str] = mapped_column(String(100), nullable=False)
    content: Mapped[dict] = mapped_column(JSONType(), nullable=False)
    file_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    user: Mapped["User"] = relationship(back_populates="reports")

    __table_args__ = (
        Index("ix_reports_user_id", "user_id"),
        Index("ix_reports_app_id", "app_id"),
        Index("ix_reports_generated_at", "generated_at"),
    )


class ScanHistory(Base):
    __tablename__ = "scan_history"

    id: Mapped[uuid.UUID] = mapped_column(GUID(), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(GUID(), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    device_id: Mapped[Optional[uuid.UUID]] = mapped_column(GUID(), ForeignKey("devices.id", ondelete="SET NULL"), nullable=True)
    scan_type: Mapped[str] = mapped_column(String(50), nullable=False)
    apps_scanned: Mapped[int] = mapped_column(Integer, default=0)
    findings_count: Mapped[int] = mapped_column(Integer, default=0)
    risk_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now)

    __table_args__ = (
        Index("ix_scan_history_user_id", "user_id"),
        Index("ix_scan_history_created_at", "created_at"),
    )
