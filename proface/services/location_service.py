"""Designated-area verification.

The deployment machine's approximate location is resolved from its
public IP (as in the original system) and checked against the active
DesignatedArea geofences in the database. Attendance may only be
marked from inside a designated area.
"""
import requests
from geopy.distance import great_circle

from ..extensions import db
from ..models import DesignatedArea


def get_user_location():
    """Return {'location': (lat, lon), 'country': str} or {'error': ...}."""
    try:
        response = requests.get("https://ipinfo.io/json", timeout=5)
        response.raise_for_status()
        data = response.json()
        loc = data.get("loc", "0,0").split(",")
        if len(loc) == 2:
            return {"location": (float(loc[0]), float(loc[1])),
                    "country": data.get("country", "Unknown Country")}
        return {"error": "Location data is not in expected format."}
    except requests.RequestException as exc:
        return {"error": str(exc)}


def verify_designated_area(location):
    """Check a (lat, lon) point against all active designated areas.

    Returns (verified: bool, area_name: str|None, distance_km: float|None)
    where distance is to the nearest area centre when not verified.
    """
    if not location:
        return False, None, None
    nearest = None
    for area in DesignatedArea.query.filter_by(active=True).all():
        distance = great_circle(
            location, (area.latitude, area.longitude)).kilometers
        if distance <= area.radius_km:
            return True, area.name, distance
        if nearest is None or distance < nearest[1]:
            nearest = (area.name, distance)
    if nearest:
        return False, nearest[0], nearest[1]
    return False, None, None


def seed_default_area(config):
    """Create the default campus area on first run."""
    if DesignatedArea.query.count() == 0:
        db.session.add(DesignatedArea(
            name=config["DEFAULT_AREA_NAME"],
            latitude=config["DEFAULT_AREA_LAT"],
            longitude=config["DEFAULT_AREA_LON"],
            radius_km=config["DEFAULT_AREA_RADIUS_KM"]))
        db.session.commit()
