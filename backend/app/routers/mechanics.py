from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user, require_roles
from app.models.models import (
    AssistanceRequest,
    LiveLocation,
    Mechanic,
    MechanicAvailability,
    MechanicRequestOffer,
    MechanicService,
    Profile,
    User,
)
from app.schemas.mechanic import (
    AvailabilityUpdate,
    MechanicProfileUpdate,
    MechanicServiceUpsert,
    OfferRejectRequest,
)
from app.services.assignment import accept_mechanic_offer, expire_stale_offers, reject_mechanic_offer
from app.services.geo import build_navigation_links, estimate_eta_minutes, haversine_km

router = APIRouter(prefix="/api/v1/mechanics", tags=["Mechanics & Discovery"])


def _get_mechanic_or_404(db: Session, user: User) -> Mechanic:
    mech = db.query(Mechanic).filter(Mechanic.user_id == user.id).first()
    if not mech:
        raise HTTPException(status_code=404, detail="Mechanic profile not found.")
    return mech


def serialize_mechanic(db: Session, mech: Mechanic, distance_km: Optional[float] = None) -> dict:
    user = db.get(User, mech.user_id)
    profile = db.query(Profile).filter(Profile.user_id == mech.user_id).first()
    avail = db.query(MechanicAvailability).filter(MechanicAvailability.mechanic_id == mech.id).first()
    services = db.query(MechanicService).filter(MechanicService.mechanic_id == mech.id).all()
    lat = avail.current_latitude if avail and avail.current_latitude is not None else mech.latitude
    lon = avail.current_longitude if avail and avail.current_longitude is not None else mech.longitude

    return {
        "id": mech.id,
        "user_id": mech.user_id,
        "name": profile.full_name if profile else mech.workshop_name,
        "email": user.email if user else None,
        "phone": user.phone if user else None,
        "is_email_verified": user.is_email_verified if user else False,
        "is_phone_verified": user.is_phone_verified if user else False,
        "workshop_name": mech.workshop_name,
        "address": mech.address,
        "city": mech.city,
        "experience_years": mech.experience_years,
        "bio": mech.bio,
        "latitude": lat,
        "longitude": lon,
        "service_radius_km": mech.service_radius_km,
        "verification_status": mech.verification_status,
        "verification_notes": mech.verification_notes,
        "avg_rating": round(float(mech.avg_rating or 0), 2),
        "total_reviews": mech.total_reviews,
        "completed_jobs": mech.completed_jobs,
        "distance_km": distance_km,
        "eta_minutes": estimate_eta_minutes(distance_km) if distance_km is not None else None,
        "navigation": build_navigation_links(lat, lon),
        "availability": {
            "is_online": avail.is_online if avail else False,
            "is_available": avail.is_available if avail else False,
            "working_hours_start": avail.working_hours_start if avail else "00:00",
            "working_hours_end": avail.working_hours_end if avail else "23:59",
            "last_location_at": avail.last_location_at.isoformat() if avail and avail.last_location_at else None,
        },
        "services": [
            {
                "id": s.id,
                "service_type": s.service_type,
                "base_price": float(s.base_price),
                "is_active": s.is_active,
                "description": s.description,
            }
            for s in services
        ],
    }


