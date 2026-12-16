"""
NetSage AI - MetricsService.

Every number here is computed live from the database - nothing is
hardcoded, per Phase 11's requirement.
"""
from collections import Counter

from sqlalchemy.orm import Session

from models import Case, Review, Diagnosis


def build_dashboard(db: Session) -> dict:
    total_cases = db.query(Case).count()

    reviews = db.query(Review).all()
    reviewed_cases = len(reviews)
    accepted = sum(1 for r in reviews if r.decision == "accepted")
    edited = sum(1 for r in reviews if r.decision == "edited")
    rejected = sum(1 for r in reviews if r.decision == "rejected")

    agreement_rate = round((accepted / reviewed_cases) * 100, 1) if reviewed_cases else 0.0

    categories = [c.category for c in db.query(Case).all()]
    issue_distribution = dict(Counter(categories))

    severities = [c.severity for c in db.query(Case).all()]
    severity_distribution = dict(Counter(severities))

    return {
        "total_cases": total_cases,
        "reviewed_cases": reviewed_cases,
        "accepted": accepted,
        "edited": edited,
        "rejected": rejected,
        "agreement_rate": agreement_rate,
        "issue_distribution": issue_distribution,
        "severity_distribution": severity_distribution,
    }
