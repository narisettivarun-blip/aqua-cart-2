"""Sign in / register / admin login / safety gate."""
from __future__ import annotations

import streamlit as st

from .. import config, services
from .components import (T, brand_html, language_selector, maybe_speak, show_error, voice_toggle)

WAVES = ('<svg class="ac-waves" viewBox="0 0 600 90" preserveAspectRatio="none" xmlns="http://www.w3.org/2000/svg" width="100%" height="70">'
         '<path d="M0 40 Q75 5 150 40 T300 40 T450 40 T600 40 V90 H0Z" fill="rgba(34,211,238,.20)"/>'
         '<path d="M0 55 Q75 25 150 55 T300 55 T450 55 T600 55 V90 H0Z" fill="rgba(59,130,246,.25)"/></svg>')


def _top_bar() -> None:
    with st.container(key="topbar"):
        c1, c2, c3 = st.columns([4.5, 2.6, 1.8], vertical_alignment="center")
        c1.markdown(brand_html(None), unsafe_allow_html=True)
        language_selector(c2, "lang_auth", collapsed=True)
        voice_toggle(c3, "voice_auth")


def _login(admin_only: bool, key: str) -> None:
    with st.form(key, border=False):
        email = st.text_input(T("email"), key=f"{key}_email", placeholder="name@example.com")
        password = st.text_input(T("password"), type="password", key=f"{key}_pw", placeholder="••••••••")
        if st.form_submit_button(f"{T('sign_in')} →", type="primary", use_container_width=True):
            try:
                st.session_state["user"] = services.authenticate(email, password, admin_only=admin_only)
                st.session_state["safety_ok"] = False
                st.session_state["nav"] = "admin" if st.session_state["user"]["is_admin"] else "home"
                st.rerun()
            except services.ServiceError as exc:
                if exc.code == "pending":
                    st.session_state["show_pending"] = True
                show_error(exc)


def _register() -> None:
    with st.form("register_form", border=False):
        name = st.text_input(T("user_name"), key="reg_name")
        phone = st.text_input(T("phone"), key="reg_phone", placeholder="9876543210")
        email = st.text_input(T("email"), key="reg_email", placeholder="name@example.com")
        password = st.text_input(f'{T("password")} (min 6)', type="password", key="reg_pw")
        if st.form_submit_button(T("create_account"), type="primary", use_container_width=True):
            try:
                services.register_user(name, phone, email, password)
                st.success(T("register_ok"))
                st.session_state["show_pending"] = True
            except services.ServiceError as exc:
                show_error(exc)


def render() -> None:
    """Logged-out screen: hero on the left, forms on the right."""
    _top_bar()
    maybe_speak("welcome", "voice_welcome")
    left, right = st.columns([1.15, 1], gap="large")
    with left:
        feats = "".join(f'<div class="ac-feat"><i>{ico}</i><span>{T(k)}</span></div>'
                        for ico, k in (("🛡️", "feat1"), ("📊", "feat2"), ("🗣️", "feat3")))
        st.markdown(f'<div class="ac-auth-hero"><span class="ac-pill">🐟 {T("app_title")}</span>'
                    f'<h1><span class="ac-grad">{T("banner_title")}</span></h1><p>{T("banner_sub")}</p>{feats}{WAVES}</div>',
                    unsafe_allow_html=True)
    with right:
        with st.container(border=True):
            tab_in, tab_up, tab_admin = st.tabs([f"🔑 {T('sign_in')}", f"✨ {T('create_account')}", f"🛡️ {T('admin_login')}"])
            with tab_in:
                _login(False, "login_form")
            with tab_up:
                _register()
            with tab_admin:
                _login(True, "admin_form")
                if config.using_default_admin_password():
                    st.caption(f"Demo: {config.DEFAULT_ADMIN_EMAIL} / {config.DEFAULT_ADMIN_PASSWORD}")
            if st.session_state.get("show_pending"):
                st.info(f"⏳ {T('pending_title')}")
                maybe_speak("pending", "voice_pending")


def render_safety() -> None:
    """Gate shown once after each login (not for admins)."""
    _top_bar()
    maybe_speak("safety", "voice_safety")
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        with st.container(border=True):
            st.subheader(T("safety_heading"))
            st.write(T("safety_desc"))
            for i in range(1, 5):
                st.markdown(f"- {T(f'safety{i}')}")
            ok, no = st.columns(2)
            if ok.button(f"✅ {T('accept')}", type="primary", use_container_width=True, key="safety_accept"):
                st.session_state["safety_ok"] = True
                st.rerun()
            if no.button(f"✖ {T('decline')}", use_container_width=True, key="safety_decline"):
                logout()


def logout() -> None:
    lang = st.session_state.get("lang", "en")
    voice_on = st.session_state.get("voice_on", False)
    st.session_state.clear()
    st.session_state["lang"] = lang
    st.session_state["voice_on"] = voice_on
    st.rerun()
