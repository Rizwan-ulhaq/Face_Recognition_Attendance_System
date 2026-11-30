"""ProFace application factory.

ProFace: Automatic Attendance via Facial Recognition using Deep
Neural Networks - real-time CNN face recognition with liveness
detection (anti-spoofing), emotion recognition, unknown-person
alerting, designated-area verification and timestamp-based marking.
"""
import os

from flask import Flask

from .config import BASE_DIR, Config
from .extensions import db, migrate


def create_app(config_class=Config):
    app = Flask(__name__,
                template_folder="../templates",
                static_folder="../static")
    app.config.from_object(config_class)

    os.makedirs(os.path.join(BASE_DIR, "instance"), exist_ok=True)
    os.makedirs(app.config["ALERTS_DIR"], exist_ok=True)
    os.makedirs(app.config["KNOWN_FACES_DIR"], exist_ok=True)

    db.init_app(app)
    migrate.init_app(app, db)

    from . import models  # noqa: F401  (register models)
    from .routes import register_routes
    register_routes(app)

    with app.app_context():
        db.create_all()
        from .services.location_service import seed_default_area
        seed_default_area(app.config)
    return app
