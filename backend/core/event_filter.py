"""
Event Filter — converts ObservationDiff into AssistantEvent candidates.

Rules:
  - Person/vehicle near center → priority 4 (danger)
  - New object at periphery → priority 2 (ambient)
  - Object disappeared → priority 1 (low)
  - Emergency keyword → priority 5 (bypass all filters)
"""

from __future__ import annotations

from backend.models.contracts import DetectedObject, ObservationDiff, AssistantEvent


# Objects that warrant higher priority (safety-relevant)
DANGER_LABELS = {"person", "car", "truck", "bus", "motorcycle", "bicycle", "dog"}

# Objects that are obstacles
OBSTACLE_LABELS = {"chair", "bench", "suitcase", "backpack", "umbrella", "fire hydrant",
                   "stop sign", "parking meter", "potted plant"}


def _is_center(position: str) -> bool:
    """Check if object is in the center of the frame (directly ahead)."""
    return "center" in position and "top" not in position


def _is_close(bbox: list[float]) -> bool:
    """Estimate if object is close based on bbox area (larger = closer)."""
    if len(bbox) < 4:
        return False
    area = (bbox[2] - bbox[0]) * (bbox[3] - bbox[1])
    return area > 0.15  # >15% of frame = close


def _direction_text(position: str) -> str:
    """Convert position to natural speech direction."""
    mapping = {
        "center": "directly ahead",
        "left": "to your left",
        "right": "to your right",
        "top-center": "ahead in the distance",
        "top-left": "ahead to your left",
        "top-right": "ahead to your right",
        "bottom-center": "close ahead",
        "bottom-left": "close to your left",
        "bottom-right": "close to your right",
    }
    return mapping.get(position, f"at your {position}")


FRIENDLY_LABELS = {
    "suitcase": "box or container",
    "handbag": "bag",
    "backpack": "backpack",
    "cell phone": "phone",
    "dining table": "table",
    "potted plant": "plant",
    "tv": "screen",
}


class EventFilter:
    """
    Converts ObservationDiff into a list of prioritized AssistantEvents.
    Determines what's worth announcing and at what priority.
    """

    def filter(self, diff: ObservationDiff) -> list[AssistantEvent]:
        """
        Process an observation diff and produce announcement events.

        Returns list of AssistantEvent candidates (may include should_speak=False).
        """
        events = []

        # Process NEW objects
        for obj in diff.new_objects:
            event = self._score_new_object(obj)
            events.append(event)

        # Process DISAPPEARED objects (low priority, optional)
        for obj in diff.disappeared_objects:
            event = self._score_disappeared_object(obj)
            events.append(event)

        return events

    def _score_new_object(self, obj: DetectedObject) -> AssistantEvent:
        """Score a newly detected object."""
        direction = _direction_text(obj.position)
        is_center = _is_center(obj.position)
        is_close = _is_close(obj.bbox)
        display_name = FRIENDLY_LABELS.get(obj.label, obj.label)

        # Danger: safety-relevant object close and center
        if obj.label in DANGER_LABELS and (is_center or is_close):
            priority = 4
            if is_close and is_center:
                message = f"Caution: {display_name} directly ahead, very close"
            elif is_close:
                message = f"Caution: {display_name} nearby {direction}"
            else:
                message = f"{display_name.capitalize()} {direction}"

            return AssistantEvent(
                event_type="obstacle" if is_close else "object",
                priority=priority,
                message=message,
                should_speak=True,
                tts_route="browser",  # Ambient alerts = free browser TTS
            )

        # Obstacle in path
        if obj.label in OBSTACLE_LABELS and is_center:
            return AssistantEvent(
                event_type="obstacle",
                priority=3,
                message=f"Obstacle: {display_name} {direction}",
                should_speak=True,
                tts_route="browser",
            )

        # Normal new object
        return AssistantEvent(
            event_type="object",
            priority=2,
            message=f"{display_name.capitalize()} detected {direction}",
            should_speak=True,
            tts_route="browser",
        )

    def _score_disappeared_object(self, obj: DetectedObject) -> AssistantEvent:
        """Score a disappeared object (low priority)."""
        display_name = FRIENDLY_LABELS.get(obj.label, obj.label)
        return AssistantEvent(
            event_type="object",
            priority=1,
            message=f"{display_name.capitalize()} is no longer in view",
            should_speak=False,  # Don't announce disappearances by default
            tts_route="browser",
        )
