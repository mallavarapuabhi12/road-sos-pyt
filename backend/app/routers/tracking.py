from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import AssistanceRequest, LiveLocation, Mechanic, MechanicAvailability, Profile, User
from app.schemas.request import LiveLocationPost
from app.services.websocket_manager import ws_manager

router = APIRouter(prefix="/api/v1/tracking", tags=["Live Tracking & GPS"])


@router.post("/location")
def post_live_location(
    payload: LiveLocationPost,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Record a real GPS or manual location ping from an active user or mechanic session."""
    now = datetime.now(timezone.utc)
    if payload.request_id:
        req = db.get(AssistanceRequest, payload.request_id)
        if not req:
            raise HTTPException(status_code=404, detail="Assistance request not found.")
        mech = db.query(Mechanic).filter(Mechanic.user_id == user.id).first() if user.role == "mechanic" else None
        if req.user_id != user.id and (not mech or req.assigned_mechanic_id != mech.id) and user.role != "admin":
            raise HTTPException(status_code=403, detail="Not authorized to update location for this request.")

    loc = LiveLocation(
        request_id=payload.request_id,
        user_id=user.id,
        role=user.role,
        latitude=payload.latitude,
        longitude=payload.longitude,
        accuracy_meters=payload.accuracy_meters,
        heading=payload.heading,
        speed_mps=payload.speed_mps,
        source=payload.source,
        recorded_at=now,
    )
    db.add(loc)

    profile = db.query(Profile).filter(Profile.user_id == user.id).first()
    if profile:
        profile.last_latitude = payload.latitude
        profile.last_longitude = payload.longitude
        profile.last_location_at = now

    if user.role == "mechanic":
        mech = db.query(Mechanic).filter(Mechanic.user_id == user.id).first()
        if mech:
            avail = db.query(MechanicAvailability).filter(MechanicAvailability.mechanic_id == mech.id).first()
            if avail:
                avail.current_latitude = payload.latitude
                avail.current_longitude = payload.longitude
                avail.last_location_at = now

    db.commit()

    event = {
        "event": "location_updated",
        "request_id": payload.request_id,
        "role": user.role,
        "latitude": payload.latitude,
        "longitude": payload.longitude,
        "accuracy_meters": payload.accuracy_meters,
        "source": payload.source,
        "recorded_at": now.isoformat(),
    }
    if payload.request_id:
        ws_manager.broadcast_sync(f"request:{payload.request_id}", event)
    return event


@router.get("/requests/{request_id}")
def get_request_tracking(
    request_id: str,
    limit: int = Query(default=20, ge=1, le=200),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = db.get(AssistanceRequest, request_id)
    if not req:
        raise HTTPException(status_code=404, detail="Assistance request not found.")
    mech = db.query(Mechanic).filter(Mechanic.user_id == user.id).first() if user.role == "mechanic" else None
    if req.user_id != user.id and (not mech or req.assigned_mechanic_id != mech.id) and user.role != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to view tracking data.")

    pings = (
        db.query(LiveLocation)
        .filter(LiveLocation.request_id == req.id)
        .order_by(LiveLocation.recorded_at.desc())
        .limit(limit)
        .all()
    )
    mech_last = None
    if req.assigned_mechanic_id:
        assigned_mech = db.get(Mechanic, req.assigned_mechanic_id)
        if assigned_mech:
            avail = db.query(MechanicAvailability).filter(MechanicAvailability.mechanic_id == assigned_mech.id).first()
            if avail and avail.current_latitude is not None and avail.current_longitude is not None:
                mech_last = {
                    "latitude": avail.current_latitude,
                    "longitude": avail.current_longitude,
                    "last_location_at": avail.last_location_at.isoformat() if avail.last_location_at else None,
                    "note": "Live GPS updates occur while the mechanic app is active with location permission granted.",
                }

    return {
        "request_id": req.id,
        "status": req.status,
        "customer_location": {
            "latitude": req.latitude,
            "longitude": req.longitude,
            "address": req.location_address,
        },
        "mechanic_last_location": mech_last,
        "history": [
            {
                "id": p.id,
                "role": p.role,
                "latitude": p.latitude,
                "longitude": p.longitude,
                "accuracy_meters": p.accuracy_meters,
                "source": p.source,
                "recorded_at": p.recorded_at.isoformat() if p.recorded_at else None,
            }
            for p in pings
        ],
    }
