from datetime import datetime, timedelta, timezone

from app.models.models import MechanicRequestOffer
from tests.conftest import login_super_admin, register_and_approve_mechanic, register_user


def test_sequential_dispatch_rejection_timeout_radius_expansion_and_lifecycle(client, db_session):
    admin = login_super_admin(client)
    user = register_user(client)
    uh = {"Authorization": f"Bearer {user['access_token']}"}

    # Mech 1: ~1.1 km away (nearest)
    m1 = register_and_approve_mechanic(
        client, admin["access_token"], email="m1@test.com", phone="+919000000101",
        workshop="Near Garage", lat=17.4400, lng=78.4500,
    )
    # Mech 2: ~18 km away (requires radius expansion from 10km -> 25km)
    m2 = register_and_approve_mechanic(
        client, admin["access_token"], email="m2@test.com", phone="+919000000102",
        workshop="Highway Rescue", lat=17.6000, lng=78.4500,
    )
    # Mech 3: ~4 km away (second nearest, will reject)
    m3 = register_and_approve_mechanic(
        client, admin["access_token"], email="m3@test.com", phone="+919000000103",
        workshop="Midtown Motors", lat=17.4700, lng=78.4500,
    )

    # Discovery returns all 3 sorted by distance
    disc = client.get("/api/v1/mechanics/nearby?lat=17.4300&lng=78.4500&radius_km=30&service_type=battery_problem")
    assert disc.status_code == 200
    names = [m["workshop_name"] for m in disc.json()["mechanics"]]
    assert names == ["Near Garage", "Midtown Motors", "Highway Rescue"]

    # Create assistance request at (17.4300, 78.4500)
    req_res = client.post(
        "/api/v1/requests",
        json={
            "service_type": "battery_problem",
            "description": "Battery dead near mall",
            "latitude": 17.4300,
            "longitude": 78.4500,
            "location_address": "Begumpet, Hyderabad",
        },
        headers=uh,
    )
    assert req_res.status_code == 201
    req = req_res.json()
    assert req["status"] == "searching_for_mechanic"
    assert len(req["offers"]) == 1
    assert req["offers"][0]["mechanic_id"] == m1["user"]["mechanic_id"]

    # Force timeout on offer #1 -> advance dispatch should expire it & offer to Mech 3 (next nearest)
    o1_id = req["offers"][0]["id"]
    offer_obj = db_session.get(MechanicRequestOffer, o1_id)
    offer_obj.expires_at = datetime.now(timezone.utc) - timedelta(seconds=5)
    db_session.commit()

    adv = client.post(f"/api/v1/requests/{req['id']}/advance-dispatch", headers=uh)
    assert adv.status_code == 200
    assert adv.json()["expired_offers"] == 1
    offers_after = adv.json()["request"]["offers"]
    assert len(offers_after) == 2
    assert offers_after[0]["offer_status"] == "expired"
    assert offers_after[1]["mechanic_id"] == m3["user"]["mechanic_id"]

    # Mech 3 rejects -> expands radius from 10 km to 25 km and offers to Mech 2
    m3h = {"Authorization": f"Bearer {m3['access_token']}"}
    rej = client.post(
        f"/api/v1/mechanics/me/offers/{offers_after[1]['id']}/reject",
        json={"reason": "Busy with another breakdown"},
        headers=m3h,
    )
    assert rej.status_code == 200
    assert rej.json()["next_offer_id"] is not None

    # Mech 2 accepts
    m2h = {"Authorization": f"Bearer {m2['access_token']}"}
    m2_offers = client.get("/api/v1/mechanics/me/offers", headers=m2h).json()
    pending = [o for o in m2_offers if o["offer_status"] == "pending"]
    assert len(pending) == 1

    acc = client.post(f"/api/v1/mechanics/me/offers/{pending[0]['id']}/accept", headers=m2h)
    assert acc.status_code == 200
    assert acc.json()["status"] == "accepted"

    # Second accept attempt fails cleanly (no double assignment)
    dup_acc = client.post(f"/api/v1/mechanics/me/offers/{pending[0]['id']}/accept", headers=m2h)
    assert dup_acc.status_code == 409

    # Walk full live status workflow + GPS ping + rating
    for next_status in ("on_the_way", "arrived", "service_in_progress"):
        st = client.put(f"/api/v1/requests/{req['id']}/status", json={"status": next_status}, headers=m2h)
        assert st.status_code == 200
        assert st.json()["status"] == next_status

    ping = client.post(
        "/api/v1/tracking/location",
        json={"request_id": req["id"], "latitude": 17.4350, "longitude": 78.4510, "source": "browser_gps"},
        headers=m2h,
    )
    assert ping.status_code == 200
    trk = client.get(f"/api/v1/tracking/requests/{req['id']}", headers=uh)
    assert trk.status_code == 200
    assert len(trk.json()["history"]) == 1

    done = client.put(
        f"/api/v1/requests/{req['id']}/status",
        json={"status": "completed", "final_amount": 450.0},
        headers=m2h,
    )
    assert done.status_code == 200
    assert done.json()["status"] == "completed"

    # Rate mechanic
    rt = client.post(
        "/api/v1/ratings",
        json={"request_id": req["id"], "score": 5, "comment": "Super fast help!"},
        headers=uh,
    )
    assert rt.status_code == 201
