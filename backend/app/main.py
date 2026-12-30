"""
PROOFLY FastAPI Application Entrypoint.
Run locally from backend/:
    uvicorn app.main:app --reload --port 8000
"""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import analyze, auth, history, system
from app.core.config import get_settings
from app.core.database import SessionLocal, init_db
from app.services.file_storage import cleanup_expired_files

settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.ensure_storage_dirs()
    init_db()
    # Run retention cleanup on startup
    db = SessionLocal()
    try:
        cleanup_expired_files(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="PROOFLY API",
    description="AI-Powered Document Authenticity & Verification Platform API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(system.router)
app.include_router(auth.router)
app.include_router(analyze.router)
app.include_router(history.router)


@app.get("/")
def root():
    return {
        "name": settings.APP_NAME,
        "tagline": "Trust What You See. Verify What You Receive.",
        "docs": "/docs",
        "health": "/api/system/health",
    }
