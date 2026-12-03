"""Account, privacy, support."""
from __future__ import annotations

import streamlit as st

from .. import config, security, services
from .auth_view import logout
from .components import T, page_head, show_error


def render_account(user: dict) -> None:
    page_head("👤", T("account_heading"))
    with st.container(border=True):
        st.subheader(T("profile"))
        with st.form("profile_form"):
            name = st.text_input(T("user_name"), value=user["name"], key="prof_name")
            phone = st.text_input(T("phone"), value=user["phone"], key="prof_phone")
            if st.form_submit_button(T("save_profile"), type="primary"):
                try:
                    st.session_state["user"] = services.update_profile(user["id"], name, phone)
                    st.session_state["flash"] = T("profile_saved")
                    st.rerun()
                except services.ServiceError as exc:
                    show_error(exc)

    with st.container(border=True):
        st.subheader(f"🔐 {T('change_password')}")
        cur = st.text_input(T("current_password"), type="password", key="pw_cur")
        new = st.text_input(T("new_password"), type="password", key="pw_new")
        if new:
            score, label = security.password_strength(new)
            st.progress((score + 1) / 5, text=label)
        if st.button(T("change_password"), key="pw_btn", type="primary"):
            try:
                services.change_password(user["id"], cur, new)
                st.success(T("password_updated"))
            except services.ServiceError as exc:
                show_error(exc)

    with st.expander(f"🔒 {T('privacy')}"):
        st.write(f"**{T('user_name')}:** {user['name']}")
        st.write(f"**{T('phone')}:** {user['phone']}")
        st.write(f"**{T('email')}:** {user['email']}")

    with st.container(border=True):
        st.subheader(T("support_heading"))
        st.write(T("support_text"))
        st.write(f"📧 **{T('email_lbl')}** {config.SUPPORT_EMAIL}")
        st.write(f"📞 **{T('helpline')}** {config.SUPPORT_PHONE}")

    if st.button(f"🚪 {T('logout')}", key="logout_btn"):
        logout()
