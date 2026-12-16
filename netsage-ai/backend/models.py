"""
NetSage AI - SQLAlchemy ORM models.

Tables: cases, diagnoses, reviews, rule_results.
Matches the schema agreed in Phase 0.
"""
from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, Text, ForeignKey, DateTime
)
from sqlalchemy.orm import relationship

from database import Base


class Case(Base):
    __tablename__ = "cases"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(String(20), unique=True, index=True, nullable=False)  # e.g. PT-017
    title = Column(String(200), nullable=False)
    category = Column(String(50), nullable=False)  # VLAN, DHCP, Routing, ACL, NAT, Wireless, Interface, Gateway, DNS
    symptom = Column(Text, nullable=False)
    topology = Column(Text, nullable=False)
    device = Column(String(100), nullable=False)
    show_output = Column(Text, nullable=False)
    expected_fault = Column(Text, nullable=False)
    osi_layer = Column(String(50), nullable=False)
    concept = Column(String(200), nullable=False)
    severity = Column(String(20), nullable=False)  # Low, Medium, High, Critical
    expected_next_command = Column(String(200), nullable=False)
    expected_fix = Column(Text, nullable=False)
    verification = Column(Text, nullable=False)

    diagnoses = relationship("Diagnosis", back_populates="case", cascade="all, delete-orphan")
    rule_results = relationship("RuleResult", back_populates="case", cascade="all, delete-orphan")


class Diagnosis(Base):
    __tablename__ = "diagnoses"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(String(20), ForeignKey("cases.case_id"), nullable=False)
    ai_response = Column(Text, nullable=False)  # JSON string matching diagnose_prompt.md schema
    ai_provider = Column(String(20), nullable=False, default="mock")  # "mock" or "claude"
    created_at = Column(DateTime, default=datetime.utcnow)

    case = relationship("Case", back_populates="diagnoses")
    reviews = relationship("Review", back_populates="diagnosis", cascade="all, delete-orphan")


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    diagnosis_id = Column(Integer, ForeignKey("diagnoses.id"), nullable=False)
    decision = Column(String(20), nullable=False)  # accepted, edited, rejected
    corrected_response = Column(Text, nullable=True)  # JSON string, only if edited
    reason = Column(Text, nullable=True)
    reviewer = Column(String(100), nullable=False, default="student_reviewer")
    created_at = Column(DateTime, default=datetime.utcnow)

    diagnosis = relationship("Diagnosis", back_populates="reviews")


class RuleResult(Base):
    __tablename__ = "rule_results"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(String(20), ForeignKey("cases.case_id"), nullable=False)
    rule = Column(String(50), nullable=False)
    status = Column(String(10), nullable=False)  # PASS, FAIL
    severity = Column(String(20), nullable=False)
    message = Column(Text, nullable=False)
    evidence = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    case = relationship("Case", back_populates="rule_results")
