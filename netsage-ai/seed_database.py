"""
NetSage AI - seeds the SQLite database from data/cases.csv.

Run from the backend/ directory (so imports resolve) with:
    python ../seed_database.py
or from repo root with backend/ on PYTHONPATH - see README.md.
"""
import csv
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR / "backend"))

from database import SessionLocal, init_db  # noqa: E402
from models import Case  # noqa: E402
from config import settings  # noqa: E402


def seed():
    init_db()
    db = SessionLocal()
    try:
        with open(settings.CASES_CSV, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            count = 0
            for row in reader:
                existing = db.query(Case).filter(Case.case_id == row["case_id"]).first()
                if existing:
                    continue  # idempotent re-seeding
                db.add(Case(**row))
                count += 1
            db.commit()
        print(f"Seeded {count} new case(s) from {settings.CASES_CSV}.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
