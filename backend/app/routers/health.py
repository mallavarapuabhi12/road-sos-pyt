from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    settings = get_settings()
    db_ok = False
    db_dialect = None
    db_error = None
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
        db_dialect = db.bind.dialect.name if db.bind else "unknown"
    except Exception as exc:
        db_error = str(exc)

    return {
        "status": "ok" if db_ok else "degraded",
        "app": settings.app_name,
        "environment": settings.app_env,
        "database": {
            "connected": db_ok,
            "dialect": db_dialect,
            "error": db_error,
        },
        "integrations": {
            "razorpay_configured": settings.razorpay_configured,
            "smtp_configured": settings.smtp_configured,
            "twilio_sms_configured": settings.twilio_sms_configured,
            "twilio_whatsapp_configured": settings.twilio_whatsapp_configured,
        },
    }
