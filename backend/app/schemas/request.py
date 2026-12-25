from typing import Literal, Optional

from pydantic import BaseModel, Field


class TowingDetailInput(BaseModel):
    drop_address: str = Field(..., min_length=3, max_length=350)
    drop_latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    drop_longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    tow_type: Literal["flatbed", "hook_and_chain", "wheel_lift", "bike_carrier"] = "flatbed"
    estimated_distance_km: Optional[float] = Field(default=None, ge=0)


class FuelDetailInput(BaseModel):
    fuel_type: Literal["petrol", "diesel"]
    litres: float = Field(default=5.0, ge=1, le=50)


class AssistanceRequestCreate(BaseModel):
    vehicle_id: Optional[str] = None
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
    description: Optional[str] = Field(default=None, max_length=1000)
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    location_address: Optional[str] = Field(default=None, max_length=350)
    towing_detail: Optional[TowingDetailInput] = None
    fuel_detail: Optional[FuelDetailInput] = None


class RequestStatusUpdate(BaseModel):
    status: Literal[
        "on_the_way",
        "arrived",
        "service_in_progress",
        "completed",
        "cancelled",
    ]
    note: Optional[str] = Field(default=None, max_length=350)
    final_amount: Optional[float] = Field(default=None, ge=0)


class LiveLocationPost(BaseModel):
    request_id: Optional[str] = None
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    accuracy_meters: Optional[float] = Field(default=None, ge=0)
    heading: Optional[float] = Field(default=None, ge=0, le=360)
    speed_mps: Optional[float] = Field(default=None, ge=0)
    source: Literal["browser_gps", "manual"] = "browser_gps"


class RatingCreateRequest(BaseModel):
    request_id: str
    score: int = Field(..., ge=1, le=5)
    comment: Optional[str] = Field(default=None, max_length=1000)


class FeedbackCreateRequest(BaseModel):
    request_id: Optional[str] = None
    category: Literal["general", "service", "app_bug", "safety", "payment"] = "general"
    subject: str = Field(..., min_length=3, max_length=150)
    message: str = Field(..., min_length=5, max_length=2000)
