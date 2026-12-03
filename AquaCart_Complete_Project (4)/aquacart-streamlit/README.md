# 🐟 Aqua Cart — AI-assisted fish marketplace (Streamlit edition)

Fresh fish, fair prices, direct from the catch. Aqua Cart connects fishermen and fish farmers
with buyers, protects both sides with **admin-approved accounts**, and uses **smart price and
freshness scoring** so buyers can instantly see whether a listing is a good deal.

This is the hackathon-grade rebuild of the original Flask app, redesigned for one-click
deployment on **Streamlit Community Cloud**.

## ▶️ Run buttons

| Where | How |
|---|---|
| **Windows** | Double-click **`run.bat`** |
| **macOS / Linux** | Run **`./run.sh`** |
| **Any OS** | `python run.py` |
| **GitHub Codespaces** (no install) | [![Open in Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/YOUR-USER/YOUR-REPO) |
| **Streamlit Cloud** (public link) | [![Deploy](https://img.shields.io/badge/Deploy%20on-Streamlit-FF4B4B?logo=streamlit)](https://share.streamlit.io/deploy?repository=YOUR-USER/YOUR-REPO&branch=main&mainModule=streamlit_app.py) |

The launcher creates a `.venv`, installs dependencies once (re-installs only if `requirements.txt` changes)
and opens the app at <http://localhost:8501>. Replace `YOUR-USER/YOUR-REPO` in the two badges with your GitHub repository.

## ✨ What's inside

| Area | Features |
|---|---|
| **Design** | Modern ocean-glass theme · sticky top bar with pill navigation (no sidebar) · live price ticker with ▲/▼ trends · hero banner with live stats · hover cards with deal badge on the photo · fully responsive (swipeable nav on phones) |
| **Trust & safety** | Admin-approval signup flow · PBKDF2 password hashing · login lockout (5 fails → 15 min) · admin actions re-verified against the database · audit log · safety-precautions gate |
| **Marketplace** | Photo upload *or* camera capture (auto-compressed) · search + sort · listing detail with seller contact · place order · mark sold/unsold · my ads |
| **Smart scoring** | **Deal rating** vs admin market price (Great / Fair / Above market / Overpriced) · **Freshness score** (0-100 from hours since catch) · "🔥 best deals" picks · live price hint while selling |
| **Market prices** | Admin-controlled price board · every change recorded in price history · trend chart per fish |
| **Insights dashboard** | KPIs (listings, sold, sales value, kg traded) · fish volume · available vs sold · seller price vs market · listings per day |
| **AI assistant** | Chat about prices, freshness, scams, how to price your catch. Uses **Claude** when `ANTHROPIC_API_KEY` is set; otherwise built-in smart rules that read live market prices, so the demo never fails |
| **Voice** | 🔊 Read-aloud guide (English / Telugu / Hindi) · 🎙️ voice search and dictation of the fish name (Chrome / Edge) |
| **Languages** | English · తెలుగు · हिंदी (new feature labels fall back to English where a translation is missing) |
| **Admin panel** | Approve / reject / delete users · moderate listings · edit market prices · audit log · CSV export · database backup · one-click demo data |

## 🚀 Run locally

```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Open http://localhost:8501. On first start the database is created automatically.

| Account | Email | Password |
|---|---|---|
| Admin | `admin@aquacart.com` | `Admin@123` |
| Demo seller (after loading demo data) | `ravi@aquacart.demo` | `Demo@123` |

Sign in as admin → **Admin Panel → Tools → Load demo data** to fill the app with sample
sellers, listings and two weeks of price history (ideal before a presentation).

## ☁️ Deploy on Streamlit Community Cloud (≈ 3 minutes)

1. **Push to GitHub**
   ```bash
   git init && git add . && git commit -m "Aqua Cart"
   git branch -M main
   git remote add origin https://github.com/<you>/aquacart.git
   git push -u origin main
   ```
2. Go to <https://share.streamlit.io> → **Create app** → choose your repo, branch `main`,
   main file **`streamlit_app.py`**.
3. **Advanced settings** → Python **3.12** → paste your secrets (see `.streamlit/secrets.toml.example`):
   ```toml
   ADMIN_EMAIL = "you@example.com"
   ADMIN_PASSWORD = "a-long-passphrase"
   # ANTHROPIC_API_KEY = "sk-ant-..."     # optional: full Claude assistant
   ```
4. Click **Deploy**. Then sign in as admin and click **Load demo data**.

> ⚠️ **Streamlit Cloud storage is ephemeral.** The SQLite file lives on the app's container, so
> data can reset when the app is rebuilt or wakes from sleep. That is fine for a demo (the demo
> data button restores everything in one click, and **Tools → Download database backup** saves
> a copy). For persistent data, self-host with the Dockerfile below on a host with a volume
> (Render, Railway, Fly.io, a VPS), or point `AQUACART_DB` at a mounted disk.

## 🐳 Docker

```bash
docker build -t aquacart .
docker run -p 8501:8501 -v aquacart-data:/data -e ADMIN_PASSWORD='change-me' aquacart
```

## 🗂 Project layout

```
streamlit_app.py          entrypoint (routing, session, sidebar)
run.py / run.bat / run.sh one-click launchers
aquacart/
  config.py               env / Streamlit-secrets settings
  db.py                   SQLite schema + seeding
  security.py             PBKDF2 hashing, validation
  services.py             all business logic (UI-free, unit-tested)
  assistant.py            Claude + offline rules assistant
  voice.py                Web Speech API components
  i18n.py                 en / te / hi strings
  images.py  fmt.py       photo compression, ₹ formatting
  seed.py                 demo data generator
  ui/                     Streamlit views (auth, market, insights, assistant, account, admin)
tests/                    pytest suite
docs/HACKATHON.md         pitch, demo script, judging-criteria map
web_demo/index.html       standalone single-file demo (open in any browser, no install)
```

## 🧪 Tests

```bash
pip install -r requirements-dev.txt
pytest -q
```

## 🔐 Security notes

- Change `ADMIN_PASSWORD` before sharing the URL — the default is public in this README. The app warns while the default is active.
- Lockout is per email address, which protects accounts from guessing but means someone could deliberately lock a known email for 15 minutes. Add IP/captcha limits before a real launch.
- Streamlit sessions live in the browser tab: a page refresh signs the user out.
- Photos are stored in the database, re-encoded to ≤ 960 px JPEG, and validated by file signature rather than by file name.

## 🔄 What changed from the Flask version

- Flask routes + vanilla-JS frontend → a single Streamlit app (no separate `/admin` URL; admins get an **Admin Panel** page).
- Photos moved from `static/uploads/` into the database so the whole app state is one file.
- Voice: the read-aloud guide and dictation are kept; the original's fully hands-free field-by-field voice-command flow is **not** ported (Streamlit can't drive page widgets continuously from the browser).
- New: smart scoring, insights dashboard, AI assistant, audit log, lockout, demo data, tests, CI, Docker.

## 🛣 Roadmap ideas

Persistent hosted database (Postgres/Supabase) · SMS/WhatsApp order alerts · real freshness check from a photo with a vision model · delivery logistics and cold-chain tracking · UPI escrow payments · live mandi-price feeds.

## License

MIT
