"""Business logic: auth, listings, market prices, scoring and analytics.

Everything here is UI-free so it can be unit-tested without Streamlit.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from . import config, db
from .security import hash_password, password_issues, valid_email, valid_phone, verify_password

TS_FMT = "%Y-%m-%d %H:%M:%S"


class ServiceError(Exception):
    """User-facing error with a short machine code (used for i18n lookups)."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


def _ts(dt: datetime) -> str:
    return dt.strftime(TS_FMT)


def _parse_ts(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.strptime(value[:19], TS_FMT)
    except ValueError:
        return None


def audit(conn, actor_id: int | None, action: str, detail: str = "") -> None:
    conn.execute("INSERT INTO audit_log (actor_id, action, detail) VALUES (?,?,?)", (actor_id, action, detail))


def _require_admin(conn, user_id: int | None) -> None:
    """Authorise against the database, never against a flag supplied by the UI."""
    row = db.one(conn, "SELECT is_admin, status FROM users WHERE id = ?", (user_id,)) if user_id else None
    if not row or not row["is_admin"] or row["status"] != "approved":
        raise ServiceError("not_admin", "Admin access required.")


def ensure_admin(user_id: int | None) -> None:
    """Public check used by the UI before privileged one-off actions."""
    with db.session() as conn:
        _require_admin(conn, user_id)


# --------------------------------------------------------------------------- users

def public_user(row: dict | None) -> dict | None:
    if not row:
        return None
    return {k: row[k] for k in ("id", "name", "phone", "email", "status")} | {"is_admin": bool(row["is_admin"])}


def register_user(name: str, phone: str, email: str, password: str) -> None:
    name, phone, email = (name or "").strip(), (phone or "").strip(), (email or "").strip().lower()
    if not (name and phone and email and password):
        raise ServiceError("fields_required", "All fields are required.")
    if not valid_email(email):
        raise ServiceError("bad_email", "Enter a valid email address.")
    if not valid_phone(phone):
        raise ServiceError("bad_phone", "Enter a valid phone number.")
    if password_issues(password):
        raise ServiceError("weak_password", "Password must be at least 6 characters.")
    with db.session() as conn:
        if db.one(conn, "SELECT id FROM users WHERE email = ?", (email,)):
            raise ServiceError("email_taken", "An account with this email already exists.")
        cur = conn.execute(
            "INSERT INTO users (name, phone, email, password_hash, status, is_admin) "
            "VALUES (?,?,?,?, 'pending', 0)",
            (name, phone, email, hash_password(password)),
        )
        audit(conn, cur.lastrowid, "register", email)


def _is_locked(conn, email: str) -> bool:
    since = _ts(utcnow() - timedelta(minutes=config.LOCKOUT_MINUTES))
    fails = conn.execute(
        "SELECT COUNT(*) FROM login_attempts WHERE email = ? AND success = 0 AND created_at >= ?",
        (email, since),
    ).fetchone()[0]
    # Only count failures since the last success.
    last_ok = conn.execute(
        "SELECT MAX(created_at) FROM login_attempts WHERE email = ? AND success = 1", (email,)
    ).fetchone()[0]
    if last_ok and last_ok >= since:
        fails = conn.execute(
            "SELECT COUNT(*) FROM login_attempts WHERE email = ? AND success = 0 AND created_at > ?",
            (email, last_ok),
        ).fetchone()[0]
    return fails >= config.MAX_FAILED_LOGINS


def authenticate(email: str, password: str, admin_only: bool = False) -> dict:
    """Return the public user dict or raise ServiceError.

    The attempt is committed *before* any error is raised, otherwise the
    rollback would erase failed-login records and lockout would never trigger.
    """
    email = (email or "").strip().lower()
    if not email or not password:
        raise ServiceError("fields_required", "Email and password are required.")
    error: ServiceError | None = None
    result: dict | None = None
    with db.session() as conn:
        if _is_locked(conn, email):
            error = ServiceError("locked", f"Too many failed attempts. Try again in {config.LOCKOUT_MINUTES} minutes.")
        else:
            user = db.one(conn, "SELECT * FROM users WHERE email = ?", (email,))
            ok = bool(user) and verify_password(password, user["password_hash"])
            if ok and admin_only and not user["is_admin"]:
                ok = False
            conn.execute("INSERT INTO login_attempts (email, success) VALUES (?,?)", (email, 1 if ok else 0))
            if not ok:
                error = ServiceError("bad_credentials", "Invalid email or password.")
            elif user["status"] == "pending":
                error = ServiceError("pending", "Your account is still pending admin approval.")
            elif user["status"] == "rejected":
                error = ServiceError("rejected", "Your account request was rejected by the admin.")
            else:
                audit(conn, user["id"], "login", email)
                result = public_user(user)
    if error:
        raise error
    return result  # type: ignore[return-value]


def get_user(user_id: int) -> dict | None:
    with db.session() as conn:
        return public_user(db.one(conn, "SELECT * FROM users WHERE id = ?", (user_id,)))


def update_profile(user_id: int, name: str, phone: str) -> dict:
    name, phone = (name or "").strip(), (phone or "").strip()
    if not name or not phone:
        raise ServiceError("fields_required", "Name and phone are required.")
    if not valid_phone(phone):
        raise ServiceError("bad_phone", "Enter a valid phone number.")
    with db.session() as conn:
        conn.execute("UPDATE users SET name = ?, phone = ? WHERE id = ?", (name, phone, user_id))
        return public_user(db.one(conn, "SELECT * FROM users WHERE id = ?", (user_id,)))


def change_password(user_id: int, current: str, new: str) -> None:
    with db.session() as conn:
        user = db.one(conn, "SELECT * FROM users WHERE id = ?", (user_id,))
        if not user or not verify_password(current or "", user["password_hash"]):
            raise ServiceError("wrong_password", "Current password is incorrect.")
        if password_issues(new or ""):
            raise ServiceError("weak_password", "New password must be at least 6 characters.")
        conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (hash_password(new), user_id))
        audit(conn, user_id, "change_password")


