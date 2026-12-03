"""Demo data for hackathon presentations: sellers, listings (with generated fish pictures),
and two weeks of market-price history so every chart has something to show.

Pictures are drawn with the standard library only (no Pillow needed).
"""
from __future__ import annotations

import random
import struct
import zlib
from datetime import timedelta

from . import db, services
from .security import hash_password

DEMO_PASSWORD = "Demo@123"
DEMO_USERS = [
    ("Ravi Kumar", "9876500001", "ravi@aquacart.demo"),
    ("Lakshmi Devi", "9876500002", "lakshmi@aquacart.demo"),
    ("Imran Sheikh", "9876500003", "imran@aquacart.demo"),
]
# fish, kg, pieces, price_per_kg, address, hours_since_catch, body colour, days_ago, note
DEMO_LISTINGS = [
    ("Rohu", 120, 60, 165, "Kolleru Lake, Eluru", 3, (230, 120, 90), 0, "Fresh catch, call after 6 PM"),
    ("Catla", 200, 70, 195, "Nagarjuna Sagar", 8, (200, 160, 70), 1, ""),
    ("Pomfret", 40, 55, 610, "Kakinada Harbour", 2, (190, 200, 215), 1, "Silver pomfret, ice packed"),
    ("Tiger Prawns", 75, 900, 585, "Bhimavaram", 5, (240, 150, 120), 2, "Farm raised, size 30 count"),
    ("Hilsa", 25, 20, 1150, "Machilipatnam", 20, (180, 190, 200), 3, ""),
    ("Tuna", 300, 40, 340, "Visakhapatnam Port", 12, (90, 120, 170), 4, "Whole fish"),
    ("Sardine", 500, 4000, 120, "Vizag Fishing Harbour", 6, (150, 170, 190), 5, "Bulk only"),
    ("Tilapia", 180, 300, 145, "Nellore", 30, (170, 140, 120), 6, ""),
]


def _png(width: int, height: int, pixel) -> bytes:
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        for x in range(width):
            raw.extend(pixel(x, y))

    def chunk(tag: bytes, data: bytes) -> bytes:
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b""))


def fish_picture(color: tuple[int, int, int], w: int = 320, h: int = 200) -> bytes:
    """Simple stylised fish on an ocean gradient."""
    cx, cy, rx, ry = 150, h // 2, 90, 48

    def px(x: int, y: int):
        r, g, b = 10 + y // 12, 70 + y // 4, 130 + y // 5  # ocean gradient
        if ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1:  # body
            shade = 1.0 - 0.25 * ((y - cy) / ry)
            r, g, b = (int(c * shade) for c in color)
        elif 240 <= x <= 300 and abs(y - cy) <= (x - 235) * 0.7:  # tail
            r, g, b = (int(c * 0.8) for c in color)
        if (x - 100) ** 2 + (y - (cy - 12)) ** 2 <= 36:  # eye
            r, g, b = (255, 255, 255)
        if (x - 101) ** 2 + (y - (cy - 12)) ** 2 <= 12:
            r, g, b = (10, 10, 10)
        return min(r, 255), min(g, 255), min(b, 255)

    return _png(w, h, px)


def load_demo_data() -> bool:
    """Insert demo users/listings/price history. Returns False if demo data already exists."""
    rng = random.Random(42)
    with db.session() as conn:
        if db.one(conn, "SELECT id FROM users WHERE email = ?", (DEMO_USERS[0][2],)):
            return False
        ids = []
        pw = hash_password(DEMO_PASSWORD)
        for name, phone, email in DEMO_USERS:
            cur = conn.execute(
                "INSERT INTO users (name, phone, email, password_hash, status, is_admin) "
                "VALUES (?,?,?,?, 'approved', 0)", (name, phone, email, pw))
            ids.append(cur.lastrowid)
        # one pending user so the admin approval flow is demo-able
        conn.execute(
            "INSERT INTO users (name, phone, email, password_hash, status, is_admin) VALUES (?,?,?,?, 'pending', 0)",
            ("Anitha Reddy", "9876500009", "anitha@aquacart.demo", pw))

        now = services.utcnow()
        for i, (fish, kg, pieces, price, addr, hours, color, days_ago, note) in enumerate(DEMO_LISTINGS):
            created = now - timedelta(days=days_ago, hours=rng.randint(0, 5))
            catch = now - timedelta(hours=hours)  # relative to now so the demo always looks fresh
            sold = i in (6, 7)
            conn.execute(
                "INSERT INTO listings (seller_id, fish_type, total_kg, pieces, price_per_kg, total_price, address, "
                "note, catch_time, photo_blob, photo_mime, status, buyer_id, sold_at, created_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (ids[i % 3], fish, kg, pieces, price, round(kg * price, 2), addr, note,
                 catch.strftime(services.TS_FMT), fish_picture(color), "image/png",
                 "Sold" if sold else "Available", ids[(i + 1) % 3] if sold else None,
                 created.strftime(services.TS_FMT) if sold else None, created.strftime(services.TS_FMT)))

        # 14 days of gently varying market history for every priced fish
        conn.execute("DELETE FROM price_history")
        for fish_name, base in db.DEFAULT_MARKET_PRICES:
            price = float(base)
            for d in range(14, 0, -1):
                price = max(10.0, price * (1 + rng.uniform(-0.04, 0.045)))
                conn.execute("INSERT INTO price_history (fish_name, price_per_kg, recorded_at) VALUES (?,?,?)",
                             (fish_name, round(price, 2), (now - timedelta(days=d)).strftime(services.TS_FMT)))
            conn.execute("INSERT INTO price_history (fish_name, price_per_kg, recorded_at) VALUES (?,?,?)",
                         (fish_name, float(base), now.strftime(services.TS_FMT)))
    return True
