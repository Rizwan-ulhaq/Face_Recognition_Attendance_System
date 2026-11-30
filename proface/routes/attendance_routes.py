"""Attendance flows: marking (face pipeline), views, CSV, alerts, areas."""
from datetime import datetime

from flask import (Response, current_app, flash, redirect, render_template,
                   request, session, url_for)

from ..extensions import db
from ..models import (Attendance, DesignatedArea, Student, UnknownAlert)
from ..services import alert_service, attendance_service, location_service
from ..vision.pipeline import get_pipeline
from .auth_routes import is_faculty_logged_in, is_student_logged_in


def register(app):
    # ------------------------------------------------------- student views
    @app.route("/student")
    @is_student_logged_in
    def student():
        courses = Attendance.query.filter_by(
            rollno=session["roll_no"]).with_entities(
            Attendance.course).distinct().order_by(Attendance.course).all()
        lectures_count = [
            Attendance.query.filter_by(
                rollno=session["roll_no"], course=c[0]).count()
            for c in courses]
        return render_template("dashboard_student.html", courses=courses,
                               lectures_count=lectures_count)

    @app.route("/my_attendance")
    @is_student_logged_in
    def view_attendance():
        unique_courses = Attendance.query.filter_by(
            rollno=session["roll_no"]).with_entities(
            Attendance.course).distinct().order_by(Attendance.course).all()
        course = request.args.get("course")
        if course is None and unique_courses:
            course = unique_courses[0][0]
        attendance = Attendance.query.filter_by(
            rollno=session["roll_no"], course=course).all()
        return render_template("view_attendance.html",
                               unique_courses=unique_courses,
                               attendance=attendance)

    # --------------------------------------------------------- mark flow
    @app.route("/attendance", methods=["GET", "POST"])
    @is_faculty_logged_in
    def mark_attendance_1():
        std_reg = Student.query.count() > 0
        if request.method == "POST":
            session["lecture_no"] = request.form["lecture"]
            return redirect(url_for("mark_attendance_2"))
        return render_template("mark_attendance_1.html", std_reg=std_reg)

    @app.route("/attendance/fr")
    @is_faculty_logged_in
    def mark_attendance_2():
        return render_template("mark_attendance_2.html")

    @app.route("/fr_attendance")
    @is_faculty_logged_in
    def mark_face_attendance():
        """Real-time loop: recognize -> liveness -> area check -> mark.

        Unknown faces raise an unknown-identification alert (snapshot +
        database record), rate-limited per area.
        """
        import cv2
        config = current_app.config
        try:
            pipeline = get_pipeline(config)
        except FileNotFoundError as exc:
            return str(exc), 500

        cap = None
        for camera_index in range(10):
            candidate = cv2.VideoCapture(camera_index)
            if candidate.isOpened():
                cap = candidate
                break
            candidate.release()
        if cap is None:
            return "No valid camera found", 400

        location_data = location_service.get_user_location()
        location = location_data.get("location")
        area_verified, area_name, _ = \
            location_service.verify_designated_area(location)
        location_str = (f"{location[0]},{location[1]}" if location
                        else "Unknown")
        header = (f"Location: {location_str} | Area: "
                  f"{area_name or 'none'} "
                  f"({'verified' if area_verified else 'NOT verified'})")

        names = {str(s.rollno): s.name for s in Student.query.all()}
        marked_rollnos = set()
        try:
            while True:
                ret, frame = cap.read()
                if not ret:
                    break
                result = pipeline.process(frame)
                for face in result.faces:
                    if face.is_unknown:
                        alert_service.raise_unknown_alert(
                            frame, area_name=area_name,
                            location_str=location_str,
                            cooldown_seconds=config[
                                "ALERT_COOLDOWN_SECONDS"],
                            alerts_dir=config["ALERTS_DIR"],
                            webhook_url=config["ALERT_WEBHOOK_URL"])
                        continue
                    if face.rollno in marked_rollnos:
                        continue
                    outcome = attendance_service.mark_attendance(
                        rollno=int(face.rollno),
                        lecture_no=session.get("lecture_no"),
                        course=session.get("course", "Unknown"),
                        marked_by=session.get("name", "Unknown"),
                        is_live=face.live, emotion=face.emotion,
                        location=location)
                    if outcome.status in ("marked", "duplicate"):
                        marked_rollnos.add(face.rollno)
                    flash(outcome.message,
                          "success" if outcome.status == "marked"
                          else "info")
                annotated = pipeline.annotate(frame, result, names, header)
                cv2.imshow("ProFace - Facial Recognition Attendance",
                           annotated)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
        finally:
            cap.release()
            cv2.destroyAllWindows()
        return redirect(url_for("mark_attendance_2"))

    # ------------------------------------------------------- faculty views
    @app.route("/view_lectures_attendance/")
    @is_faculty_logged_in
    def view_lectures_attendance():
        lect_no = request.args.get("lecture") or 1
        unique_lect_no = Attendance.query.filter_by(
            marked_by=session["name"]).with_entities(
            Attendance.lecture_no).distinct().order_by(
            Attendance.lecture_no).all()
        attendance = Attendance.query.filter_by(
            lecture_no=lect_no, marked_by=session["name"]).all()
        return render_template("view_lecture_attendance.html",
                               unique_lect_no=unique_lect_no,
                               attendance=attendance)

    @app.route("/edit_attendance/<int:att_id>", methods=["GET", "POST"])
    @is_faculty_logged_in
    def edit_attendance(att_id):
        attendance = Attendance.query.get_or_404(att_id)
        if request.method == "POST":
            attendance.rollno = request.form["rollno"]
            attendance.course = request.form["course"]
            attendance.lecture_no = request.form["lecture_no"]
            attendance.marked_by = request.form["marked_by"]
            attendance.marked_date = datetime.strptime(
                request.form["marked_date"], "%Y-%m-%d").date()
            attendance.marked_time = datetime.strptime(
                request.form["marked_time"], "%H:%M:%S").time()
            attendance.name = request.form["name"]
            attendance.location = request.form["location"]
            db.session.commit()
            flash("Attendance record updated successfully", "success")
            return redirect(url_for("view_lectures_attendance"))
        return render_template("edit_attendance.html",
                               attendance=attendance)

    @app.route("/delete_attendance/<int:att_id>", methods=["POST"])
    @is_faculty_logged_in
    def delete_attendance(att_id):
        attendance = Attendance.query.get_or_404(att_id)
        db.session.delete(attendance)
        db.session.commit()
        flash("Attendance record deleted successfully", "success")
        return redirect(url_for("view_lectures_attendance"))

    # ------------------------------------------------------------- alerts
    @app.route("/alerts")
    @is_faculty_logged_in
    def alerts():
        all_alerts = UnknownAlert.query.order_by(
            UnknownAlert.detected_at.desc()).all()
        return render_template("alerts.html", alerts=all_alerts)

    # -------------------------------------------------------------- areas
    @app.route("/areas", methods=["GET", "POST"])
    @is_faculty_logged_in
    def areas():
        if request.method == "POST":
            if "is_admin" not in session:
                flash("Only admins can change designated areas.",
                      "danger")
                return redirect(url_for("areas"))
            db.session.add(DesignatedArea(
                name=request.form["name"],
                latitude=float(request.form["latitude"]),
                longitude=float(request.form["longitude"]),
                radius_km=float(request.form["radius_km"])))
            db.session.commit()
            flash("Designated area added.", "success")
            return redirect(url_for("areas"))
        return render_template(
            "areas.html", areas=DesignatedArea.query.all())

    # ---------------------------------------------------------------- CSV
    @app.route("/facultydownloadcsv", defaults={"lect_no": 1})
    @app.route("/facultydownloadcsv/<int:lect_no>")
    @is_faculty_logged_in
    def download_attendance_csv(lect_no):
        headings = ("Roll_no,Course,Lecture_no,Marked_by,Marking_date,"
                    "Marking_Time\n")
        rows = "".join(
            f"{a.rollno},{a.course},{a.lecture_no},{a.marked_by},"
            f"{a.marked_date},{a.marked_time} \n"
            for a in Attendance.query.filter_by(
                lecture_no=lect_no, marked_by=session["name"]).all())
        return Response(headings + rows, mimetype="text/csv", headers={
            "Content-disposition": "attachment; filename=attendance.csv"})

    @app.route("/studentdownloadcsv", defaults={"course": None})
    @app.route("/studentdownloadcsv/<string:course>")
    @is_student_logged_in
    def download_student_attendance_csv(course):
        headings = ("Roll_no,Course,Lecture_no,Marked_by,Marking_date,"
                    "Marking_Time\n")
        rows = "".join(
            f"{a.rollno},{a.course},{a.lecture_no},{a.marked_by},"
            f"{a.marked_date},{a.marked_time} \n"
            for a in Attendance.query.filter_by(
                rollno=session["roll_no"], course=course).all())
        return Response(headings + rows, mimetype="text/csv", headers={
            "Content-disposition":
                "attachment; filename=my_attendance.csv"})