def list_users(status: str | None = None) -> list[dict]:
    with db.session() as conn:
        if status in ("pending", "approved", "rejected"):
            data = db.rows(conn, "SELECT * FROM users WHERE is_admin = 0 AND status = ? ORDER BY created_at DESC", (status,))
        else:
            data = db.rows(conn, "SELECT * FROM users WHERE is_admin = 0 ORDER BY created_at DESC")
    return [public_user(r) | {"created_at": r["created_at"]} for r in data]


def set_user_status(admin_id: int, user_id: int, status: str) -> None:
    if status not in ("approved", "rejected", "pending"):
        raise ServiceError("bad_status", "Invalid status.")
    with db.session() as conn:
        _require_admin(conn, admin_id)
        conn.execute("UPDATE users SET status = ? WHERE id = ? AND is_admin = 0", (status, user_id))
        audit(conn, admin_id, f"user_{status}", str(user_id))


def delete_user(admin_id: int, user_id: int) -> None:
    with db.session() as conn:
        _require_admin(conn, admin_id)
        conn.execute("DELETE FROM users WHERE id = ? AND is_admin = 0", (user_id,))
        audit(conn, admin_id, "user_delete", str(user_id))


# ------------------------------------------------------------------ market prices

def list_prices() -> list[dict]:
    with db.session() as conn:
        return db.rows(conn, "SELECT * FROM market_prices ORDER BY fish_name COLLATE NOCASE")


def _clean_price(value: Any) -> float:
    try:
        price = float(value)
    except (TypeError, ValueError):
        raise ServiceError("bad_price", "Enter a valid price.")
    if price < 0 or price != price or price == float("inf"):
        raise ServiceError("bad_price", "Enter a valid price.")
    return round(price, 2)


