"""Liveness detection for anti-spoofing.

Two signals are combined:

1. Blink detection via the Eye Aspect Ratio (EAR) over the 68 facial
   landmarks - a printed photo or screen replay cannot blink.
2. An optional CNN liveness model (liveness_model.h5). When the file
   loads successfully its real/fake score is used as a second signal;
   when it does not, the system falls back to blink detection alone.

A face counts as live when a genuine blink has been observed while it
is in view, or when the CNN scores it as real.
"""
import time

from scipy.spatial import distance as dist
import numpy as np


def eye_aspect_ratio(eye_points):
    a = dist.euclidean(eye_points[1], eye_points[5])
    b = dist.euclidean(eye_points[2], eye_points[4])
    c = dist.euclidean(eye_points[0], eye_points[3])
    return (a + b) / (2.0 * c)


def eye_points(shape, start, end):
    return np.array([(shape.part(i).x, shape.part(i).y)
                     for i in range(start, end)])


class BlinkDetector:
    def __init__(self, ear_threshold=0.2, min_blink_seconds=0.1,
                 live_window_frames=3):
        self.ear_threshold = ear_threshold
        self.min_blink_seconds = min_blink_seconds
        self.live_window_frames = live_window_frames
        self._blink_start = None
        self._blinking = False
        self._frames_without_blink = 0

    def update(self, shape):
        """Feed one frame's landmarks; returns True on a fresh blink."""
        left = eye_points(shape, 36, 42)
        right = eye_points(shape, 42, 48)
        ear = (eye_aspect_ratio(left) + eye_aspect_ratio(right)) / 2.0
        if ear < self.ear_threshold:
            if not self._blinking:
                self._blink_start = time.time()
                self._blinking = True
        else:
            if self._blinking:
                duration = time.time() - (self._blink_start or time.time())
                self._blinking = False
                if duration >= self.min_blink_seconds:
                    self._frames_without_blink = 0
                    return True
        self._frames_without_blink += 1
        return False

    def is_live(self):
        return self._frames_without_blink < self.live_window_frames


class LivenessChecker:
    def __init__(self, ear_threshold=0.2, cnn_model_path=None,
                 cnn_threshold=0.5):
        self.blink = BlinkDetector(ear_threshold)
        self.cnn_threshold = cnn_threshold
        self._cnn = None
        if cnn_model_path:
            try:
                from keras.models import load_model
                self._cnn = load_model(cnn_model_path)
            except Exception:
                self._cnn = None  # fall back to blink-only

    @property
    def cnn_available(self):
        return self._cnn is not None

    def cnn_score(self, frame_bgr, box):
        """Real-face probability from the CNN, or None if unavailable."""
        if self._cnn is None:
            return None
        try:
            import cv2
            x1, y1, x2, y2 = [max(0, int(v)) for v in box]
            crop = frame_bgr[y1:y2, x1:x2]
            if crop.size == 0:
                return None
            shape = self._cnn.input_shape
            size = (shape[2] or 64, shape[1] or 64)
            resized = cv2.resize(crop, size).astype("float32") / 255.0
            if len(shape) == 4 and shape[3] == 1:
                import cv2 as _cv2
                resized = _cv2.cvtColor(
                    resized, _cv2.COLOR_BGR2GRAY)[..., None]
            pred = self._cnn.predict(resized[None, ...], verbose=0)
            return float(np.ravel(pred)[0])
        except Exception:
            return None

    def check(self, shape, frame_bgr=None, box=None):
        """Return (is_live, detail) combining blink and CNN signals."""
        blinked = self.blink.update(shape)
        live = blinked or self.blink.is_live()
        detail = "blink" if live else "no-blink"
        score = self.cnn_score(frame_bgr, box) if frame_bgr is not None \
            else None
        if score is not None:
            cnn_live = score >= self.cnn_threshold
            detail = f"blink+cnn({score:.2f})"
            live = live or cnn_live
        return live, detail
