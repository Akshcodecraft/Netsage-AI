"""
NetSage AI - API endpoint tests.
Uses an in-memory SQLite DB (isolated from the real netsage.db) and
overrides the get_db dependency, per FastAPI's recommended testing pattern.
"""
import os

os.environ["AI_PROVIDER"] = "mock"  # ensure tests never require a real API key

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base, get_db
from models import Case
import main


@pytest.fixture()
def client():
    # StaticPool keeps a single shared connection alive for the whole test,
    # which is required for SQLite ":memory:" - otherwise each session gets
    # its own empty in-memory database and "no such table" errors follow.
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSession = sessionmaker(bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    main.app.dependency_overrides[get_db] = override_get_db

    # seed one case directly
    db = TestingSession()
    db.add(Case(
        case_id="PT-TEST", title="Test case", category="Routing",
        symptom="s", topology="t", device="R1", show_output="show ip route\nS 10.0.0.0/24",
        expected_fault="fault", osi_layer="Layer 3", concept="c", severity="High",
        expected_next_command="show ip route", expected_fix="fix", verification="verify",
    ))
    db.commit()
    db.close()

    with TestClient(main.app) as c:
        yield c

    main.app.dependency_overrides.clear()


def test_list_cases(client):
    resp = client.get("/api/cases")
    assert resp.status_code == 200
    assert len(resp.json()) == 1
    assert resp.json()[0]["case_id"] == "PT-TEST"


def test_get_case_detail(client):
    resp = client.get("/api/cases/PT-TEST")
    assert resp.status_code == 200
    assert resp.json()["title"] == "Test case"


def test_get_case_not_found(client):
    resp = client.get("/api/cases/NOPE")
    assert resp.status_code == 404


def test_run_rule_check(client):
    resp = client.post("/api/rules/check/PT-TEST")
    assert resp.status_code == 200
    body = resp.json()
    assert body["case_id"] == "PT-TEST"
    assert len(body["results"]) == 6


def test_run_diagnosis_mock(client):
    resp = client.post("/api/diagnose/PT-TEST")
    assert resp.status_code == 200
    assert resp.json()["ai_provider"] == "mock"


def test_dashboard_metrics(client):
    resp = client.get("/api/dashboard")
    assert resp.status_code == 200
    assert resp.json()["total_cases"] == 1
