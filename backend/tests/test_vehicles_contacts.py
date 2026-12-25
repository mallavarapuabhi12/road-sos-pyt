from tests.conftest import register_user


def test_vehicle_crud_and_contact_consent(client):
    reg = register_user(client)
    headers = {"Authorization": f"Bearer {reg['access_token']}"}

    # Create car
    c = client.post(
        "/api/v1/vehicles",
        json={
            "manufacturer": "Hyundai",
            "model": "i20",
            "registration_number": "TS09AB1234",
            "vehicle_type": "car",
            "fuel_type": "petrol",
            "description": "Silver hatchback",
        },
        headers=headers,
    )
    assert c.status_code == 201
    vid = c.json()["id"]

    # Update vehicle
    u = client.put(f"/api/v1/vehicles/{vid}", json={"model": "i20 N Line"}, headers=headers)
    assert u.status_code == 200
    assert u.json()["model"] == "i20 N Line"

    # List & delete
    assert len(client.get("/api/v1/vehicles", headers=headers).json()) == 1
    d = client.delete(f"/api/v1/vehicles/{vid}", headers=headers)
    assert d.status_code == 204
    assert len(client.get("/api/v1/vehicles", headers=headers).json()) == 0

    # Emergency contact without consent blocked
    no_consent = client.post(
        "/api/v1/contacts",
        json={"name": "Mom", "phone": "+919111111111", "consent_confirmed": False},
        headers=headers,
    )
    assert no_consent.status_code == 400

    # Add two contacts and switch primary
    c1 = client.post(
        "/api/v1/contacts",
        json={"name": "Mom", "phone": "+919111111111", "is_primary": True, "consent_confirmed": True},
        headers=headers,
    )
    assert c1.status_code == 201
    c2 = client.post(
        "/api/v1/contacts",
        json={"name": "Brother", "phone": "+919222222222", "is_primary": False, "consent_confirmed": True},
        headers=headers,
    )
    assert c2.status_code == 201
    client.post(f"/api/v1/contacts/{c2.json()['id']}/set-primary", headers=headers)
    contacts = client.get("/api/v1/contacts", headers=headers).json()
    primaries = [x["name"] for x in contacts if x["is_primary"]]
    assert primaries == ["Brother"]
