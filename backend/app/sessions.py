"""In-memory session store.

Maps a SHA-256 hash of the session token to the user ID and the derived
encryption key. Sessions expire after an idle timeout. Because keys live only
in memory, a server restart logs everyone out. This is a deliberate trade-off.
"""

import hashlib
import secrets
import threading
import time
from dataclasses import dataclass


@dataclass
class Session:
    user_id: int
    enc_key: bytes
    last_seen: float


class SessionStore:
    def __init__(self, idle_seconds: int, clock=time.monotonic):
        self._sessions: dict[str, Session] = {}
        self._lock = threading.Lock()
        self._idle = idle_seconds
        self._clock = clock

    @staticmethod
    def _digest(token: str) -> str:
        return hashlib.sha256(token.encode("utf-8")).hexdigest()

    def create(self, user_id: int, enc_key: bytes) -> str:
        token = secrets.token_urlsafe(32)
        with self._lock:
            self._purge_expired_locked()
            self._sessions[self._digest(token)] = Session(
                user_id=user_id, enc_key=enc_key, last_seen=self._clock()
            )
        return token

    def get(self, token: str | None) -> Session | None:
        if not token:
            return None
        key = self._digest(token)
        with self._lock:
            session = self._sessions.get(key)
            if session is None:
                return None
            now = self._clock()
            if now - session.last_seen > self._idle:
                del self._sessions[key]
                return None
            session.last_seen = now  # sliding idle timeout
            return session

    def revoke(self, token: str | None) -> None:
        if not token:
            return
        with self._lock:
            self._sessions.pop(self._digest(token), None)

    def clear(self) -> None:
        with self._lock:
            self._sessions.clear()

    def _purge_expired_locked(self) -> None:
        now = self._clock()
        expired = [k for k, s in self._sessions.items() if now - s.last_seen > self._idle]
        for key in expired:
            del self._sessions[key]
