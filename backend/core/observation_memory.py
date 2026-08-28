"""
Observation Memory — recent-frame buffer with object diffing.

Maintains a rolling buffer of the last N VisionOutput snapshots.
Compares current detections against history to identify:
  - New objects (not seen recently)
  - Disappeared objects (were seen, now gone)
  - Scene changes
"""

from __future__ import annotations

from collections import deque
from backend.models.contracts import DetectedObject, VisionOutput, ObservationDiff
from backend import config


def _compute_iou(bbox1: list[float], bbox2: list[float]) -> float:
    """Compute Intersection over Union between two normalized bboxes [x1,y1,x2,y2]."""
    x1 = max(bbox1[0], bbox2[0])
    y1 = max(bbox1[1], bbox2[1])
    x2 = min(bbox1[2], bbox2[2])
    y2 = min(bbox1[3], bbox2[3])

    intersection = max(0, x2 - x1) * max(0, y2 - y1)
    if intersection == 0:
        return 0.0

    area1 = (bbox1[2] - bbox1[0]) * (bbox1[3] - bbox1[1])
    area2 = (bbox2[2] - bbox2[0]) * (bbox2[3] - bbox2[1])
    union = area1 + area2 - intersection

    return intersection / union if union > 0 else 0.0


def _is_same_object(obj1: DetectedObject, obj2: DetectedObject, iou_threshold: float = 0.3) -> bool:
    """Two detections are the 'same object' if same label AND bbox IoU > threshold."""
    if obj1.label != obj2.label:
        return False
    return _compute_iou(obj1.bbox, obj2.bbox) > iou_threshold


class ObservationMemory:
    """
    Rolling buffer of recent VisionOutput frames.
    Diffs current frame against history to detect scene changes.
    """

    def __init__(self, max_size: int = None):
        self._max_size = max_size or config.OBSERVATION_MEMORY_SIZE
        self._history: deque[VisionOutput] = deque(maxlen=self._max_size)

    def diff(self, current: VisionOutput) -> ObservationDiff:
        """
        Compare current frame against recent history.

        Returns:
            ObservationDiff with new_objects, disappeared_objects, is_scene_changed
        """
        if not self._history:
            # First frame ever — everything is new
            self._history.append(current)
            return ObservationDiff(
                new_objects=list(current.objects),
                disappeared_objects=[],
                is_scene_changed=bool(current.objects),
            )

        # Get all objects from recent history (flattened)
        recent_objects: list[DetectedObject] = []
        for past_frame in self._history:
            recent_objects.extend(past_frame.objects)

        # Find NEW objects: in current but not matching anything in history
        new_objects = []
        for current_obj in current.objects:
            is_known = any(
                _is_same_object(current_obj, past_obj)
                for past_obj in recent_objects
            )
            if not is_known:
                new_objects.append(current_obj)

        # Find DISAPPEARED objects: in last frame but not in current
        last_frame = self._history[-1]
        disappeared_objects = []
        for past_obj in last_frame.objects:
            still_present = any(
                _is_same_object(past_obj, current_obj)
                for current_obj in current.objects
            )
            if not still_present:
                disappeared_objects.append(past_obj)

        # Is scene meaningfully changed?
        is_scene_changed = len(new_objects) > 0 or len(disappeared_objects) > 0

        # Add current frame to history
        self._history.append(current)

        return ObservationDiff(
            new_objects=new_objects,
            disappeared_objects=disappeared_objects,
            is_scene_changed=is_scene_changed,
        )

    def get_recent_objects(self) -> list[DetectedObject]:
        """Get all unique objects from recent history (for context)."""
        seen = set()
        objects = []
        for frame in reversed(self._history):
            for obj in frame.objects:
                key = f"{obj.label}_{obj.position}"
                if key not in seen:
                    seen.add(key)
                    objects.append(obj)
        return objects

    def clear(self):
        """Clear the memory buffer."""
        self._history.clear()

    @property
    def frame_count(self) -> int:
        return len(self._history)
