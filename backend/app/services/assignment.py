from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple

from sqlalchemy import and_
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.models import (
    AssistanceRequest,
    Mechanic,
    MechanicAvailability,
    MechanicRequestOffer,
    MechanicService,
    RequestStatusHistory,
)
from app.services.geo import haversine_km
from app.services.notifications import record_in_app_notification
from app.services.websocket_manager import ws_manager


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_aware(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def find_eligible_mechanics(
    db: Session,
    *,
    latitude: float,
    longitude: float,
    service_type: str,
    radius_km: float,
    excluded_mechanic_ids: Optional[set] = None,
) -> List[Tuple[Mechanic, float]]:
    """Find approved, online, available mechanics offering the service within radius_km, sorted by distance."""
    excluded = excluded_mechanic_ids or set()
    rows = (
        db.query(Mechanic, MechanicAvailability)
        .join(MechanicAvailability, MechanicAvailability.mechanic_id == Mechanic.id)
        .join(MechanicService, MechanicService.mechanic_id == Mechanic.id)
        .filter(
            Mechanic.verification_status == "approved",
            MechanicAvailability.is_online.is_(True),
            MechanicAvailability.is_available.is_(True),
            MechanicService.service_type == service_type,
            MechanicService.is_active.is_(True),
        )
        .all()
    )

    candidates: List[Tuple[Mechanic, float]] = []
    seen = set()
    for mech, avail in rows:
        if mech.id in excluded or mech.id in seen:
            continue
        m_lat = avail.current_latitude if avail.current_latitude is not None else mech.latitude
        m_lon = avail.current_longitude if avail.current_longitude is not None else mech.longitude
        if m_lat is None or m_lon is None:
            continue
        dist = haversine_km(latitude, longitude, m_lat, m_lon)
        if dist <= radius_km:
            candidates.append((mech, dist))
            seen.add(mech.id)

    candidates.sort(key=lambda item: item[1])
    return candidates


def expire_stale_offers(db: Session, request_id: Optional[str] = None) -> List[MechanicRequestOffer]:
    """Mark overdue pending offers as expired and return them."""
    now = _utcnow()
    q = db.query(MechanicRequestOffer).filter(MechanicRequestOffer.offer_status == "pending")
    if request_id:
        q = q.filter(MechanicRequestOffer.request_id == request_id)
    expired: List[MechanicRequestOffer] = []
    for offer in q.all():
        if _ensure_aware(offer.expires_at) <= now:
            offer.offer_status = "expired"
            offer.responded_at = now
            expired.append(offer)
    if expired:
        db.flush()
    return expired


def dispatch_next_mechanic_offer(
    db: Session,
    req: AssistanceRequest,
    actor_user_id: Optional[str] = None,
) -> Optional[MechanicRequestOffer]:
    """
    Sequential mechanic assignment with automatic radius expansion.
    1. Expire any overdue pending offers for this request.
    2. If an unexpired pending offer already exists or request is already assigned, do nothing.
    3. Search eligible mechanics inside current search_radius_km, expanding step-by-step up to max_radius_km.
    4. Create the next offer with a timeout and notify the mechanic + update user dashboard via WebSocket.
    """
    if req.assigned_mechanic_id or req.status in ("cancelled", "completed", "accepted", "on_the_way", "arrived", "service_in_progress"):
        return None

    expire_stale_offers(db, request_id=req.id)

    active_offer = (
        db.query(MechanicRequestOffer)
        .filter(
            MechanicRequestOffer.request_id == req.id,
            MechanicRequestOffer.offer_status == "pending",
        )
        .first()
    )
    if active_offer:
        return active_offer

    settings = get_settings()
    already_offered = {
        o.mechanic_id
        for o in db.query(MechanicRequestOffer)
        .filter(MechanicRequestOffer.request_id == req.id)
        .all()
    }
    attempt_order = len(already_offered) + 1

    current_radius = max(req.search_radius_km, settings.assignment_initial_radius_km)
    max_radius = max(current_radius, settings.assignment_max_radius_km)
    step = max(1.0, settings.assignment_radius_step_km)

    chosen: Optional[Tuple[Mechanic, float]] = None
    searched_radius = current_radius
    radius = current_radius
    while radius <= max_radius:
        candidates = find_eligible_mechanics(
            db,
            latitude=req.latitude,
            longitude=req.longitude,
            service_type=req.service_type,
            radius_km=radius,
            excluded_mechanic_ids=already_offered,
        )
        if candidates:
            chosen = candidates[0]
            searched_radius = radius
            break
        searched_radius = radius
        if radius == max_radius:
            break
        radius = min(max_radius, radius + step)

    old_status = req.status
    req.search_radius_km = searched_radius

    if not chosen:
        if req.status != "searching_for_mechanic":
            req.status = "searching_for_mechanic"
            db.add(
                RequestStatusHistory(
                    request_id=req.id,
                    old_status=old_status,
                    new_status="searching_for_mechanic",
                    changed_by_user_id=actor_user_id,
                    note=f"No eligible mechanic accepted within {searched_radius:.0f} km radius.",
                )
            )
        db.flush()
        ws_manager.broadcast_sync(
            f"request:{req.id}",
            {
                "event": "no_mechanic_found",
                "request_id": req.id,
                "status": req.status,
                "search_radius_km": searched_radius,
            },
        )
        return None

    mech, dist_km = chosen
    now = _utcnow()
    expires_at = now + timedelta(seconds=settings.assignment_offer_timeout_seconds)

    offer = MechanicRequestOffer(
        request_id=req.id,
        mechanic_id=mech.id,
        attempt_order=attempt_order,
        distance_km=dist_km,
        search_radius_km=searched_radius,
        offer_status="pending",
        offered_at=now,
        expires_at=expires_at,
    )
    db.add(offer)

    if req.status != "searching_for_mechanic":
        req.status = "searching_for_mechanic"
        db.add(
            RequestStatusHistory(
                request_id=req.id,
                old_status=old_status,
                new_status="searching_for_mechanic",
                changed_by_user_id=actor_user_id,
                note=f"Offer #{attempt_order} sent to {mech.workshop_name} ({dist_km:.2f} km away, radius {searched_radius:.0f} km).",
            )
        )
    else:
        db.add(
            RequestStatusHistory(
                request_id=req.id,
                old_status=old_status,
                new_status="searching_for_mechanic",
                changed_by_user_id=actor_user_id,
                note=f"Expanded/sequential offer #{attempt_order} sent to {mech.workshop_name} ({dist_km:.2f} km, radius {searched_radius:.0f} km).",
            )
        )

    record_in_app_notification(
        db,
        user_id=mech.user_id,
        recipient=mech.workshop_name,
        subject=f"New Assistance Request {req.request_code}",
        body=f"New {req.service_type.replace('_', ' ')} request {dist_km:.1f} km away. Respond before timeout.",
        request_id=req.id,
    )
    db.flush()

    event_payload = {
        "event": "offer_dispatched",
        "request_id": req.id,
        "offer_id": offer.id,
        "mechanic_id": mech.id,
        "attempt_order": attempt_order,
        "distance_km": dist_km,
        "search_radius_km": searched_radius,
        "expires_at": expires_at.isoformat(),
    }
    ws_manager.broadcast_sync(f"request:{req.id}", event_payload)
    ws_manager.broadcast_sync(f"mechanic:{mech.id}", event_payload)
    ws_manager.broadcast_sync("admin:ops", event_payload)
    return offer


def accept_mechanic_offer(db: Session, offer: MechanicRequestOffer, mech: Mechanic) -> AssistanceRequest:
    """
    Transaction-safe atomic acceptance preventing duplicate assignments.
    Uses conditional UPDATE on (id, version, assigned_mechanic_id IS NULL) to guarantee
    even concurrent requests on PostgreSQL or SQLite cannot double-assign a request.
    """
    now = _utcnow()
    if offer.mechanic_id != mech.id:
        raise ValueError("Offer does not belong to this mechanic.")
    if offer.offer_status != "pending":
        raise ValueError(f"Offer is no longer pending (current status: {offer.offer_status}).")
    if _ensure_aware(offer.expires_at) <= now:
        offer.offer_status = "expired"
        offer.responded_at = now
        req = db.get(AssistanceRequest, offer.request_id)
        if req:
            dispatch_next_mechanic_offer(db, req, actor_user_id=mech.user_id)
        db.commit()
        raise ValueError("Offer has expired and was passed to the next available mechanic.")

    # Lock request row when on PostgreSQL
    req_q = db.query(AssistanceRequest).filter(AssistanceRequest.id == offer.request_id)
    if db.bind and db.bind.dialect.name == "postgresql":
        req_q = req_q.with_for_update()
    req = req_q.first()
    if not req:
        raise ValueError("Assistance request not found.")
    if req.assigned_mechanic_id is not None or req.status in ("cancelled", "completed"):
        offer.offer_status = "superseded"
        offer.responded_at = now
        db.commit()
        raise ValueError("This request has already been assigned or closed.")

    # Optimistic concurrency guard using conditional UPDATE
    updated = (
        db.query(AssistanceRequest)
        .filter(
            and_(
                AssistanceRequest.id == req.id,
                AssistanceRequest.assigned_mechanic_id.is_(None),
                AssistanceRequest.version == req.version,
            )
        )
        .update(
            {
                AssistanceRequest.assigned_mechanic_id: mech.id,
                AssistanceRequest.status: "accepted",
                AssistanceRequest.version: req.version + 1,
                AssistanceRequest.updated_at: now,
            },
            synchronize_session=False,
        )
    )
    if updated != 1:
        db.rollback()
        raise ValueError("Request was just assigned to another mechanic.")

    offer.offer_status = "accepted"
    offer.responded_at = now

    # Supersede any other pending offers
    db.query(MechanicRequestOffer).filter(
        MechanicRequestOffer.request_id == req.id,
        MechanicRequestOffer.id != offer.id,
        MechanicRequestOffer.offer_status == "pending",
    ).update(
        {
            MechanicRequestOffer.offer_status: "superseded",
            MechanicRequestOffer.responded_at: now,
        },
        synchronize_session=False,
    )

    # Mark mechanic unavailable while handling active job
    avail = db.query(MechanicAvailability).filter(MechanicAvailability.mechanic_id == mech.id).first()
    if avail:
        avail.is_available = False

    db.add(
        RequestStatusHistory(
            request_id=req.id,
            old_status=req.status,
            new_status="mechanic_assigned",
            changed_by_user_id=mech.user_id,
            note=f"Assigned to {mech.workshop_name}.",
        )
    )
    db.add(
        RequestStatusHistory(
            request_id=req.id,
            old_status="mechanic_assigned",
            new_status="accepted",
            changed_by_user_id=mech.user_id,
            note=f"{mech.workshop_name} accepted the assistance request.",
        )
    )

    record_in_app_notification(
        db,
        user_id=req.user_id,
        recipient="customer",
        subject=f"Mechanic Assigned – {req.request_code}",
        body=f"{mech.workshop_name} has accepted your request and is preparing to assist.",
        request_id=req.id,
    )
    db.commit()
    db.refresh(req)

    ws_manager.broadcast_sync(
        f"request:{req.id}",
        {
            "event": "status_updated",
            "request_id": req.id,
            "status": "accepted",
            "assigned_mechanic_id": mech.id,
            "workshop_name": mech.workshop_name,
        },
    )
    ws_manager.broadcast_sync(f"user:{req.user_id}", {"event": "request_accepted", "request_id": req.id})
    ws_manager.broadcast_sync("admin:ops", {"event": "request_accepted", "request_id": req.id})
    return req


def reject_mechanic_offer(
    db: Session,
    offer: MechanicRequestOffer,
    mech: Mechanic,
    reason: Optional[str] = None,
) -> Optional[MechanicRequestOffer]:
    if offer.mechanic_id != mech.id:
        raise ValueError("Offer does not belong to this mechanic.")
    if offer.offer_status != "pending":
        raise ValueError(f"Offer is no longer pending (current status: {offer.offer_status}).")

    offer.offer_status = "rejected"
    offer.rejection_reason = reason
    offer.responded_at = _utcnow()
    db.flush()

    req = db.get(AssistanceRequest, offer.request_id)
    next_offer = None
    if req and not req.assigned_mechanic_id and req.status not in ("cancelled", "completed"):
        db.add(
            RequestStatusHistory(
                request_id=req.id,
                old_status=req.status,
                new_status="searching_for_mechanic",
                changed_by_user_id=mech.user_id,
                note=f"{mech.workshop_name} declined ({reason or 'no reason given'}). Searching next mechanic.",
            )
        )
        next_offer = dispatch_next_mechanic_offer(db, req, actor_user_id=mech.user_id)
    db.commit()
    return next_offer
