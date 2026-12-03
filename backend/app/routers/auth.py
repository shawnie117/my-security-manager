from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session as DBSession

from app.config import settings
from app.crypto import (
    burn_verify_time,
    derive_encryption_key,
    hash_login_password,
    new_salt,
    verify_login_password,
)
from app.db import get_db
from app.deps import COOKIE_NAME, require_session, session_store
from app.models import User
from app.ratelimit import LoginLimiter
from app.schemas import LoginIn, RegisterIn, UserOut
from app.sessions import Session

router = APIRouter(prefix="/api/auth", tags=["auth"])

login_limiter = LoginLimiter(
    max_failures=settings.login_max_failures,
    window_seconds=settings.login_window_seconds,
    lock_seconds=settings.login_lock_seconds,
)


@router.post("/register", status_code=status.HTTP_201_CREATED, response_model=UserOut)
def register(payload: RegisterIn, db: DBSession = Depends(get_db)):
    username = payload.username.lower()
    if db.scalar(select(User.id).where(User.username == username)) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username is already taken")

    user = User(
        username=username,
        password_hash=hash_login_password(payload.password),
        enc_salt=new_salt(),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=UserOut)
def login(payload: LoginIn, response: Response, db: DBSession = Depends(get_db)):
    username = payload.username.strip().lower()
    login_limiter.check(username)

    user = db.scalar(select(User).where(User.username == username))
    if user is None:
        burn_verify_time(payload.password)
        login_limiter.record_failure(username)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")

    if not verify_login_password(user.password_hash, payload.password):
        login_limiter.record_failure(username)
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")

    login_limiter.reset(username)
    enc_key = derive_encryption_key(payload.password, user.enc_salt)
    token = session_store.create(user_id=user.id, enc_key=enc_key)
    response.set_cookie(
        key=COOKIE_NAME,
        value=token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
        path="/",
    )
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(vault_session: str | None = Cookie(default=None)):
    session_store.revoke(vault_session)
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    response.delete_cookie(key=COOKIE_NAME, path="/", samesite="strict", secure=settings.cookie_secure)
    return response


@router.get("/me", response_model=UserOut)
def me(session: Session = Depends(require_session), db: DBSession = Depends(get_db)):
    user = db.get(User, session.user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    return user
