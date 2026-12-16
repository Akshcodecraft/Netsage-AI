"""
NetSage AI - Pydantic schemas for API request/response validation.
Kept in sync with models.py and the frontend's expected JSON shapes.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


# ---------- Case ----------

class CaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    case_id: str
    title: str
    category: str
    symptom: str
    topology: str
    device: str
    show_output: str
    expected_fault: str
    osi_layer: str
    concept: str
    severity: str
    expected_next_command: str
    expected_fix: str
    verification: str


class CaseSummary(BaseModel):
    """Lightweight shape for list views."""
    model_config = ConfigDict(from_attributes=True)

    case_id: str
    title: str
    category: str
    severity: str
    osi_layer: str


# ---------- Rule Checker ----------

class RuleResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    rule: str
    status: str  # PASS | FAIL
    severity: str
    message: str
    evidence: str


class RuleCheckResponse(BaseModel):
    case_id: str
    results: list[RuleResultOut]
    fail_count: int


# ---------- AI Diagnosis ----------

class AIDiagnosisSchema(BaseModel):
    """The structured JSON contract the AI (Claude or Mock) must return."""
    root_cause: str
    confidence: int = Field(ge=0, le=100)
    osi_layer: str
    evidence: list[str]
    next_command: str
    fix_steps: list[str]
    verification_steps: list[str]
    alternative_causes: list[str] = []


class DiagnosisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    case_id: str
    ai_response: str  # JSON-encoded AIDiagnosisSchema
    ai_provider: str
    created_at: datetime


class CustomDiagnosisRequest(BaseModel):
    symptom: str
    topology: str
    device: str
    show_output: str


# ---------- Reviews ----------

class ReviewCreate(BaseModel):
    diagnosis_id: int
    decision: str  # accepted | edited | rejected
    corrected_response: Optional[str] = None
    reason: Optional[str] = None
    reviewer: str = "student_reviewer"


class ReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    diagnosis_id: int
    decision: str
    corrected_response: Optional[str]
    reason: Optional[str]
    reviewer: str
    created_at: datetime


# ---------- Dashboard ----------

class DashboardResponse(BaseModel):
    total_cases: int
    reviewed_cases: int
    accepted: int
    edited: int
    rejected: int
    agreement_rate: float
    issue_distribution: dict[str, int]
    severity_distribution: dict[str, int]
