from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import hash_password, require_admin_roles
from app.models.models import (
    AdminAuditLog,
    AdminRole,
    AssistanceRequest,
    Feedback,
    Mechanic,
    NotificationLog,
    NotificationPreference,
    Payment,
    Profile,
    SosRequest,
    User,
    UserPreference,
)
from app.routers.mechanics import serialize_mechanic
from app.routers.payments import serialize_payment
from app.routers.requests import serialize_request
from app.routers.sos import serialize_sos
from app.schemas.admin import (
    AdminCreateRequest,
    AdminFeedbackUpdateRequest,
    MechanicVerifyRequest,
    UserStatusUpdateRequest,
)
from app.schemas.sos import SosStatusUpdateRequest
from app.services.audit import log_admin_action
from app.services.notifications import record_in_app_notification

router = APIRouter(prefix="/api/v1/admin", tags=["Administration"])


@router.get("/overview")
def admin_overview(
    _admin: User = Depends(require_admin_roles(["operations_admin", "mechanic_verification_admin", "support_admin"])),
    db: Session = Depends(get_db),
):
    revenue = db.query(func.coalesce(func.sum(Payment.amount), 0)).filter(
        Payment.status.in_(["paid", "cash_confirmed"])
    ).scalar()
    return {
        "users_total": db.query(func.count(User.id)).filter(User.role == "user").scalar() or 0,
        "mechanics_total": db.query(func.count(Mechanic.id)).scalar() or 0,
        "mechanics_pending": db.query(func.count(Mechanic.id)).filter(Mechanic.verification_status == "pending").scalar() or 0,
        "mechanics_approved": db.query(func.count(Mechanic.id)).filter(Mechanic.verification_status == "approved").scalar() or 0,
        "requests_total": db.query(func.count(AssistanceRequest.id)).scalar() or 0,
        "requests_active": db.query(func.count(AssistanceRequest.id)).filter(
            AssistanceRequest.status.notin_(["completed", "cancelled"])
        ).scalar() or 0,
        "requests_completed": db.query(func.count(AssistanceRequest.id)).filter(
            AssistanceRequest.status == "completed"
        ).scalar() or 0,
        "sos_active": db.query(func.count(SosRequest.id)).filter(SosRequest.status == "active").scalar() or 0,
        "sos_total": db.query(func.count(SosRequest.id)).scalar() or 0,
        "feedback_open": db.query(func.count(Feedback.id)).filter(Feedback.status == "open").scalar() or 0,
        "confirmed_revenue": float(revenue or 0),
    }


@router.get("/users")
def list_users(
    role: Optional[str] = Query(default=None),
    _admin: User = Depends(require_admin_roles(["operations_admin", "support_admin"])),
    db: Session = Depends(get_db),
):
    q = db.query(User)
    if role:
        q = q.filter(User.role == role)
    users = q.order_by(User.created_at.desc()).limit(200).all()
    out = []
    for u in users:
        prof = db.query(Profile).filter(Profile.user_id == u.id).first()
        ar = db.query(AdminRole).filter(AdminRole.user_id == u.id, AdminRole.is_active.is_(True)).first()
        out.append(
            {
                "id": u.id,
                "email": u.email,
                "phone": u.phone,
                "role": u.role,
                "admin_role": ar.role_name if ar else None,
                "full_name": prof.full_name if prof else "",
                "is_active": u.is_active,
                "is_email_verified": u.is_email_verified,
                "is_phone_verified": u.is_phone_verified,
                "created_at": u.created_at.isoformat() if u.created_at else None,
            }
        )
    return out


@router.put("/users/{user_id}/status")
def toggle_user_status(
    user_id: str,
    payload: UserStatusUpdateRequest,
    request: Request,
    admin: User = Depends(require_admin_roles(["super_admin"])),
    db: Session = Depends(get_db),
):
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(status_code=404, detail="User not found.")
    if target.id == admin.id and not payload.is_active:
        raise HTTPException(status_code=400, detail="You cannot deactivate your own account.")
    target.is_active = payload.is_active
    log_admin_action(
        db,
        admin_user_id=admin.id,
        action="user_status_updated",
        entity_type="user",
        entity_id=target.id,
        details={"is_active": payload.is_active},
        request=request,
    )
    db.commit()
    return {"id": target.id, "is_active": target.is_active}


