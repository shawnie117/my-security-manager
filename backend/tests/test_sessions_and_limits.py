import pytest
from fastapi import HTTPException

from app.ratelimit import LoginLimiter
from app.sessions import SessionStore


class FakeClock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now

    def advance(self, seconds: float):
        self.now += seconds


def test_session_expires_after_idle_timeout():
    clock = FakeClock()
    store = SessionStore(idle_seconds=60, clock=clock)
    token = store.create(user_id=7, enc_key=b"k" * 32)
    assert store.get(token) is not None
    clock.advance(61)
    assert store.get(token) is None


def test_session_idle_timer_slides_on_activity():
    clock = FakeClock()
    store = SessionStore(idle_seconds=60, clock=clock)
    token = store.create(user_id=7, enc_key=b"k" * 32)
    for _ in range(5):
        clock.advance(50)
        assert store.get(token) is not None  # each access refreshes the idle timer


def test_revoked_and_unknown_tokens_are_rejected():
    store = SessionStore(idle_seconds=60)
    token = store.create(user_id=1, enc_key=b"k" * 32)
    store.revoke(token)
    assert store.get(token) is None
    assert store.get("made-up-token") is None
    assert store.get(None) is None


def test_limiter_locks_after_max_failures_then_unlocks():
    clock = FakeClock()
    limiter = LoginLimiter(max_failures=3, window_seconds=600, lock_seconds=300, clock=clock)
    for _ in range(3):
        limiter.record_failure("alice")
    with pytest.raises(HTTPException) as exc:
        limiter.check("alice")
    assert exc.value.status_code == 429
    clock.advance(301)
    limiter.check("alice")  # no longer raises


def test_limiter_failures_outside_window_do_not_count():
    clock = FakeClock()
    limiter = LoginLimiter(max_failures=3, window_seconds=600, lock_seconds=300, clock=clock)
    limiter.record_failure("bob")
    limiter.record_failure("bob")
    clock.advance(601)
    limiter.record_failure("bob")
    limiter.check("bob")  # only one failure in the window, so not locked


def test_limiter_reset_clears_failures():
    limiter = LoginLimiter(max_failures=2, window_seconds=600, lock_seconds=300)
    limiter.record_failure("carol")
    limiter.reset("carol")
    limiter.record_failure("carol")
    limiter.check("carol")
