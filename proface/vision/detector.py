"""Face detection and landmark extraction (dlib HOG detector).

Heavy libraries (cv2 / dlib) are imported lazily so the web app and
its tests can run on machines without the vision stack installed.
"""
import os


class FaceDetector:
    def __init__(self, shape_predictor_path):
        import dlib
        if not os.path.exists(shape_predictor_path):
            raise FileNotFoundError(
                "shape_predictor_68_face_landmarks.dat not found. "
                "Download it from http://dlib.net/files/"
                "shape_predictor_68_face_landmarks.dat.bz2 and place it "
                "in the project root (it is ~100 MB, so it is not kept "
                "in the git repository).")
        self._detector = dlib.get_frontal_face_detector()
        self._predictor = dlib.shape_predictor(shape_predictor_path)

    def detect(self, rgb_image):
        """Return a list of dlib rectangles for faces in an RGB image."""
        return self._detector(rgb_image, 1)

    def landmarks(self, rgb_image, face_rect):
        """Return the 68-point landmark shape for one face."""
        return self._predictor(rgb_image, face_rect)

    @staticmethod
    def rect_to_box(rect):
        return rect.left(), rect.top(), rect.right(), rect.bottom()
