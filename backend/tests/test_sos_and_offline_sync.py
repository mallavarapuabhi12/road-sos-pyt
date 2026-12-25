from tests.conftest import login_super_admin, register_and_approve_mechanic, register_user


def test_sos_honest_statuses_and_offline_sync_idempotency(client):
    admin = login_super_admin(client)
    user = register_user(client)
    uh = {"Authorization": f"Bearer {user['access_token']}"}

    register_and_approve_mechanic(
        client, admin["access_token"], email="sosmech@test.com", phone="+919000000201",
        workshop="SOS Nearby Tech", lat=17.4320, lng=78.4520,
    )
    client.post(
        "/api/v1/contacts",
        json={
            "name": "Sister",
            "phone": "+919333333333",
            "email": "sister@test.com",
            "notify_sms": True,
            "notify_whatsapp": True,
            "notify_email": True,
            "consent_confirmed": True,
        },
        headers=uh,
    )

    sos = client.post(
        "/api/v1/sos",
        json={
            "client_event_id": "evt-live-001",
            "latitude": 17.4300,
            "longitude": 78.4500,
            "location_source": "gps",
            "message": "Flat tyre on highway at night",
        },
        headers=uh,
    )
    assert sos.status_code == 201
    data = sos.json()
    assert data["sos_code"].startswith("SOS-")
    # Verify NO external alert is ever falsely marked 'delivered' without provider confirmation
    ext_recipients = [r for r in data["recipients"] if r["channel"] in ("sms", "whatsapp", "email")]
    assert len(ext_recipients) == 3
    for r in ext_recipients:
        assert r["delivery_status"] == "not_configured"
    in_app_recipients = [r for r in data["recipients"] if r["channel"] == "in_app"]
    assert len(in_app_recipients) >= 2  # admin + nearby mechanic

    # Offline batch sync deduplicates same client_event_id
    sync = client.post(
        "/api/v1/sos/sync",
        json={
            "events": [
                {
                    "client_event_id": "evt-live-001",
                    "latitude": 17.4300,
                    "longitude": 78.4500,
                    "location_source": "last_known",
                },
                {
                    "client_event_id": "evt-offline-002",
                    "latitude": 17.4400,
                    "longitude": 78.4600,
                    "location_source": "last_known",
                    "message": "Queued offline",
                },
            ]
        },
        headers=uh,
    )
    assert sync.status_code == 200
    results = sync.json()["results"]
    assert results[0]["duplicate_prevented"] is True
    assert results[1]["duplicate_prevented"] is False
