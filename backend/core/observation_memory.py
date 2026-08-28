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
    Rolling buffer of recent VisionOutput frames with temporal stability verification.
    Diffs current frame against history and requires multi-frame confirmation
    to eliminate transient detection glitches.
    """

    def __init__(self, max_size: int = None, min_hits: int = None):
        self._max_size = max_size or config.OBSERVATION_MEMORY_SIZE
        self._min_hits = min_hits or config.TEMPORAL_CONFIRMATION_FRAMES
        self._history: deque[VisionOutput] = deque(maxlen=self._max_size)
        # Confirmed objects memory buffer (rolling list of confirmed object sets)
        self._confirmed_history: deque[list[DetectedObject]] = deque(maxlen=self._max_size)
        # Tracks unconfirmed candidates: list of {"obj": DetectedObject, "hits": int, "confirmed": bool}
        self._candidates: list[dict] = []

    def diff(self, current: VisionOutput) -> ObservationDiff:
        """
        Compare current frame against recent history with temporal confirmation.

        Returns:
            ObservationDiff with confirmed new_objects, disappeared_objects, is_scene_changed
        """
        # Get all objects already confirmed in recent history
        known_objects: list[DetectedObject] = []
        for past_confirmed_list in self._confirmed_history:
            known_objects.extend(past_confirmed_list)

        # Update candidates with current frame detections
        new_candidates = []
        confirmed_new_objects: list[DetectedObject] = []
        current_frame_confirmed: list[DetectedObject] = []

        for current_obj in current.objects:
            # Check if this object is already an established/confirmed object in recent memory
            is_already_known = any(
                _is_same_object(current_obj, past_obj)
                for past_obj in known_objects
            )

            # Match against existing candidate buffer
            matched_candidate = None
            for cand in self._candidates:
                if _is_same_object(current_obj, cand["obj"]):
                    matched_candidate = cand
                    break

            if matched_candidate:
                matched_candidate["hits"] += 1
                matched_candidate["obj"] = current_obj  # update to latest coordinates
                new_candidates.append(matched_candidate)

                # Check if candidate reaches confirmation threshold
                if not matched_candidate["confirmed"]:
                    if matched_candidate["hits"] >= self._min_hits or current_obj.conf >= 0.70:
                        matched_candidate["confirmed"] = True
                        if not is_already_known:
                            confirmed_new_objects.append(current_obj)
                
                if matched_candidate["confirmed"]:
                    current_frame_confirmed.append(current_obj)
            else:
                # Fresh candidate seen for the first time
                # High confidence items (>= 0.70) confirm immediately
                if current_obj.conf >= 0.70:
                    cand = {"obj": current_obj, "hits": self._min_hits, "confirmed": True}
                    new_candidates.append(cand)
                    if not is_already_known:
                        confirmed_new_objects.append(current_obj)
                    current_frame_confirmed.append(current_obj)
                else:
                    cand = {"obj": current_obj, "hits": 1, "confirmed": False}
                    new_candidates.append(cand)

        self._candidates = new_candidates

        # Find DISAPPEARED objects: was in last frame's confirmed list but not in current
        disappeared_objects = []
        if self._confirmed_history:
            last_confirmed = self._confirmed_history[-1]
            for past_obj in last_confirmed:
                still_present = any(
                    _is_same_object(past_obj, current_obj)
                    for current_obj in current.objects
                )
                if not still_present:
                    disappeared_objects.append(past_obj)

        is_scene_changed = len(confirmed_new_objects) > 0 or len(disappeared_objects) > 0

        # Add current frame to history buffers
        self._history.append(current)
        self._confirmed_history.append(current_frame_confirmed)

        if confirmed_new_objects:
            announced_summary = ", ".join(f"{o.label} ({o.position})" for o in confirmed_new_objects)
            print(f"[MEMORY] Confirmed new objects for announcement: [{announced_summary}]")

        return ObservationDiff(
            new_objects=confirmed_new_objects,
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
        self._candidates.clear()

    @property
    def frame_count(self) -> int:
        return len(self._history)
