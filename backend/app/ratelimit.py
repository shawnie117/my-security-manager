"""Simple in-memory login throttle: lock an account after repeated failures."""

import threading
import time

from fastapi import HTTPException, status


class LoginLimiter:
    def __init__(self, max_failures: int, window_seconds: int, lock_seconds: int, clock=time.monotonic):
        self._max = max_failures
        self._window = window_seconds
        self._lock_for = lock_seconds
        self._clock = clock
        self._failures: dict[str, list[float]] = {}
        self._locked_until: dict[str, float] = {}
        self._lock = threading.Lock()

    def check(self, key: str) -> None:
        with self._lock:
            until = self._locked_until.get(key)
            if until is not None and self._clock() < until:
                raise HTTPException(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    detail="Too many failed attempts. Try again later.",
                )
            if until is not None:
                self._locked_until.pop(key, None)

    def record_failure(self, key: str) -> None:
        with self._lock:
            now = self._clock()
            recent = [t for t in self._failures.get(key, []) if now - t < self._window]
            recent.append(now)
            if len(recent) >= self._max:
                self._locked_until[key] = now + self._lock_for
                self._failures.pop(key, None)
            else:
                self._failures[key] = recent

    def reset(self, key: str) -> None:
        with self._lock:
            self._failures.pop(key, None)
            self._locked_until.pop(key, None)

    def clear(self) -> None:
        with self._lock:
            self._failures.clear()
            self._locked_until.clear()