def upsert_price(admin_id: int, fish_name: str, price: Any) -> None:
    """Create or update a market price and append to the price history."""
    fish_name = (fish_name or "").strip()
    if not fish_name:
        raise ServiceError("fields_required", "Enter a fish name.")
    price = _clean_price(price)
    with db.session() as conn:
        _require_admin(conn, admin_id)
        existing = db.one(conn, "SELECT id FROM market_prices WHERE fish_name = ?", (fish_name,))
        if existing:
            conn.execute(
                "UPDATE market_prices SET price_per_kg = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (price, existing["id"]),
            )
        else:
            conn.execute("INSERT INTO market_prices (fish_name, price_per_kg) VALUES (?,?)", (fish_name, price))
        conn.execute("INSERT INTO price_history (fish_name, price_per_kg) VALUES (?,?)", (fish_name, price))
        audit(conn, admin_id, "price_set", f"{fish_name}={price}")


def delete_price(admin_id: int, price_id: int) -> None:
    with db.session() as conn:
        _require_admin(conn, admin_id)
        conn.execute("DELETE FROM market_prices WHERE id = ?", (price_id,))
        audit(conn, admin_id, "price_delete", str(price_id))


def price_history(fish_name: str | None = None) -> list[dict]:
    with db.session() as conn:
        if fish_name:
            return db.rows(
                conn, "SELECT * FROM price_history WHERE fish_name = ? ORDER BY recorded_at", (fish_name,)
            )
        return db.rows(conn, "SELECT * FROM price_history ORDER BY recorded_at")


def price_trends() -> dict[str, float]:
    """Per fish (lower-case name): % change of the latest recorded market price vs the one before it."""
    with db.session() as conn:
        data = db.rows(conn, "SELECT fish_name, price_per_kg FROM price_history ORDER BY recorded_at, id")
    last: dict[str, float] = {}
    out: dict[str, float] = {}
    for r in data:
        key = r["fish_name"].lower()
        if last.get(key):
            out[key] = round((r["price_per_kg"] - last[key]) / last[key] * 100, 1)
        last[key] = r["price_per_kg"]
    return out


def find_market_price(fish_type: str, prices: list[dict] | None = None) -> dict | None:
    """Exact (case-insensitive) match first, then loose substring match."""
    prices = prices if prices is not None else list_prices()
    needle = (fish_type or "").strip().lower()
    if not needle:
        return None
    for p in prices:
        if p["fish_name"].lower() == needle:
            return p
    for p in prices:
        name = p["fish_name"].lower()
        if needle in name or name in needle:
            return p
    return None


# ----------------------------------------------------------------- smart scoring

def deal_rating(price_per_kg: float, market_price: float | None) -> dict:
    """Compare a seller's price to the admin-set market price."""
    if not market_price or market_price <= 0:
        return {"key": "unknown", "pct": None}
    pct = round((price_per_kg - market_price) / market_price * 100, 1)
    if pct <= -10:
        key = "great"
    elif pct <= 10:
        key = "fair"
    elif pct <= 30:
        key = "high"
    else:
        key = "overpriced"
    return {"key": key, "pct": pct}


def freshness(catch_time: str | None, now: datetime | None = None) -> dict:
    """Heuristic freshness score 0-100 from hours since catch (0h=100, ~40h=0)."""
    caught = _parse_ts(catch_time)
    if not caught:
        return {"score": None, "hours": None, "key": "unknown"}
    hours = max(0.0, ((now or utcnow()) - caught).total_seconds() / 3600)
    score = int(max(0, min(100, round(100 - hours * 2.5))))
    if score >= 80:
        key = "very_fresh"
    elif score >= 50:
        key = "fresh"
    elif score >= 25:
        key = "check"
    else:
        key = "stale"
    return {"score": score, "hours": round(hours, 1), "key": key}


def compute_totals(tons: float, weight: float, unit: str, price_per_kg: float) -> tuple[float, float]:
    """Return (total_kg, total_price). Tons and weight are summed; grams convert to kg."""
    kg = max(0.0, tons) * 1000 + (weight / 1000 if unit == "g" else weight)
    return round(kg, 3), round(kg * price_per_kg, 2)


# ------------------------------------------------------------------- listings

