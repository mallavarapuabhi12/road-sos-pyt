import secrets
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.i18n import get_service_label, get_status_label
from app.core.security import get_current_user
from app.models.models import (
    AssistanceRequest,
    FuelDeliveryRequest,
    Mechanic,
    MechanicAvailability,
    MechanicRequestOffer,
    Profile,
    RequestStatusHistory,
    TowingRequest,
    User,
    UserPreference,
    Vehicle,
)
from app.schemas.request import AssistanceRequestCreate, RequestStatusUpdate
from app.services.assignment import dispatch_next_mechanic_offer, expire_stale_offers
from app.services.geo import build_navigation_links, estimate_eta_minutes, haversine_km
from app.services.notifications import record_in_app_notification
from app.services.websocket_manager import ws_manager

router = APIRouter(prefix="/api/v1/requests", tags=["Assistance Requests"])

SERVICE_BASE_PRICES = {
    "engine_problem": 599.0,
    "battery_problem": 399.0,
    "tyre_puncture": 249.0,
    "fuel_problem": 349.0,
    "starting_problem": 399.0,
    "electrical_problem": 499.0,
    "general_repair": 449.0,
    "towing": 1299.0,
    "emergency_fuel_delivery": 299.0,
}

MECHANIC_ALLOWED_TRANSITIONS = {
    "accepted": {"on_the_way", "cancelled"},
    "on_the_way": {"arrived", "cancelled"},
    "arrived": {"service_in_progress", "cancelled"},
    "service_in_progress": {"completed", "cancelled"},
}


def serialize_request(db: Session, req: AssistanceRequest, lang: str = "en") -> dict:
    mech_info = None
    if req.assigned_mechanic_id:
        mech = db.get(Mechanic, req.assigned_mechanic_id)
        if mech:
            m_user = db.get(User, mech.user_id)
            m_prof = db.query(Profile).filter(Profile.user_id == mech.user_id).first()
            avail = db.query(MechanicAvailability).filter(MechanicAvailability.mechanic_id == mech.id).first()
            m_lat = avail.current_latitude if avail and avail.current_latitude is not None else mech.latitude
            m_lon = avail.current_longitude if avail and avail.current_longitude is not None else mech.longitude
            dist = haversine_km(req.latitude, req.longitude, m_lat, m_lon) if m_lat is not None and m_lon is not None else None
            mech_info = {
                "id": mech.id,
                "name": m_prof.full_name if m_prof else mech.workshop_name,
                "workshop_name": mech.workshop_name,
                "phone": m_user.phone if m_user else None,
                "address": mech.address,
                "avg_rating": round(float(mech.avg_rating or 0), 2),
                "latitude": m_lat,
                "longitude": m_lon,
                "last_location_at": avail.last_location_at.isoformat() if avail and avail.last_location_at else None,
                "distance_km": dist,
                "eta_minutes": estimate_eta_minutes(dist) if dist is not None else None,
                "navigation": build_navigation_links(m_lat, m_lon),
            }

    vehicle = db.get(Vehicle, req.vehicle_id) if req.vehicle_id else None
    history = (
        db.query(RequestStatusHistory)
        .filter(RequestStatusHistory.request_id == req.id)
        .order_by(RequestStatusHistory.created_at.asc())
        .all()
    )
    offers = (
        db.query(MechanicRequestOffer)
        .filter(MechanicRequestOffer.request_id == req.id)
        .order_by(MechanicRequestOffer.attempt_order.asc())
        .all()
    )
    towing = db.query(TowingRequest).filter(TowingRequest.request_id == req.id).first()
    fuel = db.query(FuelDeliveryRequest).filter(FuelDeliveryRequest.request_id == req.id).first()

    return {
        "id": req.id,
        "request_code": req.request_code,
        "user_id": req.user_id,
        "service_type": req.service_type,
        "service_label": get_service_label(req.service_type, lang),
        "status": req.status,
        "status_label": get_status_label(req.status, lang),
        "description": req.description,
        "latitude": req.latitude,
        "longitude": req.longitude,
        "location_address": req.location_address,
        "search_radius_km": req.search_radius_km,
        "estimated_amount": float(req.estimated_amount),
        "final_amount": float(req.final_amount) if req.final_amount is not None else None,
        "cancellation_reason": req.cancellation_reason,
        "navigation": build_navigation_links(req.latitude, req.longitude),
        "vehicle": (
            {
                "id": vehicle.id,
                "manufacturer": vehicle.manufacturer,
                "model": vehicle.model,
                "registration_number": vehicle.registration_number,
                "vehicle_type": vehicle.vehicle_type,
                "fuel_type": vehicle.fuel_type,
            }
            if vehicle
            else None
        ),
        "assigned_mechanic": mech_info,
        "towing_detail": (
            {
                "drop_address": towing.drop_address,
                "drop_latitude": towing.drop_latitude,
                "drop_longitude": towing.drop_longitude,
                "tow_type": towing.tow_type,
                "estimated_distance_km": towing.estimated_distance_km,
            }
            if towing
            else None
        ),
        "fuel_detail": (
            {
                "fuel_type": fuel.fuel_type,
                "litres": fuel.litres,
                "unit_price": float(fuel.unit_price),
            }
            if fuel
            else None
        ),
        "offers": [
            {
                "id": o.id,
                "mechanic_id": o.mechanic_id,
                "attempt_order": o.attempt_order,
                "distance_km": o.distance_km,
                "search_radius_km": o.search_radius_km,
                "offer_status": o.offer_status,
                "rejection_reason": o.rejection_reason,
                "offered_at": o.offered_at.isoformat() if o.offered_at else None,
                "expires_at": o.expires_at.isoformat() if o.expires_at else None,
                "responded_at": o.responded_at.isoformat() if o.responded_at else None,
            }
            for o in offers
        ],
        "status_history": [
            {
                "id": h.id,
                "old_status": h.old_status,
                "new_status": h.new_status,
                "new_status_label": get_status_label(h.new_status, lang),
                "note": h.note,
                "created_at": h.created_at.isoformat() if h.created_at else None,
            }
            for h in history
        ],
        "created_at": req.created_at.isoformat() if req.created_at else None,
        "updated_at": req.updated_at.isoformat() if req.updated_at else None,
        "completed_at": req.completed_at.isoformat() if req.completed_at else None,
    }


