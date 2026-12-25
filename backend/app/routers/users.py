from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import LiveLocation, NotificationPreference, Profile, User, UserPreference
from app.schemas.user import (
    LocationUpdateRequest,
    NotificationPreferencesUpdate,
    ProfileUpdateRequest,
    UserPreferencesUpdate,
)

router = APIRouter(prefix="/api/v1/users", tags=["Users & Profiles"])


@router.get("/profile")
def get_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    profile = db.query(Profile).filter(Profile.user_id == user.id).first()
    prefs = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    notif_prefs = db.query(NotificationPreference).filter(NotificationPreference.user_id == user.id).first()
    return {
        "id": user.id,
        "email": user.email,
        "phone": user.phone,
        "role": user.role,
        "is_email_verified": user.is_email_verified,
        "is_phone_verified": user.is_phone_verified,
        "profile": {
            "full_name": profile.full_name if profile else "",
            "avatar_url": profile.avatar_url if profile else None,
            "address": profile.address if profile else None,
            "city": profile.city if profile else None,
            "state": profile.state if profile else None,
            "pincode": profile.pincode if profile else None,
            "last_latitude": profile.last_latitude if profile else None,
            "last_longitude": profile.last_longitude if profile else None,
            "last_location_at": profile.last_location_at.isoformat() if profile and profile.last_location_at else None,
        },
        "preferences": {
            "language": prefs.language if prefs else "en",
            "distance_unit": prefs.distance_unit if prefs else "km",
            "share_live_location_consent": prefs.share_live_location_consent if prefs else True,
        },
        "notification_preferences": {
            "email_enabled": notif_prefs.email_enabled if notif_prefs else True,
            "sms_enabled": notif_prefs.sms_enabled if notif_prefs else True,
            "whatsapp_enabled": notif_prefs.whatsapp_enabled if notif_prefs else True,
            "sos_auto_alert_contacts": notif_prefs.sos_auto_alert_contacts if notif_prefs else True,
        },
    }


@router.put("/profile")
def update_profile(
    payload: ProfileUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    profile = db.query(Profile).filter(Profile.user_id == user.id).first()
    if not profile:
        profile = Profile(user_id=user.id, full_name=payload.full_name or user.email.split("@")[0])
        db.add(profile)

    if payload.phone is not None and payload.phone.strip() != user.phone:
        exists = db.query(User).filter(User.phone == payload.phone.strip(), User.id != user.id).first()
        if exists:
            raise HTTPException(status_code=409, detail="Phone number is already registered to another account.")
        user.phone = payload.phone.strip()
        user.is_phone_verified = False

    for field in ("full_name", "avatar_url", "address", "city", "state", "pincode"):
        val = getattr(payload, field)
        if val is not None:
            setattr(profile, field, val.strip() if isinstance(val, str) else val)

    db.commit()
    return get_profile(user, db)


@router.put("/location")
def update_user_location(
    payload: LocationUpdateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    profile = db.query(Profile).filter(Profile.user_id == user.id).first()
    if profile:
        profile.last_latitude = payload.latitude
        profile.last_longitude = payload.longitude
        profile.last_location_at = now
    db.add(
        LiveLocation(
            user_id=user.id,
            role=user.role,
            latitude=payload.latitude,
            longitude=payload.longitude,
            accuracy_meters=payload.accuracy_meters,
            source=payload.source,
            recorded_at=now,
        )
    )
    db.commit()
    return {
        "latitude": payload.latitude,
        "longitude": payload.longitude,
        "source": payload.source,
        "recorded_at": now.isoformat(),
    }


@router.put("/preferences")
def update_preferences(
    payload: UserPreferencesUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prefs = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    if not prefs:
        prefs = UserPreference(user_id=user.id)
        db.add(prefs)
    for field in ("language", "distance_unit", "share_live_location_consent"):
        val = getattr(payload, field)
        if val is not None:
            setattr(prefs, field, val)
    db.commit()
    return {
        "language": prefs.language,
        "distance_unit": prefs.distance_unit,
        "share_live_location_consent": prefs.share_live_location_consent,
    }


@router.put("/notification-preferences")
def update_notification_preferences(
    payload: NotificationPreferencesUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    np = db.query(NotificationPreference).filter(NotificationPreference.user_id == user.id).first()
    if not np:
        np = NotificationPreference(user_id=user.id)
        db.add(np)
    for field in ("email_enabled", "sms_enabled", "whatsapp_enabled", "sos_auto_alert_contacts"):
        val = getattr(payload, field)
        if val is not None:
            setattr(np, field, val)
    db.commit()
    return {
        "email_enabled": np.email_enabled,
        "sms_enabled": np.sms_enabled,
        "whatsapp_enabled": np.whatsapp_enabled,
        "sos_auto_alert_contacts": np.sos_auto_alert_contacts,
    }
