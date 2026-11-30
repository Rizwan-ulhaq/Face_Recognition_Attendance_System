# Automatic Attendance System Using Deep Learning

**Final Year Thesis Project**

An automatic real-time facial recognition attendance system. The project automates attendance management and supports organizational surveillance: it identifies enrolled students with a CNN-based deep
learning model, marks their attendance with an exact timestamp, and
raises an identification alert whenever an **unknown individual** is
seen by the camera.

## Features

* **Real-time CNN face recognition** - 128-d face descriptors from the
  dlib ResNet model, matched against enrolled students
* **Unknown identification alerting** - unrecognized faces trigger an
  alert with a saved snapshot, timestamp and area (faculty can review
  them on the Alerts page); optional webhook notification
* **Liveness detection for anti-spoofing** - blink detection via Eye
  Aspect Ratio over 68 facial landmarks, plus an optional CNN liveness
  model (`liveness_model.h5`); attendance is only marked for live faces
* **Emotion recognition** - a Keras CNN classifies the emotion of each
  recognized face and stores it with the attendance record
* **Designated-area verification** - attendance can only be marked
  from inside geofenced designated areas (manageable from the Areas
  page); out-of-area attempts are blocked
* **Timestamp-based identification** - every mark stores the exact
  date and time, with a database constraint preventing duplicates
* Separate student / faculty / admin panels, admin approval workflow,
  downloadable CSV attendance records

## Technology

Python, OpenCV, face-recognition, dlib, ResNet CNN, TensorFlow/Keras, Flask,
SQLAlchemy, Bootstrap/Tailwind templates.

## Project structure

The codebase is organized into small, single-purpose modules:

```
run.py                    entry point
proface/
  config.py               paths, thresholds, defaults
  extensions.py           database / migration handles
  models.py               Student, Faculty, Attendance,
                          UnknownAlert, DesignatedArea
  vision/
    detector.py           face detection + 68-point landmarks
    recognizer.py         CNN descriptors + known-face registry
    liveness.py           blink (EAR) + CNN anti-spoofing
    emotion.py            emotion CNN (cropped-face classification)
    pipeline.py           per-frame detect/recognize/verify pipeline
  services/
    location_service.py   IP location + designated-area verification
    alert_service.py      unknown-person alerts (snapshot, DB, webhook)
    attendance_service.py gated, timestamp-based marking
  routes/
    main_routes.py        public pages
    auth_routes.py        login / signup / approval / logout
    admin_routes.py       faculty & student management
    attendance_routes.py  marking flow, views, CSV, alerts, areas
templates/                Jinja2 pages (HTML only - no inline CSS/JS)
static/
  css/pages/              one stylesheet per page
  js/pages/               one script file per page
migrations/               database migrations
```

## Setup

```bash
pip install -r requirements.txt
```

The face-landmark model `shape_predictor_68_face_landmarks.dat`
(~100 MB) cannot be stored on GitHub - download it from
[dlib.net](http://dlib.net/files/shape_predictor_68_face_landmarks.dat.bz2),
extract it, and place it in the project root.

```bash
python add_admin.py   # optional: create the first admin
python run.py         # http://127.0.0.1:5000
```

## How marking works

1. The camera frame is processed by the vision pipeline: faces are
   detected, encoded by the CNN and matched to enrolled students.
2. Each face must pass the **liveness** check (anti-spoofing).
3. The machine's location is verified against the **designated
   areas**.
4. Attendance is written with the current **date and time**, the
   detected **emotion**, and the verification results.
5. Any face that matches nobody raises an **unknown-person alert**.
