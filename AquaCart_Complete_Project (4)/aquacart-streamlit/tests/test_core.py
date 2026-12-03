"""Backend tests - run with:  pytest -q"""
from datetime import timedelta

import pytest

from aquacart import config, db, security, services
from aquacart.services import ServiceError

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64


@pytest.fixture(autouse=True)
def fresh_db(tmp_path, monkeypatch):
    monkeypatch.setenv("AQUACART_DB", str(tmp_path / "test.db"))
    monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    monkeypatch.delenv("ADMIN_EMAIL", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)  # tests must never call the real API
    db.init_db()
    yield


def make_user(email="a@x.com", approve=True, name="Ann", phone="9876543210"):
    services.register_user(name, phone, email, "secret1")
    uid = next(u["id"] for u in services.list_users() if u["email"] == email)
    if approve:
        services.set_user_status(1, uid, "approved")
    return uid


def make_listing(seller, fish="Rohu", price=180.0, hours=1.0):
    return services.create_listing(
        seller, fish_type=fish, tons=0, weight=50, unit="kg", pieces=100, price_per_kg=price,
        address="Hyderabad", note="fresh", hours_since_catch=hours, photo=PNG, photo_mime="image/png",
    )


# ------------------------------------------------------------------ security
def test_password_hash_roundtrip():
    h = security.hash_password("Secret#1")
    assert security.verify_password("Secret#1", h)
    assert not security.verify_password("wrong", h)
    assert not security.verify_password("x", "garbage")


def test_validators():
    assert security.valid_email("a@b.co") and not security.valid_email("nope")
    assert security.valid_phone("+91 98765 43210") and not security.valid_phone("abc")
    assert security.password_strength("Abcd1234!")[0] == 4


# ---------------------------------------------------------------------- auth
def test_admin_seeded_and_can_login():
    user = services.authenticate(config.DEFAULT_ADMIN_EMAIL, config.DEFAULT_ADMIN_PASSWORD, admin_only=True)
    assert user["is_admin"]


def test_new_user_pending_until_approved():
    make_user(approve=False)
    with pytest.raises(ServiceError) as e:
        services.authenticate("a@x.com", "secret1")
    assert e.value.code == "pending"
    uid = next(u["id"] for u in services.list_users("pending"))
    services.set_user_status(1, uid, "approved")
    assert services.authenticate("a@x.com", "secret1")["email"] == "a@x.com"


def test_rejected_user_blocked():
    uid = make_user(approve=False)
    services.set_user_status(1, uid, "rejected")
    with pytest.raises(ServiceError) as e:
        services.authenticate("a@x.com", "secret1")
    assert e.value.code == "rejected"


def test_duplicate_and_validation_errors():
    make_user()
    with pytest.raises(ServiceError) as e:
        services.register_user("B", "9876543210", "a@x.com", "secret1")
    assert e.value.code == "email_taken"
    with pytest.raises(ServiceError) as e:
        services.register_user("B", "9876543210", "bad-email", "secret1")
    assert e.value.code == "bad_email"
    with pytest.raises(ServiceError) as e:
        services.register_user("B", "9876543210", "b@x.com", "123")
    assert e.value.code == "weak_password"


def test_non_admin_cannot_use_admin_login():
    make_user()
    with pytest.raises(ServiceError) as e:
        services.authenticate("a@x.com", "secret1", admin_only=True)
    assert e.value.code == "bad_credentials"


def test_lockout_after_repeated_failures():
    make_user()
    for _ in range(config.MAX_FAILED_LOGINS):
        with pytest.raises(ServiceError):
            services.authenticate("a@x.com", "wrong")
    with pytest.raises(ServiceError) as e:
        services.authenticate("a@x.com", "secret1")  # correct password but locked
    assert e.value.code == "locked"


def test_change_password():
    uid = make_user()
    with pytest.raises(ServiceError):
        services.change_password(uid, "bad", "newpass1")
    services.change_password(uid, "secret1", "newpass1")
    assert services.authenticate("a@x.com", "newpass1")