_LISTING_SELECT = """
    SELECT l.*, s.name AS seller_name, s.phone AS seller_phone,
           b.name AS buyer_name, b.phone AS buyer_phone
    FROM listings l
    JOIN users s ON s.id = l.seller_id
    LEFT JOIN users b ON b.id = l.buyer_id
"""


def _decorate(listing: dict, prices: list[dict]) -> dict:
    mp = find_market_price(listing["fish_type"], prices)
    listing["market_price"] = mp["price_per_kg"] if mp else None
    listing["deal"] = deal_rating(listing["price_per_kg"], listing["market_price"])
    listing["fresh"] = freshness(listing["catch_time"])
    return listing


def create_listing(seller_id: int, *, fish_type: str, tons: float, weight: float, unit: str, pieces: int,
                   price_per_kg: float, address: str, note: str, hours_since_catch: float | None,
                   photo: bytes | None, photo_mime: str | None) -> int:
    fish_type, address, note = (fish_type or "").strip(), (address or "").strip(), (note or "").strip()[:500]
    if not fish_type or not address:
        raise ServiceError("fields_required", "Please fill all required fields.")
    if not photo:
        raise ServiceError("photo_required", "Please attach a photo.")
    if len(photo) > config.MAX_PHOTO_BYTES:
        raise ServiceError("photo_big", "Photo is too large (max 5 MB).")
    if photo_mime not in ("image/png", "image/jpeg", "image/webp", "image/gif"):
        raise ServiceError("photo_type", "Unsupported image type.")
    if price_per_kg is None or price_per_kg <= 0:
        raise ServiceError("bad_price", "Enter a valid price.")
    total_kg, total_price = compute_totals(tons or 0, weight or 0, unit, price_per_kg)
    if total_kg <= 0:
        raise ServiceError("bad_weight", "Enter tons or weight greater than zero.")
    catch = _ts(utcnow() - timedelta(hours=max(0.0, hours_since_catch))) if hours_since_catch is not None else None
    with db.session() as conn:
        cur = conn.execute(
            "INSERT INTO listings (seller_id, fish_type, total_kg, pieces, price_per_kg, total_price, address, "
            "note, catch_time, photo_blob, photo_mime) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            (seller_id, fish_type, total_kg, int(pieces or 0), price_per_kg, total_price, address, note,
             catch, photo, photo_mime),
        )
        audit(conn, seller_id, "listing_create", str(cur.lastrowid))
        return cur.lastrowid


def get_listings(*, query: str = "", seller_id: int | None = None, only_available: bool = False,
                 sort: str = "newest") -> list[dict]:
    sql, args = _LISTING_SELECT, []
    where = []
    if seller_id is not None:
        where.append("l.seller_id = ?")
        args.append(seller_id)
    if only_available:
        where.append("l.status = 'Available'")
    if query.strip():
        where.append("(LOWER(l.fish_type) LIKE ? OR LOWER(l.address) LIKE ?)")
        like = f"%{query.strip().lower()}%"
        args += [like, like]
    if where:
        sql += " WHERE " + " AND ".join(where)
    order = {"newest": "l.created_at DESC, l.id DESC", "price_low": "l.price_per_kg ASC",
             "price_high": "l.price_per_kg DESC", "quantity": "l.total_kg DESC"}.get(sort, "l.created_at DESC")
    sql += f" ORDER BY {order}"
    with db.session() as conn:
        data = db.rows(conn, sql, tuple(args))
    prices = list_prices()
    return [_decorate(r, prices) for r in data]


def get_listing(listing_id: int) -> dict | None:
    with db.session() as conn:
        row = db.one(conn, _LISTING_SELECT + " WHERE l.id = ?", (listing_id,))
    return _decorate(row, list_prices()) if row else None


