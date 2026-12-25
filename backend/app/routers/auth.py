from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_otp_code,
    generate_secure_token,
    get_current_user,
    hash_password,
    hash_token,
    verify_password,
)
from app.models.models import (
    AdminRole,
    AuthToken,
    Mechanic,
    MechanicAvailability,
    MechanicService,
    NotificationPreference,
    Profile,
    User,
    UserPreference,
)
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    MechanicRegisterRequest,
    RefreshTokenRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserRegisterRequest,
    VerifyTokenRequest,
)
from app.services.notifications import record_in_app_notification, send_email_notification, send_twilio_message

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


def serialize_user(db: Session, user: User) -> dict:
    profile = db.query(Profile).filter(Profile.user_id == user.id).first()
    prefs = db.query(UserPreference).filter(UserPreference.user_id == user.id).first()
    admin_role = (
        db.query(AdminRole).filter(AdminRole.user_id == user.id, AdminRole.is_active.is_(True)).first()
        if user.role == "admin"
        else None
    )
    mech = db.query(Mechanic).filter(Mechanic.user_id == user.id).first() if user.role == "mechanic" else None
    return {
        "id": user.id,
        "email": user.email,
        "phone": user.phone,
        "role": user.role,
        "admin_role": admin_role.role_name if admin_role else None,
        "is_active": user.is_active,
        "is_email_verified": user.is_email_verified,
        "is_phone_verified": user.is_phone_verified,
        "full_name": profile.full_name if profile else user.email.split("@")[0],
        "avatar_url": profile.avatar_url if profile else None,
        "city": profile.city if profile else None,
        "language": prefs.language if prefs else "en",
        "mechanic_id": mech.id if mech else None,
        "mechanic_verification_status": mech.verification_status if mech else None,
        "created_at": user.created_at.isoformat() if user.created_at else None,
    }


def _issue_tokens(db: Session, user: User) -> TokenResponse:
    settings = get_settings()
    admin_role = (
        db.query(AdminRole).filter(AdminRole.user_id == user.id, AdminRole.is_active.is_(True)).first()
        if user.role == "admin"
        else None
    )
    role_name = admin_role.role_name if admin_role else None
    access = create_access_token(user.id, user.role, role_name)
    refresh = create_refresh_token(user.id, user.role, role_name)
    return TokenResponse(
        access_token=access,
        refresh_token=refresh,
        expires_in=settings.access_token_expire_minutes * 60,
        user=serialize_user(db, user),
    )


def _create_auth_token(db: Session, user_id: str, purpose: str, raw_token: str, minutes: int) -> AuthToken:
    tok = AuthToken(
        user_id=user_id,
        purpose=purpose,
        token_hash=hash_token(raw_token),
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=minutes),
    )
    db.add(tok)
    db.flush()
    return tok


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_user(payload: UserRegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    phone = payload.phone.strip()
    if db.query(User).filter(or_(User.email == email, User.phone == phone)).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email or phone number already exists.",
        )

    user = User(
        email=email,
        phone=phone,
        password_hash=hash_password(payload.password),
        role="user",
        is_active=True,
    )
    db.add(user)
    db.flush()

    db.add(Profile(user_id=user.id, full_name=payload.full_name.strip()))
    db.add(UserPreference(user_id=user.id, language=payload.language))
    db.add(NotificationPreference(user_id=user.id))

    verify_token = generate_secure_token(24)
    _create_auth_token(db, user.id, "email_verify", verify_token, minutes=60 * 24)
    settings = get_settings()
    verify_link = f"{settings.frontend_url.rstrip('/')}/verify-email?token={verify_token}"

    record_in_app_notification(
        db,
        user_id=user.id,
        recipient=email,
        subject="Welcome to ROAD SOS",
        body="Your account is active. Please verify your email address for emergency alert delivery.",
    )
    send_email_notification(
        db,
        to_email=email,
        subject="Verify your ROAD SOS email",
        body=f"Hello {payload.full_name},\n\nVerify your email using this link:\n{verify_link}\n",
        user_id=user.id,
    )
    db.commit()
    db.refresh(user)
    return _issue_tokens(db, user)


