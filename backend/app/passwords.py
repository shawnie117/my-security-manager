"""Password strength scoring and secure random password generation."""

import secrets
import string

from zxcvbn import zxcvbn

SYMBOLS = "!@#$%^&*()-_=+[]{};:,.?"


def estimate_strength(password: str) -> int:
    """Return zxcvbn score 0 (very weak) to 4 (very strong). Input is truncated for speed."""
    return int(zxcvbn(password[:256])["score"])


def generate_password(
    length: int = 20,
    upper: bool = True,
    lower: bool = True,
    digits: bool = True,
    symbols: bool = True,
) -> str:
    pools = []
    if upper:
        pools.append(string.ascii_uppercase)
    if lower:
        pools.append(string.ascii_lowercase)
    if digits:
        pools.append(string.digits)
    if symbols:
        pools.append(SYMBOLS)
    if not pools:
        raise ValueError("At least one character set must be selected.")
    if length < len(pools):
        raise ValueError("Length is too short for the selected character sets.")

    alphabet = "".join(pools)
    # Guarantee at least one character from each selected set.
    chars = [secrets.choice(pool) for pool in pools]
    chars += [secrets.choice(alphabet) for _ in range(length - len(chars))]
    # Fisher-Yates shuffle using the CSPRNG so the guaranteed chars aren't always first.
    for i in range(len(chars) - 1, 0, -1):
        j = secrets.randbelow(i + 1)
        chars[i], chars[j] = chars[j], chars[i]
    return "".join(chars)
