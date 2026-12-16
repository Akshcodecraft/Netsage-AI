import csv

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from database import get_db
from schemas import DashboardResponse
from services.metrics_service import build_dashboard
from config import settings

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/dashboard", response_model=DashboardResponse)
def get_dashboard(db: Session = Depends(get_db)):
    return build_dashboard(db)


@router.get("/responsible-ai")
def get_responsible_ai_log():
    """Returns the Responsible AI corrected-cases log (built in Phase 10)."""
    if not settings.RESPONSIBLE_AI_CSV.exists():
        return {"entries": [], "note": "responsible_ai_log.csv not yet populated (Phase 10)."}

    with open(settings.RESPONSIBLE_AI_CSV, newline="", encoding="utf-8") as f:
        entries = list(csv.DictReader(f))
    return {"entries": entries}
