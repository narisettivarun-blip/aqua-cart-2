"""Home (browse + detail), Sell, My Ads."""
from __future__ import annotations

import streamlit as st

from .. import images, services, voice
from ..fmt import inr
from .components import (T, banner, deal_badge, empty_state, freshness_html, lang, listing_card_html,
                         market_ticker, maybe_speak, page_head, photo_uri, section, show_error)

GRID_COLS = 3


def _best_deals(items: list[dict], n: int = 3) -> list[dict]:
    """Smart picks: available, priced below market, and not stale."""
    ok = [i for i in items if i["status"] == "Available" and i["deal"]["pct"] is not None
          and i["deal"]["pct"] <= 5 and (i["fresh"]["score"] is None or i["fresh"]["score"] >= 50)]
    return sorted(ok, key=lambda i: i["deal"]["pct"])[:n]


def _grid(items: list[dict], user: dict, key_prefix: str) -> None:
    for start in range(0, len(items), GRID_COLS):
        cols = st.columns(GRID_COLS)
        for col, item in zip(cols, items[start:start + GRID_COLS]):
            with col, st.container(border=True):
                st.markdown(listing_card_html(item), unsafe_allow_html=True)
                if st.button(f"🔎 {T('view_details')}", key=f"{key_prefix}_view_{item['id']}", use_container_width=True):
                    st.session_state["detail_id"] = item["id"]
                    st.rerun()


# ----------------------------------------------------------------------- Home

def render_home(user: dict) -> None:
    if st.session_state.get("detail_id"):
        return _render_detail(user, st.session_state["detail_id"])

    maybe_speak("home", "voice_home")
    banner(services.platform_stats())
    market_ticker(services.list_prices())

    search_label = T("search_ph")
    c1, c2, c3, c4 = st.columns([5, 1.4, 2.4, 2], vertical_alignment="center")
    query = c1.text_input(search_label, key="home_query", label_visibility="collapsed", placeholder=search_label)
    with c2:
        voice.voice_input(lang(), search_label, "🎙️")
    sort_opts = ["newest", "price_low", "price_high", "quantity"]
    sort = c3.selectbox(T("sort_by"), sort_opts, format_func=lambda k: "↕ " + T(f"sort_{k}"), key="home_sort",
                        label_visibility="collapsed")
    only_av = c4.checkbox(T("only_available"), key="home_only_av", value=False)

    items = services.get_listings(query=query, only_available=only_av, sort=sort)
    if not items:
        empty_state("🔍" if query else "🐟", T("no_results") if query else T("no_listings"))
        return

    if not query:
        picks = _best_deals(items)
        if picks:
            section(f"🔥 {T('best_deals')}")
            _grid(picks, user, "pick")
            section(f"🐟 {T('all_listings')}")
    _grid(items, user, "all")


def _render_detail(user: dict, listing_id: int) -> None:
    item = services.get_listing(listing_id)
    if st.button(T("back"), key="detail_back"):
        st.session_state["detail_id"] = None
        st.rerun()
    if not item:
        st.error(T("err_not_found"))
        return

    left, right = st.columns([3, 2])
    with left:
        img = photo_uri(item["photo_blob"], item["photo_mime"])
        st.markdown(f'<img class="ac-detail-photo" src="{img}"/>', unsafe_allow_html=True)
    with right:
        sold = item["status"] == "Sold"
        st.subheader(f"{item['fish_type']} {'· ' + T('sold_badge') if sold else ''}")
        st.markdown(f'<div class="ac-bigprice">{inr(item["price_per_kg"])} /kg</div>', unsafe_allow_html=True)
        st.markdown(deal_badge(item["deal"]) + freshness_html(item["fresh"]), unsafe_allow_html=True)
        if item["market_price"]:
            st.caption(f"{T('market_price')}: {inr(item['market_price'])}/kg")
        st.markdown(f"**{T('fish_info')}**")
        st.write(f"📦 {T('total_weight')}: **{item['total_kg']:g} kg**")
        st.write(f"🧮 {T('pieces')}: **{item['pieces']}**")
        st.write(f"💰 {T('total_price')}: **{inr(item['total_price'])}**")
        st.write(f"📍 {T('address')}: {item['address']}")
        if item["note"]:
            st.info(f"📝 {item['note']}")

    with st.container(border=True):
        st.markdown(f"**{T('seller_contact')}**")
        st.write(f"👤 {item['seller_name']}  ·  📞 {item['seller_phone']}")
        if sold and item["buyer_name"] and (user["id"] in (item["seller_id"], item["buyer_id"]) or user["is_admin"]):
            st.write(f"🛒 {T('buyer')}: {item['buyer_name']} · {item['buyer_phone']}")

    if not sold and item["seller_id"] != user["id"]:
        if st.button(f"🛒 {T('place_order')}", type="primary", key="detail_order"):
            try:
                services.place_order(user["id"], listing_id)
                st.session_state["flash"] = T("order_ok")
                st.rerun()
            except services.ServiceError as exc:
                show_error(exc)


