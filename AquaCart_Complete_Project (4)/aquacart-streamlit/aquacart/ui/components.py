"""Shared UI helpers and HTML builders."""
from __future__ import annotations

import base64
import html

import streamlit as st

from .. import i18n, services, voice
from ..fmt import inr


def lang() -> str:
    return st.session_state.get("lang", "en")


def T(key: str, **fmt) -> str:
    return i18n.t(lang(), key, **fmt)


def show_error(exc) -> None:
    st.error(i18n.err(lang(), getattr(exc, "code", ""), getattr(exc, "message", str(exc))))


def maybe_speak(key: str, text_key: str) -> None:
    """Read a screen aloud when the voice guide is on."""
    if st.session_state.get("voice_on"):
        voice.speak(T(text_key), lang(), key=f"{key}:{lang()}")


def photo_uri(blob: bytes | None, mime: str | None) -> str:
    if not blob:
        return ""
    return f"data:{mime or 'image/jpeg'};base64,{base64.b64encode(blob).decode()}"


# ------------------------------------------------------------------ small HTML pieces

def badge(text: str, kind: str) -> str:
    return f'<span class="ac-badge ac-{kind}">{html.escape(text)}</span>'


def deal_badge(deal: dict) -> str:
    text = T(f"deal_{deal['key']}")
    if deal["pct"] is not None:
        text += f" ({deal['pct']:+.0f}%)"
    return badge(text, deal["key"] if deal["key"] in ("great", "fair", "high", "overpriced") else "unknown")


def freshness_html(fresh: dict) -> str:
    if fresh["score"] is None:
        return badge(T("fresh_unknown"), "unknown")
    color = ("#22c55e" if fresh["score"] >= 80 else "#38bdf8" if fresh["score"] >= 50
             else "#f59e0b" if fresh["score"] >= 25 else "#ef4444")
    return (f'<div class="ac-muted">{html.escape(T("freshness"))}: <b>{fresh["score"]}/100</b> '
            f'· {html.escape(T("fresh_" + fresh["key"]))} · {fresh["hours"]:g}h</div>'
            f'<div class="ac-bar"><span style="width:{fresh["score"]}%;background:{color}"></span></div>')


def page_head(icon: str, title: str) -> None:
    st.markdown(f'<div class="ac-pagehead"><div class="ac-ico">{icon}</div><h2>{html.escape(title)}</h2></div>',
                unsafe_allow_html=True)


def section(title: str) -> None:
    st.markdown(f'<div class="ac-section">{html.escape(title)}</div>', unsafe_allow_html=True)


def empty_state(icon: str, text: str) -> None:
    st.markdown(f'<div class="ac-empty"><i>{icon}</i>{html.escape(text)}</div>', unsafe_allow_html=True)


def brand_html(user: dict | None) -> str:
    chip = ""
    if user:
        initial = html.escape((user["name"] or "?").strip()[:1].upper())
        chip = f'<div class="ac-user"><div class="ac-avatar">{initial}</div><span>{html.escape(user["name"])}</span></div>'
    return (f'<div class="ac-brand"><div class="ac-logo">🐟</div>'
            f'<div><b>{html.escape(T("app_title"))}</b><small>{html.escape(T("tagline"))}</small></div>{chip}</div>')


def banner(stats: dict) -> None:
    cells = [(stats["available_listings"], T("live_now")), (stats["sold_listings"], T("kpi_sold")),
             (f'{stats["kg_listed"]:,.0f}', T("kpi_kg_listed"))]
    stat_html = "".join(f'<div class="ac-stat"><b>{v}</b><span>{html.escape(str(l))}</span></div>' for v, l in cells)
    st.markdown(f'<div class="ac-banner"><div><h2>{html.escape(T("banner_title"))}</h2>'
                f'<p>{html.escape(T("banner_sub"))}</p></div><div class="ac-stats">{stat_html}</div></div>',
                unsafe_allow_html=True)


def market_ticker(prices: list[dict]) -> None:
    """Auto-scrolling price strip with ▲/▼ change versus the previous recorded price."""
    if not prices:
        st.info(T("no_market"))
        return
    trends = services.price_trends()
    items = []
    for p in prices:
        tr = trends.get(p["fish_name"].lower())
        arrow = ""
        if tr:
            arrow = f' <span class="{"up" if tr > 0 else "down"}">{"▲" if tr > 0 else "▼"} {abs(tr):.1f}%</span>'
        items.append(f'<span class="ac-tick">{html.escape(p["fish_name"])} <b>{inr(p["price_per_kg"])}</b>/kg{arrow}</span>')
    track = "".join(items)
    st.markdown(f'<div class="ac-marquee" title="{html.escape(T("market_note"))}"><div class="ac-track">{track}{track}</div></div>',
                unsafe_allow_html=True)


def listing_card_html(item: dict, with_photo: bool = True) -> str:
    sold = item["status"] == "Sold"
    img = photo_uri(item.get("photo_blob"), item.get("photo_mime"))
    photo = ""
    if with_photo:
        ribbon = f'<div class="ac-ribbon">{html.escape(T("sold_badge"))}</div>' if sold else ""
        photo = (f'<div class="ac-imgwrap"><img class="ac-photo" src="{img}" alt="{html.escape(item["fish_type"])}"/>'
                 f'<div class="ac-over">{deal_badge(item["deal"])}</div>{ribbon}</div>')
    top_badge = "" if with_photo else deal_badge(item["deal"])
    market = (f'<span>📊 {html.escape(T("market_price"))} {inr(item["market_price"])}/kg</span>'
              if item.get("market_price") else "")
    return (f'{photo}<div class="ac-title">{html.escape(item["fish_type"])} {top_badge}</div>'
            f'<div class="ac-price">{inr(item["price_per_kg"])}<span class="ac-unit"> /kg</span></div>'
            f'<div class="ac-meta"><span>📦 {item["total_kg"]:g} kg</span><span>📍 {html.escape(item["address"])}</span>{market}</div>'
            f'{freshness_html(item["fresh"])}')


# ------------------------------------------------------------------ top-bar widgets

def language_selector(where, key: str, collapsed: bool = False) -> None:
    from ..config import LANGUAGES

    codes = list(LANGUAGES)
    choice = where.selectbox(T("language"), codes, index=codes.index(lang()), format_func=lambda c: LANGUAGES[c],
                             key=key, label_visibility="collapsed" if collapsed else "visible")
    if choice != lang():
        st.session_state["lang"] = choice
        st.rerun()


def voice_toggle(where, key: str) -> None:
    """Voice-guide switch. The widget key is separate from the persisted flag because Streamlit
    discards a widget's state whenever it is not rendered (e.g. on the safety screen)."""
    st.session_state["voice_on"] = where.toggle(
        T("voice_short"), value=st.session_state.get("voice_on", False), key=key,
        help=T("voice_guide"))
