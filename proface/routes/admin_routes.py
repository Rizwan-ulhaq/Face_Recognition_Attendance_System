"""Admin & faculty management: approvals, registration, records CRUD."""
import os
import time
from datetime import datetime

from flask import (current_app, flash, redirect, render_template, request,
                   session, url_for)

from ..extensions import db
from ..models import Attendance, Faculty, Student, UnknownAlert
from .auth_routes import hash_password, is_faculty_logged_in


def register(app):
    @app.route("/admin/approve_requests", methods=["GET", "POST"])
    @is_faculty_logged_in
    def approve_requests():
        if "is_admin" not in session:
            flash("Unauthorized access!", "danger")
            return redirect(url_for("login_faculty"))
        if request.method == "POST":
            user_type = request.form["user_type"]
            user_id = request.form["user_id"]
            if user_type == "student":
                Student.query.get(user_id).approved = True
            elif user_type == "faculty":
                Faculty.query.get(user_id).approved = True
            db.session.commit()
            flash("User approved successfully.", "success")
            return redirect(url_for("approve_requests"))
        return render_template(
            "approve_requests.html",
            pending_students=Student.query.filter_by(approved=False).all(),
            pending_faculty=Faculty.query.filter_by(approved=False).all())

    @app.route("/faculty")
    @is_faculty_logged_in
    def faculty():
        lectures_count = Attendance.query.filter_by(
            marked_by=session["name"]).with_entities(
            Attendance.lecture_no).distinct().count()
        students_count = Student.query.with_entities(Student.rollno).count()
        faculty_count = Faculty.query.with_entities(Faculty.f_id).count()
        alerts_count = UnknownAlert.query.count()
        return render_template(
            "dashboard_faculty.html", lectures_count=lectures_count,
            students_count=students_count, faculty_count=faculty_count,
            alerts_count=alerts_count)

    @app.route("/student_registration", methods=["GET", "POST"])
    @is_faculty_logged_in
    def register_student():
        if request.method == "POST":
            if Student.query.filter_by(
                    email=request.form["email"]).first() is None:
                db.session.add(Student(
                    rollno=request.form["rollno"],
                    name=request.form["name"],
                    semester=request.form["semester"],
                    email=request.form["email"],
                    password=hash_password(request.form["password"]),
                    pic_path=f'static/images/users/'
                             f'{request.form["rollno"]}.jpg',
                    registered_on=datetime.now()))
                db.session.commit()
                temp = os.path.join(current_app.root_path, "..",
                                    "static", "images", "users",
                                    "temp.jpg")
                if os.path.isfile(temp):
                    os.rename(temp, os.path.join(
                        os.path.dirname(temp),
                        f'{request.form["rollno"]}.jpg'))
                session.pop("img_captured", None)
                flash("Student registration successful", "success")
                return render_template("register_student.html")
            flash("Student with this email already exists!", "danger")
        temp_pic = os.path.isfile(os.path.join(
            current_app.root_path, "..", "static", "images", "users",
            "temp.jpg"))
        return render_template("register_student.html", temp_pic=temp_pic)

    @app.route("/faculty_registration", methods=["GET", "POST"])
    @is_faculty_logged_in
    def register_faculty():
        if request.method == "POST":
            if Faculty.query.filter_by(
                    email=request.form["email"]).first() is None:
                db.session.add(Faculty(
                    name=request.form["name"],
                    course=request.form["course"],
                    email=request.form["email"],
                    password=hash_password(request.form["password"]),
                    is_admin="isAdmin" in request.form,
                    registered_on=datetime.now()))
                db.session.commit()
                flash("Faculty registration successful", "success")
                return render_template("register_faculty.html")
            flash("Faculty with this email already exists!", "danger")
        return render_template("register_faculty.html")

    @app.route("/capture_image")
    @is_faculty_logged_in
    def capture_image():
        import cv2
        session["dt"] = datetime.now()
        path = os.path.join(current_app.root_path, "..",
                            "static", "images", "users")
        os.makedirs(path, exist_ok=True)
        cap = cv2.VideoCapture(0)
        while True:
            ret, frame = cap.read()
            cv2.imshow("Press c to capture image", frame)
            if cv2.waitKey(1) & 0xFF == ord("c"):
                cv2.imwrite(os.path.join(path, "temp.jpg"), frame)
                time.sleep(2)
                break
        cap.release()
        cv2.destroyAllWindows()
        session["img_captured"] = True
        return redirect(url_for("register_student"))

    @app.route("/faculty_list")
    def faculty_list():
        return render_template("faculty_info.html",
                               faculty=Faculty.query.all())

    @app.route("/edit_faculty/<int:faculty_id>", methods=["GET", "POST"])
    def edit_faculty(faculty_id):
        member = Faculty.query.get_or_404(faculty_id)
        if request.method == "POST":
            member.name = request.form["name"]
            member.course = request.form["course"]
            member.email = request.form["email"]
            db.session.commit()
            return redirect(url_for("faculty_list"))
        return render_template("edit_faculty.html", faculty=member)

    @app.route("/delete_faculty/<int:faculty_id>")
    def delete_faculty(faculty_id):
        member = Faculty.query.get_or_404(faculty_id)
        db.session.delete(member)
        db.session.commit()
        return redirect(url_for("faculty_list"))

    @app.route("/students_list")
    def students_list():
        return render_template("student_info.html",
                               students=Student.query.all())

    @app.route("/delete_student/<int:student_id>", methods=["POST"])
    def delete_student(student_id):
        student = Student.query.get_or_404(student_id)
        db.session.delete(student)
        db.session.commit()
        flash("Student deleted successfully", "success")
        return redirect(url_for("students_list"))

    @app.route("/edit_student/<int:student_id>", methods=["GET", "POST"])
    def edit_student(student_id):
        student = Student.query.get_or_404(student_id)
        if request.method == "POST":
            student.name = request.form["name"]
            student.rollno = request.form["rollno"]
            student.semester = request.form["semester"]
            student.email = request.form["email"]
            student.password = hash_password(request.form["password"])
            db.session.commit()
            flash("Student details updated successfully", "success")
            return redirect(url_for("students_list"))
        return render_template("edit_student.html", student=student)

    @app.route("/lectures_list")
    def lectures_list():
        lectures = db.session.query(
            Attendance.course, Attendance.marked_by,
            Attendance.marked_date, Attendance.marked_time
        ).distinct().all()
        items = [{"course": lec.course, "marked_by": lec.marked_by,
                  "date": lec.marked_date, "time": lec.marked_time}
                 for lec in lectures]
        return render_template("lectures_list.html", lectures=items)
