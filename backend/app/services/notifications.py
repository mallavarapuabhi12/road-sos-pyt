import logging
import smtplib
from email.message import EmailMessage
from typing import Optional

import httpx
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.models import NotificationLog

logger = logging.getLogger(__name__)


def record_in_app_notification(
    db: Session,
    *,
    user_id: Optional[str],
    recipient: str,
    subject: str,
    body: str,
    request_id: Optional[str] = None,
    sos_id: Optional[str] = None,
) -> NotificationLog:
    log = NotificationLog(
        user_id=user_id,
        request_id=request_id,
        sos_id=sos_id,
        channel="in_app",
        recipient=recipient,
        subject=subject,
        body=body,
        provider="roadsos_internal",
        delivery_status="in_app_saved",
    )
    db.add(log)
    db.flush()
    return log


def send_email_notification(
    db: Session,
    *,
    to_email: str,
    subject: str,
    body: str,
    user_id: Optional[str] = None,
    request_id: Optional[str] = None,
    sos_id: Optional[str] = None,
) -> NotificationLog:
    """Send email via SMTP when configured. Never marks delivered without provider confirmation."""
    settings = get_settings()
    if not settings.smtp_configured:
        log = NotificationLog(
            user_id=user_id,
            request_id=request_id,
            sos_id=sos_id,
            channel="email",
            recipient=to_email,
            subject=subject,
            body=body,
            provider="smtp",
            delivery_status="not_configured",
            error_detail="SMTP credentials are not configured on the server.",
        )
        db.add(log)
        db.flush()
        return log

    status = "failed"
    error_detail = None
    try:
        msg = EmailMessage()
        msg["Subject"] = subject
        msg["From"] = settings.smtp_from_email
        msg["To"] = to_email
        msg.set_content(body)
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
            if settings.smtp_use_tls:
                server.starttls()
            if settings.smtp_username and settings.smtp_password:
                server.login(settings.smtp_username, settings.smtp_password)
            server.send_message(msg)
        # SMTP relay acceptance is NOT end-user inbox delivery confirmation.
        status = "sent_to_provider"
    except Exception as exc:
        logger.warning("SMTP send failed for %s: %s", to_email, exc)
        error_detail = str(exc)[:500]

    log = NotificationLog(
        user_id=user_id,
        request_id=request_id,
        sos_id=sos_id,
        channel="email",
        recipient=to_email,
        subject=subject,
        body=body,
        provider="smtp",
        delivery_status=status,
        error_detail=error_detail,
    )
    db.add(log)
    db.flush()
    return log


def send_twilio_message(
    db: Session,
    *,
    channel: str,  # 'sms' or 'whatsapp'
    to_phone: str,
    body: str,
    user_id: Optional[str] = None,
    request_id: Optional[str] = None,
    sos_id: Optional[str] = None,
) -> NotificationLog:
    """Send SMS or WhatsApp via Twilio REST API. Never fakes delivery status."""
    settings = get_settings()
    is_whatsapp = channel == "whatsapp"
    configured = settings.twilio_whatsapp_configured if is_whatsapp else settings.twilio_sms_configured

    if not configured:
        log = NotificationLog(
            user_id=user_id,
            request_id=request_id,
            sos_id=sos_id,
            channel=channel,
            recipient=to_phone,
            subject=f"ROAD SOS {channel.upper()} Alert",
            body=body,
            provider="twilio",
            delivery_status="not_configured",
            error_detail=f"Twilio {channel.upper()} credentials are not configured on the server.",
        )
        db.add(log)
        db.flush()
        return log

    from_addr = settings.twilio_whatsapp_from if is_whatsapp else settings.twilio_sms_from
    to_addr = f"whatsapp:{to_phone}" if is_whatsapp and not to_phone.startswith("whatsapp:") else to_phone
    if is_whatsapp and not from_addr.startswith("whatsapp:"):
        from_addr = f"whatsapp:{from_addr}"

    url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.twilio_account_sid}/Messages.json"
    status = "failed"
    provider_sid = None
    error_detail = None

    try:
        resp = httpx.post(
            url,
            data={"From": from_addr, "To": to_addr, "Body": body},
            auth=(settings.twilio_account_sid, settings.twilio_auth_token),
            timeout=10.0,
        )
        if resp.status_code in (200, 201):
            data = resp.json()
            provider_sid = data.get("sid")
            status = "sent_to_provider"
        else:
            error_detail = f"Twilio HTTP {resp.status_code}: {resp.text[:400]}"
    except Exception as exc:
        error_detail = str(exc)[:500]

    log = NotificationLog(
        user_id=user_id,
        request_id=request_id,
        sos_id=sos_id,
        channel=channel,
        recipient=to_phone,
        subject=f"ROAD SOS {channel.upper()} Alert",
        body=body,
        provider="twilio",
        provider_message_id=provider_sid,
        delivery_status=status,
        error_detail=error_detail,
    )
    db.add(log)
    db.flush()
    return log
