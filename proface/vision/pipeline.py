"""Per-frame vision pipeline.

For every frame: detect faces -> recognize each face (CNN descriptor
matching) -> check liveness (anti-spoofing) -> read emotion. Faces
with no registry match are reported as unknown so the caller can
raise an unknown-identification alert.
"""
from dataclasses import dataclass, field

from .detector import FaceDetector
from .recognizer import FaceRecognizer, KnownFaceRegistry
from .liveness import LivenessChecker
from .emotion import EmotionRecognizer


@dataclass
class FaceResult:
    box: tuple
    rollno: str = None            # None => unknown person
    distance: float = None
    live: bool = False
    liveness_detail: str = ""
    emotion: str = "Unknown"

    @property
    def is_unknown(self):
        return self.rollno is None


@dataclass
class FrameResult:
    faces: list = field(default_factory=list)

    @property
    def recognized_rollnos(self):
        return [f.rollno for f in self.faces if not f.is_unknown]

    @property
    def has_unknown(self):
        return any(f.is_unknown for f in self.faces)


class FramePipeline:
    def __init__(self, config):
        self.detector = FaceDetector(config["SHAPE_PREDICTOR_PATH"])
        self.recognizer = FaceRecognizer(
            self.detector, config["FACE_REC_MODEL_PATH"],
            tolerance=config["FACE_TOLERANCE"])
        self.registry = KnownFaceRegistry(
            self.recognizer, config["KNOWN_FACES_DIR"]).load()
        self.liveness = LivenessChecker(
            ear_threshold=config["EAR_BLINK_THRESHOLD"],
            cnn_model_path=config.get("LIVENESS_MODEL_PATH"),
            cnn_threshold=config["LIVENESS_CNN_THRESHOLD"])
        self.emotion = EmotionRecognizer(config["EMOTION_MODEL_PATH"])

    def process(self, frame_bgr):
        import cv2
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        result = FrameResult()
        for rect in self.detector.detect(rgb):
            box = FaceDetector.rect_to_box(rect)
            shape = self.detector.landmarks(rgb, rect)
            encoding = self.recognizer.encoding_for(rgb, rect)
            rollno, distance = self.registry.match(encoding)
            live, detail = self.liveness.check(shape, frame_bgr, box)
            emotion = self.emotion.predict(frame_bgr, box)
            result.faces.append(FaceResult(
                box=box, rollno=rollno, distance=distance, live=live,
                liveness_detail=detail, emotion=emotion))
        return result

    @staticmethod
    def annotate(frame_bgr, frame_result, names_by_rollno, header_text=""):
        """Draw boxes and labels (name, roll no, emotion, liveness)."""
        import cv2
        for face in frame_result.faces:
            x1, y1, x2, y2 = face.box
            color = (0, 255, 0) if not face.is_unknown else (0, 0, 255)
            cv2.rectangle(frame_bgr, (x1, y1), (x2, y2), color, 2)
            name = names_by_rollno.get(face.rollno, "Unknown Person")
            lines = [
                f"Name: {name}",
                f"Roll No: {face.rollno or 'Unknown'}",
                f"Emotion: {face.emotion}",
                f"Liveness: {'Live' if face.live else 'Fake'}",
            ]
            for i, line in enumerate(lines):
                cv2.putText(frame_bgr, line, (x1, y1 - 60 + i * 20),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
        if header_text:
            cv2.putText(frame_bgr, header_text, (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 0, 0), 1)
        return frame_bgr


_pipeline = None


def get_pipeline(config):
    """Process-wide singleton (models are expensive to load)."""
    global _pipeline
    if _pipeline is None:
        _pipeline = FramePipeline(config)
    return _pipeline
