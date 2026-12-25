from typing import Literal, Optional

from pydantic import BaseModel, Field


class MechanicProfileUpdate(BaseModel):
    workshop_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    address: Optional[str] = Field(default=None, min_length=5, max_length=300)
    city: Optional[str] = Field(default=None, max_length=100)
    experience_years: Optional[int] = Field(default=None, ge=0, le=80)
    bio: Optional[str] = Field(default=None, max_length=1000)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    service_radius_km: Optional[float] = Field(default=None, ge=1, le=200)


class MechanicServiceUpsert(BaseModel):
    service_type: Literal[
        "engine_problem",
        "battery_problem",
        "tyre_puncture",
        "fuel_problem",
        "starting_problem",
        "electrical_problem",
        "general_repair",
        "towing",
        "emergency_fuel_delivery",
    ]
    base_price: float = Field(default=299.0, ge=0)
    is_active: bool = True
    description: Optional[str] = Field(default=None, max_length=250)


class AvailabilityUpdate(BaseModel):
    is_online: Optional[bool] = None
    is_available: Optional[bool] = None
    working_hours_start: Optional[str] = Field(default=None, max_length=10)
    working_hours_end: Optional[str] = Field(default=None, max_length=10)
    current_latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    current_longitude: Optional[float] = Field(default=None, ge=-180, le=180)


class OfferRejectRequest(BaseModel):
    reason: Optional[str] = Field(default=None, max_length=250)
