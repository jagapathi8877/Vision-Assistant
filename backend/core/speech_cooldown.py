"""
Speech Cooldown — prevents the same object from being announced repeatedly.

Tracks last-spoken timestamp per object label.
An object won't be re-announced within COOLDOWN_SECONDS (default: 30s).
Emergency and user commands have zero cooldown (always speak).
"""

from __future__ import annotations

import time
from backend.models.contracts import AssistantEvent
from backend import config


# Event types that bypass cooldown entirely
NO_COOLDOWN_TYPES = {"emergency", "command", "scene", "ocr"}


class SpeechCooldown:
    """
    Per-label cooldown timer to suppress repeated announcements.
    """

    def __init__(self):
        self._cooldown_seconds = config.SPEECH_COOLDOWN_SECONDS
        self._last_spoken: dict[str, float] = {}  # label → timestamp

    def apply(self, event: AssistantEvent) -> AssistantEvent:
        """
        Check if an event should be suppressed due to cooldown.
        Modifies event.should_speak to False if within cooldown window.

        Returns the event (modified in place).
        """
        if not event.should_speak:
            return event

        # Emergency and commands bypass cooldown
        if event.event_type in NO_COOLDOWN_TYPES:
            return event

        # Extract the object label from the message for cooldown tracking
        cooldown_key = self._extract_key(event)
        now = time.time()

        last_time = self._last_spoken.get(cooldown_key, 0)
        elapsed = now - last_time

        if elapsed < self._cooldown_seconds:
            # Within cooldown — suppress
            event.should_speak = False
            event.priority = 0  # Mark as suppressed
            return event

        # Outside cooldown — allow and record
        self._last_spoken[cooldown_key] = now
        return event

    def mark_spoken(self, label: str):
        """Manually mark a label as just spoken."""
        self._last_spoken[label] = time.time()

    def reset(self, label: str = None):
        """Reset cooldown for a specific label, or all labels."""
        if label:
            self._last_spoken.pop(label, None)
        else:
            self._last_spoken.clear()

    def _extract_key(self, event: AssistantEvent) -> str:
        """
        Extract a cooldown key from the event.
        Uses the first word of the message as a proxy for the object label.
        """
        # Try to extract the object label from the message
        message = event.message.lower()

        # Common patterns: "Person detected...", "Caution: car...", "Obstacle: chair..."
        for prefix in ("caution: ", "obstacle: "):
            if message.startswith(prefix):
                remainder = message[len(prefix):]
                return remainder.split()[0] if remainder else message

        # Default: first meaningful word
        words = message.split()
        return words[0] if words else "unknown"
