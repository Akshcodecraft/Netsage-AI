from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import Diagnosis, Review
from schemas import ReviewCreate, ReviewOut

router = APIRouter(prefix="/api/reviews", tags=["reviews"])

VALID_DECISIONS = {"accepted", "edited", "rejected"}


@router.post("", response_model=ReviewOut)
def create_review(payload: ReviewCreate, db: Session = Depends(get_db)):
    if payload.decision not in VALID_DECISIONS:
        raise HTTPException(status_code=400, detail=f"decision must be one of {VALID_DECISIONS}")

    diagnosis = db.query(Diagnosis).filter(Diagnosis.id == payload.diagnosis_id).first()
    if not diagnosis:
        raise HTTPException(status_code=404, detail=f"Diagnosis {payload.diagnosis_id} not found.")

    if payload.decision == "edited" and not payload.corrected_response:
        raise HTTPException(status_code=400, detail="corrected_response is required when decision='edited'.")
    if payload.decision == "rejected" and not payload.reason:
        raise HTTPException(status_code=400, detail="reason is required when decision='rejected'.")

    review = Review(
        diagnosis_id=payload.diagnosis_id,
        decision=payload.decision,
        corrected_response=payload.corrected_response,
        reason=payload.reason,
        reviewer=payload.reviewer,
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    return review


@router.get("", response_model=list[ReviewOut])
def list_reviews(db: Session = Depends(get_db)):
    return db.query(Review).order_by(Review.created_at.desc()).all()
