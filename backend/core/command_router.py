"""
Command Router — rule-based keyword matching for voice commands.

Maps spoken commands to specific actions. No LLM call for these —
pure keyword matching keeps it fast, reliable, and free.

Commands:
  "repeat" / "say again"           → re-speak last announcement
  "stop" / "quiet" / "silence"     → pause awareness loop
  "emergency" / "help" / "danger"  → trigger emergency
  "read this" / "read" / "what does it say" → OCR
  "describe" / "surroundings" / "what's in front" / "scene" → scene description
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass
class CommandMatch:
    """Result of command routing."""
    action: Literal["repeat", "stop", "emergency", "ocr", "describe", "currency", "identify", "unknown"]
    confidence: float  # 0-1, how well the command matched
    original_text: str


# Command patterns — ordered by priority (emergency first)
COMMAND_PATTERNS: list[tuple[list[str], str]] = [
    # Emergency — highest priority, checked first
    (["emergency", "help me", "danger", "i need help", "call for help"], "emergency"),

    # Currency recognition
    (["currency", "money", "note", "rupee", "how much", "denomination",
      "what note", "which note", "cash"], "currency"),

    # Object identification
    (["what is this", "what am i holding", "identify", "what's this",
      "what is in my hand", "what object", "what item"], "identify"),

    # Scene description
    (["describe", "surroundings", "what's in front", "what is in front",
      "what do you see", "what can you see", "scene", "look around",
      "tell me what you see", "what's around"], "describe"),

    # OCR / Read text
    (["read this", "read that", "what does it say", "read the text",
      "what's written", "read sign", "read the sign"], "ocr"),

    # Repeat
    (["repeat", "say again", "say that again", "what did you say",
      "repeat that", "come again"], "repeat"),

    # Stop / Quiet
    (["stop", "quiet", "silence", "shut up", "be quiet", "pause",
      "mute", "stop talking"], "stop"),
]


class CommandRouter:
    """
    Routes voice commands to actions via keyword matching.
    No LLM needed — fast, reliable, free.
    """

    def route(self, text: str) -> CommandMatch:
        """
        Match spoken text to a command action.

        Args:
            text: Transcribed voice command

        Returns:
            CommandMatch with the matched action and confidence
        """
        normalized = text.lower().strip()

        if not normalized:
            return CommandMatch(action="unknown", confidence=0.0, original_text=text)

        # Check each pattern group
        for keywords, action in COMMAND_PATTERNS:
            for keyword in keywords:
                if keyword in normalized:
                    # Confidence based on how much of the text the keyword covers
                    confidence = len(keyword) / max(len(normalized), 1)
                    confidence = min(1.0, confidence + 0.3)  # Boost since it's a match

                    return CommandMatch(
                        action=action,
                        confidence=round(confidence, 2),
                        original_text=text,
                    )

        # No match — treat as a general query (could pass to LLM later)
        return CommandMatch(action="unknown", confidence=0.0, original_text=text)
