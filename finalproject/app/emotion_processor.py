"""Lightweight facial emotion detection and image adjustment using OpenCV DNN."""

from dataclasses import dataclass
import os
import threading
import cv2
import numpy as np


# Paths to ONNX models bundled in the container image (or downloaded locally).
DEFAULT_MODELS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")
YUNET_MODEL_PATH = os.environ.get(
    "YUNET_MODEL_PATH",
    os.path.join(DEFAULT_MODELS_DIR, "face_detection_yunet_2023mar.onnx"),
)
FER_MODEL_PATH = os.environ.get(
    "FER_MODEL_PATH",
    os.path.join(DEFAULT_MODELS_DIR, "facial_expression_recognition_mobilefacenet_2022july.onnx"),
)

# MobileFaceNet FER class order from OpenCV Zoo.
EMOTION_LABELS = (
    "angry",
    "disgust",
    "fearful",
    "happy",
    "neutral",
    "sad",
    "surprised",
)

# Minimum confidence required to apply an emotion filter instead of treating the expression as neutral.
EMOTION_THRESHOLD = 0.45

# Cap large image dimensions to keep peak memory comfortably under 512 MB.
MAX_IMAGE_DIMENSION = 960

# Canonical 112x112 5-point landmark coordinates (right eye, left eye, nose, right mouth, left mouth).
ALIGNMENT_REFERENCE_POINTS = np.array(
    [
        [38.2946, 51.6963],
        [73.5318, 51.5014],
        [56.0252, 71.7366],
        [41.5493, 92.3655],
        [70.7299, 92.2041],
    ],
    dtype=np.float32,
)


@dataclass
class AnalysisResult:
    """Result returned after analyzing an image and applying emotion effects."""

    image: np.ndarray
    emotion: str
    confidence: float
    effect: str
    message: str


def _softmax(logits: np.ndarray) -> np.ndarray:
    """Convert raw model logits into normalized probabilities."""
    shifted = logits - np.max(logits)
    exps = np.exp(shifted)
    return exps / np.sum(exps)


def _resize_if_needed(image: np.ndarray, max_dim: int = MAX_IMAGE_DIMENSION) -> np.ndarray:
    """Downscale overly large images while keeping aspect ratio to bound memory usage."""
    height, width = image.shape[:2]
    largest = max(height, width)
    if largest <= max_dim:
        return image

    scale = max_dim / float(largest)
    new_size = (int(round(width * scale)), int(round(height * scale)))
    return cv2.resize(image, new_size, interpolation=cv2.INTER_AREA)


def _align_face(image: np.ndarray, face_row: np.ndarray) -> np.ndarray:
    """Warp the detected face into a canonical 112x112 crop using 5 facial landmarks."""
    landmarks = face_row[4:14].reshape((5, 2)).astype(np.float32)
    transform_matrix, _ = cv2.estimateAffinePartial2D(
        landmarks,
        ALIGNMENT_REFERENCE_POINTS,
        method=cv2.LMEDS,
    )

    if transform_matrix is not None:
        return cv2.warpAffine(
            image,
            transform_matrix,
            (112, 112),
            flags=cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_CONSTANT,
            borderValue=(0, 0, 0),
        )

    # Fall back to bounding-box crop if landmark transform cannot be estimated.
    height, width = image.shape[:2]
    x, y, w, h = face_row[:4].astype(int)
    x1 = max(0, x)
    y1 = max(0, y)
    x2 = min(width, x + max(1, w))
    y2 = min(height, y + max(1, h))
    crop = image[y1:y2, x1:x2]
    if crop.size == 0:
        crop = image
    return cv2.resize(crop, (112, 112), interpolation=cv2.INTER_LINEAR)


def _adjust_saturation_brightness(
    image: np.ndarray,
    saturation_scale: float,
    value_scale: float = 1.0,
) -> np.ndarray:
    """Scale HSV saturation and value channels cleanly to alter color vividness."""
    hsv = cv2.cvtColor(image, cv2.COLOR_BGR2HSV).astype(np.float32)
    hsv[:, :, 1] = np.clip(hsv[:, :, 1] * saturation_scale, 0, 255)
    hsv[:, :, 2] = np.clip(hsv[:, :, 2] * value_scale, 0, 255)
    return cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)


def _adjust_contrast(image: np.ndarray, contrast_alpha: float) -> np.ndarray:
    """Scale contrast symmetrically around mid-gray (128) without blowing out brightness."""
    centered = (image.astype(np.float32) - 128.0) * contrast_alpha + 128.0
    return np.clip(centered, 0, 255).astype(np.uint8)


