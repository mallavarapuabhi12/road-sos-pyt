import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import (
    EmergencyContact,
    Mechanic,
    MechanicAvailability,
    Profile,
    SosRecipient,
    SosRequest,
    User,
)
from app.schemas.sos import SosBatchSyncRequest, SosCreateRequest
from app.services.geo import haversine_km
from app.services.notifications import (
    record_in_app_notification,
    send_email_notification,
    send_twilio_message,
)
from app.services.websocket_manager import ws_manager

router = APIRouter(prefix="/api/v1/sos", tags=["Emergency SOS"])


def serialize_sos(db: Session, sos: SosRequest) -> dict:
    recipients = db.query(SosRecipient).filter(SosRecipient.sos_id == sos.id).all()
    user_prof = db.query(Profile).filter(Profile.user_id == sos.user_id).first()
    user = db.get(User, sos.user_id)
    return {
        "id": sos.id,
        "sos_code": sos.sos_code,
        "client_event_id": sos.client_event_id,
        "user_id": sos.user_id,
        "user_name": user_prof.full_name if user_prof else (user.email if user else "Unknown"),
        "user_phone": user.phone if user else None,
        "latitude": sos.latitude,
        "longitude": sos.longitude,
        "location_source": sos.location_source,
        "location_address": sos.location_address,
        "message": sos.message,
        "status": sos.status,
        "synced_from_offline": sos.synced_from_offline,
        "client_created_at": sos.client_created_at.isoformat() if sos.client_created_at else None,
        "resolution_notes": sos.resolution_notes,
        "created_at": sos.created_at.isoformat() if sos.created_at else None,
        "resolved_at": sos.resolved_at.isoformat() if sos.resolved_at else None,
        "recipients": [
            {
                "id": r.id,
                "recipient_type": r.recipient_type,
                "recipient_name": r.recipient_name,
                "recipient_target": r.recipient_target,
                "channel": r.channel,
                "delivery_status": r.delivery_status,
                "error_detail": r.error_detail,
            }
            for r in recipients
        ],
    }