@router.get("/mechanics")
def list_all_mechanics(
    verification_status: Optional[str] = Query(default=None),
    _admin: User = Depends(require_admin_roles(["mechanic_verification_admin", "operations_admin"])),
    db: Session = Depends(get_db),
):
    q = db.query(Mechanic)
    if verification_status:
        q = q.filter(Mechanic.verification_status == verification_status)
    rows = q.order_by(Mechanic.created_at.desc()).all()
    return [serialize_mechanic(db, m) for m in rows]


@router.put("/mechanics/{mechanic_id}/verify")
def verify_mechanic(
    mechanic_id: str,
    payload: MechanicVerifyRequest,
    request: Request,
    admin: User = Depends(require_admin_roles(["mechanic_verification_admin"])),
    db: Session = Depends(get_db),
):
    mech = db.get(Mechanic, mechanic_id)
    if not mech:
        raise HTTPException(status_code=404, detail="Mechanic not found.")
    mech.verification_status = payload.status
    mech.verification_notes = payload.notes
    mech.verified_by = admin.id
    mech.verified_at = datetime.now(timezone.utc)

    record_in_app_notification(
        db,
        user_id=mech.user_id,
        recipient=mech.workshop_name,
        subject=f"Workshop Verification: {payload.status.title()}",
        body=payload.notes or f"Your workshop verification status is now {payload.status}.",
    )
    log_admin_action(
        db,
        admin_user_id=admin.id,
        action=f"mechanic_{payload.status}",
        entity_type="mechanic",
        entity_id=mech.id,
        details={"notes": payload.notes},
        request=request,
    )
    db.commit()
    db.refresh(mech)
    return serialize_mechanic(db, mech)


@router.get("/requests")
def monitor_requests(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    _admin: User = Depends(require_admin_roles(["operations_admin", "support_admin"])),
    db: Session = Depends(get_db),
):
    q = db.query(AssistanceRequest)
    if status_filter:
        q = q.filter(AssistanceRequest.status == status_filter)
    rows = q.order_by(AssistanceRequest.created_at.desc()).limit(200).all()
    return [serialize_request(db, r) for r in rows]


@router.get("/sos")
def monitor_sos(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    _admin: User = Depends(require_admin_roles(["operations_admin", "support_admin"])),
    db: Session = Depends(get_db),
):
    q = db.query(SosRequest)
    if status_filter:
        q = q.filter(SosRequest.status == status_filter)
    rows = q.order_by(SosRequest.created_at.desc()).limit(200).all()
    return [serialize_sos(db, s) for s in rows]


@router.put("/sos/{sos_id}")
def update_sos_status(
    sos_id: str,
    payload: SosStatusUpdateRequest,
    request: Request,
    admin: User = Depends(require_admin_roles(["operations_admin", "support_admin"])),
    db: Session = Depends(get_db),
):
    sos = db.get(SosRequest, sos_id)
    if not sos:
        raise HTTPException(status_code=404, detail="SOS event not found.")
    sos.status = payload.status
    sos.resolution_notes = payload.resolution_notes
    if payload.status in ("resolved", "cancelled"):
        sos.resolved_by_user_id = admin.id
        sos.resolved_at = datetime.now(timezone.utc)
    log_admin_action(
        db,
        admin_user_id=admin.id,
        action=f"sos_{payload.status}",
        entity_type="sos_request",
        entity_id=sos.id,
        details={"notes": payload.resolution_notes},
        request=request,
    )
    db.commit()
    db.refresh(sos)
    return serialize_sos(db, sos)


@router.get("/notifications")
def list_notification_logs(
    _admin: User = Depends(require_admin_roles(["operations_admin", "support_admin"])),
    db: Session = Depends(get_db),
):
    rows = db.query(NotificationLog).order_by(NotificationLog.created_at.desc()).limit(200).all()
    return [
        {
            "id": n.id,
            "channel": n.channel,
            "recipient": n.recipient,
            "subject": n.subject,
            "provider": n.provider,
            "delivery_status": n.delivery_status,
            "error_detail": n.error_detail,
            "created_at": n.created_at.isoformat() if n.created_at else None,
        }
        for n in rows
    ]


@router.get("/payments")
def monitor_payments(
    _admin: User = Depends(require_admin_roles(["operations_admin", "support_admin"])),
    db: Session = Depends(get_db),
):
    rows = db.query(Payment).order_by(Payment.created_at.desc()).limit(200).all()
    return [serialize_payment(db, p) for p in rows]


