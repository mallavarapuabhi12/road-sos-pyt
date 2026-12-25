import uuid
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def _uuid_str() -> str:
    return str(uuid.uuid4())


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


SERVICE_TYPES = (
    "engine_problem",
    "battery_problem",
    "tyre_puncture",
    "fuel_problem",
    "starting_problem",
    "electrical_problem",
    "general_repair",
    "towing",
    "emergency_fuel_delivery",
)

REQUEST_STATUSES = (
    "request_created",
    "searching_for_mechanic",
    "mechanic_assigned",
    "accepted",
    "on_the_way",
    "arrived",
    "service_in_progress",
    "completed",
    "cancelled",
)

ADMIN_ROLE_NAMES = (
    "super_admin",
    "operations_admin",
    "mechanic_verification_admin",
    "support_admin",
)


# 1. users
class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('user', 'mechanic', 'admin')", name="ck_users_role"),
        Index("ix_users_role_active", "role", "is_active"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    phone: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(20), default="user", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_email_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_phone_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    profile: Mapped[Optional["Profile"]] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")
    preferences: Mapped[Optional["UserPreference"]] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")
    notification_preferences: Mapped[Optional["NotificationPreference"]] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")
    mechanic: Mapped[Optional["Mechanic"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan", foreign_keys="[Mechanic.user_id]"
    )
    admin_role: Mapped[Optional["AdminRole"]] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan", foreign_keys="[AdminRole.user_id]"
    )
    vehicles: Mapped[List["Vehicle"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    emergency_contacts: Mapped[List["EmergencyContact"]] = relationship(back_populates="user", cascade="all, delete-orphan")


# 2. profiles
class Profile(Base):
    __tablename__ = "profiles"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    avatar_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    state: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    pincode: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    last_latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    last_longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    last_location_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="profile")


# 3. user_preferences
class UserPreference(Base):
    __tablename__ = "user_preferences"
    __table_args__ = (
        CheckConstraint("language IN ('en', 'te', 'ta')", name="ck_user_preferences_lang"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False)
    language: Mapped[str] = mapped_column(String(5), default="en", nullable=False)
    distance_unit: Mapped[str] = mapped_column(String(5), default="km", nullable=False)
    share_live_location_consent: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="preferences")


# 4. notification_preferences
class NotificationPreference(Base):
    __tablename__ = "notification_preferences"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False)
    email_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    sms_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    whatsapp_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    sos_auto_alert_contacts: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="notification_preferences")


