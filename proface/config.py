"""ProFace configuration.

All paths and thresholds live here so the rest of the code never
hard-codes them. Values can be overridden with environment variables.
"""
import os

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def _path(*parts):
    return os.path.join(BASE_DIR, *parts)


class Config:
    SECRET_KEY = os.environ.get("PROFACE_SECRET_KEY",
                                "3e9d5f1b7c4a8d6f3b2e0e1f2a4b5c6d")
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + _path("instance", "site.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- model files -------------------------------------------------
    SHAPE_PREDICTOR_PATH = _path("shape_predictor_68_face_landmarks.dat")
    FACE_REC_MODEL_PATH = _path("dlib_face_recognition_resnet_model_v1.dat")
    EMOTION_MODEL_PATH = _path("emotion_model.h5")
    LIVENESS_MODEL_PATH = _path("liveness_model.h5")
    FACE_CASCADE_PATH = _path("haarcascade_frontalface_default.xml")
    EYE_CASCADE_PATH = _path("haarcascade_eye.xml")

    KNOWN_FACES_DIR = _path("static", "images", "users")
    ALERTS_DIR = _path("static", "alerts")

    # --- recognition --------------------------------------------------
    FACE_TOLERANCE = 0.6          # max distance for a positive match

    # --- liveness (anti-spoofing) -------------------------------------
    EAR_BLINK_THRESHOLD = 0.2     # eye-aspect-ratio below this = closed
    BLINK_MIN_SECONDS = 0.1
    LIVENESS_CNN_THRESHOLD = 0.5  # used only if liveness_model.h5 loads

    # --- unknown-person alerting --------------------------------------
    ALERT_COOLDOWN_SECONDS = 60   # one alert per area per minute max
    ALERT_WEBHOOK_URL = os.environ.get("PROFACE_ALERT_WEBHOOK_URL", "")

    # --- designated-area verification ---------------------------------
    # Default designated area: Khushal Khan Khattak University, Karak.
    DEFAULT_AREA_NAME = "KKKUK Main Campus, Karak"
    DEFAULT_AREA_LAT = 32.193
    DEFAULT_AREA_LON = 70.0633
    DEFAULT_AREA_RADIUS_KM = 10.0
