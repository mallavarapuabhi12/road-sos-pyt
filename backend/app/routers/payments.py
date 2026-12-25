import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import AssistanceRequest, Mechanic, Payment, PaymentTransaction, User
from app.schemas.payment import PaymentCreateRequest, RazorpayVerifyRequest
from app.services.payments import create_razorpay_order, verify_razorpay_signature

router = APIRouter(prefix="/api/v1/payments", tags=["Payments"])


def serialize_payment(db: Session, p: Payment) -> dict:
    req = db.get(AssistanceRequest, p.request_id)
    txns = (
        db.query(PaymentTransaction)
        .filter(PaymentTransaction.payment_id == p.id)
        .order_by(PaymentTransaction.created_at.asc())
        .all()
    )
    return {
        "id": p.id,
        "receipt_number": p.receipt_number,
        "request_id": p.request_id,
        "request_code": req.request_code if req else None,
        "service_type": req.service_type if req else None,
        "amount": float(p.amount),
        "currency": p.currency,
        "payment_method": p.payment_method,
        "status": p.status,
        "provider": p.provider,
        "provider_order_id": p.provider_order_id,
        "provider_payment_id": p.provider_payment_id,
        "paid_at": p.paid_at.isoformat() if p.paid_at else None,
        "created_at": p.created_at.isoformat() if p.created_at else None,
        "transactions": [
            {
                "id": t.id,
                "event_type": t.event_type,
                "amount": float(t.amount),
                "status": t.status,
                "provider_reference": t.provider_reference,
                "created_at": t.created_at.isoformat() if t.created_at else None,
            }
            for t in txns
        ],
    }


@router.get("/config")
def payment_config():
    settings = get_settings()
    return {
        "razorpay_enabled": settings.razorpay_configured,
        "razorpay_key_id": settings.razorpay_key_id if settings.razorpay_configured else None,
        "supported_methods": ["cash", "online"] if settings.razorpay_configured else ["cash"],
        "currency": "INR",
    }


@router.post("/orders", status_code=status.HTTP_201_CREATED)
def create_payment(
    payload: PaymentCreateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    req = db.get(AssistanceRequest, payload.request_id)
    if not req or req.user_id != user.id:
        raise HTTPException(status_code=404, detail="Assistance request not found.")

    amount = float(payload.amount if payload.amount is not None else (req.final_amount or req.estimated_amount))
    receipt_no = f"RCP-{datetime.now(timezone.utc).strftime('%y%m%d')}-{secrets.token_hex(3).upper()}"

    if payload.payment_method == "cash":
        payment = Payment(
            receipt_number=receipt_no,
            request_id=req.id,
            user_id=user.id,
            mechanic_id=req.assigned_mechanic_id,
            amount=amount,
            currency="INR",
            payment_method="cash",
            status="cash_pending",
            provider="cash",
        )
        db.add(payment)
        db.flush()
        db.add(
            PaymentTransaction(
                payment_id=payment.id,
                event_type="cash_selected",
                amount=amount,
                status="cash_pending",
            )
        )
        db.commit()
        db.refresh(payment)
        return {"payment": serialize_payment(db, payment), "razorpay": None}

    # Online payment strictly requires real Razorpay credentials — never simulated.
    order = create_razorpay_order(
        amount_inr=amount,
        receipt=receipt_no,
        notes={"request_code": req.request_code, "user_id": user.id},
    )
    payment = Payment(
        receipt_number=receipt_no,
        request_id=req.id,
        user_id=user.id,
        mechanic_id=req.assigned_mechanic_id,
        amount=amount,
        currency=order["currency"],
        payment_method="online",
        status="order_created",
        provider="razorpay",
        provider_order_id=order["order_id"],
    )
    db.add(payment)
    db.flush()
    db.add(
        PaymentTransaction(
            payment_id=payment.id,
            event_type="order_created",
            amount=amount,
            status="order_created",
            provider_reference=order["order_id"],
        )
    )
    db.commit()
    db.refresh(payment)
    return {"payment": serialize_payment(db, payment), "razorpay": order}


@router.post("/verify")
def verify_online_payment(
    payload: RazorpayVerifyRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payment = db.get(Payment, payload.payment_id)
    if not payment or payment.user_id != user.id:
        raise HTTPException(status_code=404, detail="Payment record not found.")
    if payment.provider_order_id != payload.razorpay_order_id:
        raise HTTPException(status_code=400, detail="Order ID mismatch.")

    ok, msg = verify_razorpay_signature(
        payload.razorpay_order_id,
        payload.razorpay_payment_id,
        payload.razorpay_signature,
    )
    if not ok:
        payment.status = "failed"
        db.add(
            PaymentTransaction(
                payment_id=payment.id,
                event_type="verification_failed",
                amount=float(payment.amount),
                status="failed",
                provider_reference=payload.razorpay_payment_id,
                raw_metadata={"reason": msg},
            )
        )
        db.commit()
        raise HTTPException(status_code=400, detail=msg)

    payment.status = "paid"
    payment.provider_payment_id = payload.razorpay_payment_id
    payment.paid_at = datetime.now(timezone.utc)
    db.add(
        PaymentTransaction(
            payment_id=payment.id,
            event_type="signature_verified_paid",
            amount=float(payment.amount),
            status="paid",
            provider_reference=payload.razorpay_payment_id,
        )
    )
    db.commit()
    db.refresh(payment)
    return serialize_payment(db, payment)


@router.post("/{payment_id}/confirm-cash")
def confirm_cash_payment(
    payment_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payment = db.get(Payment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment record not found.")
    if payment.payment_method != "cash":
        raise HTTPException(status_code=400, detail="Only cash payments can be manually confirmed.")
    mech = db.query(Mechanic).filter(Mechanic.user_id == user.id).first() if user.role == "mechanic" else None
    is_assigned_mech = mech is not None and payment.mechanic_id == mech.id
    if not (is_assigned_mech or user.role == "admin"):
        raise HTTPException(status_code=403, detail="Only the assigned mechanic or an administrator can confirm cash received.")
    payment.status = "cash_confirmed"
    payment.paid_at = datetime.now(timezone.utc)
    db.add(
        PaymentTransaction(
            payment_id=payment.id,
            event_type="cash_confirmed",
            amount=float(payment.amount),
            status="cash_confirmed",
            provider_reference=user.id,
        )
    )
    db.commit()
    db.refresh(payment)
    return serialize_payment(db, payment)


@router.get("")
def list_my_payments(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role == "mechanic":
        mech = db.query(Mechanic).filter(Mechanic.user_id == user.id).first()
        if not mech:
            return []
        rows = db.query(Payment).filter(Payment.mechanic_id == mech.id).order_by(Payment.created_at.desc()).all()
    else:
        rows = db.query(Payment).filter(Payment.user_id == user.id).order_by(Payment.created_at.desc()).all()
    return [serialize_payment(db, p) for p in rows]


@router.get("/{payment_id}/receipt")
def get_payment_receipt(
    payment_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    payment = db.get(Payment, payment_id)
    if not payment:
        raise HTTPException(status_code=404, detail="Payment record not found.")
    mech = db.query(Mechanic).filter(Mechanic.user_id == user.id).first() if user.role == "mechanic" else None
    if payment.user_id != user.id and (not mech or payment.mechanic_id != mech.id) and user.role != "admin":
        raise HTTPException(status_code=403, detail="Not authorized.")
    return serialize_payment(db, payment)
