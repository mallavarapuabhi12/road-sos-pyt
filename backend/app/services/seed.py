import logging

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import hash_password
from app.models.models import AdminRole, NotificationPreference, Profile, User, UserPreference

logger = logging.getLogger(__name__)


def bootstrap_initial_super_admin(db: Session) -> None:
    """Create the initial Super Admin ONLY when env vars are set and no Super Admin exists yet."""
    settings = get_settings()
    if not settings.initial_super_admin_email or not settings.initial_super_admin_password:
        return

    existing_super = (
        db.query(AdminRole).filter(AdminRole.role_name == "super_admin", AdminRole.is_active.is_(True)).first()
    )
    if existing_super:
        return

    email = settings.initial_super_admin_email.lower().strip()
    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user:
        return

    user = User(
        email=email,
        phone=settings.initial_super_admin_phone.strip(),
        password_hash=hash_password(settings.initial_super_admin_password),
        role="admin",
        is_active=True,
        is_email_verified=True,
        is_phone_verified=True,
    )
    db.add(user)
    db.flush()
    db.add(Profile(user_id=user.id, full_name=settings.initial_super_admin_name))
    db.add(UserPreference(user_id=user.id, language="en"))
    db.add(NotificationPreference(user_id=user.id))
    db.add(AdminRole(user_id=user.id, role_name="super_admin", is_active=True))
    db.commit()
    logger.info("Bootstrapped initial Super Admin account for %s", email)