# ------------------------------------------------------------------- pricing
def test_totals_tons_and_grams():
    assert services.compute_totals(2, 0, "kg", 100) == (2000.0, 200000.0)
    assert services.compute_totals(0, 500, "g", 200) == (0.5, 100.0)
    assert services.compute_totals(1, 50, "kg", 10) == (1050.0, 10500.0)


@pytest.mark.parametrize("price,market,key", [
    (150, 180, "great"), (180, 180, "fair"), (190, 180, "fair"),
    (220, 180, "high"), (300, 180, "overpriced"), (100, None, "unknown"),
])
def test_deal_rating(price, market, key):
    assert services.deal_rating(price, market)["key"] == key


def test_freshness_decay():
    now = services.utcnow()
    ts = lambda h: (now - timedelta(hours=h)).strftime(services.TS_FMT)
    assert services.freshness(ts(1), now)["key"] == "very_fresh"
    assert services.freshness(ts(16), now)["key"] == "fresh"
    assert services.freshness(ts(24), now)["key"] == "check"
    assert services.freshness(ts(48), now) == {"score": 0, "hours": 48.0, "key": "stale"}
    assert services.freshness(None)["key"] == "unknown"


def test_market_price_matching_and_history():
    assert services.find_market_price("rohu")["price_per_kg"] == 180
    assert services.find_market_price("Seer Fish")["fish_name"].startswith("Seer")
    assert services.find_market_price("unicorn fish") is None
    services.upsert_price(1, "Rohu", 200)
    assert services.find_market_price("Rohu")["price_per_kg"] == 200
    assert [h["price_per_kg"] for h in services.price_history("Rohu")] == [180, 200]
    with pytest.raises(ServiceError):
        services.upsert_price(1, "Rohu", -5)


# ------------------------------------------------------------------ listings
def test_listing_lifecycle_and_order():
    seller, buyer = make_user("s@x.com"), make_user("b@x.com", name="Bob")
    lid = make_listing(seller)
    item = services.get_listings()[0]
    assert item["id"] == lid and item["market_price"] == 180 and item["deal"]["key"] == "fair"
    with pytest.raises(ServiceError) as e:
        services.place_order(seller, lid)
    assert e.value.code == "own_listing"
    services.place_order(buyer, lid)
    assert services.get_listing(lid)["buyer_name"] == "Bob"
    with pytest.raises(ServiceError) as e:
        services.place_order(buyer, lid)
    assert e.value.code == "already_sold"
    services.set_sold(seller, lid, False)
    assert services.get_listing(lid)["status"] == "Available"


def test_ownership_enforced():
    a, b = make_user("a@x.com"), make_user("b@x.com")
    lid = make_listing(a)
    with pytest.raises(ServiceError):
        services.set_sold(b, lid, True)
    with pytest.raises(ServiceError):
        services.delete_listing(b, lid)
    services.delete_listing(1, lid, is_admin=True)
    assert services.get_listing(lid) is None


def test_listing_validation():
    uid = make_user()
    base = dict(fish_type="Rohu", tons=0, weight=10, unit="kg", pieces=1, price_per_kg=100, address="x",
                note="", hours_since_catch=1, photo=PNG, photo_mime="image/png")
    for patch, code in [({"photo": None}, "photo_required"), ({"photo_mime": "text/html"}, "photo_type"),
                        ({"price_per_kg": 0}, "bad_price"), ({"weight": 0}, "bad_weight"),
                        ({"fish_type": ""}, "fields_required"),
                        ({"photo": b"0" * (config.MAX_PHOTO_BYTES + 1)}, "photo_big")]:
        with pytest.raises(ServiceError) as e:
            services.create_listing(uid, **{**base, **patch})
        assert e.value.code == code


def test_search_sort_and_stats():
    uid = make_user()
    make_listing(uid, "Rohu", 180)
    make_listing(uid, "Pomfret", 700)
    assert [r["fish_type"] for r in services.get_listings(query="pom")] == ["Pomfret"]
    assert services.get_listings(sort="price_high")[0]["fish_type"] == "Pomfret"
    services.place_order(make_user("b@x.com"), services.get_listings(query="rohu")[0]["id"])
    s = services.platform_stats()
    assert s["total_listings"] == 2 and s["sold_listings"] == 1 and s["gmv"] == 9000.0
    assert len(services.listings_frame_rows()) == 2
    assert services.audit_rows()


