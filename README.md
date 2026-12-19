# 🌾 Smart Farm Market

### Smart Decisions. Fair Prices.

**Smart Farm Market** is a multilingual agricultural marketplace connecting farmers and buyers directly across **English**, **తెలుగు (Telugu)**, and **हिन्दी (Hindi)**.

- 🌐 **Live Demo:** [Smart Farm Market](https://smart-farm-market-c4pckdsqvybfequkt49nvl.streamlit.app/)
- 💻 **Source Code:** [GitHub Repository](https://github.com/VenkataPrasanna25/Smart-Farm-Market)

---

## 🚀 Key Features

- **👨‍🌾 Farmer Portal** — Register (with phone and optional email), wait for admin approval, log in with phone or email, add/manage crop listings (including custom crop names and dynamic unit steps), track listing status and remaining quantity, view/mark purchase request notifications, and use **Kisan Vani** AI voice assistant.
- **🛒 Buyer Portal** — Browse and filter available crop listings without forced sign-up, then log in or register to submit purchase requests validated against remaining available stock, track submitted requests, and use **Kisan Vani** AI voice assistant.
- **🎙️ Kisan Vani (AI Voice Assistant)** — Built inside both logged-in Farmer and Buyer portals in English, తెలుగు, and हिन्दी. Supports live browser voice mode (Web Speech API) plus guided chat/quick prompts grounded in live database records. Optionally set `GEMINI_API_KEY` for generative Gemini AI replies and recorded voice-clip understanding.
- **📊 Market Intelligence** — Unit-safe price and quantity analytics (never mixes Kg, Quintal, and Tonne), crop/location comparisons, highest/lowest listing highlights, and CSV report export.
- **🚚 Transport Calculator** — Supports Kg, Quintal, and Tonne, vehicle capacity / trip count calculation, optional prefill from live listings, optional packaging cost integration, and clear net-return formatting.
- **🔔 Price Alerts** — User-scoped alerts (logged-in farmers or buyers) for any crop (including currently unavailable crops), matched in a single query with no N+1 DB calls.
- **🛍️ Bags & Packaging** — Packaging options catalog and bag cost estimator with accurate singular/plural summaries and localized guides.
- **⚙️ Admin Dashboard** — Protected by real administrator authentication configured via Streamlit Secrets or environment variables (locked when unset). Never displays or exports password hashes.

---

## 🏗️ Project Structure

```text
Smart-Farm-Market/
├── .streamlit/
│   └── config.toml          # Explicit light theme matching the green/cream palette
├── views/
│   ├── home.py              # Home page with aligned service cards
│   ├── farmer.py            # Farmer authentication, listings & notifications
│   ├── buyer.py             # Public browsing + authenticated purchase requests
│   ├── kisan_vani_ui.py     # Kisan Vani voice & chat assistant UI
│   ├── market.py            # Unit-safe market analytics & CSV export
│   ├── transport.py         # Transport & net-return calculator
│   ├── alerts.py            # Scoped price alerts
│   ├── packaging.py         # Bags & packaging estimator
│   └── admin.py             # Authenticated admin dashboard
├── app.py                   # Entry point, navigation & session setup
├── auth.py                  # PBKDF2 hashing & Farmer/Buyer/Admin authentication
├── db.py                    # SQLite connection manager, schema migrations & queries
├── i18n.py                  # Structured English / Telugu / Hindi translations
├── kisan_vani.py            # Kisan Vani assistant engine (built-in + optional Gemini AI)
├── ui.py                    # Shared CSS (with Noto Sans Telugu/Devanagari) & UI helpers
├── requirements.txt         # Pinned dependencies
└── .env.example             # Configuration template
```

---

## ⚙️ Installation and Setup

### Prerequisites
- Python 3.10 or later
- pip

### Local Setup

```bash
git clone https://github.com/VenkataPrasanna25/Smart-Farm-Market.git
cd Smart-Farm-Market
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS / Linux:
source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

### Configuring Admin Access (Optional for local dev, required for Admin Dashboard)

The **Admin Dashboard** stays locked until credentials are configured via `.streamlit/secrets.toml` (or Streamlit Cloud → Settings → Secrets) or environment variables:

```toml
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD_HASH = "salt$pbkdf2_hex"
```

Generate a password hash locally:

```bash
python -c "from auth import hash_password; print(hash_password('choose-a-strong-password'))"
```

For quick local testing you may also set `ADMIN_PASSWORD` in your environment instead of `ADMIN_PASSWORD_HASH`.

> **Persistence Note:** By default, data is stored in a local SQLite file (`smart_farm.db`). On Streamlit Community Cloud, local files reset on redeploy or container restart. Override `SMART_FARM_DB_PATH` to point at a persistent volume, or migrate `db.py` to a managed database (such as Postgres, Supabase, or Turso/libSQL) for production deployments.

---

## 📸 Application Screenshots

### 🏠 Home Dashboard
![Home Dashboard](screenshots/Home.png)

### 👨‍🌾 Farmer Portal – Telugu
![Farmer Portal](screenshots/Farmer_portal.png)

### 📊 Market Intelligence – Hindi
![Market Intelligence](screenshots/Market_Intelligence.png)

---

## 👥 Team Members

1. **Venkata Prasanna**
2. **Kuntrapakam Rohitha**
3. **Thulasi**

---

*Built to support farmers through technology, accessibility and transparent agricultural marketplaces.* 🌱