@router.post("/register-mechanic", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register_mechanic(payload: MechanicRegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    phone = payload.phone.strip()
    if db.query(User).filter(or_(User.email == email, User.phone == phone)).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email or phone number already exists.",
        )

    user = User(
        email=email,
        phone=phone,
        password_hash=hash_password(payload.password),
        role="mechanic",
        is_active=True,
    )
    db.add(user)
    db.flush()

    db.add(Profile(user_id=user.id, full_name=payload.full_name.strip(), address=payload.address, city=payload.city))
    db.add(UserPreference(user_id=user.id, language=payload.language))
    db.add(NotificationPreference(user_id=user.id))

    mech = Mechanic(
        user_id=user.id,
        workshop_name=payload.workshop_name.strip(),
        address=payload.address.strip(),
        city=payload.city,
        experience_years=payload.experience_years,
        bio=payload.bio,
        latitude=payload.latitude,
        longitude=payload.longitude,
        service_radius_km=payload.service_radius_km,
        verification_status="pending",
    )
    db.add(mech)
    db.flush()

    db.add(
        MechanicAvailability(
            mechanic_id=mech.id,
            is_online=False,
            is_available=True,
            current_latitude=payload.latitude,
            current_longitude=payload.longitude,
        )
    )

    services_to_add = payload.services or []
    seen = set()
    for s in services_to_add:
        if s.service_type in seen:
            continue
        seen.add(s.service_type)
        db.add(
            MechanicService(
                mechanic_id=mech.id,
                service_type=s.service_type,
                base_price=s.base_price,
                description=s.description,
                is_active=True,
            )
        )

    email_token = generate_secure_token(24)
    phone_otp = generate_otp_code(6)
    _create_auth_token(db, user.id, "email_verify", email_token, minutes=60 * 24)
    _create_auth_token(db, user.id, "phone_verify", phone_otp, minutes=15)

    settings = get_settings()
    verify_link = f"{settings.frontend_url.rstrip('/')}/verify-email?token={email_token}"
    send_email_notification(
        db,
        to_email=email,
        subject="Verify your ROAD SOS Mechanic email",
        body=f"Welcome {payload.full_name},\n\nVerify your email here:\n{verify_link}\n",
        user_id=user.id,
    )
    send_twilio_message(
        db,
        channel="sms",
        to_phone=phone,
        body=f"Your ROAD SOS mechanic phone verification code is {phone_otp}.",
        user_id=user.id,
    )
    record_in_app_notification(
        db,
        user_id=user.id,
        recipient=email,
        subject="Mechanic Registration Pending Approval",
        body="Please verify your email and phone. An administrator must approve your workshop before receiving requests.",
    )
    db.commit()
    db.refresh(user)
    return _issue_tokens(db, user)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    ident = payload.identifier.strip().lower()
    user = db.query(User).filter(or_(User.email == ident, User.phone == payload.identifier.strip())).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email/phone or password.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated. Contact support.",
        )
    if payload.expected_role and user.role != payload.expected_role:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"This login portal is for {payload.expected_role} accounts only.",
        )
    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)
    return _issue_tokens(db, user)


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(payload: RefreshTokenRequest, db: Session = Depends(get_db)):
    decoded = decode_token(payload.refresh_token, expected_type="refresh")
    user = db.get(User, decoded.get("sub"))
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token.")
    return _issue_tokens(db, user)


@router.post("/logout")
def logout(_user: User = Depends(get_current_user)):
    # Stateless JWT logout; frontend discards access & refresh tokens securely.
    return {"message": "Logged out successfully."}


@router.get("/me")
def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return serialize_user(db, user)


