from typing import Literal, Optional

from pydantic import BaseModel, Field


class PaymentCreateRequest(BaseModel):
    request_id: str
    payment_method: Literal["online", "cash"]
    amount: Optional[float] = Field(default=None, gt=0)


class RazorpayVerifyRequest(BaseModel):
    payment_id: str
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str
