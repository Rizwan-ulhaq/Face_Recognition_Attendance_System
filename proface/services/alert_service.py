"""Unknown-identification alerting.

When the pipeline sees a face that matches no enrolled student, this
service raises an alert: it saves the frame as evidence, stores an
UnknownAlert row (with timestamp and area), and optionally posts to a
webhook. A per-area cooldown prevents alert spam while the same
unknown person stands in front of the camera.
"""
import os
from datetime import datetime

import requests

from ..extensions import db
from ..models import UnknownAlert

_last_alert_at = {}


def raise_unknown_alert(frame_bgr, area_name=None, location_str="Unknown",
                        camera="webcam", cooldown_seconds=60,
                        alerts_dir=None, webhook_url=""):
    """Raise an alert unless the area is still in cooldown.

    Returns the UnknownAlert row, or None when suppressed.
    """
    now = datetime.now()
    key = area_name or "unknown-area"
    last = _last_alert_at.get(key)
    if last and (now - last).total_seconds() < cooldown_seconds:
        return None
    _last_alert_at[key] = now

    snapshot_path = None
    if frame_bgr is not None and alerts_dir:
        try:
            import cv2
            os.makedirs(alerts_dir, exist_ok=True)
            filename = f"alert_{now.strftime('%Y%m%d_%H%M%S')}.jpg"
            cv2.imwrite(os.path.join(alerts_dir, filename), frame_bgr)
            snapshot_path = f"alerts/{filename}"
        except Exception:
            snapshot_path = None

    alert = UnknownAlert(detected_at=now, area=area_name,
                         location=location_str,
                         snapshot_path=snapshot_path, camera=camera)
    db.session.add(alert)
    db.session.commit()

    if webhook_url:
        try:
            requests.post(webhook_url, timeout=3, json={
                "event": "unknown_person_detected",
                "detected_at": now.isoformat(),
                "area": area_name, "location": location_str,
                "snapshot": snapshot_path})
        except requests.RequestException:
            pass  # alerting must never crash the attendance loop
    return alert
