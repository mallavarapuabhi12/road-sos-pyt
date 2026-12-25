# ROAD SOS – Smart Roadside Assistance System (Python Full-Stack)

A production-ready roadside assistance platform powered by **Python 3.12 + FastAPI + SQLAlchemy + Alembic + PostgreSQL** on the backend and **React + Vite + Tailwind CSS + Leaflet + OpenStreetMap** on the frontend.

---

## Architecture Overview

```
road-sos-python/
├── backend/                  # Python 3.12 + FastAPI REST & WebSocket API
│   ├── app/
│   │   ├── core/             # Config, DB engine, Argon2/JWT security, RBAC, i18n
│   │   ├── models/           # 24 required relational tables + auth_tokens
│   │   ├── schemas/          # Pydantic request/response validation schemas
│   │   ├── services/         # Sequential dispatch, geo/Haversine, SOS/SMTP/Twilio, Razorpay, WebSockets
│   │   └── routers/          # Auth, users, vehicles, contacts, mechanics, requests, tracking, SOS, payments, ratings, admin, WS
│   ├── alembic/              # Database migrations
│   ├── tests/                # Automated Pytest suite
│   ├── Dockerfile            # Production container image
│   ├── requirements.txt
│   └── .env.example
├── frontend/                 # React + Vite + Tailwind CSS + Lucide + Leaflet
│   ├── public/assets/        # Studio automotive imagery
│   ├── src/
│   │   ├── components/       # AppShell (floating dark pill nav), LeafletMap, TopDownCarIllustration
│   │   ├── context/          # Auth, i18n (EN/TE/TA), Toast
│   │   ├── lib/              # API client, IndexedDB Offline SOS queue, i18n dictionary
│   │   └── pages/            # Home, Discover, Request, LiveTracking, SOS, Profile, Contacts, Payments, Notifications, Mechanic, Admin
│   ├── vercel.json
│   └── .env.example
├── render.yaml               # One-click Render Blueprint for Python API
└── DEPLOYMENT.md             # Step-by-step Supabase + Render + Vercel guide
```

---

## Key Features Implemented

- **Three Roles & RBAC**: Driver (`user`), Workshop (`mechanic`), and Administrator (`super_admin`, `operations_admin`, `mechanic_verification_admin`, `support_admin`). Public administrator registration is blocked.
- **Secure Authentication**: Argon2 password hashing, JWT access & refresh tokens, DB-backed email/phone verification tokens, and password reset flow.
- **Vehicles & Emergency Contacts**: Full CRUD for cars & bikes, consent-enforced emergency contacts with primary contact selection, notification channel preferences, and direct `tel:` links.
- **Mechanic Verification & Discovery**: Approved mechanics with real coordinates discovered via Haversine distance sorting, Leaflet/OpenStreetMap map, and Google Maps / OSM navigation links. No fake live mechanic locations.
- **Sequential Mechanic Dispatch Engine**: Transaction-safe Python engine that selects the nearest eligible mechanic, starts a timeout timer, handles rejections and expirations, expands the search radius step-by-step, and guards against double assignments using conditional optimistic updates (plus `SELECT FOR UPDATE` on PostgreSQL).
- **Live Tracking**: WebSocket real-time updates, all 9 assistance request statuses, browser GPS pings with honest last-update timestamp disclosure, and concentric radar view + interactive Leaflet map.
- **Emergency SOS & Offline-First Sync**: One-tap red SOS button with GPS/last-known fallback, honest per-recipient notification status logging (never marks external SMS/WhatsApp/Email as delivered without provider confirmation), and browser IndexedDB offline queue with idempotent auto-sync (`client_event_id`).
- **Payments**: Cash payment workflow with mechanic/admin confirmation + real Razorpay order creation & HMAC-SHA256 verification on the Python backend (never simulates real payments when keys are unset).
- **Multilingual UI**: Complete English, Telugu (`తెలుగు`), and Tamil (`தமிழ்`) translations.
- **Admin Console**: Overview KPIs, mechanic verification, user status management, request & SOS monitoring, notification logs, payment records, feedback handling, Super Admin creation, reports, and audit logs.

---

## Local Development

### 1. Backend (FastAPI)

```bash
cd backend
cp .env.example .env
# Create venv with Python 3.12 (e.g., uv venv --python 3.12 .venv)
uv pip install --python .venv/bin/python -r requirements.txt
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --reload --port 8000
```

- Health check: `http://127.0.0.1:8000/health`
- Swagger / OpenAPI docs: `http://127.0.0.1:8000/docs`

### 2. Frontend (React + Vite)

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

- App URL: `http://127.0.0.1:5173`

### 3. Run Backend Tests

```bash
cd backend
.venv/bin/pytest -v
```

---

## Environment Variables

See `backend/.env.example` and `frontend/.env.example`. Never commit real credentials or expose backend secrets in `frontend/`.
