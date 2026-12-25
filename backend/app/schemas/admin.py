from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field


class MechanicVerifyRequest(BaseModel):
    status: Literal["approved", "rejected", "suspended"]
    notes: Optional[str] = Field(default=None, max_length=1000)


class UserStatusUpdateRequest(BaseModel):
    is_active: bool


class AdminCreateRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(..., min_length=8, max_length=20)
    password: str = Field(..., min_length=10, max_length=128)
    admin_role: Literal[
        "super_admin",
        "operations_admin",
        "mechanic_verification_admin",
        "support_admin",
    ]


class AdminFeedbackUpdateRequest(BaseModel):
    status: Literal["open", "in_review", "resolved"]
    admin_response: Optional[str] = Field(default=None, max_length=2000)
