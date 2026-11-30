"""Public pages."""
from flask import render_template


def register(app):
    @app.route("/")
    def index():
        return render_template("index.html")

    @app.route("/home")
    def home():
        return render_template("home.html")

    @app.route("/student_home")
    def student_home():
        return render_template("student_home.html")

    @app.route("/documentation")
    def documentation():
        return render_template("documentation.html")
