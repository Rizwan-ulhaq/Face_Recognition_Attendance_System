"""Smoke + service tests for ProFace (no camera / vision stack needed)."""
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest

from proface import create_app
from proface.config import Config
from proface.extensions import db
from proface.models import (Attendance, DesignatedArea, Student,
                            UnknownAlert)
from proface.services import alert_service, attendance_service
from proface.services.location_service import verify_designated_area

KARAK = (32.193, 70.0633)      # inside the default designated area
LAHORE = (31.5204, 74.3587)    # far outside it


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


@pytest.fixture()
def app():
    app = create_app(TestConfig)
    with app.app_context():
        yield app


@pytest.fixture()
def client(app):
    return app.test_client()


def test_public_pages(client):
    for path in ["/", "/home", "/documentation", "/login_student",
                 "/login_faculty", "/signup_student"]:
        assert client.get(path).status_code == 200, path


def test_default_area_seeded(app):
    areas = DesignatedArea.query.all()
    assert len(areas) == 1
    assert areas[0].name == Config.DEFAULT_AREA_NAME


def test_area_verification(app):
    ok, name, _ = verify_designated_area(KARAK)
    assert ok and name == Config.DEFAULT_AREA_NAME
    ok, name, dist = verify_designated_area(LAHORE)
    assert not ok and dist > 100


def test_signup_approval_login_flow(client, app):
    r = client.post("/signup_student", data={
        "email": "rizwi12345@gmail.com", "password": "secret1",
        "rollno": 101, "name": "Test Student"})
    assert r.status_code == 302
    with app.app_context():
        student = Student.query.filter_by(rollno=101).first()
        assert student is not None
        assert student.password != "secret1"      # stored hashed
        assert not student.approved
    # login blocked before approval: stays on login page, no session
    r = client.post("/login_student", data={
        "email": "rizwi12345@gmail.com", "password": "secret1"})
    assert r.status_code == 200
    assert client.get("/student").status_code == 302
    with app.app_context():
        Student.query.filter_by(rollno=101).first().approved = True
        db.session.commit()
    r = client.post("/login_student", data={
        "email": "rizwi12345@gmail.com", "password": "secret1"})
    assert r.status_code == 302  # into the student dashboard


def _add_student(app, rollno=7):
    db.session.add(Student(rollno=rollno, name="Area Tester",
                           email="t@gmail.com", password="x",
                           approved=True))
    db.session.commit()


def test_attendance_gates(app):
    _add_student(app)
    # liveness gate
    res = attendance_service.mark_attendance(
        7, 1, "AI", "Prof", is_live=False, location=KARAK)
    assert res.status == "blocked_liveness"
    # designated-area gate (known location, outside)
    res = attendance_service.mark_attendance(
        7, 1, "AI", "Prof", is_live=True, location=LAHORE)
    assert res.status == "blocked_area"
    # happy path: live + inside area -> timestamped mark
    res = attendance_service.mark_attendance(
        7, 1, "AI", "Prof", is_live=True, emotion="Happy",
        location=KARAK)
    assert res.status == "marked"
    rec = res.record
    assert rec.marked_date == datetime.now().date()
    assert rec.marked_time is not None
    assert rec.area_verified and rec.liveness_verified
    assert rec.emotion == "Happy"
    # duplicate guard
    res = attendance_service.mark_attendance(
        7, 1, "AI", "Prof", is_live=True, location=KARAK)
    assert res.status == "duplicate"
    assert Attendance.query.count() == 1


def test_unknown_alert_and_cooldown(app, tmp_path):
    alert_service._last_alert_at.clear()
    first = alert_service.raise_unknown_alert(
        None, area_name="Campus", alerts_dir=str(tmp_path),
        cooldown_seconds=60)
    assert first is not None
    assert UnknownAlert.query.count() == 1
    assert first.detected_at is not None
    second = alert_service.raise_unknown_alert(
        None, area_name="Campus", alerts_dir=str(tmp_path),
        cooldown_seconds=60)
    assert second is None                      # cooldown suppresses
    assert UnknownAlert.query.count() == 1


def test_alerts_and_areas_pages_need_login(client):
    assert client.get("/alerts").status_code == 302
    assert client.get("/areas").status_code == 302