@router.get("/feedback")
def list_all_feedback(
    _admin: User = Depends(require_admin_roles(["support_admin", "operations_admin"])),
    db: Session = Depends(get_db),
):
    rows = db.query(Feedback).order_by(Feedback.created_at.desc()).limit(200).all()
    return [
        {
            "id": f.id,
            "user_id": f.user_id,
            "request_id": f.request_id,
            "category": f.category,
            "subject": f.subject,
            "message": f.message,
            "status": f.status,
            "admin_response": f.admin_response,
            "created_at": f.created_at.isoformat() if f.created_at else None,
        }
        for f in rows
    ]


@router.put("/feedback/{feedback_id}")
def respond_feedback(
    feedback_id: str,
    payload: AdminFeedbackUpdateRequest,
    request: Request,
    admin: User = Depends(require_admin_roles(["support_admin"])),
    db: Session = Depends(get_db),
):
    fb = db.get(Feedback, feedback_id)
    if not fb:
        raise HTTPException(status_code=404, detail="Feedback item not found.")
    fb.status = payload.status
    fb.admin_response = payload.admin_response
    log_admin_action(
        db,
        admin_user_id=admin.id,
        action="feedback_updated",
        entity_type="feedback",
        entity_id=fb.id,
        details={"status": payload.status},
        request=request,
    )
    db.commit()
    return {"id": fb.id, "status": fb.status, "admin_response": fb.admin_response}


@router.post("/admins", status_code=status.HTTP_201_CREATED)
def create_admin_account(
    payload: AdminCreateRequest,
    request: Request,
    super_admin: User = Depends(require_admin_roles(["super_admin"])),
    db: Session = Depends(get_db),
):
    """Only Super Admin may create new administrators or assign privileged roles."""
    email = payload.email.lower().strip()
    phone = payload.phone.strip()
    if db.query(User).filter((User.email == email) | (User.phone == phone)).first():
        raise HTTPException(status_code=409, detail="Email or phone already exists.")

    new_admin = User(
        email=email,
        phone=phone,
        password_hash=hash_password(payload.password),
        role="admin",
        is_active=True,
        is_email_verified=True,
    )
    db.add(new_admin)
    db.flush()
    db.add(Profile(user_id=new_admin.id, full_name=payload.full_name.strip()))
    db.add(UserPreference(user_id=new_admin.id, language="en"))
    db.add(NotificationPreference(user_id=new_admin.id))
    db.add(
        AdminRole(
            user_id=new_admin.id,
            role_name=payload.admin_role,
            assigned_by_user_id=super_admin.id,
            is_active=True,
        )
    )
    log_admin_action(
        db,
        admin_user_id=super_admin.id,
        action="admin_created",
        entity_type="user",
        entity_id=new_admin.id,
        details={"email": email, "admin_role": payload.admin_role},
        request=request,
    )
    db.commit()
    return {"id": new_admin.id, "email": email, "admin_role": payload.admin_role}


@router.get("/reports/summary")
def reports_summary(
    _admin: User = Depends(require_admin_roles(["operations_admin"])),
    db: Session = Depends(get_db),
):
    by_service = (
        db.query(AssistanceRequest.service_type, func.count(AssistanceRequest.id))
        .group_by(AssistanceRequest.service_type)
        .all()
    )
    by_status = (
        db.query(AssistanceRequest.status, func.count(AssistanceRequest.id))
        .group_by(AssistanceRequest.status)
        .all()
    )
    return {
        "requests_by_service": [{"service_type": s, "count": c} for s, c in by_service],
        "requests_by_status": [{"status": s, "count": c} for s, c in by_status],
    }


@router.get("/audit-logs")
def list_audit_logs(
    _admin: User = Depends(require_admin_roles(["super_admin", "operations_admin"])),
    db: Session = Depends(get_db),
):
    rows = db.query(AdminAuditLog).order_by(AdminAuditLog.created_at.desc()).limit(250).all()
    return [
        {
            "id": a.id,
            "admin_user_id": a.admin_user_id,
            "action": a.action,
            "entity_type": a.entity_type,
            "entity_id": a.entity_id,
            "details": a.details,
            "ip_address": a.ip_address,
            "created_at": a.created_at.isoformat() if a.created_at else None,
        }
        for a in rows
    ]
