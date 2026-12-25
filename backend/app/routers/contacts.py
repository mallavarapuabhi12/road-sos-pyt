from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import EmergencyContact, User
from app.schemas.user import EmergencyContactCreateRequest, EmergencyContactUpdateRequest

router = APIRouter(prefix="/api/v1/contacts", tags=["Emergency Contacts"])


def _serialize(c: EmergencyContact) -> dict:
    return {
        "id": c.id,
        "name": c.name,
        "relationship_label": c.relationship_label,
        "phone": c.phone,
        "email": c.email,
        "is_primary": c.is_primary,
        "notify_sms": c.notify_sms,
        "notify_whatsapp": c.notify_whatsapp,
        "notify_email": c.notify_email,
        "consent_confirmed": c.consent_confirmed,
        "tel_href": f"tel:{c.phone}",
        "created_at": c.created_at.isoformat() if c.created_at else None,
    }


@router.get("")
def list_contacts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(EmergencyContact)
        .filter(EmergencyContact.user_id == user.id)
        .order_by(EmergencyContact.is_primary.desc(), EmergencyContact.created_at.desc())
        .all()
    )
    return [_serialize(c) for c in rows]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_contact(
    payload: EmergencyContactCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not payload.consent_confirmed:
        raise HTTPException(
            status_code=400,
            detail="You must confirm consent before storing and alerting an emergency contact.",
        )
    if payload.is_primary:
        db.query(EmergencyContact).filter(EmergencyContact.user_id == user.id).update(
            {EmergencyContact.is_primary: False}
        )
    contact = EmergencyContact(
        user_id=user.id,
        name=payload.name.strip(),
        relationship_label=payload.relationship_label.strip() if payload.relationship_label else None,
        phone=payload.phone.strip(),
        email=str(payload.email).lower() if payload.email else None,
        is_primary=payload.is_primary,
        notify_sms=payload.notify_sms,
        notify_whatsapp=payload.notify_whatsapp,
        notify_email=payload.notify_email,
        consent_confirmed=payload.consent_confirmed,
    )
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return _serialize(contact)


@router.put("/{contact_id}")
def update_contact(
    contact_id: str,
    payload: EmergencyContactUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    contact = (
        db.query(EmergencyContact)
        .filter(EmergencyContact.id == contact_id, EmergencyContact.user_id == user.id)
        .first()
    )
    if not contact:
        raise HTTPException(status_code=404, detail="Emergency contact not found.")
    if payload.is_primary is True:
        db.query(EmergencyContact).filter(EmergencyContact.user_id == user.id).update(
            {EmergencyContact.is_primary: False}
        )
    for field in (
        "name",
        "relationship_label",
        "phone",
        "is_primary",
        "notify_sms",
        "notify_whatsapp",
        "notify_email",
        "consent_confirmed",
    ):
        val = getattr(payload, field)
        if val is not None:
            setattr(contact, field, val.strip() if isinstance(val, str) else val)
    if payload.email is not None:
        contact.email = str(payload.email).lower()
    db.commit()
    db.refresh(contact)
    return _serialize(contact)


@router.post("/{contact_id}/set-primary")
def set_primary_contact(
    contact_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    contact = (
        db.query(EmergencyContact)
        .filter(EmergencyContact.id == contact_id, EmergencyContact.user_id == user.id)
        .first()
    )
    if not contact:
        raise HTTPException(status_code=404, detail="Emergency contact not found.")
    db.query(EmergencyContact).filter(EmergencyContact.user_id == user.id).update(
        {EmergencyContact.is_primary: False}
    )
    contact.is_primary = True
    db.commit()
    db.refresh(contact)
    return _serialize(contact)


@router.delete("/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_contact(
    contact_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    contact = (
        db.query(EmergencyContact)
        .filter(EmergencyContact.id == contact_id, EmergencyContact.user_id == user.id)
        .first()
    )
    if not contact:
        raise HTTPException(status_code=404, detail="Emergency contact not found.")
    db.delete(contact)
    db.commit()
    return None
