import os
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Configure test env BEFORE importing app
_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.name}"
os.environ["APP_ENV"] = "test"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-with-plenty-of-length-1234567890"
os.environ["ASSIGNMENT_OFFER_TIMEOUT_SECONDS"] = "30"
os.environ["ASSIGNMENT_INITIAL_RADIUS_KM"] = "10"
os.environ["ASSIGNMENT_RADIUS_STEP_KM"] = "15"
os.environ["ASSIGNMENT_MAX_RADIUS_KM"] = "60"
os.environ["INITIAL_SUPER_ADMIN_EMAIL"] = "super@roadsos.test"
os.environ["INITIAL_SUPER_ADMIN_PASSWORD"] = "SuperSecure@123"
os.environ["INITIAL_SUPER_ADMIN_PHONE"] = "+919999900001"

from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.services.seed import bootstrap_initial_super_admin  # noqa: E402


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        bootstrap_initial_super_admin(db)
    finally:
        db.close()
    yield


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def db_session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def register_user(client, email="user@test.com", phone="+919000000001", name="Test Driver"):
    r = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": name,
            "email": email,
            "phone": phone,
            "password": "Password@123",
            "language": "en",
        },
    )
    assert r.status_code == 201, r.text
    return r.json()


def login_super_admin(client):
    r = client.post(
        "/api/v1/auth/login",
        json={
            "identifier": "super@roadsos.test",
            "password": "SuperSecure@123",
            "expected_role": "admin",
        },
    )
    assert r.status_code == 200, r.text
    return r.json()


def register_and_approve_mechanic(
    client,
    admin_token,
    *,
    email,
    phone,
    workshop,
    lat,
    lng,
    services=("battery_problem", "tyre_puncture", "engine_problem"),
):
    r = client.post(
        "/api/v1/auth/register-mechanic",
        json={
            "full_name": workshop,
            "email": email,
            "phone": phone,
            "password": "Password@123",
            "workshop_name": workshop,
            "address": "Test Main Road",
            "city": "Hyderabad",
            "experience_years": 5,
            "latitude": lat,
            "longitude": lng,
            "services": [{"service_type": s, "base_price": 350.0} for s in services],
        },
    )
    assert r.status_code == 201, r.text
    mech_data = r.json()
    mech_id = mech_data["user"]["mechanic_id"]
    vr = client.put(
        f"/api/v1/admin/mechanics/{mech_id}/verify",
        json={"status": "approved", "notes": "Documents checked"},
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert vr.status_code == 200, vr.text
    ar = client.put(
        "/api/v1/mechanics/me/availability",
        json={"is_online": True, "is_available": True, "current_latitude": lat, "current_longitude": lng},
        headers={"Authorization": f"Bearer {mech_data['access_token']}"},
    )
    assert ar.status_code == 200, ar.text
    return mech_data
