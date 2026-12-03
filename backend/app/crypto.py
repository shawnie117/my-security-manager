"""Password hashing and field-level encryption helpers.

Two independent derivations come from the user's login password:
  1. Login verifier: Argon2id hash (with its own random salt) stored in the DB.
  2. Encryption key: Argon2id raw output using a separate per-user salt.
     This key is never stored on disk. It only lives in the in-memory session.
"""

import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from argon2.low_level import Type, hash_secret_raw
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

KDF_TIME_COST = 3
KDF_MEMORY_COST = 64 * 1024  # KiB
KDF_PARALLELISM = 4
KEY_LENGTH = 32
NONCE_SIZE = 12
SALT_SIZE = 16

_hasher = PasswordHasher(
    time_cost=KDF_TIME_COST,
    memory_cost=KDF_MEMORY_COST,
    parallelism=KDF_PARALLELISM,
)

# Used to keep login timing similar when the username does not exist.
_DUMMY_HASH = _hasher.hash("timing-equalizer-not-a-real-password")


def hash_login_password(password: str) -> str:
    return _hasher.hash(password)


def verify_login_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def burn_verify_time(password: str) -> None:
    """Run a dummy verification so unknown users cost the same time as real ones."""
    verify_login_password(_DUMMY_HASH, password)


def new_salt() -> bytes:
    return secrets.token_bytes(SALT_SIZE)


def derive_encryption_key(password: str, salt: bytes) -> bytes:
    return hash_secret_raw(
        secret=password.encode("utf-8"),
        salt=salt,
        time_cost=KDF_TIME_COST,
        memory_cost=KDF_MEMORY_COST,
        parallelism=KDF_PARALLELISM,
        hash_len=KEY_LENGTH,
        type=Type.ID,
    )


def encrypt_field(key: bytes, plaintext: str, aad: bytes) -> bytes:
    """Return nonce || ciphertext(+tag). A fresh random nonce is used on every call."""
    nonce = secrets.token_bytes(NONCE_SIZE)
    ciphertext = AESGCM(key).encrypt(nonce, plaintext.encode("utf-8"), aad)
    return nonce + ciphertext


def decrypt_field(key: bytes, blob: bytes, aad: bytes) -> str:
    nonce, ciphertext = blob[:NONCE_SIZE], blob[NONCE_SIZE:]
    return AESGCM(key).decrypt(nonce, ciphertext, aad).decode("utf-8")


def field_aad(user_id: int, entry_id: int, field_name: str) -> bytes:
    """Bind each ciphertext to its owner, record, and field so blobs can't be swapped."""
    return f"{user_id}:{entry_id}:{field_name}".encode("utf-8")
