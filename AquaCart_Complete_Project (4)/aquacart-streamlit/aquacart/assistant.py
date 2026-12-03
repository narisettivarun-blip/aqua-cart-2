"""AI assistant.

Mode 1 (full AI):   set ANTHROPIC_API_KEY (Streamlit secret or env var) and `pip install anthropic`.
Mode 2 (no key):    deterministic "smart rules" that still use live market prices from the database,
                    so the demo works offline and never fails on stage.
"""
from __future__ import annotations

from . import config, services

LANG_NAMES = {"en": "English", "te": "Telugu", "hi": "Hindi"}
DEFAULT_MODEL = "claude-sonnet-5-5"

SYSTEM_PROMPT = """You are the Aqua Cart assistant, helping Indian fish buyers and sellers (fishermen, \
small traders, households). Be practical, short (under 150 words) and friendly.
Rules:
- Reply in {language}.
- Use ONLY the market prices and listings given below for price facts; if a fish is not listed, say so.
- Prices are Rs per kg and are set by the platform admin as a reference, not a guarantee.
- For freshness advice mention: clear bulging eyes, bright red gills, firm elastic flesh, mild sea smell.
- Always encourage safe dealing: inspect before paying, meet in public places, never share OTPs or bank PINs.
- Never invent sellers, phone numbers or prices.

MARKET PRICES:
{prices}

CURRENT AVAILABLE LISTINGS (top 15):
{listings}
"""


def ai_available() -> bool:
    if not config.get_setting("ANTHROPIC_API_KEY"):
        return False
    try:
        import anthropic  # noqa: F401
    except ImportError:
        return False
    return True


def _context() -> tuple[str, str]:
    prices = services.list_prices()
    price_txt = "\n".join(f"- {p['fish_name']}: Rs {p['price_per_kg']:g}/kg" for p in prices) or "(none)"
    items = services.get_listings(only_available=True)[:15]
    list_txt = "\n".join(
        f"- #{i['id']} {i['fish_type']}: {i['total_kg']:g} kg at Rs {i['price_per_kg']:g}/kg, "
        f"{i['address']}, freshness {i['fresh']['score'] if i['fresh']['score'] is not None else 'unknown'}"
        for i in items
    ) or "(none)"
    return price_txt, list_txt


_STOPWORDS = {"fish", "fresh", "water", "sea"}


def _mentions(question_lower: str, fish_name: str) -> bool:
    """True if the question names this fish (full name, or a distinctive word of it like 'vanjaram')."""
    name = fish_name.lower()
    if name in question_lower:
        return True
    words = [w for w in name.replace("(", " ").replace(")", " ").split() if len(w) > 3 and w not in _STOPWORDS]
    return any(w in question_lower for w in words)


def rule_based_answer(question: str, prices: list[dict]) -> str:
    """Offline fallback. Pure function so it can be unit-tested."""
    q = (question or "").lower()
    hit = next((p for p in prices if _mentions(q, p["fish_name"])), None)
    parts: list[str] = []
    if hit:
        base = hit["price_per_kg"]
        parts.append(
            f"Today's reference market price for {hit['fish_name']} is ₹{base:g}/kg. "
            f"A fair listing price is roughly ₹{base * 0.9:.0f}–₹{base * 1.1:.0f}/kg; "
            f"below ₹{base * 0.9:.0f} is a great deal, above ₹{base * 1.3:.0f} looks overpriced."
        )
    if any(w in q for w in ("fresh", "quality", "stale", "smell", "check")):
        parts.append("Freshness check: bright, clear, bulging eyes; bright red (not brown) gills; firm flesh that "
                     "springs back when pressed; mild sea smell, not sour or ammonia-like.")
    if any(w in q for w in ("scam", "safe", "advance", "otp", "trust", "fraud", "pay")):
        parts.append("Stay safe: never pay in advance without inspecting the fish, meet in a public place, "
                     "and never share OTPs or bank details with anyone.")
    if any(w in q for w in ("sell", "charge", "list", "post")) and not hit:
        parts.append("To price your catch: check the market price board on Home, price within ±10% of it, "
                     "add a clear photo, and enter how many hours ago it was caught so buyers see a freshness score.")
    if not parts:
        names = ", ".join(p["fish_name"] for p in prices[:5])
        parts.append("I can help with market prices, freshness checks, safe buying and how to price your catch. "
                     f"Try asking about a fish, for example: {names}.")
    return "\n\n".join(parts)


def answer(question: str, lang: str = "en", history: list[dict] | None = None) -> tuple[str, str]:
    """Return (reply, mode) where mode is 'ai' or 'rules'. Never raises: falls back to rules on any failure."""
    prices = services.list_prices()
    if ai_available():
        try:
            import anthropic

            price_txt, list_txt = _context()
            client = anthropic.Anthropic(api_key=config.get_setting("ANTHROPIC_API_KEY"))
            msgs = [m for m in (history or []) if m["role"] in ("user", "assistant")][-8:]
            msgs.append({"role": "user", "content": question})
            resp = client.messages.create(
                model=config.get_setting("ANTHROPIC_MODEL", DEFAULT_MODEL),
                max_tokens=500,
                system=SYSTEM_PROMPT.format(language=LANG_NAMES.get(lang, "English"), prices=price_txt, listings=list_txt),
                messages=msgs,
            )
            text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text").strip()
            if text:
                return text, "ai"
        except Exception:
            pass  # network / quota / key problems -> degrade gracefully
    return rule_based_answer(question, prices), "rules"
