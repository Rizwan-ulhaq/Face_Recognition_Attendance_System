"""Timestamp-based attendance marking.

A mark is written only when every gate passes:

1. the student is recognized (handled by the caller),
2. liveness is verified (anti-spoofing),
3. the location is inside a designated area - when a location fix is
   available and it falls outside every area, marking is blocked;
   when no fix is available the mark is stored flagged unverified,
4. no mark already exists for this student + lecture + date
   (also enforced by a database unique constraint).

Every successful mark stores the exact date and time, the emotion
read at marking time, and the verification results.
"""
from datetime import datetime

from ..extensions import db
from ..models import Attendance, Student
from .location_service import verify_designated_area


class MarkResult:
    def __init__(self, status, message, record=None):
        self.status = status      # marked | duplicate | blocked_area |
        self.message = message    #          blocked_liveness
        self.record = record


def mark_attendance(rollno, lecture_no, course, marked_by,
                    is_live, emotion="Unknown", location=None):
    student = Student.query.filter_by(rollno=rollno).first()
    name = student.name if student else "Unknown Student"
    today = datetime.now().date()

    if not is_live:
        return MarkResult(
            "blocked_liveness",
            f"Liveness check failed for roll number {rollno}; "
            "attendance not marked.")

    area_verified, area_name, _dist = verify_designated_area(location)
    if location is not None and not area_verified:
        return MarkResult(
            "blocked_area",
            f"Outside designated area; attendance not marked for "
            f"roll number {rollno}.")

    existing = Attendance.query.filter_by(
        rollno=rollno, lecture_no=lecture_no, marked_date=today).first()
    if existing:
        return MarkResult(
            "duplicate",
            f"Roll number {rollno} has already been marked for "
            "this lecture.")

    record = Attendance(
        name=name, rollno=rollno, course=course, lecture_no=lecture_no,
        marked_by=marked_by, marked_date=today,
        marked_time=datetime.now().time(),
        location=(f"{location[0]},{location[1]}" if location
                  else "Unknown"),
        emotion=emotion, area=area_name,
        area_verified=area_verified, liveness_verified=True)
    db.session.add(record)
    db.session.commit()
    return MarkResult(
        "marked", f"Attendance marked for roll number {rollno}.", record)
