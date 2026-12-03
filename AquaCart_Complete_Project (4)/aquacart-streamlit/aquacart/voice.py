"""Browser voice features via the Web Speech API (no server-side audio, no extra dependencies).

* speak()        - text-to-speech guide that reads a screen aloud (en/te/hi)
* voice_input()  - microphone button that dictates into a Streamlit text_input

Both run in a small same-origin iframe (st.components.v1.html). Speech recognition works in
Chrome / Edge / Android Chrome; Safari and Firefox have limited support, so everything degrades
gracefully to normal typing.
"""
from __future__ import annotations

import json

import streamlit as st
import streamlit.components.v1 as components

from .config import SPEECH_CODES


def speak(text: str, lang: str, key: str, label: str = "🔊") -> None:
    """Show a 'read aloud' button and auto-speak once per `key` per session."""
    state_key = "_spoken_keys"
    spoken = st.session_state.setdefault(state_key, set())
    auto = key not in spoken
    spoken.add(key)
    code = SPEECH_CODES.get(lang, "en-IN")
    html = f"""
    <button id="b" style="cursor:pointer;border:1px solid #38bdf8;background:#0c4a6e;color:#e0f2fe;
      border-radius:999px;padding:6px 14px;font-size:14px;">{label}</button>
    <script>
    const text = {json.dumps(text)}, code = {json.dumps(code)};
    function pick() {{
      const vs = speechSynthesis.getVoices();
      return vs.find(v => v.lang === code) || vs.find(v => v.lang.startsWith(code.split('-')[0])) || null;
    }}
    function say() {{
      if (!('speechSynthesis' in window)) return;
      speechSynthesis.cancel();
      const u = new SpeechSynthesisUtterance(text);
      u.lang = code; u.rate = 0.95; const v = pick(); if (v) u.voice = v;
      speechSynthesis.speak(u);
    }}
    document.getElementById('b').onclick = say;
    if ({json.dumps(auto)}) setTimeout(say, 350);
    </script>"""
    components.html(html, height=44)


def voice_input(lang: str, target_label: str, button_label: str = "🎙️") -> None:
    """Mic button that writes the recognised phrase into the text_input whose label is `target_label`."""
    code = SPEECH_CODES.get(lang, "en-IN")
    html = f"""
    <button id="m" style="cursor:pointer;border:1px solid #38bdf8;background:#0c4a6e;color:#e0f2fe;
      border-radius:999px;padding:6px 14px;font-size:14px;">{button_label}</button>
    <span id="s" style="font:13px sans-serif;color:#94a3b8;margin-left:8px;"></span>
    <script>
    const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
    const btn = document.getElementById('m'), status = document.getElementById('s');
    if (!SR) {{ btn.disabled = true; status.textContent = 'Voice input needs Chrome or Edge'; }}
    else btn.onclick = () => {{
      const r = new SR(); r.lang = {json.dumps(code)}; r.interimResults = false; r.maxAlternatives = 1;
      status.textContent = 'Listening...';
      r.onresult = e => {{
        const said = e.results[0][0].transcript;
        status.textContent = '"' + said + '"';
        try {{
          const doc = window.parent.document;
          const el = doc.querySelector('input[aria-label=' + JSON.stringify({json.dumps(target_label)}) + ']');
          if (el) {{
            const setter = Object.getOwnPropertyDescriptor(window.parent.HTMLInputElement.prototype, 'value').set;
            setter.call(el, said);
            el.dispatchEvent(new Event('input', {{ bubbles: true }}));
            el.blur();
          }}
        }} catch (err) {{ status.textContent = 'Heard: ' + said; }}
      }};
      r.onerror = e => status.textContent = 'Mic error: ' + e.error;
      r.onend = () => {{ if (status.textContent === 'Listening...') status.textContent = ''; }};
      r.start();
    }};
    </script>"""
    components.html(html, height=44)
