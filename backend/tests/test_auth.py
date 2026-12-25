from tests.conftest import register_user


def test_health_check(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["database"]["connected"] is True


def test_user_registration_login_and_duplicate_block(client):
    reg = register_user(client)
    assert reg["user"]["role"] == "user"
    assert "access_token" in reg

    # Duplicate email rejected
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Dup",
            "email": "user@test.com",
            "phone": "+919000000099",
            "password": "Password@123",
        },
    )
    assert dup.status_code == 409

    # Wrong password rejected
    bad = client.post(
        "/api/v1/auth/login",
        json={"identifier": "user@test.com", "password": "wrong"},
    )
    assert bad.status_code == 401

    # Valid login with expected_role mismatch blocked
    wrong_role = client.post(
        "/api/v1/auth/login",
        json={"identifier": "user@test.com", "password": "Password@123", "expected_role": "admin"},
    )
    assert wrong_role.status_code == 403

    # Correct login succeeds
    ok = client.post(
        "/api/v1/auth/login",
        json={"identifier": "user@test.com", "password": "Password@123", "expected_role": "user"},
    )
    assert ok.status_code == 200


def test_email_phone_verification_and_password_reset(client):
    reg = register_user(client, email="verify@test.com", phone="+919000000010")
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    ev = client.post("/api/v1/auth/request-email-verification", headers=headers)
    assert ev.status_code == 200
    token = ev.json()["dev_verification_token"]
    v_res = client.post("/api/v1/auth/verify-email", json={"token": token})
    assert v_res.status_code == 200
    assert v_res.json()["is_email_verified"] is True

    pv = client.post("/api/v1/auth/request-phone-verification", headers=headers)
    assert pv.status_code == 200
    otp = pv.json()["dev_otp"]
    p_res = client.post("/api/v1/auth/verify-phone", json={"token": otp}, headers=headers)
    assert p_res.status_code == 200
    assert p_res.json()["is_phone_verified"] is True

    fp = client.post("/api/v1/auth/forgot-password", json={"email": "verify@test.com"})
    assert fp.status_code == 200
    reset_tok = fp.json()["dev_reset_token"]
    rp = client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_tok, "new_password": "NewPassword@456"},
    )
    assert rp.status_code == 200

    # Login works with new password only
    old_login = client.post("/api/v1/auth/login", json={"identifier": "verify@test.com", "password": "Password@123"})
    assert old_login.status_code == 401
    new_login = client.post("/api/v1/auth/login", json={"identifier": "verify@test.com", "password": "NewPassword@456"})
    assert new_login.status_code == 200
