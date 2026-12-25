import math
from typing import Optional

EARTH_RADIUS_KM = 6371.0088


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Return great-circle distance in kilometres between two WGS84 coordinates."""
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    d_phi = math.radians(lat2 - lat1)
    d_lambda = math.radians(lon2 - lon1)

    a = (
        math.sin(d_phi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(d_lambda / 2.0) ** 2
    )
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))
    return round(EARTH_RADIUS_KM * c, 2)


def estimate_eta_minutes(distance_km: float, avg_speed_kmh: float = 32.0) -> int:
    if distance_km <= 0.1:
        return 2
    return max(3, int(math.ceil((distance_km / avg_speed_kmh) * 60.0)))


def build_navigation_links(lat: Optional[float], lon: Optional[float]) -> dict:
    if lat is None or lon is None:
        return {"google_maps": None, "openstreetmap": None}
    return {
        "google_maps": f"https://www.google.com/maps/dir/?api=1&destination={lat},{lon}",
        "openstreetmap": f"https://www.openstreetmap.org/?mlat={lat}&mlon={lon}#map=16/{lat}/{lon}",
    }