# ----------------------------------------------------------------------- Sell

def render_sell(user: dict) -> None:
    page_head("💰", T("sell_heading"))
    n = st.session_state.setdefault("sell_nonce", 0)  # bump to reset the form after a successful post
    k = lambda name: f"sell_{name}_{n}"

    tab_up, tab_cam = st.tabs([f"📁 {T('upload_photo')}", f"📷 {T('take_photo')}"])
    with tab_up:
        up = st.file_uploader(T("fish_photo"), type=["png", "jpg", "jpeg", "webp"], key=k("file"))
    with tab_cam:
        cam = st.camera_input(T("take_photo"), key=k("cam"))
    photo = cam or up

    fish_label = T("fish_type")
    c1, c2 = st.columns([4, 1])
    fish = c1.text_input(fish_label, key=k("fish"))
    with c2:
        st.write("")
        voice.voice_input(lang(), fish_label, "🎙️")

    c1, c2, c3, c4 = st.columns(4)
    tons = c1.number_input(T("tons"), min_value=0.0, value=0.0, step=0.1, key=k("tons"))
    weight = c2.number_input(T("weight"), min_value=0.0, value=0.0, step=1.0, key=k("weight"))
    unit = c3.selectbox(T("unit"), ["kg", "g"], key=k("unit"))
    pieces = c4.number_input(T("pieces"), min_value=0, value=0, step=1, key=k("pieces"))

    c1, c2 = st.columns(2)
    price = c1.number_input(T("price_kg"), min_value=0.0, value=0.0, step=5.0, key=k("price"))
    hours = c2.number_input(T("hours_since_catch"), min_value=0.0, max_value=240.0, value=2.0, step=0.5, key=k("hours"))

    # Live smart hints
    total_kg, total_price = services.compute_totals(tons, weight, unit, price)
    market = services.find_market_price(fish)
    h1, h2, h3 = st.columns(3)
    h1.metric(T("total_weight"), f"{total_kg:g} kg")
    h2.metric(T("total_price"), inr(total_price))
    if market and price > 0:
        h3.markdown(deal_badge(services.deal_rating(price, market["price_per_kg"])), unsafe_allow_html=True)
    if market:
        st.caption("💡 " + T("price_hint", fish=market["fish_name"], price=f"{market['price_per_kg']:g}"))

    address = st.text_input(T("address"), key=k("addr"))
    note = st.text_area(T("note"), max_chars=500, key=k("note"))

    if st.button(f"✅ {T('submit_listing')}", type="primary", key=k("submit")):
        try:
            blob = photo.getvalue() if photo else None
            mime = None
            if blob:
                blob, mime = images.compress(blob)
            services.create_listing(
                user["id"], fish_type=fish, tons=tons, weight=weight, unit=unit, pieces=pieces,
                price_per_kg=price, address=address, note=note, hours_since_catch=hours,
                photo=blob, photo_mime=mime)
            st.session_state["sell_nonce"] = n + 1
            st.session_state["flash"] = T("listing_posted")
            st.rerun()
        except ValueError:
            st.error(T("err_photo_type"))
        except services.ServiceError as exc:
            show_error(exc)


# ---------------------------------------------------------------------- My Ads

def render_my_ads(user: dict) -> None:
    page_head("📋", T("nav_myads"))
    items = services.get_listings(seller_id=user["id"])
    if not items:
        empty_state("📋", T("no_myads"))
        return
    for item in items:
        with st.container(border=True):
            c1, c2 = st.columns([1, 3])
            c1.markdown(f'<img class="ac-photo" src="{photo_uri(item["photo_blob"], item["photo_mime"])}"/>',
                        unsafe_allow_html=True)
            with c2:
                st.markdown(listing_card_html(item, with_photo=False), unsafe_allow_html=True)
                if item["note"]:
                    st.caption(f"📝 {item['note']}")
                if item["status"] == "Sold" and item["buyer_name"]:
                    st.write(f"🛒 {T('buyer')}: **{item['buyer_name']}** · {item['buyer_phone']}")
                b1, b2, _ = st.columns([1, 1, 2])
                try:
                    if item["status"] == "Available":
                        if b1.button(f"✔ {T('mark_sold')}", key=f"sold_{item['id']}"):
                            services.set_sold(user["id"], item["id"], True)
                            st.rerun()
                    elif b1.button(f"↩ {T('mark_unsold')}", key=f"unsold_{item['id']}"):
                        services.set_sold(user["id"], item["id"], False)
                        st.rerun()
                    if b2.button(f"🗑 {T('delete')}", key=f"del_{item['id']}"):
                        services.delete_listing(user["id"], item["id"])
                        st.rerun()
                except services.ServiceError as exc:
                    show_error(exc)
