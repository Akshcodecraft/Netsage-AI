"""
NetSage AI - FastAPI application entrypoint.

Run with:  uvicorn main:app --reload --port 8000
(from inside the backend/ directory - see README.md)
"""
import sys
from contextlib import asynccontextmanager
from pathlib import Path

# rule_checker/ lives at the repo root, one level above backend/ - make it
# importable regardless of which directory the process was launched from.
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from config import settings
from database import init_db
from routes import cases, rules, diagnosis, reviews, dashboard

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="AI-assisted network troubleshooting with mandatory human review.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(cases.router)
app.include_router(rules.router)
app.include_router(diagnosis.router)
app.include_router(diagnosis.custom_router)
app.include_router(reviews.router)
app.include_router(dashboard.router)


@app.get("/api/health")
def health_check():
    from config import using_mock_ai
    return {"status": "ok", "ai_mode": "mock" if using_mock_ai() else "claude"}


# Serve the frontend directly so the whole app runs from one process.
# Path is resolved from this file's location, not the process's cwd, so
# the app works whether it's launched from backend/ or elsewhere (e.g. tests).
# IMPORTANT: this mount must be registered LAST - Starlette matches routes
# in registration order, and a mount at "/" would otherwise shadow every
# route defined after it (e.g. /api/health returned 404 until this was
# moved below the route definitions).
app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
