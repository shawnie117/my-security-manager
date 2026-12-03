from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session as DBSession

from app.crypto import decrypt_field, encrypt_field, field_aad
from app.db import get_db
from app.deps import require_session
from app.models import Entry
from app.passwords import estimate_strength, generate_password
from app.schemas import (
    EntryDetail,
    EntryIn,
    EntryListItem,
    EntryUpdate,
    GeneratedPasswordOut,
    PasswordOut,
)
from app.sessions import Session

router = APIRouter(prefix="/api", tags=["entries"])


def _owned_entry(db: DBSession, session: Session, entry_id: int) -> Entry:
    """Look up an entry scoped to the current user. Foreign IDs return 404, not 403."""
    entry = db.scalar(select(Entry).where(Entry.id == entry_id, Entry.user_id == session.user_id))
    if entry is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Entry not found")
    return entry


def _set_password(entry: Entry, enc_key: bytes, password: str) -> None:
    entry.password_ciphertext = encrypt_field(
        enc_key, password, field_aad(entry.user_id, entry.id, "password")
    )
    entry.strength = estimate_strength(password)


def _set_notes(entry: Entry, enc_key: bytes, notes: str | None) -> None:
    if notes:
        entry.notes_ciphertext = encrypt_field(
            enc_key, notes, field_aad(entry.user_id, entry.id, "notes")
        )
    else:
        entry.notes_ciphertext = None


def _to_detail(entry: Entry, enc_key: bytes) -> EntryDetail:
    notes = None
    if entry.notes_ciphertext:
        notes = decrypt_field(enc_key, entry.notes_ciphertext, field_aad(entry.user_id, entry.id, "notes"))
    return EntryDetail(
        id=entry.id,
        site_name=entry.site_name,
        site_url=entry.site_url,
        username=entry.username,
        strength=entry.strength,
        updated_at=entry.updated_at,
        created_at=entry.created_at,
        notes=notes,
    )


@router.get("/entries", response_model=list[EntryListItem])
def list_entries(
    q: str | None = Query(default=None, max_length=100),
    session: Session = Depends(require_session),
    db: DBSession = Depends(get_db),
):
    stmt = select(Entry).where(Entry.user_id == session.user_id)
    if q:
        pattern = f"%{q.lower()}%"
        stmt = stmt.where(
            or_(func.lower(Entry.site_name).like(pattern), func.lower(Entry.username).like(pattern))
        )
    entries = db.scalars(stmt.order_by(func.lower(Entry.site_name), Entry.id)).all()
    return entries


@router.post("/entries", status_code=status.HTTP_201_CREATED, response_model=EntryDetail)
def create_entry(
    payload: EntryIn,
    session: Session = Depends(require_session),
    db: DBSession = Depends(get_db),
):
    entry = Entry(
        user_id=session.user_id,
        site_name=payload.site_name.strip(),
        site_url=payload.site_url,
        username=payload.username.strip(),
        password_ciphertext=b"",
    )
    db.add(entry)
    db.flush()  # assigns entry.id, which is needed for the AAD
    _set_password(entry, session.enc_key, payload.password)
    _set_notes(entry, session.enc_key, payload.notes)
    db.commit()
    db.refresh(entry)
    return _to_detail(entry, session.enc_key)


@router.get("/entries/{entry_id}", response_model=EntryDetail)
def get_entry(
    entry_id: int,
    session: Session = Depends(require_session),
    db: DBSession = Depends(get_db),
):
    entry = _owned_entry(db, session, entry_id)
    return _to_detail(entry, session.enc_key)


@router.get("/entries/{entry_id}/password", response_model=PasswordOut)
def reveal_password(
    entry_id: int,
    session: Session = Depends(require_session),
    db: DBSession = Depends(get_db),
):
    entry = _owned_entry(db, session, entry_id)
    password = decrypt_field(
        session.enc_key, entry.password_ciphertext, field_aad(entry.user_id, entry.id, "password")
    )
    return PasswordOut(password=password)


@router.put("/entries/{entry_id}", response_model=EntryDetail)
def update_entry(
    entry_id: int,
    payload: EntryUpdate,
    session: Session = Depends(require_session),
    db: DBSession = Depends(get_db),
):
    entry = _owned_entry(db, session, entry_id)
    provided = payload.model_dump(exclude_unset=True)

    if "site_name" in provided and payload.site_name is not None:
        entry.site_name = payload.site_name.strip()
    if "site_url" in provided:
        entry.site_url = payload.site_url
    if "username" in provided and payload.username is not None:
        entry.username = payload.username.strip()
    if "password" in provided and payload.password is not None:
        _set_password(entry, session.enc_key, payload.password)
    if "notes" in provided:
        _set_notes(entry, session.enc_key, payload.notes)

    db.commit()
    db.refresh(entry)
    return _to_detail(entry, session.enc_key)


@router.delete("/entries/{entry_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_entry(
    entry_id: int,
    session: Session = Depends(require_session),
    db: DBSession = Depends(get_db),
):
    entry = _owned_entry(db, session, entry_id)
    db.delete(entry)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/generate-password", response_model=GeneratedPasswordOut)
def generate(
    length: int = Query(default=20, ge=8, le=128),
    upper: bool = True,
    lower: bool = True,
    digits: bool = True,
    symbols: bool = True,
    _session: Session = Depends(require_session),
):
    try:
        password = generate_password(
            length=length, upper=upper, lower=lower, digits=digits, symbols=symbols
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return GeneratedPasswordOut(password=password, strength=estimate_strength(password))
