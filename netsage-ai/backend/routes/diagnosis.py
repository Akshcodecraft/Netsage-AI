import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models import Case, Diagnosis
from schemas import DiagnosisOut, CustomDiagnosisRequest, AIDiagnosisSchema
from services.ai_service import get_ai_service
from config import settings

router = APIRouter(prefix="/api/diagnose", tags=["diagnosis"])


@router.post("/{case_id}", response_model=DiagnosisOut)
def diagnose_case(case_id: str, db: Session = Depends(get_db)):
    case = db.query(Case).filter(Case.case_id == case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail=f"Case '{case_id}' not found.")

    ai_service = get_ai_service()
    result: AIDiagnosisSchema = ai_service.diagnose(case)

    diagnosis = Diagnosis(
        case_id=case_id,
        ai_response=result.model_dump_json(),
        ai_provider=settings.AI_PROVIDER if not _is_mock(ai_service) else "mock",
    )
    db.add(diagnosis)
    db.commit()
    db.refresh(diagnosis)
    return diagnosis


def _is_mock(ai_service) -> bool:
    return ai_service.__class__.__name__ == "MockAIService"


# Separate router so the path matches the Phase 0 API design exactly: /api/custom-diagnosis
custom_router = APIRouter(prefix="/api/custom-diagnosis", tags=["diagnosis"])


@custom_router.post("", response_model=AIDiagnosisSchema)
def diagnose_custom(payload: CustomDiagnosisRequest):
    """Custom troubleshooting (Phase 14): not persisted as a Case, evaluated live."""
    ai_service = get_ai_service()
    return ai_service.diagnose_custom(
        symptom=payload.symptom,
        topology=payload.topology,
        device=payload.device,
        show_output=payload.show_output,
    )