# ------------------------------------------------------------ assistant + seed
def test_rule_based_assistant():
    from aquacart import assistant
    prices = services.list_prices()
    reply = assistant.rule_based_answer("What is a fair price for Rohu today?", prices)
    assert "₹180/kg" in reply and "162" in reply and "198" in reply
    assert "vanjaram" not in assistant.rule_based_answer("is the fish fresh?", prices).lower()
    assert "Seer Fish" in assistant.rule_based_answer("price of vanjaram", prices)
    assert "eyes" in assistant.rule_based_answer("how to check freshness", prices)
    assert "OTP" in assistant.rule_based_answer("is advance payment a scam", prices)
    assert "market prices" in assistant.rule_based_answer("hello", prices)
    reply, mode = assistant.answer("price of tuna?", "en")  # no API key in tests -> rules
    assert mode == "rules" and "₹350/kg" in reply


def test_demo_seed_idempotent_and_valid():
    from aquacart import seed
    assert seed.load_demo_data() is True
    assert seed.load_demo_data() is False
    items = services.get_listings()
    assert len(items) == 8 and all(i["photo_blob"][:4] == b"\x89PNG" for i in items)
    assert any(i["status"] == "Sold" for i in items)
    assert len(services.list_users("pending")) == 1
    assert len(services.price_history("Rohu")) == 15
    assert services.authenticate("ravi@aquacart.demo", seed.DEMO_PASSWORD)["name"] == "Ravi Kumar"


def test_i18n_fallback_and_errors():
    from aquacart import i18n
    assert i18n.t("te", "sign_in") != i18n.t("en", "sign_in")
    assert i18n.t("te", "deal_great")  # translated
    assert i18n.t("hi", "kpi_gmv") == i18n.EN["kpi_gmv"]  # falls back to English
    assert i18n.t("en", "price_hint", fish="Rohu", price=180) == "Market price for Rohu: ₹180/kg"
    assert i18n.t("en", "no_such_key") == "no_such_key"
    assert i18n.err("en", "pending") == i18n.EN["err_pending"]
    assert i18n.err("en", "weird_code", "fallback msg") == "fallback msg"


def test_admin_actions_require_real_admin():
    normal = make_user("n@x.com")
    victim = make_user("v@x.com")
    lid = make_listing(victim)
    calls = [
        lambda: services.set_user_status(normal, victim, "rejected"),
        lambda: services.delete_user(normal, victim),
        lambda: services.upsert_price(normal, "Rohu", 1),
        lambda: services.delete_price(normal, 1),
        lambda: services.delete_listing(normal, lid, is_admin=True),  # spoofed flag must not work
    ]
    for call in calls:
        with pytest.raises(ServiceError) as e:
            call()
        assert e.value.code in ("not_admin",)
    assert services.get_listing(lid) is not None
    assert services.find_market_price("Rohu")["price_per_kg"] == 180


def test_formatting_and_image_sniffing():
    from aquacart import fmt, images
    assert fmt.inr(1234567) == "₹12,34,567" and fmt.inr(950) == "₹950" and fmt.inr(1500) == "₹1,500"
    assert fmt.inr(100000) == "₹1,00,000" and fmt.inr(None) == "—" and fmt.inr(-2500) == "-₹2,500"
    assert images.sniff_mime(PNG) == "image/png"
    assert images.sniff_mime(b"\xff\xd8\xff\xe0abc") == "image/jpeg"
    assert images.sniff_mime(b"<html>") is None
    with pytest.raises(ValueError):
        images.compress(b"<script>alert(1)</script>")
    data, mime = images.compress(PNG)  # invalid PNG body -> falls back to passthrough, never crashes
    assert mime in ("image/png", "image/jpeg") and data


def test_price_trends():
    services.upsert_price(1, "Rohu", 198)   # 180 -> 198 = +10%
    services.upsert_price(1, "Tuna", 315)   # 350 -> 315 = -10%
    tr = services.price_trends()
    assert tr["rohu"] == 10.0 and tr["tuna"] == -10.0 and "catla" not in tr
