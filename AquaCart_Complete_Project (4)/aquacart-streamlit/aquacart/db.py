"""SQLite layer: schema, connections, admin seeding."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from . import config
from .security import hash_password

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    phone         TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    status        TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending','approved','rejected')),
    is_admin      INTEGER NOT NULL DEFAULT 0,
    created_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS listings (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    seller_id     INTEGER NOT NULL,
    fish_type     TEXT NOT NULL,
    total_kg      REAL NOT NULL CHECK (total_kg > 0),
    pieces        INTEGER NOT NULL DEFAULT 0,
    price_per_kg  REAL NOT NULL CHECK (price_per_kg >= 0),
    total_price   REAL NOT NULL,
    address       TEXT NOT NULL,
    note          TEXT,
    catch_time    TIMESTAMP,
    photo_blob    BLOB,
    photo_mime    TEXT,
    status        TEXT NOT NULL DEFAULT 'Available' CHECK (status IN ('Available','Sold')),
    buyer_id      INTEGER,
    sold_at       TIMESTAMP,
    created_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (seller_id) REFERENCES users (id) ON DELETE CASCADE,
    FOREIGN KEY (buyer_id)  REFERENCES users (id) ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS market_prices (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    fish_name    TEXT NOT NULL UNIQUE COLLATE NOCASE,
    price_per_kg REAL NOT NULL CHECK (price_per_kg >= 0),
    updated_at   TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS price_history (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    fish_name    TEXT NOT NULL COLLATE NOCASE,
    price_per_kg REAL NOT NULL,
    recorded_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS login_attempts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    email      TEXT NOT NULL,
    success    INTEGER NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS audit_log (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    actor_id   INTEGER,
    action     TEXT NOT NULL,
    detail     TEXT,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_listings_seller ON listings (seller_id);
CREATE INDEX IF NOT EXISTS idx_listings_status ON listings (status);
CREATE INDEX IF NOT EXISTS idx_users_status ON users (status);
CREATE INDEX IF NOT EXISTS idx_history_fish ON price_history (fish_name, recorded_at);
CREATE INDEX IF NOT EXISTS idx_attempts_email ON login_attempts (email, created_at);
"""

DEFAULT_MARKET_PRICES = [
    ("Rohu", 180), ("Catla", 190), ("Pomfret", 650), ("Tiger Prawns", 550),
    ("Hilsa", 900), ("Seer Fish (Vanjaram)", 800), ("Tuna", 350),
    ("Mackerel", 220), ("Sardine", 150), ("Tilapia", 140), ("Pangasius (Basa)", 130),
]


def connect(path: Path | str | None = None) -> sqlite3.Connection:
    p = Path(path) if path else config.db_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(p, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


@contextmanager
def session(path: Path | str | None = None) -> Iterator[sqlite3.Connection]:
    """Short-lived connection that commits on success and rolls back on error."""
    conn = connect(path)
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(path: Path | str | None = None) -> None:
    """Create schema, seed admin and sample market prices. Safe to call repeatedly."""
    with session(path) as conn:
        conn.executescript(SCHEMA)
        email, password = config.admin_credentials()
        if conn.execute("SELECT 1 FROM users WHERE is_admin = 1 LIMIT 1").fetchone() is None:
            conn.execute(
                "INSERT INTO users (name, phone, email, password_hash, status, is_admin) "
                "VALUES ('Aqua Cart Admin', '0000000000', ?, ?, 'approved', 1)",
                (email, hash_password(password)),
            )
        if conn.execute("SELECT COUNT(*) FROM market_prices").fetchone()[0] == 0:
            conn.executemany(
                "INSERT INTO market_prices (fish_name, price_per_kg) VALUES (?, ?)",
                DEFAULT_MARKET_PRICES,
            )
            conn.executemany(
                "INSERT INTO price_history (fish_name, price_per_kg) VALUES (?, ?)",
                DEFAULT_MARKET_PRICES,
            )


def rows(conn: sqlite3.Connection, sql: str, args: tuple = ()) -> list[dict]:
    return [dict(r) for r in conn.execute(sql, args).fetchall()]


def one(conn: sqlite3.Connection, sql: str, args: tuple = ()) -> dict | None:
    r = conn.execute(sql, args).fetchone()
    return dict(r) if r else None