def apply_emotion_effect(
    image: np.ndarray,
    scores: dict[str, float],
    threshold: float = EMOTION_THRESHOLD,
) -> tuple[np.ndarray, str, float, str, str]:
    """Select and apply the specification's image effect based on emotion probabilities."""
    dominant_emotion = max(scores, key=scores.get)
    dominant_confidence = float(scores[dominant_emotion])

    non_neutral_scores = [
        value for label, value in scores.items() if label != "neutral"
    ]
    all_below_threshold = all(value < threshold for value in non_neutral_scores)

    if dominant_emotion == "neutral" or all_below_threshold:
        reason = (
            "neutral expression detected"
            if dominant_emotion == "neutral"
            else f"all emotion scores below {threshold:.0%} threshold"
        )
        return (
            image,
            "neutral",
            dominant_confidence,
            "none",
            f"No changes applied ({reason}).",
        )

    if dominant_emotion == "happy":
        altered = _adjust_saturation_brightness(
            image,
            saturation_scale=1.5,
            value_scale=1.06,
        )
        return (
            altered,
            "happy",
            dominant_confidence,
            "vivid colors",
            f"Detected 'happy' ({dominant_confidence:.0%}): increased color vividness.",
        )

    if dominant_emotion == "sad":
        altered = _adjust_saturation_brightness(
            image,
            saturation_scale=0.35,
            value_scale=0.95,
        )
        return (
            altered,
            "sad",
            dominant_confidence,
            "lower saturation",
            f"Detected 'sad' ({dominant_confidence:.0%}): lowered image saturation.",
        )

    if dominant_emotion == "angry":
        altered = _adjust_contrast(image, contrast_alpha=1.45)
        return (
            altered,
            "angry",
            dominant_confidence,
            "higher contrast",
            f"Detected 'angry' ({dominant_confidence:.0%}): increased image contrast.",
        )

    return (
        image,
        dominant_emotion,
        dominant_confidence,
        "none",
        f"Detected '{dominant_emotion}' ({dominant_confidence:.0%}): no image adjustment defined for this expression.",
    )


class EmotionProcessor:
    """Loads OpenCV YuNet and MobileFaceNet FER models once and analyzes single images."""

    def __init__(
        self,
        yunet_path: str = YUNET_MODEL_PATH,
        fer_path: str = FER_MODEL_PATH,
        threshold: float = EMOTION_THRESHOLD,
    ) -> None:
        if not os.path.exists(yunet_path):
            raise FileNotFoundError(f"Face detection model not found: {yunet_path}")
        if not os.path.exists(fer_path):
            raise FileNotFoundError(f"Emotion recognition model not found: {fer_path}")

        self._threshold = threshold
        self._inference_lock = threading.Lock()

        # Initialize YuNet face detector on CPU.
        self._face_detector = cv2.FaceDetectorYN.create(
            model=yunet_path,
            config="",
            input_size=(320, 320),
            score_threshold=0.6,
            nms_threshold=0.3,
            top_k=5000,
        )

        # Initialize MobileFaceNet ONNX emotion classifier on CPU.
        self._fer_net = cv2.dnn.readNetFromONNX(fer_path)
        self._fer_net.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV)
        self._fer_net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)

    def _classify_aligned_face(self, aligned_face: np.ndarray) -> dict[str, float]:
        """Run MobileFaceNet emotion inference on a 112x112 BGR face crop."""
        # Scale BGR->RGB pixels from [0, 255] to [-1, 1] matching (pixel / 255 - 0.5) / 0.5.
        blob = cv2.dnn.blobFromImage(
            aligned_face,
            scalefactor=1.0 / 127.5,
            size=(112, 112),
            mean=(127.5, 127.5, 127.5),
            swapRB=True,
            crop=False,
        )
        self._fer_net.setInput(blob, "data")
        raw_scores = self._fer_net.forward("label")[0].astype(np.float64)

        # Normalize logits to probabilities if the ONNX graph outputs unnormalized logits.
        if np.any(raw_scores < 0.0) or not np.isclose(np.sum(raw_scores), 1.0, atol=1e-3):
            probabilities = _softmax(raw_scores)
        else:
            probabilities = raw_scores

        return {
            label: float(prob)
            for label, prob in zip(EMOTION_LABELS, probabilities)
        }

    def analyze_image(self, image_bytes: bytes) -> AnalysisResult:
        """Decode image bytes, detect the primary face, classify emotion, and adjust colors."""
        raw_buffer = np.frombuffer(image_bytes, dtype=np.uint8)
        bgr_image = cv2.imdecode(raw_buffer, cv2.IMREAD_COLOR)
        if bgr_image is None:
            raise ValueError("Uploaded data could not be decoded as a valid image.")

        bgr_image = _resize_if_needed(bgr_image)
        height, width = bgr_image.shape[:2]

        with self._inference_lock:
            self._face_detector.setInputSize((width, height))
            _, faces = self._face_detector.detect(bgr_image)

            if faces is None or len(faces) == 0:
                return AnalysisResult(
                    image=bgr_image,
                    emotion="none",
                    confidence=0.0,
                    effect="none",
                    message="No face detected in the captured image. Returning original image unchanged.",
                )

            # Focus on the largest detected face (width * height) for webcam interaction.
            primary_face = max(faces, key=lambda row: float(row[2] * row[3]))
            aligned_face = _align_face(bgr_image, primary_face)
            emotion_scores = self._classify_aligned_face(aligned_face)

        altered_image, emotion, confidence, effect, message = apply_emotion_effect(
            bgr_image,
            emotion_scores,
            threshold=self._threshold,
        )

        return AnalysisResult(
            image=altered_image,
            emotion=emotion,
            confidence=confidence,
            effect=effect,
            message=message,
        )
