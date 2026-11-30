"""Database models for ProFace.

Student / Faculty / Attendance are the original thesis models.
UnknownAlert and DesignatedArea support the two security features
from the research plan: unknown-identification alerting and
designated-area verification.
"""
from .extensions import db


class Student(db.Model):
    __tablename__ = "Student"
    __table_args__ = {"extend_existing": True}

    id = db.Column(db.Integer, primary_key=True)
    rollno = db.Column(db.Integer, unique=True, nullable=False)
    name = db.Column(db.String(80))
    semester = db.Column(db.String(80))
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(255))
    pic_path = db.Column(db.Text)
    registered_on = db.Column(db.DateTime)
    approved = db.Column(db.Boolean, default=False)


class Faculty(db.Model):
    __tablename__ = "Faculty"
    __table_args__ = {"extend_existing": True}

    f_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80))
    course = db.Column(db.String(80))
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(255))
    is_admin = db.Column(db.Boolean, default=False)
    registered_on = db.Column(db.DateTime)
    approved = db.Column(db.Boolean, default=False)


class Attendance(db.Model):
    __tablename__ = "Attendance"
    __table_args__ = (
        db.UniqueConstraint("rollno", "lecture_no", "marked_date",
                            name="uix_1"),
        {"extend_existing": True},
    )

    att_id = db.Column(db.Integer, primary_key=True)
    rollno = db.Column(db.Integer)
    course = db.Column(db.String(80))
    lecture_no = db.Column(db.Integer)
    marked_by = db.Column(db.String(80))
    marked_date = db.Column(db.Date)          # timestamp-based marking
    marked_time = db.Column(db.Time)          # (date + time + DB constraint)
    name = db.Column(db.String(80))
    location = db.Column(db.String(80))
    emotion = db.Column(db.String(30))        # emotion at marking time
    area = db.Column(db.String(120))          # designated area matched
    area_verified = db.Column(db.Boolean, default=False)
    liveness_verified = db.Column(db.Boolean, default=False)


class UnknownAlert(db.Model):
    """One row per unknown-person detection (rate-limited by cooldown)."""
    __tablename__ = "UnknownAlert"

    id = db.Column(db.Integer, primary_key=True)
    detected_at = db.Column(db.DateTime, nullable=False)
    area = db.Column(db.String(120))
    location = db.Column(db.String(80))
    snapshot_path = db.Column(db.String(255))  # frame saved as evidence
    camera = db.Column(db.String(50), default="webcam")


class DesignatedArea(db.Model):
    """A geofenced area where attendance marking is allowed."""
    __tablename__ = "DesignatedArea"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    latitude = db.Column(db.Float, nullable=False)
    longitude = db.Column(db.Float, nullable=False)
    radius_km = db.Column(db.Float, default=1.0)
    active = db.Column(db.Boolean, default=True)