def _create_and_dispatch_sos(db: Session, user: User, payload: SosCreateRequest) -> tuple[SosRequest, bool]:
    """Create SOS idempotently (using client_event_id) and dispatch honest alerts to admins, contacts, and nearby mechanics."""
    if payload.client_event_id:
        existing = db.query(SosRequest).filter(SosRequest.client_event_id == payload.client_event_id).first()
        if existing:
            return existing, True

    lat = payload.latitude
    lng = payload.longitude
    loc_source = payload.location_source
    profile = db.query(Profile).filter(Profile.user_id == user.id).first()
    if (lat is None or lng is None) and profile and profile.last_latitude is not None and profile.last_longitude is not None:
        lat = profile.last_latitude
        lng = profile.last_longitude
        loc_source = "last_known"
    if lat is None or lng is None:
        loc_source = "unavailable"

    sos_code = f"SOS-{datetime.now(timezone.utc).strftime('%y%m%d')}-{secrets.token_hex(3).upper()}"
    sos = SosRequest(
        sos_code=sos_code,
        client_event_id=payload.client_event_id,
        user_id=user.id,
        latitude=lat,
        longitude=lng,
        location_source=loc_source,
        location_address=payload.location_address,
        message=payload.message or "Emergency roadside SOS triggered.",
        status="active",
        synced_from_offline=payload.synced_from_offline,
        client_created_at=payload.client_created_at,
    )
    db.add(sos)
    db.flush()

    user_name = profile.full_name if profile else user.email
    loc_text = f"https://www.openstreetmap.org/?mlat={lat}&mlon={lng}#map=16/{lat}/{lng}" if (lat is not None and lng is not None) else "Location unavailable"
    alert_body = (
        f"EMERGENCY SOS [{sos_code}] from {user_name} ({user.phone}). "
        f"Message: {sos.message}. Location ({loc_source}): {loc_text}"
    )

    # 1. Notify all active administrators
    admins = db.query(User).filter(User.role == "admin", User.is_active.is_(True)).all()
    for admin in admins:
        log = record_in_app_notification(
            db,
            user_id=admin.id,
            recipient=admin.email,
            subject=f"EMERGENCY SOS: {sos_code}",
            body=alert_body,
            sos_id=sos.id,
        )
        db.add(
            SosRecipient(
                sos_id=sos.id,
                recipient_type="admin",
                recipient_ref_id=admin.id,
                recipient_name="Administrator",
                recipient_target=admin.email,
                channel="in_app",
                delivery_status=log.delivery_status,
            )
        )

    # 2. Notify configured emergency contacts
    contacts = (
        db.query(EmergencyContact)
        .filter(EmergencyContact.user_id == user.id, EmergencyContact.consent_confirmed.is_(True))
        .all()
    )
    for c in contacts:
        if c.notify_sms:
            sms_log = send_twilio_message(
                db, channel="sms", to_phone=c.phone, body=alert_body, user_id=user.id, sos_id=sos.id
            )
            db.add(
                SosRecipient(
                    sos_id=sos.id,
                    recipient_type="emergency_contact",
                    recipient_ref_id=c.id,
                    recipient_name=c.name,
                    recipient_target=c.phone,
                    channel="sms",
                    delivery_status=sms_log.delivery_status,
                    error_detail=sms_log.error_detail,
                )
            )
        if c.notify_whatsapp:
            wa_log = send_twilio_message(
                db, channel="whatsapp", to_phone=c.phone, body=alert_body, user_id=user.id, sos_id=sos.id
            )
            db.add(
                SosRecipient(
                    sos_id=sos.id,
                    recipient_type="emergency_contact",
                    recipient_ref_id=c.id,
                    recipient_name=c.name,
                    recipient_target=c.phone,
                    channel="whatsapp",
                    delivery_status=wa_log.delivery_status,
                    error_detail=wa_log.error_detail,
                )
            )
        if c.notify_email and c.email:
            em_log = send_email_notification(
                db,
                to_email=c.email,
                subject=f"URGENT: ROAD SOS Emergency ({sos_code})",
                body=alert_body,
                user_id=user.id,
                sos_id=sos.id,
            )
            db.add(
                SosRecipient(
                    sos_id=sos.id,
                    recipient_type="emergency_contact",
                    recipient_ref_id=c.id,
                    recipient_name=c.name,
                    recipient_target=c.email,
                    channel="email",
                    delivery_status=em_log.delivery_status,
                    error_detail=em_log.error_detail,
                )
            )

    # 3. Notify nearby approved mechanics (within 25 km if coordinates available)
    if lat is not None and lng is not None:
        mech_rows = (
            db.query(Mechanic, MechanicAvailability)
            .outerjoin(MechanicAvailability, MechanicAvailability.mechanic_id == Mechanic.id)
            .filter(Mechanic.verification_status == "approved")
            .all()
        )
        notified_count = 0
        for mech, avail in mech_rows:
            m_lat = avail.current_latitude if avail and avail.current_latitude is not None else mech.latitude
            m_lon = avail.current_longitude if avail and avail.current_longitude is not None else mech.longitude
            if m_lat is None or m_lon is None:
                continue
            dist = haversine_km(lat, lng, m_lat, m_lon)
            if dist <= 25.0 and notified_count < 10:
                notified_count += 1
                m_log = record_in_app_notification(
                    db,
                    user_id=mech.user_id,
                    recipient=mech.workshop_name,
                    subject=f"Nearby Emergency SOS ({sos_code})",
                    body=f"Emergency SOS {dist:.1f} km from your workshop. {alert_body}",
                    sos_id=sos.id,
                )
                db.add(
                    SosRecipient(
                        sos_id=sos.id,
                        recipient_type="mechanic",
                        recipient_ref_id=mech.id,
                        recipient_name=mech.workshop_name,
                        recipient_target=f"{dist:.1f} km",
                        channel="in_app",
                        delivery_status=m_log.delivery_status,
                    )
                )
                ws_manager.broadcast_sync(
                    f"mechanic:{mech.id}",
                    {"event": "sos_alert", "sos_code": sos_code, "distance_km": dist},
                )

    db.flush()
    ws_manager.broadcast_sync(
        "admin:ops",
        {"event": "sos_triggered", "sos_id": sos.id, "sos_code": sos_code, "latitude": lat, "longitude": lng},
    )
    return sos, False


@router.post("", status_code=status.HTTP_201_CREATED)
def trigger_sos(
    payload: SosCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sos, was_duplicate = _create_and_dispatch_sos(db, user, payload)
    db.commit()
    db.refresh(sos)
    data = serialize_sos(db, sos)
    data["duplicate_prevented"] = was_duplicate
    return data


@router.post("/sync")
def sync_offline_sos(
    payload: SosBatchSyncRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Idempotent offline SOS synchronisation endpoint used by the browser IndexedDB queue."""
    synced = []
    for item in payload.events:
        item.synced_from_offline = True
        sos, dup = _create_and_dispatch_sos(db, user, item)
        synced.append(
            {
                "client_event_id": item.client_event_id,
                "sos_id": sos.id,
                "sos_code": sos.sos_code,
                "status": sos.status,
                "duplicate_prevented": dup,
            }
        )
    db.commit()
    return {"synced_count": len(synced), "results": synced}


@router.get("")
def list_my_sos(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(SosRequest)
        .filter(SosRequest.user_id == user.id)
        .order_by(SosRequest.created_at.desc())
        .all()
    )
    return [serialize_sos(db, s) for s in rows]


@router.get("/{sos_id}")
def get_sos_detail(sos_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sos = db.get(SosRequest, sos_id)
    if not sos:
        raise HTTPException(status_code=404, detail="SOS request not found.")
    if sos.user_id != user.id and user.role != "admin":
        raise HTTPException(status_code=403, detail="Not authorized.")
    return serialize_sos(db, sos)
