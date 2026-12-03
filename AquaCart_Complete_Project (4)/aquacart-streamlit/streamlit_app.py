"""Aqua Cart - Streamlit entrypoint.

Run locally:   streamlit run streamlit_app.py
Deploy:        push to GitHub -> https://share.streamlit.io -> pick this repo, main file = streamlit_app.py
"""
import streamlit as st

# set_page_config must be the first Streamlit command
st.set_page_config(page_title="Aqua Cart", page_icon="🐟", layout="wide", initial_sidebar_state="collapsed")

from aquacart import __version__, config, db, services  # noqa: E402
from aquacart.ui import styles  # noqa: E402
from aquacart.ui.account_view import render_account  # noqa: E402
from aquacart.ui.admin_view import render_admin  # noqa: E402
from aquacart.ui.assistant_view import render_assistant  # noqa: E402
from aquacart.ui.auth_view import logout, render, render_safety  # noqa: E402
from aquacart.ui.components import T, brand_html, language_selector, voice_toggle  # noqa: E402
from aquacart.ui.insights_view import render_insights  # noqa: E402
from aquacart.ui.market_view import render_home, render_my_ads, render_sell  # noqa: E402


@st.cache_resource(show_spinner=False)
def boot() -> bool:
    """Create the database, admin account and sample prices once per server process."""
    db.init_db()
    return True


NAV_ICONS = {"home": "🏠", "sell": "💰", "myads": "📋", "insights": "📈", "assistant": "🤖", "account": "👤", "admin": "🛡️"}


def top_bar(user: dict) -> str:
    """Sticky brand bar (language, voice, logout) with pill navigation underneath."""
    pages = ["home", "sell", "myads", "insights", "assistant", "account"] + (["admin"] if user["is_admin"] else [])
    if st.session_state.get("nav") not in pages:
        st.session_state["nav"] = pages[0]
    with st.container(key="topbar"):
        c1, c2, c3, c4 = st.columns([4.5, 2.6, 1.8, 0.8], vertical_alignment="center")
        c1.markdown(brand_html(user), unsafe_allow_html=True)
        language_selector(c2, "lang_top", collapsed=True)
        voice_toggle(c3, "voice_top")
        if c4.button("🚪", key="logout_top", help=T("logout"), use_container_width=True):
            logout()
        page = st.radio("nav", pages, key="nav", horizontal=True, label_visibility="collapsed",
                        format_func=lambda p: f"{NAV_ICONS[p]} {T(f'nav_{p}')}")
    return page


def main() -> None:
    boot()
    st.session_state.setdefault("lang", "en")
    st.session_state.setdefault("voice_on", False)
    styles.inject()

    user = st.session_state.get("user")
    if user:  # re-validate every run: an admin may have rejected/deleted this account meanwhile
        fresh = services.get_user(user["id"])
        if not fresh or fresh["status"] != "approved":
            logout()
        st.session_state["user"] = user = fresh

    if not user:
        render()
        return
    if not user["is_admin"] and not st.session_state.get("safety_ok"):
        render_safety()
        return

    page = top_bar(user)
    if st.session_state.get("_last_page") != page:  # leaving a page closes any open listing detail
        st.session_state["detail_id"] = None
        st.session_state["_last_page"] = page
    if flash := st.session_state.pop("flash", None):
        st.toast(flash, icon="✅")

    if page == "home":
        render_home(user)
    elif page == "sell":
        render_sell(user)
    elif page == "myads":
        render_my_ads(user)
    elif page == "insights":
        render_insights()
    elif page == "assistant":
        render_assistant()
    elif page == "account":
        render_account(user)
    elif page == "admin":
        render_admin(user)

    if user["is_admin"] and config.using_default_admin_password():
        st.warning(T("default_pw_warning"))
    st.markdown(f'<div class="ac-footer">🐟 Aqua Cart v{__version__} · Streamlit</div>', unsafe_allow_html=True)


main()
