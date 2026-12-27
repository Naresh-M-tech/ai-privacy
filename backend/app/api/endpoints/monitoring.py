"""Consent-based network metadata monitoring endpoints."""

import uuid
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.device import Device
from app.models.others import BehaviorSession, NetworkEvent
from app.models.user import User
from app.research.pipeline import match_tracker_domain
from app.schemas import MonitoringEventCreate, MonitoringSessionCreate, MonitoringSessionStop

router = APIRouter(tags=["monitoring"])


@router.post("/sessions")
def create_session(
    payload: MonitoringSessionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    device = db.query(Device).filter(
        Device.device_id == payload.device_id,
        Device.user_id == current_user.id,
    ).first()
    session_id = str(uuid.uuid4())
    bs = BehaviorSession(
        user_id=current_user.id,
        device_id=device.id if device else None,
        session_id=session_id,
        is_active=True,
        session_metadata=payload.metadata or {"consent_given": True, "https_inspection": False},
    )
    db.add(bs)
    db.commit()
    db.refresh(bs)
    return {
        "session_id": bs.session_id,
        "device_id": payload.device_id,
        "start_time": bs.start_time.isoformat(),
        "is_active": bs.is_active,
    }


@router.post("/sessions/stop")
def stop_session(
    payload: MonitoringSessionStop,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    bs = db.query(BehaviorSession).filter(
        BehaviorSession.session_id == payload.session_id,
        BehaviorSession.user_id == current_user.id,
    ).first()
    if not bs:
        raise HTTPException(status_code=404, detail="Monitoring session not found")
    now = datetime.now(timezone.utc)
    start = bs.start_time if bs.start_time.tzinfo else bs.start_time.replace(tzinfo=timezone.utc)
    bs.end_time = now
    bs.duration_seconds = max(0, int((now - start).total_seconds()))
    bs.is_active = False
    db.commit()
    return {
        "session_id": bs.session_id,
        "is_active": False,
        "duration_seconds": bs.duration_seconds,
        "end_time": now.isoformat(),
    }


@router.get("/sessions")
def list_sessions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sessions = (
        db.query(BehaviorSession)
        .filter(BehaviorSession.user_id == current_user.id)
        .order_by(BehaviorSession.start_time.desc())
        .all()
    )
    return [
        {
            "id": str(s.id),
            "session_id": s.session_id,
            "device_id": str(s.device_id) if s.device_id else None,
            "start_time": s.start_time.isoformat(),
            "end_time": s.end_time.isoformat() if s.end_time else None,
            "duration_seconds": s.duration_seconds,
            "is_active": s.is_active,
            "session_metadata": s.session_metadata,
        }
        for s in sessions
    ]


@router.post("/events")
def create_event(
    payload: MonitoringEventCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    tracker_match = match_tracker_domain(payload.domain or payload.destination)
    event = NetworkEvent(
        user_id=current_user.id,
        session_id=payload.session_id,
        destination=payload.destination,
        domain=payload.domain,
        ip_address=payload.ip_address,
        port=payload.port,
        protocol=payload.protocol,
        bytes_sent=payload.bytes_sent,
        bytes_received=payload.bytes_received,
        app_attribution=payload.app_attribution or "unknown",
        attribution_confidence=payload.attribution_confidence if payload.attribution_confidence is not None else (0.0 if not payload.app_attribution else 0.7),
        is_tracker=bool(tracker_match),
        event_metadata={"tracker_match": tracker_match} if tracker_match else None,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return {
        "id": str(event.id),
        "session_id": event.session_id,
        "timestamp": event.timestamp.isoformat(),
        "destination": event.destination,
        "domain": event.domain,
        "port": event.port,
        "protocol": event.protocol,
        "bytes_sent": event.bytes_sent,
        "bytes_received": event.bytes_received,
        "app_attribution": event.app_attribution,
        "attribution_confidence": event.attribution_confidence,
        "is_tracker": event.is_tracker,
        "tracker_match": tracker_match,
    }


@router.get("/events")
def list_events(
    session_id: Optional[str] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(NetworkEvent).filter(NetworkEvent.user_id == current_user.id)
    if session_id:
        query = query.filter(NetworkEvent.session_id == session_id)
    events = query.order_by(NetworkEvent.timestamp.desc()).offset(skip).limit(min(limit, 500)).all()
    return [
        {
            "id": str(e.id),
            "session_id": e.session_id,
            "timestamp": e.timestamp.isoformat(),
            "destination": e.destination,
            "domain": e.domain,
            "ip_address": e.ip_address,
            "port": e.port,
            "protocol": e.protocol,
            "bytes_sent": e.bytes_sent,
            "bytes_received": e.bytes_received,
            "app_attribution": e.app_attribution,
            "attribution_confidence": e.attribution_confidence,
            "is_tracker": e.is_tracker,
            "event_metadata": e.event_metadata,
        }
        for e in events
    ]
