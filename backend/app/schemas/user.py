from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field


class ProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    phone: Optional[str] = Field(default=None, min_length=8, max_length=20)
    avatar_url: Optional[str] = Field(default=None, max_length=500)
    address: Optional[str] = Field(default=None, max_length=300)
    city: Optional[str] = Field(default=None, max_length=100)
    state: Optional[str] = Field(default=None, max_length=100)
    pincode: Optional[str] = Field(default=None, max_length=20)


class LocationUpdateRequest(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    accuracy_meters: Optional[float] = Field(default=None, ge=0)
    source: Literal["browser_gps", "manual"] = "browser_gps"


class UserPreferencesUpdate(BaseModel):
    language: Optional[Literal["en", "te", "ta"]] = None
    distance_unit: Optional[Literal["km", "mi"]] = None
    share_live_location_consent: Optional[bool] = None


class NotificationPreferencesUpdate(BaseModel):
    email_enabled: Optional[bool] = None
    sms_enabled: Optional[bool] = None
    whatsapp_enabled: Optional[bool] = None
    sos_auto_alert_contacts: Optional[bool] = None


class VehicleCreateRequest(BaseModel):
    manufacturer: str = Field(..., min_length=1, max_length=80)
    model: str = Field(..., min_length=1, max_length=80)
    registration_number: str = Field(..., min_length=3, max_length=40)
    vehicle_type: Literal["car", "bike"]
    fuel_type: Literal["petrol", "diesel", "electric", "cng", "hybrid"]
    description: Optional[str] = Field(default=None, max_length=500)


class VehicleUpdateRequest(BaseModel):
    manufacturer: Optional[str] = Field(default=None, min_length=1, max_length=80)
    model: Optional[str] = Field(default=None, min_length=1, max_length=80)
    registration_number: Optional[str] = Field(default=None, min_length=3, max_length=40)
    vehicle_type: Optional[Literal["car", "bike"]] = None
    fuel_type: Optional[Literal["petrol", "diesel", "electric", "cng", "hybrid"]] = None
    description: Optional[str] = Field(default=None, max_length=500)


class EmergencyContactCreateRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    relationship_label: Optional[str] = Field(default=None, max_length=60)
    phone: str = Field(..., min_length=8, max_length=20)
    email: Optional[EmailStr] = None
    is_primary: bool = False
    notify_sms: bool = True
    notify_whatsapp: bool = True
    notify_email: bool = False
    consent_confirmed: bool = Field(..., description="User confirms consent to store and notify this contact")


class EmergencyContactUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    relationship_label: Optional[str] = Field(default=None, max_length=60)
    phone: Optional[str] = Field(default=None, min_length=8, max_length=20)
    email: Optional[EmailStr] = None
    is_primary: Optional[bool] = None
    notify_sms: Optional[bool] = None
    notify_whatsapp: Optional[bool] = None
    notify_email: Optional[bool] = None
    consent_confirmed: Optional[bool] = None
