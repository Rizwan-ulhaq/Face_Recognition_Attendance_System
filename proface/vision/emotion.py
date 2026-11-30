"""Emotion recognition with the trained Keras CNN (emotion_model.h5).

The model classifies a cropped, 48x48 grayscale face into one of
seven emotions. (The original code classified the whole frame; this
version correctly crops the detected face region first.)
"""

EMOTION_LABELS = ["Angry", "Disgust", "Fear", "Happy", "Sad",
                  "Surprise", "Neutral"]


class EmotionRecognizer:
    def __init__(self, model_path):
        self._model = None
        try:
            from keras.models import load_model
            self._model = load_model(model_path)
        except Exception:
            self._model = None  # emotion is an enhancement, not a gate

    @property
    def available(self):
        return self._model is not None

    def predict(self, frame_bgr, box):
        """Emotion label for the face inside box, or 'Unknown'."""
        if self._model is None:
            return "Unknown"
        try:
            import cv2
            import numpy as np
            x1, y1, x2, y2 = [max(0, int(v)) for v in box]
            crop = frame_bgr[y1:y2, x1:x2]
            if crop.size == 0:
                return "Unknown"
            gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
            resized = cv2.resize(gray, (48, 48)).astype("float32") / 255.0
            arr = np.expand_dims(resized, axis=(0, -1))
            prediction = self._model.predict(arr, verbose=0)
            return EMOTION_LABELS[int(np.argmax(prediction))]
        except Exception:
            return "Unknown"
