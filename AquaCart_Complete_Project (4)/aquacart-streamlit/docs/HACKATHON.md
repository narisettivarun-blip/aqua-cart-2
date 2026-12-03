# Hackathon kit

## One-line pitch
**Aqua Cart gives fishermen and fish farmers a trusted, multilingual marketplace with AI price and
freshness guidance — so they sell at fair prices and buyers stop overpaying for stale fish.**

## The problem
- Small fishermen depend on middlemen who set prices opaquely and take a large cut.
- Buyers cannot tell whether fish is fresh or fairly priced; online scams ("advance payment") are common.
- Many users are more comfortable in Telugu or Hindi, and with voice than typing.

## The solution (what judges will see)
1. **Trust:** every account is approved by an admin; all admin actions are audited.
2. **Transparency:** a daily market-price board (set by the admin) and an automatic **deal rating** on every listing.
3. **Freshness:** sellers enter hours since catch → buyers see a **0-100 freshness score**.
4. **Accessibility:** English / Telugu / Hindi, read-aloud guide, voice search.
5. **AI assistant:** answers price, freshness and safety questions grounded in live platform data.
6. **Insights:** dashboard for volume, sales value and price-vs-market trends.

## 3-minute demo script
1. *(0:00)* Open the app → switch language to **తెలుగు** → switch back. Turn on the voice guide.
2. *(0:20)* **Create account** as a new seller → show "pending admin approval".
3. *(0:40)* Sign in as **admin** → Pending Approvals → **Approve**. Mention the audit log.
4. *(1:00)* Sign in as the seller → **Sell** → take a photo, type "Rohu", price ₹150 →
   watch the live **"Great deal"** badge and market hint appear.
5. *(1:40)* **Home** → 🔥 best deals, search by voice (🎙️), open a listing → freshness bar → **Place order**.
6. *(2:10)* **AI Assistant** → "What is a fair price for Pomfret today?" and "How do I spot stale fish?".
7. *(2:35)* **Insights** → price-vs-market chart and the Rohu price-trend line.
8. *(2:50)* Close on impact and roadmap.

Prep: sign in as admin → **Tools → Load demo data** (demo seller `ravi@aquacart.demo` / `Demo@123`).

## Mapping to typical judging criteria
| Criterion | Where it shows |
|---|---|
| Innovation | Deal rating + freshness score, grounded AI assistant, voice in regional languages |
| Technical depth | UI-free service layer, PBKDF2 + lockout + DB-verified admin checks, 28+ automated tests, CI, Docker |
| Impact | Fair pricing for small fishermen, scam-awareness, local-language access |
| UX | Dark ocean theme, mobile-friendly, camera capture, live hints |
| Completeness | Full auth → list → buy → admin → analytics loop, one-click deploy |

## Likely judge questions
- **How is freshness computed?** A transparent heuristic: 100 minus 2.5 points per hour since catch (0 at ~40 h). The roadmap replaces it with a vision model on the photo.
- **Who sets the market price?** The admin, with full history; the roadmap adds live mandi feeds.
- **Does the AI hallucinate prices?** The assistant is given only the platform's market prices and current listings, and told not to invent others. Without an API key it uses deterministic rules.
- **Is data safe?** Hashed passwords, lockout, server-side authorization, audit trail; see the README security notes.
- **Does it scale?** The service layer is UI-free, so swapping SQLite for Postgres only touches `db.py`.
