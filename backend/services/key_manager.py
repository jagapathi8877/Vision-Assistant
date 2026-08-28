"""
Key Manager — 4-key rotation pool for Sarvam API.

Reads keys from the Sarvam_API_keys file (via config.load_sarvam_keys).
Rotates through keys on rate-limit (429) or credit exhaustion.
Thread-safe via asyncio.Lock.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Optional


class AllKeysExhausted(Exception):
    """Raised when every key in the pool is either rate-limited or exhausted."""
    pass


@dataclass
class KeyState:
    """Tracks the health of a single API key."""
    key: str
    index: int
    is_rate_limited: bool = False
    cooldown_until: float = 0.0  # Unix timestamp
    is_exhausted: bool = False
    total_calls: int = 0
    last_used: float = 0.0


class KeyManager:
    """
    Manages a pool of Sarvam API keys with automatic rotation.

    Usage:
        km = KeyManager(["key1", "key2", "key3", "key4"])

        key = await km.get_key()
        try:
            response = await call_sarvam(key, ...)
        except RateLimited:
            await km.mark_rate_limited(key, retry_after=60)
            key = await km.get_key()  # gets next available key
            response = await call_sarvam(key, ...)
    """

    def __init__(self, keys: list[str]):
        if not keys:
            print("[KEY_MANAGER] WARNING: No API keys loaded! All Sarvam calls will fail.")

        self._keys: list[KeyState] = [
            KeyState(key=k, index=i)
            for i, k in enumerate(keys)
        ]
        self._current_index: int = 0
        self._lock = asyncio.Lock()

        print(f"[KEY_MANAGER] Initialized with {len(self._keys)} keys")

    @property
    def pool_size(self) -> int:
        return len(self._keys)

    async def get_key(self) -> str:
        """
        Returns the next usable key from the pool.
        Raises AllKeysExhausted if no key is available.
        """
        async with self._lock:
            now = time.time()

            # Try each key in the pool
            for _ in range(len(self._keys)):
                ks = self._keys[self._current_index]

                # Auto-clear expired rate limits
                if ks.is_rate_limited and now >= ks.cooldown_until:
                    ks.is_rate_limited = False
                    ks.cooldown_until = 0.0
                    print(f"[KEY_MANAGER] Key {ks.index} cooldown expired, back in rotation")

                if not ks.is_rate_limited and not ks.is_exhausted:
                    ks.total_calls += 1
                    ks.last_used = now
                    return ks.key

                # Move to next key
                self._current_index = (self._current_index + 1) % len(self._keys)

            raise AllKeysExhausted(
                "All Sarvam API keys are rate-limited or exhausted. "
                "Falling back to browser APIs."
            )

    async def mark_rate_limited(self, key: str, retry_after: float = 60.0):
        """Mark a key as rate-limited with a cooldown period."""
        async with self._lock:
            for ks in self._keys:
                if ks.key == key:
                    ks.is_rate_limited = True
                    ks.cooldown_until = time.time() + retry_after
                    print(
                        f"[KEY_MANAGER] Key {ks.index} rate-limited, "
                        f"cooldown for {retry_after}s"
                    )
                    # Advance to next key
                    self._current_index = (ks.index + 1) % len(self._keys)
                    break

    async def mark_exhausted(self, key: str):
        """Permanently disable a key for this session (credit exhaustion)."""
        async with self._lock:
            for ks in self._keys:
                if ks.key == key:
                    ks.is_exhausted = True
                    print(f"[KEY_MANAGER] Key {ks.index} EXHAUSTED (credits depleted)")
                    # Advance to next key
                    self._current_index = (ks.index + 1) % len(self._keys)
                    break

    def get_pool_status(self) -> list[dict]:
        """Return status of all keys for the debug panel."""
        now = time.time()
        status = []
        for ks in self._keys:
            cooldown_remaining = max(0.0, ks.cooldown_until - now) if ks.is_rate_limited else 0.0
            status.append({
                "index": ks.index,
                "is_active": not ks.is_rate_limited and not ks.is_exhausted,
                "is_rate_limited": ks.is_rate_limited,
                "is_exhausted": ks.is_exhausted,
                "total_calls": ks.total_calls,
                "cooldown_remaining_seconds": round(cooldown_remaining, 1),
            })
        return status

    async def execute_with_retry(
        self,
        call_fn,
        max_retries: int = None,
    ):
        """
        Execute a function with automatic key rotation on failure.

        call_fn: async function that takes (api_key: str) and returns a result.
                 Should raise specific exceptions for rate-limit or exhaustion.

        Returns the result of call_fn on success.
        Raises AllKeysExhausted if all keys fail.
        """
        if max_retries is None:
            max_retries = len(self._keys)

        last_error = None

        for attempt in range(max_retries):
            try:
                key = await self.get_key()
                result = await call_fn(key)
                return result
            except AllKeysExhausted:
                raise
            except RateLimitError as e:
                await self.mark_rate_limited(e.key, retry_after=e.retry_after)
                last_error = e
                continue
            except CreditExhaustedError as e:
                await self.mark_exhausted(e.key)
                last_error = e
                continue

        raise AllKeysExhausted(
            f"All retry attempts exhausted. Last error: {last_error}"
        )


class RateLimitError(Exception):
    """Raised when a Sarvam API call returns 429."""
    def __init__(self, key: str, retry_after: float = 60.0, message: str = ""):
        self.key = key
        self.retry_after = retry_after
        super().__init__(message or f"Rate limited on key, retry after {retry_after}s")


class CreditExhaustedError(Exception):
    """Raised when a Sarvam API key's credits are depleted."""
    def __init__(self, key: str, message: str = ""):
        self.key = key
        super().__init__(message or "API key credits exhausted")
