"""Face recognition with the dlib ResNet (CNN) model.

Produces 128-dimensional face descriptors and matches them against
the registry of enrolled students by Euclidean distance - the deep
neural network at the core of ProFace.
"""
import os

import numpy as np


class FaceRecognizer:
    def __init__(self, detector, model_path, tolerance=0.6):
        import dlib
        self.detector = detector
        self._model = dlib.face_recognition_model_v1(model_path)
        self.tolerance = tolerance

    def encoding_for(self, rgb_image, face_rect):
        shape = self.detector.landmarks(rgb_image, face_rect)
        return np.array(
            self._model.compute_face_descriptor(rgb_image, shape))

    def encodings(self, rgb_image, face_rects):
        return [self.encoding_for(rgb_image, r) for r in face_rects]


class KnownFaceRegistry:
    """Encodings of enrolled students, loaded from their photos.

    Photo files are named <rollno>.jpg inside the users image folder
    (the same convention the registration flow saves them with).
    """

    def __init__(self, recognizer, faces_dir):
        self.recognizer = recognizer
        self.faces_dir = faces_dir
        self.encodings = []
        self.rollnos = []

    def load(self):
        import dlib
        self.encodings, self.rollnos = [], []
        if not os.path.isdir(self.faces_dir):
            return self
        for filename in sorted(os.listdir(self.faces_dir)):
            if not filename.lower().endswith((".jpg", ".png")):
                continue
            image = dlib.load_rgb_image(
                os.path.join(self.faces_dir, filename))
            rects = self.recognizer.detector.detect(image)
            if not rects:
                continue
            self.encodings.append(
                self.recognizer.encoding_for(image, rects[0]))
            self.rollnos.append(filename.split(".")[0])
        return self

    def match(self, encoding):
        """Return (rollno, distance) for the best match, or (None, best)."""
        if not self.encodings:
            return None, None
        distances = np.linalg.norm(
            np.array(self.encodings) - encoding, axis=1)
        best = int(np.argmin(distances))
        if distances[best] <= self.recognizer.tolerance:
            return self.rollnos[best], float(distances[best])
        return None, float(distances[best])
