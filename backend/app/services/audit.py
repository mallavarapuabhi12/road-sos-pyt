from typing import Optional

from fastapi import Request
from sqlalchemy.orm import Session

from app.models.models import AdminAuditLog


def log_admin_action(
    db: Session,
    *,
    admin_user_id: Optional[str],
    action: str,
    entity_type: str,
    entity_id: Optional[str] = None,
    details: Optional[dict] = None,
    request: Optional[Request] = None,
) -> AdminAuditLog:
    ip_addr = request.client.host if request and request.client else None
    entry = AdminAuditLog(
        admin_user_id=admin_user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
        ip_address=ip_addr,
    )
    db.add(entry)
    db.flush()
    return entry
