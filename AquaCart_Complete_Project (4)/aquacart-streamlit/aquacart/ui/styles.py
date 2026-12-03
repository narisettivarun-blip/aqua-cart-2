"""Global CSS: ocean glass theme, sticky top bar with pill navigation, cards, hero, ticker."""
import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root{--acc1:#22d3ee;--acc2:#3b82f6;--line:rgba(255,255,255,.10);--glass:rgba(255,255,255,.055);
      --mut:#9db3c8;--ink:#e6f1fb;--navy:#06121f}
html,body,.stApp,[data-testid="stAppViewContainer"],button,input,textarea{font-family:'Inter',system-ui,-apple-system,'Segoe UI',sans-serif}
.stApp{background:radial-gradient(900px 520px at 6% -8%,rgba(34,211,238,.20),transparent 60%),
       radial-gradient(800px 520px at 100% 0%,rgba(59,130,246,.22),transparent 55%),var(--navy)}

/* ---- hide Streamlit chrome, we ship our own top bar ---- */
[data-testid="stHeader"],[data-testid="stToolbar"],[data-testid="stDecoration"],[data-testid="stSidebar"],
[data-testid="collapsedControl"],[data-testid="stSidebarCollapsedControl"],#MainMenu,footer{display:none!important}
.block-container{max-width:1200px;padding:0 1.2rem 4rem!important}

/* ---- sticky top bar + pill navigation ---- */
.st-key-topbar{position:sticky;top:0;z-index:100;margin:0 -1.2rem 16px;padding:10px 1.2rem 8px;
  background:rgba(6,18,31,.84);backdrop-filter:blur(14px);-webkit-backdrop-filter:blur(14px);border-bottom:1px solid var(--line)}
.st-key-topbar [data-testid="stHorizontalBlock"]{align-items:center;flex-wrap:nowrap!important;gap:.6rem}
.st-key-topbar [data-testid="stColumn"],.st-key-topbar [data-testid="column"]{min-width:0!important;width:auto!important}
.st-key-topbar [data-baseweb="select"]>div{min-height:38px}
.st-key-topbar label p{white-space:nowrap;margin:0}
.ac-brand{display:flex;align-items:center;gap:10px;min-width:0}
.ac-logo{flex:0 0 auto;width:40px;height:40px;border-radius:13px;display:grid;place-items:center;font-size:22px;
  background:linear-gradient(135deg,var(--acc1),var(--acc2));box-shadow:0 6px 20px rgba(34,211,238,.35)}
.ac-brand b{display:block;font-size:1.12rem;font-weight:800;line-height:1.1;letter-spacing:.2px}
.ac-brand small{color:var(--mut);font-size:.72rem}
.ac-user{margin-left:auto;display:flex;align-items:center;gap:8px;min-width:0;font-size:.85rem;color:var(--mut);white-space:nowrap}
.ac-avatar{flex:0 0 auto;width:30px;height:30px;border-radius:50%;display:grid;place-items:center;font-weight:700;color:#06121f;
  background:linear-gradient(135deg,var(--acc1),#a5b4fc)}
.ac-user span{overflow:hidden;text-overflow:ellipsis}

[data-testid="stRadio"] [role="radiogroup"]{flex-wrap:nowrap;overflow-x:auto;gap:6px;padding:5px;margin-top:8px;
  background:var(--glass);border:1px solid var(--line);border-radius:16px;scrollbar-width:none}
[data-testid="stRadio"] [role="radiogroup"]::-webkit-scrollbar{display:none}
[data-testid="stRadio"] label{flex:0 0 auto;margin:0!important;padding:8px 16px;border-radius:12px;cursor:pointer;transition:background .15s,transform .15s}
[data-testid="stRadio"] label>div:first-child{display:none}
[data-testid="stRadio"] label:hover{background:rgba(255,255,255,.08)}
[data-testid="stRadio"] label p{font-weight:600;font-size:.92rem;white-space:nowrap}
[data-testid="stRadio"] label:has(input:checked){background:linear-gradient(135deg,var(--acc1),var(--acc2));box-shadow:0 6px 16px rgba(34,211,238,.3)}
[data-testid="stRadio"] label:has(input:checked) p{color:#06121f!important;font-weight:800}

/* ---- page head, sections, empty states ---- */
.ac-pagehead{display:flex;align-items:center;gap:12px;margin:2px 0 14px}
.ac-ico{width:44px;height:44px;border-radius:14px;display:grid;place-items:center;font-size:22px;
  background:linear-gradient(135deg,rgba(34,211,238,.28),rgba(59,130,246,.28));border:1px solid var(--line)}
.ac-pagehead h2{margin:0;padding:0;font-size:1.55rem;font-weight:800}
.ac-section{display:flex;align-items:center;gap:10px;margin:22px 0 10px;font-weight:700;font-size:1.05rem}
.ac-section:after{content:"";flex:1;height:1px;background:var(--line)}
.ac-empty{text-align:center;padding:42px 16px;border:1px dashed var(--line);border-radius:18px;color:var(--mut);background:var(--glass)}
.ac-empty i{display:block;font-style:normal;font-size:2.4rem;margin-bottom:6px}

/* ---- banner + live ticker ---- */
.ac-banner{position:relative;overflow:hidden;display:flex;flex-wrap:wrap;gap:18px;justify-content:space-between;align-items:center;
  padding:24px 26px;margin-bottom:14px;border-radius:22px;border:1px solid var(--line);
  background:linear-gradient(120deg,rgba(14,116,144,.60),rgba(30,64,175,.48))}
.ac-banner:after{content:"🐟";position:absolute;right:-8px;bottom:-30px;font-size:140px;opacity:.10;transform:rotate(-12deg)}
.ac-banner h2{margin:0;padding:0;font-size:1.8rem;font-weight:800;line-height:1.15}
.ac-banner p{margin:6px 0 0;color:#cfe6f7;max-width:520px}
.ac-stats{display:flex;gap:10px;flex-wrap:wrap;position:relative;z-index:1}
.ac-stat{min-width:96px;padding:9px 16px;text-align:center;border-radius:14px;background:rgba(6,18,31,.45);border:1px solid var(--line)}
.ac-stat b{display:block;font-size:1.35rem;font-weight:800}
.ac-stat span{font-size:.72rem;color:var(--mut)}
.ac-marquee{overflow:hidden;margin-bottom:16px;border:1px solid var(--line);border-radius:14px;background:var(--glass);
  -webkit-mask-image:linear-gradient(90deg,transparent,#000 4%,#000 96%,transparent);mask-image:linear-gradient(90deg,transparent,#000 4%,#000 96%,transparent)}
.ac-track{display:flex;gap:10px;width:max-content;padding:9px 8px;animation:acscroll 45s linear infinite}
.ac-marquee:hover .ac-track{animation-play-state:paused}
@keyframes acscroll{to{transform:translateX(-50%)}}
.ac-tick{white-space:nowrap;font-size:.88rem;padding:3px 13px;border-radius:99px;background:rgba(255,255,255,.07)}
.ac-tick b{color:#67e8f9}.ac-tick .up{color:#4ade80}.ac-tick .down{color:#f87171}

/* ---- listing cards ---- */
[data-testid="stVerticalBlockBorderWrapper"]{border-radius:18px!important;border-color:var(--line)!important;background:var(--glass)}
[data-testid="stVerticalBlockBorderWrapper"]:has(.ac-photo){transition:transform .18s,box-shadow .18s,border-color .18s}
[data-testid="stVerticalBlockBorderWrapper"]:has(.ac-photo):hover{transform:translateY(-4px);box-shadow:0 16px 36px rgba(0,0,0,.38);border-color:rgba(34,211,238,.55)!important}
.ac-imgwrap{position:relative}
.ac-photo{width:100%;aspect-ratio:16/10;object-fit:cover;border-radius:14px;display:block;background:#0b2236}
.ac-over{position:absolute;left:8px;top:8px}
.ac-over .ac-badge{background:rgba(6,18,31,.78);backdrop-filter:blur(6px)}
.ac-ribbon{position:absolute;right:8px;top:8px;padding:3px 11px;border-radius:8px;background:#ef4444;color:#fff;font-size:.72rem;font-weight:800;letter-spacing:.7px}
.ac-title{margin:10px 0 0;font-size:1.1rem;font-weight:700}
.ac-price{font-size:1.4rem;font-weight:800;background:linear-gradient(90deg,var(--acc1),#93c5fd);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.ac-price .ac-unit{font-size:.8rem;font-weight:500;-webkit-text-fill-color:var(--mut)}
.ac-meta{display:flex;flex-wrap:wrap;gap:4px 12px;margin:6px 0 4px;font-size:.82rem;color:var(--mut)}
.ac-muted{color:var(--mut);font-size:.85rem}
.ac-badge{display:inline-block;margin:2px 4px 2px 0;padding:2px 10px;border-radius:999px;border:1px solid transparent;font-size:.74rem;font-weight:700}
.ac-great{background:rgba(34,197,94,.16);color:#86efac;border-color:rgba(34,197,94,.45)}
.ac-fair{background:rgba(56,189,248,.15);color:#7dd3fc;border-color:rgba(56,189,248,.45)}
.ac-high{background:rgba(245,158,11,.15);color:#fcd34d;border-color:rgba(245,158,11,.45)}
.ac-overpriced{background:rgba(239,68,68,.15);color:#fca5a5;border-color:rgba(239,68,68,.45)}
.ac-unknown{background:rgba(148,163,184,.14);color:#cbd5e1;border-color:rgba(148,163,184,.35)}
.ac-sold{background:#ef4444;color:#fff}
.ac-bar{height:7px;margin:4px 0 2px;border-radius:999px;background:rgba(255,255,255,.12);overflow:hidden}
.ac-bar>span{display:block;height:100%;border-radius:999px}
.ac-detail-photo{width:100%;max-height:440px;object-fit:cover;border-radius:20px;border:1px solid var(--line)}
.ac-bigprice{font-size:2rem;font-weight:800;background:linear-gradient(90deg,var(--acc1),#93c5fd);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}

/* ---- sign-in screen ---- */
.ac-auth-hero{padding:18px 4px}
.ac-pill{display:inline-block;padding:5px 14px;border-radius:99px;background:var(--glass);border:1px solid var(--line);font-weight:600;font-size:.85rem}
.ac-auth-hero h1{margin:14px 0 6px;padding:0;font-size:2.8rem;font-weight:800;line-height:1.08}
.ac-grad{background:linear-gradient(90deg,#67e8f9,#60a5fa,#a5b4fc);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.ac-auth-hero p{color:#bcd3e6;font-size:1.05rem;margin:0 0 14px}
.ac-feat{display:flex;align-items:center;gap:12px;margin:10px 0;padding:12px 14px;border-radius:14px;background:var(--glass);border:1px solid var(--line)}
.ac-feat i{font-style:normal;font-size:1.4rem}
.ac-waves{margin-top:16px;opacity:.9}

/* ---- widgets ---- */
[data-baseweb="input"],[data-baseweb="textarea"],[data-baseweb="select"]>div{border-radius:12px!important;background:rgba(255,255,255,.06)!important;border-color:var(--line)!important}
[data-testid="stForm"]{border-radius:18px;border-color:var(--line);background:var(--glass)}
.stButton>button,.stDownloadButton>button,[data-testid="stFormSubmitButton"]>button{border-radius:12px;font-weight:600;border:1px solid var(--line);background:var(--glass);transition:all .15s}
.stButton>button:hover,.stDownloadButton>button:hover,[data-testid="stFormSubmitButton"]>button:hover{border-color:var(--acc1);color:var(--acc1);transform:translateY(-1px)}
button[kind="primary"],button[kind="primaryFormSubmit"],[data-testid="stBaseButton-primary"],[data-testid="stBaseButton-primaryFormSubmit"]{
  background:linear-gradient(135deg,var(--acc1),var(--acc2))!important;color:#06121f!important;border:none!important;font-weight:800!important;box-shadow:0 8px 20px rgba(34,211,238,.28)}
button[kind="primary"]:hover,[data-testid="stBaseButton-primary"]:hover{filter:brightness(1.08);color:#06121f!important}
[data-baseweb="tab-list"]{gap:6px;padding:5px;border-radius:14px;background:var(--glass);border:1px solid var(--line)}
button[data-baseweb="tab"]{border-radius:10px;padding:6px 14px;background:transparent}
button[data-baseweb="tab"][aria-selected="true"]{background:linear-gradient(135deg,rgba(34,211,238,.26),rgba(59,130,246,.26))}
[data-baseweb="tab-highlight"],[data-baseweb="tab-border"]{display:none}
[data-testid="stMetric"]{padding:12px 16px;border-radius:16px;background:var(--glass);border:1px solid var(--line)}
[data-testid="stMetricValue"]{font-weight:800}
[data-testid="stExpander"]{border-radius:14px;border-color:var(--line)}
[data-testid="stChatMessage"]{border-radius:16px;background:var(--glass);border:1px solid var(--line)}
.ac-footer{margin-top:30px;text-align:center;color:var(--mut);font-size:.78rem}

@media (max-width:700px){
  .block-container{padding:0 .8rem 3rem!important}
  .st-key-topbar{margin:0 -.8rem 12px;padding:8px .8rem 6px}
  .ac-user,.ac-brand small{display:none}
  .ac-stats{width:100%;flex-wrap:nowrap}.ac-stat{flex:1;min-width:0;padding:8px 4px}
  .ac-banner{padding:18px}.ac-banner h2{font-size:1.4rem}
  .ac-auth-hero h1{font-size:2rem}
  [data-testid="stRadio"] label{padding:7px 12px}
}
</style>
"""


def inject() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