@router.post("/request-email-verification")
def request_email_verification(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.is_email_verified:
        return {"message": "Email is already verified.", "delivery_status": "already_verified"}
    raw = generate_secure_token(24)
    _create_auth_token(db, user.id, "email_verify", raw, minutes=60 * 24)
    settings = get_settings()
    link = f"{settings.frontend_url.rstrip('/')}/verify-email?token={raw}"
    log = send_email_notification(
        db,
        to_email=user.email,
        subject="Verify your ROAD SOS email",
        body=f"Verify your email using this link:\n{link}\n",
        user_id=user.id,
    )
    db.commit()
    response = {
        "message": "Verification request processed.",
        "delivery_status": log.delivery_status,
    }
    if settings.app_env != "production" and not settings.smtp_configured:
        response["dev_verification_token"] = raw
    return response


@router.post("/verify-email")
def verify_email(payload: VerifyTokenRequest, db: Session = Depends(get_db)):
    token_hash = hash_token(payload.token.strip())
    rec = (
        db.query(AuthToken)
        .filter(
            AuthToken.purpose == "email_verify",
            AuthToken.token_hash == token_hash,
            AuthToken.used_at.is_(None),
        )
        .first()
    )
    now = datetime.now(timezone.utc)
    if not rec:
        raise HTTPException(status_code=400, detail="Invalid or already used verification token.")
    exp = rec.expires_at if rec.expires_at.tzinfo else rec.expires_at.replace(tzinfo=timezone.utc)
    if exp < now:
        raise HTTPException(status_code=400, detail="Verification token has expired.")
    user = db.get(User, rec.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    user.is_email_verified = True
    rec.used_at = now
    db.commit()
    return {"message": "Email verified successfully.", "is_email_verified": True}


@router.post("/request-phone-verification")
def request_phone_verification(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.is_phone_verified:
        return {"message": "Phone number is already verified.", "delivery_status": "already_verified"}
    otp = generate_otp_code(6)
    _create_auth_token(db, user.id, "phone_verify", otp, minutes=15)
    log = send_twilio_message(
        db,
        channel="sms",
        to_phone=user.phone,
        body=f"Your ROAD SOS phone verification code is {otp}. Valid for 15 minutes.",
        user_id=user.id,
    )
    db.commit()
    settings = get_settings()
    response = {
        "message": "Phone OTP request processed.",
        "delivery_status": log.delivery_status,
    }
    if settings.app_env != "production" and not settings.twilio_sms_configured:
        response["dev_otp"] = otp
    return response


@router.post("/verify-phone")
def verify_phone(
    payload: VerifyTokenRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    token_hash = hash_token(payload.token.strip())
    rec = (
        db.query(AuthToken)
        .filter(
            AuthToken.user_id == user.id,
            AuthToken.purpose == "phone_verify",
            AuthToken.token_hash == token_hash,
            AuthToken.used_at.is_(None),
        )
        .first()
    )
    now = datetime.now(timezone.utc)
    if not rec:
        raise HTTPException(status_code=400, detail="Invalid OTP code.")
    exp = rec.expires_at if rec.expires_at.tzinfo else rec.expires_at.replace(tzinfo=timezone.utc)
    if exp < now:
        raise HTTPException(status_code=400, detail="OTP code has expired.")
    user.is_phone_verified = True
    rec.used_at = now
    db.commit()
    return {"message": "Phone number verified successfully.", "is_phone_verified": True}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    email = payload.email.lower().strip()
    user = db.query(User).filter(User.email == email).first()
    settings = get_settings()
    if user:
        raw = generate_secure_token(24)
        _create_auth_token(db, user.id, "password_reset", raw, minutes=30)
        reset_link = f"{settings.frontend_url.rstrip('/')}/reset-password?token={raw}"
        send_email_notification(
            db,
            to_email=email,
            subject="Reset your ROAD SOS password",
            body=f"Reset your password using this link (valid 30 minutes):\n{reset_link}\n",
            user_id=user.id,
        )
        db.commit()
        if settings.app_env != "production" and not settings.smtp_configured:
            return {
                "message": "If an account exists for that email, a reset link has been generated.",
                "dev_reset_token": raw,
            }
    return {"message": "If an account exists for that email, a reset link has been sent."}


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    token_hash = hash_token(payload.token.strip())
    rec = (
        db.query(AuthToken)
        .filter(
            AuthToken.purpose == "password_reset",
            AuthToken.token_hash == token_hash,
            AuthToken.used_at.is_(None),
        )
        .first()
    )
    now = datetime.now(timezone.utc)
    if not rec:
        raise HTTPException(status_code=400, detail="Invalid or already used password reset token.")
    exp = rec.expires_at if rec.expires_at.tzinfo else rec.expires_at.replace(tzinfo=timezone.utc)
    if exp < now:
        raise HTTPException(status_code=400, detail="Password reset token has expired.")
    user = db.get(User, rec.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="Account not found.")
    user.password_hash = hash_password(payload.new_password)
    rec.used_at = now
    db.commit()
    return {"message": "Password has been reset successfully. You can now log in."}
