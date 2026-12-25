import hashlib
import hmac
from typing import Tuple

import httpx
from fastapi import HTTPException, status

from app.core.config import get_settings


def create_razorpay_order(amount_inr: float, receipt: str, notes: dict | None = None) -> dict:
    """Create a real Razorpay order via REST API. Raises 503 if credentials are unset."""
    settings = get_settings()
    if not settings.razorpay_configured:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Online payments via Razorpay are not configured on this server yet. "
                "Please choose Cash payment or configure RAZORPAY_KEY_ID and RAZORPAY_KEY_SECRET."
            ),
        )

    amount_paise = int(round(amount_inr * 100))
    payload = {
        "amount": amount_paise,
        "currency": "INR",
        "receipt": receipt[:40],
        "notes": notes or {},
    }
    resp = httpx.post(
        "https://api.razorpay.com/v1/orders",
        json=payload,
        auth=(settings.razorpay_key_id, settings.razorpay_key_secret),
        timeout=15.0,
    )
    if resp.status_code not in (200, 201):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Failed to create payment order with Razorpay (HTTP {resp.status_code}).",
        )
    data = resp.json()
    return {
        "order_id": data["id"],
        "amount_paise": data["amount"],
        "currency": data["currency"],
        "key_id": settings.razorpay_key_id,
    }


def verify_razorpay_signature(order_id: str, payment_id: str, signature: str) -> Tuple[bool, str]:
    """Verify Razorpay HMAC-SHA256 signature on the Python backend."""
    settings = get_settings()
    if not settings.razorpay_configured:
        return False, "Razorpay credentials are not configured"
    expected_msg = f"{order_id}|{payment_id}".encode("utf-8")
    expected_sig = hmac.new(
        settings.razorpay_key_secret.encode("utf-8"),
        expected_msg,
        hashlib.sha256,
    ).hexdigest()
    if hmac.compare_digest(expected_sig, signature):
        return True, "verified"
    return False, "Payment signature verification failed"
