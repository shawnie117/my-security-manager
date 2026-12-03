from fastapi import Cookie, HTTPException, status

from app.sessions import Session, SessionStore
from app.config import settings

COOKIE_NAME = "vault_session"

session_store = SessionStore(idle_seconds=settings.session_idle_seconds)


def require_session(vault_session: str | None = Cookie(default=None)) -> Session:
    session = session_store.get(vault_session)
    if session is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return session
