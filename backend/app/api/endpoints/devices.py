"""Device management endpoints with user ownership enforcement."""

from datetime import datetime, timezone
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.database.session import get_db
from app.models.device import Device
from app.models.user import User
from app.schemas import DeviceOut, DeviceRegister

router = APIRouter(tags=["devices"])


@router.post("/register", response_model=DeviceOut)
def register_device(
    payload: DeviceRegister,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    now = datetime.now(timezone.utc)
    existing = db.query(Device).filter(Device.device_id == payload.device_id).first()
    if existing:
        if existing.user_id != current_user.id and not current_user.is_superuser:
            raise HTTPException(status_code=403, detail="Device belongs to another user")
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(existing, field, value)
        existing.last_seen_at = now
        existing.is_active = True
        db.commit()
        db.refresh(existing)
        return existing

    device = Device(
        user_id=current_user.id,
        last_seen_at=now,
        **payload.model_dump(),
    )
    db.add(device)
    db.commit()
    db.refresh(device)
    return device


@router.get("", response_model=List[DeviceOut])
def list_devices(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(Device)
        .filter(Device.user_id == current_user.id)
        .order_by(Device.registered_at.desc())
        .all()
    )


@router.delete("/{device_id}")
def delete_device(
    device_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    device = db.query(Device).filter(
        Device.device_id == device_id,
        Device.user_id == current_user.id,
    ).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    db.delete(device)
    db.commit()
    return {"status": "deleted", "device_id": device_id}