def place_order(buyer_id: int, listing_id: int) -> None:
    with db.session() as conn:
        row = db.one(conn, "SELECT * FROM listings WHERE id = ?", (listing_id,))
        if not row:
            raise ServiceError("not_found", "Listing not found.")
        if row["status"] == "Sold":
            raise ServiceError("already_sold", "This listing is already sold.")
        if row["seller_id"] == buyer_id:
            raise ServiceError("own_listing", "You cannot order your own listing.")
        updated = conn.execute(
            "UPDATE listings SET status='Sold', buyer_id=?, sold_at=CURRENT_TIMESTAMP "
            "WHERE id=? AND status='Available'", (buyer_id, listing_id)
        ).rowcount
        if not updated:
            raise ServiceError("already_sold", "This listing is already sold.")
        audit(conn, buyer_id, "order", str(listing_id))


def set_sold(seller_id: int, listing_id: int, sold: bool) -> None:
    with db.session() as conn:
        row = db.one(conn, "SELECT seller_id FROM listings WHERE id = ?", (listing_id,))
        if not row:
            raise ServiceError("not_found", "Listing not found.")
        if row["seller_id"] != seller_id:
            raise ServiceError("not_owner", "You do not own this listing.")
        if sold:
            conn.execute("UPDATE listings SET status='Sold', sold_at=CURRENT_TIMESTAMP WHERE id=?", (listing_id,))
        else:
            conn.execute("UPDATE listings SET status='Available', buyer_id=NULL, sold_at=NULL WHERE id=?", (listing_id,))


def delete_listing(actor_id: int, listing_id: int, is_admin: bool = False) -> None:
    with db.session() as conn:
        row = db.one(conn, "SELECT seller_id FROM listings WHERE id = ?", (listing_id,))
        if not row:
            raise ServiceError("not_found", "Listing not found.")
        if row["seller_id"] != actor_id:
            if not is_admin:
                raise ServiceError("not_owner", "You do not own this listing.")
            _require_admin(conn, actor_id)
        conn.execute("DELETE FROM listings WHERE id = ?", (listing_id,))
        audit(conn, actor_id, "listing_delete", str(listing_id))


# ------------------------------------------------------------------ analytics

def platform_stats() -> dict:
    with db.session() as conn:
        def n(sql: str) -> int:
            return conn.execute(sql).fetchone()[0] or 0
        return {
            "pending_users": n("SELECT COUNT(*) FROM users WHERE status='pending'"),
            "approved_users": n("SELECT COUNT(*) FROM users WHERE status='approved' AND is_admin=0"),
            "rejected_users": n("SELECT COUNT(*) FROM users WHERE status='rejected'"),
            "total_listings": n("SELECT COUNT(*) FROM listings"),
            "available_listings": n("SELECT COUNT(*) FROM listings WHERE status='Available'"),
            "sold_listings": n("SELECT COUNT(*) FROM listings WHERE status='Sold'"),
            "gmv": n("SELECT COALESCE(SUM(total_price),0) FROM listings WHERE status='Sold'"),
            "kg_traded": n("SELECT COALESCE(SUM(total_kg),0) FROM listings WHERE status='Sold'"),
            "kg_listed": n("SELECT COALESCE(SUM(total_kg),0) FROM listings WHERE status='Available'"),
        }


def listings_frame_rows() -> list[dict]:
    """Flat rows (no blobs) for charts and CSV export."""
    with db.session() as conn:
        data = db.rows(
            conn,
            "SELECT l.id, l.fish_type, l.total_kg, l.pieces, l.price_per_kg, l.total_price, l.address, "
            "l.status, l.catch_time, l.created_at, l.sold_at, s.name AS seller FROM listings l "
            "JOIN users s ON s.id = l.seller_id ORDER BY l.created_at",
        )
    prices = list_prices()
    for r in data:
        mp = find_market_price(r["fish_type"], prices)
        r["market_price"] = mp["price_per_kg"] if mp else None
        r["vs_market_pct"] = deal_rating(r["price_per_kg"], r["market_price"])["pct"]
    return data


def audit_rows(limit: int = 200) -> list[dict]:
    with db.session() as conn:
        return db.rows(
            conn,
            "SELECT a.created_at, COALESCE(u.email,'system') AS actor, a.action, a.detail "
            "FROM audit_log a LEFT JOIN users u ON u.id = a.actor_id ORDER BY a.id DESC LIMIT ?",
            (limit,),
        )
