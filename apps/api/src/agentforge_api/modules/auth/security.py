"""Stdlib scrypt password hashing, opaque SHA-256 session tokens, and input validation."""

import hashlib
import hmac
import re
import secrets
from functools import lru_cache

from agentforge_api.core.errors import AppError

_SCRYPT_SCHEME = "scrypt"
_SCRYPT_N = 16_384
_SCRYPT_R = 8
_SCRYPT_P = 1
_SCRYPT_DKLEN = 32
_SCRYPT_MAXMEM = 33_554_432
_MIN_SECRET_LENGTH = 12
_USERNAME_PATTERN = re.compile(r"^[a-z0-9][a-z0-9._\-]{2,63}$")


def normalize_username(raw_username: str) -> str:
    """Normalize and validate an account username."""
    cleaned = raw_username.strip().lower()
    if not _USERNAME_PATTERN.fullmatch(cleaned):
        raise AppError(
            code="invalid_username",
            status_code=400,
            message=(
                "Username must be 3-64 characters using lowercase letters, digits, '.', '_', "
                "or '-'."
            ),
        )
    return cleaned


def validate_password_strength(raw_value: str) -> str:
    """Enforce minimum baseline strength without blocking passphrase styles."""
    if len(raw_value) < _MIN_SECRET_LENGTH or len(raw_value) > 256:
        raise AppError(
            code="weak_password",
            status_code=400,
            message=f"Password must be between {_MIN_SECRET_LENGTH} and 256 characters long.",
        )
    if raw_value.strip() == "":
        raise AppError(
            code="weak_password",
            status_code=400,
            message="Password cannot consist solely of whitespace.",
        )
    return raw_value


def hash_password(raw_value: str) -> str:
    """Hash a credential using stdlib scrypt with a 128-bit CSPRNG salt."""
    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(
        raw_value.encode("utf-8"),
        salt=salt,
        n=_SCRYPT_N,
        r=_SCRYPT_R,
        p=_SCRYPT_P,
        maxmem=_SCRYPT_MAXMEM,
        dklen=_SCRYPT_DKLEN,
    )
    return f"{_SCRYPT_SCHEME}${_SCRYPT_N}${_SCRYPT_R}${_SCRYPT_P}${salt.hex()}${derived.hex()}"


def verify_password(raw_value: str, stored_hash: str) -> bool:
    """Verify a candidate credential against a stored scrypt hash in constant time."""
    parts = stored_hash.split("$")
    if len(parts) != 6 or parts[0] != _SCRYPT_SCHEME:
        return False
    try:
        n_param = int(parts[1])
        r_param = int(parts[2])
        p_param = int(parts[3])
        salt = bytes.fromhex(parts[4])
        expected = bytes.fromhex(parts[5])
    except ValueError:
        return False

    if (
        n_param < 1024
        or n_param > 65_536
        or (n_param & (n_param - 1)) != 0
        or r_param < 1
        or r_param > 16
        or p_param < 1
        or p_param > 4
        or not salt
        or not expected
    ):
        return False

    try:
        candidate = hashlib.scrypt(
            raw_value.encode("utf-8"),
            salt=salt,
            n=n_param,
            r=r_param,
            p=p_param,
            maxmem=_SCRYPT_MAXMEM,
            dklen=len(expected),
        )
    except ValueError:
        return False
    return hmac.compare_digest(candidate, expected)


@lru_cache(maxsize=1)
def _dummy_scrypt_hash() -> str:
    return hash_password(secrets.token_urlsafe(24))


def consume_dummy_verification(raw_value: str) -> None:
    """Run constant-cost scrypt verification when an account does not exist."""
    verify_password(raw_value, _dummy_scrypt_hash())


def generate_session_credential() -> tuple[str, str]:
    """Return (raw_opaque_cookie_value, sha256_hex_digest_for_db)."""
    raw_value = secrets.token_urlsafe(32)
    return raw_value, hash_session_credential(raw_value)


def hash_session_credential(raw_value: str) -> str:
    """Return SHA-256 hex digest for storing/looking up opaque cookie credentials."""
    return hashlib.sha256(raw_value.encode("utf-8")).hexdigest()
