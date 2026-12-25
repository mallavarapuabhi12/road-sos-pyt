from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import NotificationLog, User

router = APIRouter(prefix="/api/v1/notifications", tags=["Notifications"])


@router.get("")
def list_my_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(NotificationLog)
        .filter(NotificationLog.user_id == user.id)
        .order_by(NotificationLog.created_at.desc())
        .limit(100)
        .all()
    )
    return [
        {
            "id": n.id,
            "channel": n.channel,
            "subject": n.subject,
            "body": n.body,
            "recipient": n.recipient,
            "provider": n.provider,
            "delivery_status": n.delivery_status,
            "error_detail": n.error_detail,
            "is_read": n.is_read,
            "request_id": n.request_id,
            "sos_id": n.sos_id,
            "created_at": n.created_at.isoformat() if n.created_at else None,
        }
        for n in rows
    ]


@router.put("/{notification_id}/read")
def mark_notification_read(
    notification_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = db.query(NotificationLog).filter(NotificationLog.id == notification_id, NotificationLog.user_id == user.id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found.")
    n.is_read = True
    db.commit()
    return {"id": n.id, "is_read": True}