@router.get("/nearby")
def discover_nearby_mechanics(
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(default=25.0, ge=1, le=200),
    service_type: Optional[str] = Query(default=None),
    only_online: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    """Discover approved mechanics with real saved coordinates near (lat, lng). Never returns fake live locations."""
    q = (
        db.query(Mechanic, MechanicAvailability)
        .outerjoin(MechanicAvailability, MechanicAvailability.mechanic_id == Mechanic.id)
        .filter(Mechanic.verification_status == "approved")
    )
    if service_type:
        q = q.join(MechanicService, MechanicService.mechanic_id == Mechanic.id).filter(
            MechanicService.service_type == service_type,
            MechanicService.is_active.is_(True),
        )
    if only_online:
        q = q.filter(
            MechanicAvailability.is_online.is_(True),
            MechanicAvailability.is_available.is_(True),
        )

    results = []
    seen = set()
    for mech, avail in q.all():
        if mech.id in seen:
            continue
        m_lat = avail.current_latitude if avail and avail.current_latitude is not None else mech.latitude
        m_lon = avail.current_longitude if avail and avail.current_longitude is not None else mech.longitude
        if m_lat is None or m_lon is None:
            continue
        dist = haversine_km(lat, lng, m_lat, m_lon)
        if dist <= radius_km:
            data = serialize_mechanic(db, mech, distance_km=dist)
            # Don't leak private email in public discovery list
            data.pop("email", None)
            results.append(data)
            seen.add(mech.id)

    results.sort(key=lambda item: item["distance_km"])
    return {
        "origin": {"latitude": lat, "longitude": lng},
        "radius_km": radius_km,
        "count": len(results),
        "mechanics": results,
    }


@router.get("/me")
def get_my_mechanic_profile(
    user: User = Depends(require_roles(["mechanic"])),
    db: Session = Depends(get_db),
):
    mech = _get_mechanic_or_404(db, user)
    return serialize_mechanic(db, mech)


@router.put("/me")
def update_my_mechanic_profile(
    payload: MechanicProfileUpdate,
    user: User = Depends(require_roles(["mechanic"])),
    db: Session = Depends(get_db),
):
    mech = _get_mechanic_or_404(db, user)
    for field in (
        "workshop_name",
        "address",
        "city",
        "experience_years",
        "bio",
        "latitude",
        "longitude",
        "service_radius_km",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(mech, field, val.strip() if isinstance(val, str) else val)
    db.commit()
    db.refresh(mech)
    return serialize_mechanic(db, mech)


@router.post("/me/services", status_code=status.HTTP_201_CREATED)
def upsert_mechanic_service(
    payload: MechanicServiceUpsert,
    user: User = Depends(require_roles(["mechanic"])),
    db: Session = Depends(get_db),
):
    mech = _get_mechanic_or_404(db, user)
    svc = (
        db.query(MechanicService)
        .filter(
            MechanicService.mechanic_id == mech.id,
            MechanicService.service_type == payload.service_type,
        )
        .first()
    )
    if svc:
        svc.base_price = payload.base_price
        svc.is_active = payload.is_active
        svc.description = payload.description
    else:
        svc = MechanicService(
            mechanic_id=mech.id,
            service_type=payload.service_type,
            base_price=payload.base_price,
            is_active=payload.is_active,
            description=payload.description,
        )
        db.add(svc)
    db.commit()
    db.refresh(svc)
    return {
        "id": svc.id,
        "service_type": svc.service_type,
        "base_price": float(svc.base_price),
        "is_active": svc.is_active,
        "description": svc.description,
    }


@router.delete("/me/services/{service_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_mechanic_service(
    service_id: str,
    user: User = Depends(require_roles(["mechanic"])),
    db: Session = Depends(get_db),
):
    mech = _get_mechanic_or_404(db, user)
    svc = (
        db.query(MechanicService)
        .filter(MechanicService.id == service_id, MechanicService.mechanic_id == mech.id)
        .first()
    )
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found.")
    db.delete(svc)
    db.commit()
    return None


@router.put("/me/availability")
def update_availability(
    payload: AvailabilityUpdate,
    user: User = Depends(require_roles(["mechanic"])),
    db: Session = Depends(get_db),
):
    mech = _get_mechanic_or_404(db, user)
    if payload.is_online is True and mech.verification_status != "approved":
        raise HTTPException(
            status_code=403,
            detail="Your workshop must be approved by an administrator before going online.",
        )

    avail = db.query(MechanicAvailability).filter(MechanicAvailability.mechanic_id == mech.id).first()
    if not avail:
        avail = MechanicAvailability(mechanic_id=mech.id)
        db.add(avail)

    now = datetime.now(timezone.utc)
    if payload.is_online is not None:
        avail.is_online = payload.is_online
    if payload.is_available is not None:
        avail.is_available = payload.is_available
    if payload.working_hours_start is not None:
        avail.working_hours_start = payload.working_hours_start
    if payload.working_hours_end is not None:
        avail.working_hours_end = payload.working_hours_end
    if payload.current_latitude is not None and payload.current_longitude is not None:
        avail.current_latitude = payload.current_latitude
        avail.current_longitude = payload.current_longitude
        avail.last_location_at = now
        if mech.latitude is None or mech.longitude is None:
            mech.latitude = payload.current_latitude
            mech.longitude = payload.current_longitude
        db.add(
            LiveLocation(
                user_id=user.id,
                role="mechanic",
                latitude=payload.current_latitude,
                longitude=payload.current_longitude,
                source="browser_gps",
                recorded_at=now,
            )
        )
    db.commit()
    return serialize_mechanic(db, mech)["availability"]


@router.get("/me/offers")
def list_my_offers(
    user: User = Depends(require_roles(["mechanic"])),
    db: Session = Depends(get_db),
):
    mech = _get_mechanic_or_404(db, user)
    expire_stale_offers(db)
    db.commit()
    offers = (
        db.query(MechanicRequestOffer)
        .filter(MechanicRequestOffer.mechanic_id == mech.id)
        .order_by(MechanicRequestOffer.offered_at.desc())
        .limit(50)
        .all()
    )
    out = []
    for o in offers:
        req = db.get(AssistanceRequest, o.request_id)
        out.append(
            {
                "id": o.id,
                "request_id": o.request_id,
                "request_code": req.request_code if req else None,
                "service_type": req.service_type if req else None,
                "description": req.description if req else None,
                "location_address": req.location_address if req else None,
                "latitude": req.latitude if req else None,
                "longitude": req.longitude if req else None,
                "estimated_amount": float(req.estimated_amount) if req else None,
                "distance_km": o.distance_km,
                "attempt_order": o.attempt_order,
                "offer_status": o.offer_status,
                "offered_at": o.offered_at.isoformat() if o.offered_at else None,
                "expires_at": o.expires_at.isoformat() if o.expires_at else None,
                "responded_at": o.responded_at.isoformat() if o.responded_at else None,
            }
        )
    return out


@router.post("/me/offers/{offer_id}/accept")
def accept_offer(
    offer_id: str,
    user: User = Depends(require_roles(["mechanic"])),
    db: Session = Depends(get_db),
):
    mech = _get_mechanic_or_404(db, user)
    if mech.verification_status != "approved":
        raise HTTPException(status_code=403, detail="Only approved mechanics can accept requests.")
    offer = db.get(MechanicRequestOffer, offer_id)
    if not offer or offer.mechanic_id != mech.id:
        raise HTTPException(status_code=404, detail="Offer not found.")
    try:
        req = accept_mechanic_offer(db, offer, mech)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {
        "message": "Request accepted successfully.",
        "request_id": req.id,
        "request_code": req.request_code,
        "status": req.status,
    }


@router.post("/me/offers/{offer_id}/reject")
def reject_offer(
    offer_id: str,
    payload: OfferRejectRequest,
    user: User = Depends(require_roles(["mechanic"])),
    db: Session = Depends(get_db),
):
    mech = _get_mechanic_or_404(db, user)
    offer = db.get(MechanicRequestOffer, offer_id)
    if not offer or offer.mechanic_id != mech.id:
        raise HTTPException(status_code=404, detail="Offer not found.")
    try:
        next_offer = reject_mechanic_offer(db, offer, mech, reason=payload.reason)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return {
        "message": "Offer rejected. Request forwarded to next eligible mechanic." if next_offer else "Offer rejected. No additional eligible mechanics found within max radius.",
        "next_offer_id": next_offer.id if next_offer else None,
    }


@router.get("/me/jobs")
def list_my_jobs(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    user: User = Depends(require_roles(["mechanic"])),
    db: Session = Depends(get_db),
):
    mech = _get_mechanic_or_404(db, user)
    q = db.query(AssistanceRequest).filter(AssistanceRequest.assigned_mechanic_id == mech.id)
    if status_filter:
        q = q.filter(AssistanceRequest.status == status_filter)
    jobs = q.order_by(AssistanceRequest.updated_at.desc()).all()
    results = []
    for req in jobs:
        cust = db.get(User, req.user_id)
        cust_profile = db.query(Profile).filter(Profile.user_id == req.user_id).first()
        results.append(
            {
                "id": req.id,
                "request_code": req.request_code,
                "service_type": req.service_type,
                "status": req.status,
                "description": req.description,
                "latitude": req.latitude,
                "longitude": req.longitude,
                "location_address": req.location_address,
                "estimated_amount": float(req.estimated_amount),
                "final_amount": float(req.final_amount) if req.final_amount is not None else None,
                "customer_name": cust_profile.full_name if cust_profile else "Customer",
                "customer_phone": cust.phone if cust else None,
                "navigation": build_navigation_links(req.latitude, req.longitude),
                "created_at": req.created_at.isoformat() if req.created_at else None,
                "updated_at": req.updated_at.isoformat() if req.updated_at else None,
                "completed_at": req.completed_at.isoformat() if req.completed_at else None,
            }
        )
    return results


@router.get("/{mechanic_id}")
def get_mechanic_detail(mechanic_id: str, db: Session = Depends(get_db)):
    mech = db.get(Mechanic, mechanic_id)
    if not mech or mech.verification_status != "approved":
        raise HTTPException(status_code=404, detail="Mechanic not found.")
    data = serialize_mechanic(db, mech)
    data.pop("email", None)
    return data
