"""
Vision Service — YOLOv8 object detection.

Uses ultralytics YOLOv8 (nano) for real-time object detection.
This is the model, not a swappable constraint.
"""

from __future__ import annotations

import base64
import io
import uuid
from datetime import datetime

from PIL import Image
import numpy as np

from backend.models.contracts import DetectedObject, VisionOutput
from backend import config


def _compute_position(bbox: list[float]) -> str:
    """Convert normalized bbox [x1, y1, x2, y2] to human-readable position."""
    cx = (bbox[0] + bbox[2]) / 2
    cy = (bbox[1] + bbox[3]) / 2

    horizontal = "center"
    if cx < 0.33:
        horizontal = "left"
    elif cx > 0.66:
        horizontal = "right"

    vertical = ""
    if cy < 0.33:
        vertical = "top-"
    elif cy > 0.66:
        vertical = "bottom-"

    return f"{vertical}{horizontal}" if vertical else horizontal


def _decode_base64_frame(frame_b64: str) -> Image.Image:
    """Decode a base64-encoded JPEG/PNG to a PIL Image."""
    if "," in frame_b64:
        frame_b64 = frame_b64.split(",", 1)[1]
    image_bytes = base64.b64decode(frame_b64)
    return Image.open(io.BytesIO(image_bytes))


class VisionService:
    """
    YOLOv8 object detection service.

    Loads yolov8n.pt at startup and runs inference on camera frames.
    """

    def __init__(self):
        self._model = None
        self._conf_threshold = config.DETECTION_CONFIDENCE_THRESHOLD
        self._load_model()

    def _load_model(self):
        """Load YOLOv8 nano model."""
        try:
            from ultralytics import YOLO
            model_path = config.YOLO_MODEL_PATH
            print(f"[VISION] Loading YOLOv8 model: {model_path}")
            self._model = YOLO(model_path)
            print(f"[VISION] YOLOv8 model loaded successfully")
        except ImportError:
            print("[VISION] ERROR: ultralytics not installed. Run: pip install ultralytics")
            raise
        except Exception as e:
            print(f"[VISION] ERROR loading YOLOv8: {e}")
            raise

    def detect(self, frame_b64: str) -> VisionOutput:
        """
        Run YOLOv8 inference on a base64-encoded frame.

        Args:
            frame_b64: Base64-encoded JPEG image from the camera

        Returns:
            VisionOutput with detected objects, bboxes, and confidence scores
        """
        frame_id = str(uuid.uuid4())[:8]
        timestamp = datetime.utcnow().isoformat()

        try:
            image = _decode_base64_frame(frame_b64)
            image_np = np.array(image)

            results = self._model.predict(
                source=image_np,
                conf=self._conf_threshold,
                verbose=False,
            )

            objects = []
            if results and len(results) > 0:
                result = results[0]
                img_h, img_w = result.orig_shape

                for box in result.boxes:
                    x1, y1, x2, y2 = box.xyxy[0].tolist()
                    normalized_bbox = [
                        x1 / img_w, y1 / img_h,
                        x2 / img_w, y2 / img_h,
                    ]

                    label = result.names[int(box.cls[0])]
                    confidence = float(box.conf[0])

                    obj = DetectedObject(
                        label=label,
                        conf=round(confidence, 3),
                        bbox=[round(v, 4) for v in normalized_bbox],
                        position=_compute_position(normalized_bbox),
                    )
                    objects.append(obj)

            return VisionOutput(
                objects=objects,
                text_regions=[],
                frame_id=frame_id,
                timestamp=timestamp,
            )

        except Exception as e:
            print(f"[VISION] Detection error: {e}")
            return VisionOutput(
                objects=[], text_regions=[],
                frame_id=frame_id, timestamp=timestamp,
            )

    def get_model_info(self) -> dict:
        """Return info about the YOLOv8 model."""
        return {
            "model": config.YOLO_MODEL_PATH,
            "confidence_threshold": self._conf_threshold,
            "loaded": self._model is not None,
        }
