import hashlib
import hmac

from app.core.config import get_settings
from app.services.payments import verify_razorpay_signature
from tests.conftest import login_super_admin, register_and_approve_mechanic, register_user


def test_payments_and_admin_rbac(client):
    admin = login_super_admin(client)
    ah = {"Authorization": f"Bearer {admin['access_token']}"}
    user = register_user(client)
    uh = {"Authorization": f"Bearer {user['access_token']}"}

    mech = register_and_approve_mechanic(
        client, admin["access_token"], email="paymech@test.com", phone="+919000000301",
        workshop="Pay Garage", lat=17.4300, lng=78.4500,
    )
    mh = {"Authorization": f"Bearer {mech['access_token']}"}

    req = client.post(
        "/api/v1/requests",
        json={"service_type": "tyre_puncture", "latitude": 17.4300, "longitude": 78.4500},
        headers=uh,
    ).json()

    # Accept offer
    offer_id = client.get("/api/v1/mechanics/me/offers", headers=mh).json()[0]["id"]
    client.post(f"/api/v1/mechanics/me/offers/{offer_id}/accept", headers=mh)

    # Online payment refuses to simulate when Razorpay credentials aren't configured
    online_try = client.post(
        "/api/v1/payments/orders",
        json={"request_id": req["id"], "payment_method": "online"},
        headers=uh,
    )
    assert online_try.status_code == 503

    # Cash payment works end-to-end
    cash = client.post(
        "/api/v1/payments/orders",
        json={"request_id": req["id"], "payment_method": "cash"},
        headers=uh,
    )
    assert cash.status_code == 201
    pay_id = cash.json()["payment"]["id"]
    assert cash.json()["payment"]["status"] == "cash_pending"

    # Customer cannot self-confirm cash
    bad_confirm = client.post(f"/api/v1/payments/{pay_id}/confirm-cash", headers=uh)
    assert bad_confirm.status_code == 403

    # Assigned mechanic confirms cash
    ok_confirm = client.post(f"/api/v1/payments/{pay_id}/confirm-cash", headers=mh)
    assert ok_confirm.status_code == 200
    assert ok_confirm.json()["status"] == "cash_confirmed"

    # Admin RBAC: Super Admin creates Support Admin; Support Admin cannot create admins
    new_admin = client.post(
        "/api/v1/admin/admins",
        json={
            "full_name": "Support Staff",
            "email": "support@test.com",
            "phone": "+919888888801",
            "password": "StrongPassword@123",
            "admin_role": "support_admin",
        },
        headers=ah,
    )
    assert new_admin.status_code == 201
    sup_tok = client.post(
        "/api/v1/auth/login",
        json={"identifier": "support@test.com", "password": "StrongPassword@123"},
    ).json()["access_token"]
    sh = {"Authorization": f"Bearer {sup_tok}"}

    denied = client.post(
        "/api/v1/admin/admins",
        json={
            "full_name": "Rogue",
            "email": "rogue@test.com",
            "phone": "+919888888802",
            "password": "StrongPassword@123",
            "admin_role": "super_admin",
        },
        headers=sh,
    )
    assert denied.status_code == 403

    # Audit logs recorded
    logs = client.get("/api/v1/admin/audit-logs", headers=ah)
    assert logs.status_code == 200
    assert any(l["action"] == "admin_created" for l in logs.json())

    # Verify HMAC signature helper with temporary secret
    settings = get_settings()
    orig_id, orig_sec = settings.razorpay_key_id, settings.razorpay_key_secret
    settings.razorpay_key_id = "rzp_test_key"
    settings.razorpay_key_secret = "rzp_test_secret"
    try:
        sig = hmac.new(b"rzp_test_secret", b"order_123|pay_456", hashlib.sha256).hexdigest()
        assert verify_razorpay_signature("order_123", "pay_456", sig)[0] is True
        assert verify_razorpay_signature("order_123", "pay_456", "bad_sig")[0] is False
    finally:
        settings.razorpay_key_id, settings.razorpay_key_secret = orig_id, orig_sec
