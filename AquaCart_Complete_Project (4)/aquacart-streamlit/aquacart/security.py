"""Password hashing and input validation (stdlib only)."""
from __future__ import annotations

import hashlib
import hmac
import os
import re

_ITERATIONS = 240_000
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
_PHONE_RE = re.compile(r"^\+?[0-9][0-9\s\-]{6,14}$")


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, _ITERATIONS)
    return f"pbkdf2${_ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, iters, salt_hex, digest_hex = stored.split("$")
        if scheme != "pbkdf2":
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), int(iters))
        return hmac.compare_digest(digest.hex(), digest_hex)
    except (ValueError, AttributeError):
        return False


def valid_email(email: str) -> bool:
    return bool(_EMAIL_RE.match(email or ""))


def valid_phone(phone: str) -> bool:
    return bool(_PHONE_RE.match((phone or "").strip()))


def password_issues(password: str) -> list[str]:
    """Return a list of problems (empty list = acceptable)."""
    issues = []
    if len(password or "") < 6:
        issues.append("at least 6 characters")
    return issues


def password_strength(password: str) -> tuple[int, str]:
    """Return (score 0-4, label) for a UI strength meter."""
    score = 0
    if len(password) >= 8:
        score += 1
    if re.search(r"[a-z]", password) and re.search(r"[A-Z]", password):
        score += 1
    if re.search(r"\d", password):
        score += 1
    if re.search(r"[^A-Za-z0-9]", password):
        score += 1
    return score, ["Very weak", "Weak", "Okay", "Good", "Strong"][score]
