from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import Case
from schemas import RuleCheckResponse
from services.rule_service import run_and_store

router = APIRouter(prefix="/api/rules", tags=["rules"])


@router.post("/check/{case_id}", response_model=RuleCheckResponse)
def check_case(case_id: str, db: Session = Depends(get_db)):
    case = db.query(Case).filter(Case.case_id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found.")

    results = run_and_store(db, case)
    fail_count = sum(1 for r in results if r.status == "FAIL")

    return RuleCheckResponse(
        case_id=case_id,
        results=[
            {
                "rule": r.rule, "status": r.status, "severity": r.severity,
                "message": r.message, "evidence": r.evidence,
            }
            for r in results
        ],
        fail_count=fail_count,
    )
