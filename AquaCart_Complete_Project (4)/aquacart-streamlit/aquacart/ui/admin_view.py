"""Admin panel: approvals, moderation, market prices, audit log, tools."""
from __future__ import annotations

import csv
import io

import streamlit as st

from .. import config, seed, services
from ..fmt import inr
from .components import T, page_head, show_error


def _guard(fn, *args) -> None:
    try:
        fn(*args)
        st.rerun()
    except services.ServiceError as exc:
        show_error(exc)


def _users_tab(admin: dict, status: str) -> None:
    users = services.list_users(status)
    if not users:
        st.info(T("no_users"))
        return
    for u in users:
        with st.container(border=True):
            c1, c2, c3, c4 = st.columns([4, 1, 1, 1])
            c1.markdown(f"**{u['name']}**  \n{u['email']} · {u['phone']}  \n"
                        f"<span class='ac-muted'>{u['created_at']}</span>", unsafe_allow_html=True)
            if status != "approved" and c2.button(f"✔ {T('approve')}", key=f"ap_{u['id']}", type="primary"):
                _guard(services.set_user_status, admin["id"], u["id"], "approved")
            if status != "rejected" and c3.button(f"✖ {T('reject')}", key=f"rj_{u['id']}"):
                _guard(services.set_user_status, admin["id"], u["id"], "rejected")
            if c4.button("🗑", key=f"du_{u['id']}"):
                _guard(services.delete_user, admin["id"], u["id"])


def _listings_tab(admin: dict) -> None:
    items = services.get_listings()
    if not items:
        st.info(T("no_listings"))
        return
    for i in items:
        with st.container(border=True):
            c1, c2 = st.columns([6, 1])
            c1.markdown(f"**#{i['id']} {i['fish_type']}** · {i['total_kg']:g} kg · {inr(i['price_per_kg'])}/kg · "
                        f"{i['status']}  \n{T('seller_contact')}: {i['seller_name']} ({i['seller_phone']})")
            if c2.button("🗑", key=f"al_{i['id']}"):
                _guard(services.delete_listing, admin["id"], i["id"], True)


def _prices_tab(admin: dict) -> None:
    with st.form("price_form", clear_on_submit=True):
        c1, c2 = st.columns([3, 2])
        name = c1.text_input(T("fish_name"), key="pf_name")
        price = c2.number_input(T("price_kg"), min_value=0.0, value=0.0, step=5.0, key="pf_price")
        if st.form_submit_button(T("save_price"), type="primary"):
            try:
                services.upsert_price(admin["id"], name, price)
                st.session_state["flash"] = T("price_saved")
                st.rerun()
            except services.ServiceError as exc:
                show_error(exc)
    for p in services.list_prices():
        c1, c2, c3 = st.columns([3, 2, 1])
        c1.write(f"**{p['fish_name']}**")
        c2.write(f"{inr(p['price_per_kg'])}/kg  ·  {p['updated_at'][:10]}")
        if c3.button("🗑", key=f"dp_{p['id']}"):
            _guard(services.delete_price, admin["id"], p["id"])


def _tools_tab(admin: dict) -> None:
    rows = services.listings_frame_rows()
    buf = io.StringIO()
    if rows:
        writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    st.download_button(f"⬇ {T('export_csv')}", buf.getvalue().encode("utf-8-sig"), "aquacart_listings.csv",
                       "text/csv", disabled=not rows, key="dl_csv")
    path = config.db_path()
    if path.exists():
        st.download_button(f"💾 {T('backup_db')}", path.read_bytes(), "aquacart_backup.db",
                           "application/octet-stream", key="dl_db")
    if st.button(f"🧪 {T('load_demo')}", key="demo_btn"):
        # demo loader is only reachable from this admin-only screen; re-verify anyway
        services.ensure_admin(admin["id"])
        st.session_state["flash"] = T("demo_loaded") if seed.load_demo_data() else T("demo_exists")
        st.rerun()
    if config.using_default_admin_password():
        st.warning(T("default_pw_warning"))


def render_admin(admin: dict) -> None:
    if not admin.get("is_admin"):
        st.error(T("err_not_admin"))
        return
    page_head("🛡️", T("nav_admin"))
    s = services.platform_stats()
    k = st.columns(6)
    for col, (label, val) in zip(k, [(T("pending_approvals"), s["pending_users"]), (T("approved_users"), s["approved_users"]),
                                     (T("rejected_users"), s["rejected_users"]), (T("kpi_listings"), s["total_listings"]),
                                     (T("kpi_sold"), s["sold_listings"]), (T("kpi_gmv"), inr(s["gmv"]))]):
        col.metric(label, val)
    tabs = st.tabs([f"⏳ {T('pending_approvals')}", f"✅ {T('approved_users')}", f"✖ {T('rejected_users')}",
                    f"🐟 {T('all_listings')}", f"📊 {T('market_prices')}", f"🧾 {T('audit_log')}", f"🧰 {T('tools')}"])
    with tabs[0]:
        _users_tab(admin, "pending")
    with tabs[1]:
        _users_tab(admin, "approved")
    with tabs[2]:
        _users_tab(admin, "rejected")
    with tabs[3]:
        _listings_tab(admin)
    with tabs[4]:
        _prices_tab(admin)
    with tabs[5]:
        st.dataframe(services.audit_rows(), use_container_width=True, hide_index=True)
    with tabs[6]:
        _tools_tab(admin)
