# Production Deployment Guide

Deploy ROAD SOS with **GitHub** (source), **Supabase PostgreSQL** (database), **Render** (Python FastAPI backend), and **Vercel** (React frontend).

---

## 1. Database — Supabase PostgreSQL

1. Create a new project in [Supabase](https://supabase.com/).
2. Go to **Project Settings → Database → Connection string (URI)** (use Session pooler or direct connection compatible with psycopg3).
3. Save the connection URI in this format:
   ```
   postgresql+psycopg://postgres.<ref>:<PASSWORD>@<HOST>:5432/postgres?sslmode=require
   ```

## 2. Backend — Render (Python FastAPI)

1. Push `road-sos-python/` to a **new** GitHub repository (do not overwrite any older ROAD SOS repo).
2. In [Render](https://render.com/), choose **New → Blueprint** and select the repo (`render.yaml` is included).
3. Fill in the required environment variables in Render:
   - `DATABASE_URL` = your Supabase PostgreSQL URI
   - `CORS_ORIGINS` = your Vercel frontend URL (e.g. `https://road-sos-python.vercel.app`)
   - `FRONTEND_URL` = your Vercel frontend URL
   - `INITIAL_SUPER_ADMIN_EMAIL` & `INITIAL_SUPER_ADMIN_PASSWORD` = credentials for bootstrapping the first Super Admin account
   - *(Optional)* `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `SMTP_*`, `TWILIO_*`
4. Render automatically runs:
   ```
   alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT
   ```
5. Verify `https://<your-render-url>/health` returns `"status": "ok"` and `"connected": true`, and check `/docs`.

## 3. Frontend — Vercel (React + Vite)

1. In [Vercel](https://vercel.com/), import the same GitHub repository.
2. Set **Root Directory** to `frontend`.
3. Add environment variable:
   - `VITE_API_BASE_URL` = `https://<your-render-url>` (no trailing slash)
4. Deploy! `frontend/vercel.json` handles SPA route rewrites and security headers automatically.

## 4. Post-Deployment Verification Checklist

- [ ] Open the live Vercel URL and check browser console for zero CORS or JS errors.
- [ ] Register a test driver and sign in.
- [ ] Confirm `/health` shows PostgreSQL connected (`"dialect": "postgresql"`).
- [ ] Register a test mechanic and verify approval workflow in Admin Console.
- [ ] Test Nearby discovery, Assistance request dispatch, Live tracking, SOS trigger, and Offline SOS queue.
- [ ] Check mobile widths (`360px`, `375px`, `390px`, `430px`), tablet, and desktop.
- [ ] Confirm Render server logs have no unhandled exceptions.
