"""Authentication: login, signup (with admin approval), logout.

Passwords are stored hashed for new accounts. Older plaintext rows
(from before the refactor) still log in and are transparently
upgraded to a hash on first successful login.
"""
import re
from functools import wraps

from flask import (flash, redirect, render_template, request, session,
                   url_for)
from werkzeug.security import check_password_hash, generate_password_hash

from ..extensions import db
from ..models import Faculty, Student

EMAIL_RE = r"^[a-zA-Z0-9._%+-]{5,}@(gmail\.com|kkkuk\.edu\.pk)$"


def hash_password(raw):
    return generate_password_hash(raw)


def verify_password(stored, raw):
    """Return (ok, needs_upgrade) for hashed or legacy plaintext rows."""
    if stored and (stored.startswith("pbkdf2:") or
                   stored.startswith("scrypt:")):
        return check_password_hash(stored, raw), False
    return stored == raw, stored == raw


def is_student_logged_in(f):
    @wraps(f)
    def wrap(*args, **kwargs):
        if "std_logged_in" in session:
            return f(*args, **kwargs)
        flash("Unauthorized, Please login!", "danger")
        return redirect(url_for("login_student"))
    return wrap


def is_faculty_logged_in(f):
    @wraps(f)
    def wrap(*args, **kwargs):
        if "fty_logged_in" in session:
            return f(*args, **kwargs)
        flash("Unauthorized, Please login!", "danger")
        return redirect(url_for("login_faculty"))
    return wrap


def register(app):
    @app.route("/login_student", methods=["GET", "POST"])
    def login_student():
        if request.method == "POST":
            student = Student.query.filter_by(
                email=request.form["email"]).first()
            ok = False
            if student is not None:
                ok, upgrade = verify_password(
                    student.password, request.form["password"])
                if ok and upgrade:
                    student.password = hash_password(
                        request.form["password"])
                    db.session.commit()
            if ok:
                if not student.approved:
                    flash("Approval pending. Please wait for admin "
                          "approval.", "warning")
                    return render_template("login_student.html")
                session["std_logged_in"] = True
                session["uname"] = student.email.split("@")[0]
                session["roll_no"] = student.rollno
                flash("You are now logged in", "success")
                return redirect(url_for("student"))
            flash("Invalid email or password.", "danger")
        return render_template("login_student.html")

    @app.route("/login_faculty", methods=["GET", "POST"])
    def login_faculty():
        if request.method == "POST":
            faculty = Faculty.query.filter_by(
                email=request.form["email"]).first()
            ok = False
            if faculty is not None:
                ok, upgrade = verify_password(
                    faculty.password, request.form["password"])
                if ok and upgrade:
                    faculty.password = hash_password(
                        request.form["password"])
                    db.session.commit()
            if ok:
                if faculty.is_admin:
                    session["fty_logged_in"] = True
                    session["uname"] = faculty.email.split("@")[0]
                    session["name"] = faculty.name
                    session["is_admin"] = True
                    flash("Admin login successful", "success")
                    return redirect(url_for("faculty"))
                if not faculty.approved:
                    flash("Approval pending. Please wait for admin "
                          "approval.", "warning")
                    return render_template("login_faculty.html")
                session["fty_logged_in"] = True
                session["uname"] = faculty.email.split("@")[0]
                session["name"] = faculty.name
                session["course"] = faculty.course
                flash("You are now logged in", "success")
                return redirect(url_for("faculty"))
            flash("Invalid email or password.", "danger")
        return render_template("login_faculty.html")

    @app.route("/signup_student", methods=["GET", "POST"])
    def signup_student():
        if request.method == "POST":
            email = request.form["email"]
            if not re.match(EMAIL_RE, email):
                flash("Invalid email address. Please use a valid Gmail "
                      "or KKKUK email.", "danger")
                return redirect(url_for("signup_student"))
            if Student.query.filter_by(email=email).first() is None:
                db.session.add(Student(
                    email=email,
                    password=hash_password(request.form["password"]),
                    rollno=request.form["rollno"],
                    name=request.form["name"]))
                db.session.commit()
                flash("Signup request submitted. Awaiting admin "
                      "approval.", "success")
                return redirect(url_for("login_student"))
            flash("Email already exists. Please log in.", "danger")
            return redirect(url_for("login_student"))
        return render_template("signup_student.html")

    @app.route("/signup_faculty", methods=["GET", "POST"])
    def signup_faculty():
        if request.method == "POST":
            email = request.form["email"]
            if not re.match(EMAIL_RE, email):
                flash("Invalid email address. Please use a valid Gmail "
                      "or KKKUK email.", "danger")
                return redirect(url_for("signup_faculty"))
            if Faculty.query.filter_by(email=email).first() is None:
                db.session.add(Faculty(
                    email=email,
                    password=hash_password(request.form["password"]),
                    name=request.form["name"],
                    course=request.form["course"],
                    is_admin="is_admin" in request.form))
                db.session.commit()
                flash("Signup request submitted. Awaiting admin "
                      "approval.", "success")
                return redirect(url_for("login_faculty"))
            flash("Email already exists. Please log in.", "danger")
            return redirect(url_for("login_faculty"))
        return render_template("signup_faculty.html")

    @app.route("/logout")
    def logout():
        session.clear()
        return redirect(url_for("index"))
