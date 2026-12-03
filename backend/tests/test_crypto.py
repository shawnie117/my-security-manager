import pytest
from cryptography.exceptions import InvalidTag

from app.crypto import (
    decrypt_field,
    derive_encryption_key,
    encrypt_field,
    field_aad,
    hash_login_password,
    new_salt,
    verify_login_password,
)


def test_encrypt_decrypt_roundtrip():
    key = derive_encryption_key("my-master-pass-123", new_salt())
    aad = field_aad(1, 2, "password")
    blob = encrypt_field(key, "s3cret!", aad)
    assert b"s3cret!" not in blob
    assert decrypt_field(key, blob, aad) == "s3cret!"


def test_nonce_is_unique_per_encryption():
    key = derive_encryption_key("my-master-pass-123", new_salt())
    aad = field_aad(1, 2, "password")
    assert encrypt_field(key, "same", aad) != encrypt_field(key, "same", aad)


def test_wrong_aad_is_rejected_so_ciphertexts_cannot_be_swapped():
    key = derive_encryption_key("my-master-pass-123", new_salt())
    blob = encrypt_field(key, "value", field_aad(1, 2, "password"))
    with pytest.raises(InvalidTag):
        decrypt_field(key, blob, field_aad(1, 3, "password"))
    with pytest.raises(InvalidTag):
        decrypt_field(key, blob, field_aad(1, 2, "notes"))


def test_tampered_ciphertext_is_rejected():
    key = derive_encryption_key("my-master-pass-123", new_salt())
    aad = field_aad(1, 2, "password")
    blob = bytearray(encrypt_field(key, "value", aad))
    blob[-1] ^= 0x01
    with pytest.raises(InvalidTag):
        decrypt_field(key, bytes(blob), aad)


def test_key_derivation_is_deterministic_per_salt_and_password():
    salt = new_salt()
    assert derive_encryption_key("password-one-long", salt) == derive_encryption_key("password-one-long", salt)
    assert derive_encryption_key("password-one-long", salt) != derive_encryption_key("password-two-long", salt)
    assert derive_encryption_key("password-one-long", salt) != derive_encryption_key("password-one-long", new_salt())


def test_login_hash_verifies_only_the_right_password():
    stored = hash_login_password("right-password-xyz")
    assert verify_login_password(stored, "right-password-xyz") is True
    assert verify_login_password(stored, "wrong-password-xyz") is False
    assert verify_login_password("not-a-hash", "anything") is False
