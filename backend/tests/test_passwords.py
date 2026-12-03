import pytest

from app.passwords import estimate_strength, generate_password


def test_generated_password_has_requested_length_and_all_classes():
    pwd = generate_password(length=24, upper=True, lower=True, digits=True, symbols=True)
    assert len(pwd) == 24
    assert any(c.isupper() for c in pwd)
    assert any(c.islower() for c in pwd)
    assert any(c.isdigit() for c in pwd)
    assert any(not c.isalnum() for c in pwd)


def test_generator_respects_disabled_sets():
    pwd = generate_password(length=30, upper=False, lower=False, digits=True, symbols=False)
    assert pwd.isdigit()


def test_generator_rejects_empty_charset_and_short_length():
    with pytest.raises(ValueError):
        generate_password(length=12, upper=False, lower=False, digits=False, symbols=False)
    with pytest.raises(ValueError):
        generate_password(length=2, upper=True, lower=True, digits=True, symbols=True)


def test_generated_passwords_differ():
    assert generate_password(length=20) != generate_password(length=20)


def test_strength_scores_weak_below_strong():
    assert estimate_strength("password") <= 1
    assert estimate_strength(generate_password(length=24)) >= 3