def _user_lang(db: Session, user: User) -> str:
    pref = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    return pref.language if pref else "en"


@router.post("", status_code=status.HTTP_201_CREATED)
def create_assistance_request(
    payload: AssistanceRequestCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.vehicle_id:
        veh = db.query(Vehicle).filter(Vehicle.id == payload.vehicle_id, Vehicle.user_id == user.id).first()
        if not veh:
            raise HTTPException(status_code=404, detail="Selected vehicle not found.")

    settings = get_settings()
    base_amount = SERVICE_BASE_PRICES.get(payload.service_type, 399.0)
    if payload.service_type == "emergency_fuel_delivery" and payload.fuel_detail:
        base_amount += payload.fuel_detail.litres * 105.0
    elif payload.service_type == "towing" and payload.towing_detail and payload.towing_detail.estimated_distance_km:
        base_amount += payload.towing_detail.estimated_distance_km * 35.0

    code = f"RS-{secrets.token_hex(3).upper()}"
    req = AssistanceRequest(
        request_code=code,
        user_id=user.id,
        vehicle_id=payload.vehicle_id,
        service_type=payload.service_type,
        status="request_created",
        description=payload.description,
        latitude=payload.latitude,
        longitude=payload.longitude,
        location_address=payload.location_address,
        search_radius_km=settings.assignment_initial_radius_km,
        estimated_amount=round(base_amount, 2),
    )
    db.add(req)
    db.flush()

    db.add(
        RequestStatusHistory(
            request_id=req.id,
            old_status=None,
            new_status="request_created",
            changed_by_user_id=user.id,
            note="Customer submitted roadside assistance request.",
        )
    )

    if payload.service_type == "towing" and payload.towing_detail:
        db.add(
            TowingRequest(
                request_id=req.id,
                drop_address=payload.towing_detail.drop_address,
                drop_latitude=payload.towing_detail.drop_latitude,
                drop_longitude=payload.towing_detail.drop_longitude,
                tow_type=payload.towing_detail.tow_type,
                estimated_distance_km=payload.towing_detail.estimated_distance_km,
            )
        )
    if payload.service_type == "emergency_fuel_delivery" and payload.fuel_detail:
        db.add(
            FuelDeliveryRequest(
                request_id=req.id,
                fuel_type=payload.fuel_detail.fuel_type,
                litres=payload.fuel_detail.litres,
                unit_price=105.00,
            )
        )

    dispatch_next_mechanic_offer(db, req, actor_user_id=user.id)
    db.commit()
    db.refresh(req)

    ws_manager.broadcast_sync(
        "admin:ops",
        {"event": "request_created", "request_id": req.id, "request_code": req.request_code},
    )
    return serialize_request(db, req, lang=_user_lang(db, user))


@router.get("")
def list_my_requests(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(AssistanceRequest).filter(AssistanceRequest.user_id == user.id)
    if status_filter:
        q = q.filter(AssistanceRequest.status == status_filter)
    rows = q.order_by(AssistanceRequest.created_at.desc()).all()
    lang = _user_lang(db, user)
    return [serialize_request(db, r, lang=lang) for r in rows]


@router.get("/{request_id}")
def get_request_detail(
    request_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = db.get(AssistanceRequest, request_id)
    if not req:
        raise HTTPException(status_code=404, detail="Assistance request not found.")
    mech = db.query(Mechanic).filter(Mechanic.user_id == user.id).first() if user.role == "mechanic" else None
    is_owner = req.user_id == user.id
    is_assigned = mech is not None and req.assigned_mechanic_id == mech.id
    is_offered = (
        mech is not None
        and db.query(MechanicRequestOffer)
        .filter(MechanicRequestOffer.request_id == req.id, MechanicRequestOffer.mechanic_id == mech.id)
        .first()
        is not None
    )
    if not (is_owner or is_assigned or is_offered or user.role == "admin"):
        raise HTTPException(status_code=403, detail="Not authorized to view this request.")
    return serialize_request(db, req, lang=_user_lang(db, user))


@router.post("/{request_id}/advance-dispatch")
def advance_dispatch(
    request_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Expire timed-out offers and dispatch the next closest eligible mechanic (expanding radius if needed)."""
    req = db.get(AssistanceRequest, request_id)
    if not req:
        raise HTTPException(status_code=404, detail="Assistance request not found.")
    if req.user_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Not authorized to advance dispatch for this request.")
    expired = expire_stale_offers(db, request_id=req.id)
    next_offer = dispatch_next_mechanic_offer(db, req, actor_user_id=user.id)
    db.commit()
    db.refresh(req)
    return {
        "expired_offers": len(expired),
        "new_offer_id": next_offer.id if next_offer else None,
        "request": serialize_request(db, req, lang=_user_lang(db, user)),
    }


@router.put("/{request_id}/status")
def update_request_status(
    request_id: str,
    payload: RequestStatusUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = db.get(AssistanceRequest, request_id)
    if not req:
        raise HTTPException(status_code=404, detail="Assistance request not found.")

    old_status = req.status
    now = datetime.now(timezone.utc)

    if user.role == "user":
        if req.user_id != user.id:
            raise HTTPException(status_code=403, detail="Not authorized.")
        if payload.status != "cancelled":
            raise HTTPException(status_code=403, detail="Customers can only cancel their own requests.")
        if req.status in ("completed", "cancelled"):
            raise HTTPException(status_code=400, detail=f"Request is already {req.status}.")
        req.cancellation_reason = payload.note
        if req.assigned_mechanic_id:
            avail = db.query(MechanicAvailability).filter(MechanicAvailability.mechanic_id == req.assigned_mechanic_id).first()
            if avail:
                avail.is_available = True
    elif user.role == "mechanic":
        mech = db.query(Mechanic).filter(Mechanic.user_id == user.id).first()
        if not mech or req.assigned_mechanic_id != mech.id:
            raise HTTPException(status_code=403, detail="You are not assigned to this request.")
        allowed = MECHANIC_ALLOWED_TRANSITIONS.get(req.status, set())
        if payload.status not in allowed:
            raise HTTPException(
                status_code=400,
                detail=f"Cannot transition request from '{req.status}' to '{payload.status}'.",
            )
        if payload.status == "completed":
            req.completed_at = now
            req.final_amount = payload.final_amount if payload.final_amount is not None else req.estimated_amount
            mech.completed_jobs = (mech.completed_jobs or 0) + 1
            avail = db.query(MechanicAvailability).filter(MechanicAvailability.mechanic_id == mech.id).first()
            if avail:
                avail.is_available = True
        elif payload.status == "cancelled":
            req.cancellation_reason = payload.note
            avail = db.query(MechanicAvailability).filter(MechanicAvailability.mechanic_id == mech.id).first()
            if avail:
                avail.is_available = True
    elif user.role == "admin":
        if payload.status == "completed":
            req.completed_at = now
            if payload.final_amount is not None:
                req.final_amount = payload.final_amount
        elif payload.status == "cancelled":
            req.cancellation_reason = payload.note
    else:
        raise HTTPException(status_code=403, detail="Not authorized.")

    req.status = payload.status
    req.version += 1
    db.add(
        RequestStatusHistory(
            request_id=req.id,
            old_status=old_status,
            new_status=payload.status,
            changed_by_user_id=user.id,
            note=payload.note,
        )
    )
    if payload.status == "cancelled":
        db.query(MechanicRequestOffer).filter(
            MechanicRequestOffer.request_id == req.id,
            MechanicRequestOffer.offer_status == "pending",
        ).update({MechanicRequestOffer.offer_status: "superseded", MechanicRequestOffer.responded_at: now})

    record_in_app_notification(
        db,
        user_id=req.user_id,
        recipient="customer",
        subject=f"Request {req.request_code} Updated",
        body=f"Your assistance request status is now: {get_status_label(payload.status, 'en')}.",
        request_id=req.id,
    )
    db.commit()
    db.refresh(req)

    ws_payload = {
        "event": "status_updated",
        "request_id": req.id,
        "status": req.status,
        "updated_at": now.isoformat(),
    }
    ws_manager.broadcast_sync(f"request:{req.id}", ws_payload)
    ws_manager.broadcast_sync(f"user:{req.user_id}", ws_payload)
    ws_manager.broadcast_sync("admin:ops", ws_payload)
    return serialize_request(db, req, lang=_user_lang(db, user))
