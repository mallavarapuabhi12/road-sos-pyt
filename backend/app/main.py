import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.exceptions import register_exception_handlers
from app.routers import (
    admin,
    auth,
    contacts,
    health,
    mechanics,
    notifications,
    payments,
    ratings,
    requests as assistance_requests,
    sos,
    tracking,
    users,
    vehicles,
    ws,
)
from app.services.seed import bootstrap_initial_super_admin

logging.basicConfig(level=logging.INFO)
settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure schema exists for local SQLite development; in production Alembic runs migrations before startup.
    if settings.normalized_database_url.startswith("sqlite"):
        Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        bootstrap_initial_super_admin(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="ROAD SOS – Smart Roadside Assistance API",
    description=(
        "Production Python FastAPI backend powering ROAD SOS with sequential mechanic dispatch, "
        "live GPS/WebSocket tracking, emergency & offline-sync SOS, Razorpay/cash payments, "
        "multilingual support (EN/TE/TA), and role-based administration."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

app.include_router(health.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(vehicles.router)
app.include_router(contacts.router)
app.include_router(mechanics.router)
app.include_router(assistance_requests.router)
app.include_router(tracking.router)
app.include_router(sos.router)
app.include_router(notifications.router)
app.include_router(payments.router)
app.include_router(ratings.router)
app.include_router(admin.router)
app.include_router(ws.router)


@app.get("/", tags=["Health"])
def root():
    return {
        "service": "ROAD SOS API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health",
    }