# Supporting table for real email/phone verification & password reset tokens
class AuthToken(Base):
    __tablename__ = "auth_tokens"
    __table_args__ = (
        CheckConstraint("purpose IN ('email_verify', 'phone_verify', 'password_reset')", name="ck_auth_tokens_purpose"),
        Index("ix_auth_tokens_user_purpose", "user_id", "purpose"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    purpose: Mapped[str] = mapped_column(String(30), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


# 5. vehicles
class Vehicle(Base):
    __tablename__ = "vehicles"
    __table_args__ = (
        CheckConstraint("vehicle_type IN ('car', 'bike')", name="ck_vehicles_type"),
        CheckConstraint("fuel_type IN ('petrol', 'diesel', 'electric', 'cng', 'hybrid')", name="ck_vehicles_fuel"),
        UniqueConstraint("user_id", "registration_number", name="uq_vehicles_user_reg"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    manufacturer: Mapped[str] = mapped_column(String(80), nullable=False)
    model: Mapped[str] = mapped_column(String(80), nullable=False)
    registration_number: Mapped[str] = mapped_column(String(40), nullable=False)
    vehicle_type: Mapped[str] = mapped_column(String(10), nullable=False)
    fuel_type: Mapped[str] = mapped_column(String(20), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="vehicles")


# 6. mechanics
class Mechanic(Base):
    __tablename__ = "mechanics"
    __table_args__ = (
        CheckConstraint(
            "verification_status IN ('pending', 'approved', 'rejected', 'suspended')",
            name="ck_mechanics_verification",
        ),
        Index("ix_mechanics_status_geo", "verification_status", "latitude", "longitude"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False)
    workshop_name: Mapped[str] = mapped_column(String(150), nullable=False)
    address: Mapped[str] = mapped_column(String(300), nullable=False)
    city: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    experience_years: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    service_radius_km: Mapped[float] = mapped_column(Float, default=15.0, nullable=False)
    verification_status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    verification_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    verified_by: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    avg_rating: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    total_reviews: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    completed_jobs: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="mechanic", foreign_keys=[user_id])
    services: Mapped[List["MechanicService"]] = relationship(back_populates="mechanic", cascade="all, delete-orphan")
    availability: Mapped[Optional["MechanicAvailability"]] = relationship(back_populates="mechanic", uselist=False, cascade="all, delete-orphan")


# 7. mechanic_services
class MechanicService(Base):
    __tablename__ = "mechanic_services"
    __table_args__ = (
        UniqueConstraint("mechanic_id", "service_type", name="uq_mechanic_service_type"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    mechanic_id: Mapped[str] = mapped_column(String(36), ForeignKey("mechanics.id", ondelete="CASCADE"), index=True, nullable=False)
    service_type: Mapped[str] = mapped_column(String(40), nullable=False)
    base_price: Mapped[float] = mapped_column(Numeric(10, 2), default=299.00, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(String(250), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    mechanic: Mapped["Mechanic"] = relationship(back_populates="services")


# 8. mechanic_availability
class MechanicAvailability(Base):
    __tablename__ = "mechanic_availability"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    mechanic_id: Mapped[str] = mapped_column(String(36), ForeignKey("mechanics.id", ondelete="CASCADE"), unique=True, index=True, nullable=False)
    is_online: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_available: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    working_hours_start: Mapped[str] = mapped_column(String(10), default="00:00", nullable=False)
    working_hours_end: Mapped[str] = mapped_column(String(10), default="23:59", nullable=False)
    current_latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    current_longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    last_location_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    mechanic: Mapped["Mechanic"] = relationship(back_populates="availability")


# 9. emergency_contacts
class EmergencyContact(Base):
    __tablename__ = "emergency_contacts"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    relationship_label: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    phone: Mapped[str] = mapped_column(String(32), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notify_sms: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_whatsapp: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notify_email: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    consent_confirmed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="emergency_contacts")


# 10. assistance_requests
class AssistanceRequest(Base):
    __tablename__ = "assistance_requests"
    __table_args__ = (
        CheckConstraint(
            "status IN ('request_created','searching_for_mechanic','mechanic_assigned','accepted','on_the_way','arrived','service_in_progress','completed','cancelled')",
            name="ck_assistance_requests_status",
        ),
        Index("ix_assistance_requests_user_status", "user_id", "status"),
        Index("ix_assistance_requests_mechanic_status", "assigned_mechanic_id", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    request_code: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    vehicle_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("vehicles.id", ondelete="SET NULL"), nullable=True)
    assigned_mechanic_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("mechanics.id", ondelete="SET NULL"), nullable=True)
    service_type: Mapped[str] = mapped_column(String(40), nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="request_created", nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    location_address: Mapped[Optional[str]] = mapped_column(String(350), nullable=True)
    search_radius_km: Mapped[float] = mapped_column(Float, default=10.0, nullable=False)
    estimated_amount: Mapped[float] = mapped_column(Numeric(10, 2), default=299.00, nullable=False)
    final_amount: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    cancellation_reason: Mapped[Optional[str]] = mapped_column(String(300), nullable=True)
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    offers: Mapped[List["MechanicRequestOffer"]] = relationship(back_populates="request", cascade="all, delete-orphan")
    status_history: Mapped[List["RequestStatusHistory"]] = relationship(back_populates="request", cascade="all, delete-orphan")
    towing_detail: Mapped[Optional["TowingRequest"]] = relationship(back_populates="request", uselist=False, cascade="all, delete-orphan")
    fuel_detail: Mapped[Optional["FuelDeliveryRequest"]] = relationship(back_populates="request", uselist=False, cascade="all, delete-orphan")


# 11. mechanic_request_offers
class MechanicRequestOffer(Base):
    __tablename__ = "mechanic_request_offers"
    __table_args__ = (
        CheckConstraint("offer_status IN ('pending', 'accepted', 'rejected', 'expired', 'superseded')", name="ck_offer_status"),
        UniqueConstraint("request_id", "mechanic_id", name="uq_request_mechanic_offer"),
        Index("ix_offers_mechanic_status", "mechanic_id", "offer_status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    request_id: Mapped[str] = mapped_column(String(36), ForeignKey("assistance_requests.id", ondelete="CASCADE"), index=True, nullable=False)
    mechanic_id: Mapped[str] = mapped_column(String(36), ForeignKey("mechanics.id", ondelete="CASCADE"), nullable=False)
    attempt_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    distance_km: Mapped[float] = mapped_column(Float, nullable=False)
    search_radius_km: Mapped[float] = mapped_column(Float, nullable=False)
    offer_status: Mapped[str] = mapped_column(String(20), default="pending", nullable=False)
    rejection_reason: Mapped[Optional[str]] = mapped_column(String(250), nullable=True)
    offered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    responded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    request: Mapped["AssistanceRequest"] = relationship(back_populates="offers")


# 12. request_status_history
class RequestStatusHistory(Base):
    __tablename__ = "request_status_history"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    request_id: Mapped[str] = mapped_column(String(36), ForeignKey("assistance_requests.id", ondelete="CASCADE"), index=True, nullable=False)
    old_status: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    new_status: Mapped[str] = mapped_column(String(30), nullable=False)
    changed_by_user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    note: Mapped[Optional[str]] = mapped_column(String(350), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    request: Mapped["AssistanceRequest"] = relationship(back_populates="status_history")


# 13. live_locations
class LiveLocation(Base):
    __tablename__ = "live_locations"
    __table_args__ = (
        Index("ix_live_locations_req_ts", "request_id", "recorded_at"),
        Index("ix_live_locations_user_ts", "user_id", "recorded_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    request_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("assistance_requests.id", ondelete="CASCADE"), nullable=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role: Mapped[str] = mapped_column(String(20), nullable=False)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    accuracy_meters: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    heading: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    speed_mps: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    source: Mapped[str] = mapped_column(String(20), default="browser_gps", nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


# 14. towing_requests
class TowingRequest(Base):
    __tablename__ = "towing_requests"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    request_id: Mapped[str] = mapped_column(String(36), ForeignKey("assistance_requests.id", ondelete="CASCADE"), unique=True, index=True, nullable=False)
    drop_address: Mapped[str] = mapped_column(String(350), nullable=False)
    drop_latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    drop_longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    tow_type: Mapped[str] = mapped_column(String(30), default="flatbed", nullable=False)
    estimated_distance_km: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    request: Mapped["AssistanceRequest"] = relationship(back_populates="towing_detail")


# 15. fuel_delivery_requests
class FuelDeliveryRequest(Base):
    __tablename__ = "fuel_delivery_requests"
    __table_args__ = (
        CheckConstraint("fuel_type IN ('petrol', 'diesel')", name="ck_fuel_delivery_type"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    request_id: Mapped[str] = mapped_column(String(36), ForeignKey("assistance_requests.id", ondelete="CASCADE"), unique=True, index=True, nullable=False)
    fuel_type: Mapped[str] = mapped_column(String(20), nullable=False)
    litres: Mapped[float] = mapped_column(Float, default=5.0, nullable=False)
    unit_price: Mapped[float] = mapped_column(Numeric(10, 2), default=105.00, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    request: Mapped["AssistanceRequest"] = relationship(back_populates="fuel_detail")


# 16. sos_requests
class SosRequest(Base):
    __tablename__ = "sos_requests"
    __table_args__ = (
        CheckConstraint("status IN ('active', 'acknowledged', 'resolved', 'cancelled')", name="ck_sos_status"),
        Index("ix_sos_user_status", "user_id", "status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    sos_code: Mapped[str] = mapped_column(String(36), unique=True, index=True, nullable=False)
    client_event_id: Mapped[Optional[str]] = mapped_column(String(80), unique=True, index=True, nullable=True)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    location_source: Mapped[str] = mapped_column(String(30), default="gps", nullable=False)
    location_address: Mapped[Optional[str]] = mapped_column(String(350), nullable=True)
    message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    synced_from_offline: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    client_created_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    resolved_by_user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    resolution_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    recipients: Mapped[List["SosRecipient"]] = relationship(back_populates="sos_request", cascade="all, delete-orphan")


# 17. sos_recipients
class SosRecipient(Base):
    __tablename__ = "sos_recipients"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    sos_id: Mapped[str] = mapped_column(String(36), ForeignKey("sos_requests.id", ondelete="CASCADE"), index=True, nullable=False)
    recipient_type: Mapped[str] = mapped_column(String(30), nullable=False)  # admin | emergency_contact | mechanic
    recipient_ref_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)
    recipient_name: Mapped[str] = mapped_column(String(120), nullable=False)
    recipient_target: Mapped[str] = mapped_column(String(255), nullable=False)  # email or phone
    channel: Mapped[str] = mapped_column(String(20), nullable=False)  # in_app | email | sms | whatsapp
    delivery_status: Mapped[str] = mapped_column(String(30), default="queued", nullable=False)
    error_detail: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    sos_request: Mapped["SosRequest"] = relationship(back_populates="recipients")


# 18. notification_logs
class NotificationLog(Base):
    __tablename__ = "notification_logs"
    __table_args__ = (
        CheckConstraint(
            "delivery_status IN ('queued', 'sent_to_provider', 'delivered', 'failed', 'not_configured', 'in_app_saved')",
            name="ck_notification_delivery_status",
        ),
        Index("ix_notifications_user_created", "user_id", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    sos_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("sos_requests.id", ondelete="SET NULL"), nullable=True)
    request_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("assistance_requests.id", ondelete="SET NULL"), nullable=True)
    channel: Mapped[str] = mapped_column(String(20), nullable=False)  # in_app | email | sms | whatsapp
    recipient: Mapped[str] = mapped_column(String(255), nullable=False)
    subject: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    provider: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    provider_message_id: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    delivery_status: Mapped[str] = mapped_column(String(30), default="queued", nullable=False)
    error_detail: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


# 19. payments
class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (
        CheckConstraint("payment_method IN ('online', 'cash')", name="ck_payment_method"),
        CheckConstraint(
            "status IN ('pending', 'order_created', 'paid', 'cash_pending', 'cash_confirmed', 'failed', 'refunded')",
            name="ck_payment_status",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    receipt_number: Mapped[str] = mapped_column(String(40), unique=True, index=True, nullable=False)
    request_id: Mapped[str] = mapped_column(String(36), ForeignKey("assistance_requests.id", ondelete="CASCADE"), index=True, nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    mechanic_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("mechanics.id", ondelete="SET NULL"), nullable=True)
    amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), default="INR", nullable=False)
    payment_method: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(String(25), default="pending", nullable=False)
    provider: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    provider_order_id: Mapped[Optional[str]] = mapped_column(String(120), index=True, nullable=True)
    provider_payment_id: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    paid_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)

    transactions: Mapped[List["PaymentTransaction"]] = relationship(back_populates="payment", cascade="all, delete-orphan")


# 20. payment_transactions
class PaymentTransaction(Base):
    __tablename__ = "payment_transactions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    payment_id: Mapped[str] = mapped_column(String(36), ForeignKey("payments.id", ondelete="CASCADE"), index=True, nullable=False)
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    amount: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(30), nullable=False)
    provider_reference: Mapped[Optional[str]] = mapped_column(String(150), nullable=True)
    raw_metadata: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    payment: Mapped["Payment"] = relationship(back_populates="transactions")


# 21. ratings
class Rating(Base):
    __tablename__ = "ratings"
    __table_args__ = (
        CheckConstraint("score >= 1 AND score <= 5", name="ck_rating_score"),
        UniqueConstraint("request_id", "user_id", name="uq_rating_request_user"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    request_id: Mapped[str] = mapped_column(String(36), ForeignKey("assistance_requests.id", ondelete="CASCADE"), index=True, nullable=False)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    mechanic_id: Mapped[str] = mapped_column(String(36), ForeignKey("mechanics.id", ondelete="CASCADE"), index=True, nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    comment: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)


# 22. feedback
class Feedback(Base):
    __tablename__ = "feedback"
    __table_args__ = (
        CheckConstraint("status IN ('open', 'in_review', 'resolved')", name="ck_feedback_status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True)
    request_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("assistance_requests.id", ondelete="SET NULL"), nullable=True)
    category: Mapped[str] = mapped_column(String(40), default="general", nullable=False)
    subject: Mapped[str] = mapped_column(String(150), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="open", nullable=False)
    admin_response: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False)


# 23. admin_roles
class AdminRole(Base):
    __tablename__ = "admin_roles"
    __table_args__ = (
        CheckConstraint(
            "role_name IN ('super_admin', 'operations_admin', 'mechanic_verification_admin', 'support_admin')",
            name="ck_admin_role_name",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False)
    role_name: Mapped[str] = mapped_column(String(40), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    assigned_by_user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="admin_role", foreign_keys=[user_id])


# 24. admin_audit_logs
class AdminAuditLog(Base):
    __tablename__ = "admin_audit_logs"
    __table_args__ = (
        Index("ix_admin_audit_created", "created_at"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    admin_user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(60), nullable=False)
    entity_id: Mapped[Optional[str]] = mapped_column(String(60), nullable=True)
    details: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    ip_address: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
