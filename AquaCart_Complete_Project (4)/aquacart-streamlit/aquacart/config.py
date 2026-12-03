"""Central configuration. Reads environment variables first, then Streamlit secrets."""
from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DB = ROOT / "data" / "aquacart.db"

DEFAULT_ADMIN_EMAIL = "admin@aquacart.com"
DEFAULT_ADMIN_PASSWORD = "Admin@123"  # demo default - override via secrets in production

MAX_PHOTO_BYTES = 5 * 1024 * 1024
MAX_FAILED_LOGINS = 5
LOCKOUT_MINUTES = 15
SUPPORT_EMAIL = "support@aquacart.com"
SUPPORT_PHONE = "1800-XXX-XXXX"

LANGUAGES = {"en": "English", "te": "తెలుగు (Telugu)", "hi": "हिंदी (Hindi)"}
SPEECH_CODES = {"en": "en-IN", "te": "te-IN", "hi": "hi-IN"}


def get_setting(name: str, default: str | None = None) -> str | None:
    """Env var > st.secrets > default. Never raises if secrets are missing."""
    val = os.environ.get(name)
    if val:
        return val
    try:
        import streamlit as st

        if name in st.secrets:
            return str(st.secrets[name])
    except Exception:
        pass
    return default


def db_path() -> Path:
    return Path(get_setting("AQUACART_DB", str(DEFAULT_DB)))


def admin_credentials() -> tuple[str, str]:
    return (
        (get_setting("ADMIN_EMAIL", DEFAULT_ADMIN_EMAIL) or DEFAULT_ADMIN_EMAIL).lower(),
        get_setting("ADMIN_PASSWORD", DEFAULT_ADMIN_PASSWORD) or DEFAULT_ADMIN_PASSWORD,
    )


def using_default_admin_password() -> bool:
    return admin_credentials()[1] == DEFAULT_ADMIN_PASSWORD
