"""
Priority Engine — sorts and filters AssistantEvents by priority.

Priority levels:
  5 = Emergency (bypass everything)
  4 = Danger (person/vehicle very close)
  3 = Important (obstacle in path)
  2 = User request response / ambient new object
  1 = Low (object disappeared)
  0 = Suppressed (already announced)

Only the highest-priority event speaks per cycle (prevents avalanche).
Events below MIN_PRIORITY_THRESHOLD are dropped.
"""

from __future__ import annotations

from backend.models.contracts import AssistantEvent
from backend import config


class PriorityEngine:
    """
    Sorts events by priority and selects the single most important one to speak.
    """

    def __init__(self):
        self._min_threshold = config.MIN_PRIORITY_THRESHOLD

    def select(self, events: list[AssistantEvent]) -> AssistantEvent | None:
        """
        From a list of candidate events, select the ONE event to announce.

        Rules:
          1. Drop events below minimum priority threshold
          2. Drop events where should_speak is False
          3. Sort remaining by priority descending
          4. Return the highest-priority event (only one per cycle)
          5. Return None if nothing passes the filter

        Returns:
            The single highest-priority AssistantEvent to speak, or None
        """
        if not events:
            return None

        # Filter: must be speakable and above threshold
        candidates = [
            e for e in events
            if e.should_speak and e.priority >= self._min_threshold
        ]

        if not candidates:
            return None

        # Sort by priority descending — highest first
        candidates.sort(key=lambda e: e.priority, reverse=True)

        # Return only the top event (prevents announcement avalanche)
        return candidates[0]

    def select_all(self, events: list[AssistantEvent]) -> list[AssistantEvent]:
        """
        Return ALL events that pass the filter, sorted by priority.
        Used when you want to queue multiple announcements (e.g., initial scene scan).
        """
        candidates = [
            e for e in events
            if e.should_speak and e.priority >= self._min_threshold
        ]
        candidates.sort(key=lambda e: e.priority, reverse=True)
        return candidates
