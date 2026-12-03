"""Chat assistant (Claude when an API key is configured, smart rules otherwise)."""
from __future__ import annotations

import streamlit as st

from .. import assistant, voice
from .components import T, page_head, lang

SUGGESTIONS = ["What is a fair price for Rohu today?", "How do I check if fish is fresh?",
               "How can I avoid scams when buying?", "How should I price my catch?"]


def _ask(question: str) -> None:
    history = st.session_state.setdefault("chat", [])
    reply, mode = assistant.answer(question, lang(), history)
    history.append({"role": "user", "content": question})
    history.append({"role": "assistant", "content": reply, "mode": mode})
    st.session_state["chat_speak_idx"] = len(history) - 1


def render_assistant() -> None:
    page_head("🤖", T("assistant_heading"))
    st.caption(T("assistant_intro"))
    st.caption("✨ " + (T("assistant_mode_ai") if assistant.ai_available() else T("assistant_mode_rules")))

    history = st.session_state.setdefault("chat", [])
    cols = st.columns(len(SUGGESTIONS))
    for i, (col, text) in enumerate(zip(cols, SUGGESTIONS)):
        if col.button(text, key=f"sugg_{i}", use_container_width=True):
            _ask(text)
            st.rerun()

    for msg in history:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    prompt = st.chat_input(T("assistant_ph"))
    if prompt:
        _ask(prompt)
        st.rerun()

    idx = st.session_state.pop("chat_speak_idx", None)
    if st.session_state.get("voice_on") and idx is not None and history and history[idx]["role"] == "assistant":
        voice.speak(history[idx]["content"], lang(), key=f"chat{idx}:{len(history)}")
    if history and st.button("🧹", key="chat_clear"):
        st.session_state["chat"] = []
        st.rerun()
