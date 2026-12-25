from typing import List, Literal, Optional

from pydantic import BaseModel, EmailStr, Field


class UserRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(..., min_length=8, max_length=20)
    password: str = Field(..., min_length=8, max_length=128)
    language: Literal["en", "te", "ta"] = "en"


class MechanicServiceInput(BaseModel):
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
    description: Optional[str] = Field(default=None, max_length=250)


class MechanicRegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(..., min_length=8, max_length=20)
    password: str = Field(..., min_length=8, max_length=128)
    workshop_name: str = Field(..., min_length=2, max_length=150)
    address: str = Field(..., min_length=5, max_length=300)
    city: Optional[str] = Field(default=None, max_length=100)
    experience_years: int = Field(default=1, ge=0, le=80)
    bio: Optional[str] = Field(default=None, max_length=1000)
    latitude: Optional[float] = Field(default=None, ge=-90, le=90)
    longitude: Optional[float] = Field(default=None, ge=-180, le=180)
    service_radius_km: float = Field(default=15.0, ge=1, le=200)
    services: List[MechanicServiceInput] = Field(default_factory=list)
    language: Literal["en", "te", "ta"] = "en"


class LoginRequest(BaseModel):
    identifier: str = Field(..., description="Email or phone number")
    password: str = Field(..., min_length=1)
    expected_role: Optional[Literal["user", "mechanic", "admin"]] = None


class RefreshTokenRequest(BaseModel):
    refresh_token: str


class VerifyTokenRequest(BaseModel):
    token: str = Field(..., min_length=4, max_length=256)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(..., min_length=8, max_length=256)
    new_password: str = Field(..., min_length=8, max_length=128)


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
    user: dict
