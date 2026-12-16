"""
NetSage AI - human review workflow tests (Accept / Edit / Reject).
Reuses the `client` fixture from test_api.py via conftest-style import.
"""
import os
os.environ["AI_PROVIDER"] = "mock"

import pytest
from tests.test_api import client  # noqa: F401  (reuse the fixture)


def _run_diagnosis(client):
    resp = client.post("/api/diagnose/PT-TEST")
    return resp.json()["id"]


def test_accept_review(client):
    diagnosis_id = _run_diagnosis(client)
    resp = client.post("/api/reviews", json={
        "diagnosis_id": diagnosis_id, "decision": "accepted", "reviewer": "tester",
    })
    assert resp.status_code == 200
    assert resp.json()["decision"] == "accepted"


def test_edit_review_requires_corrected_response(client):
    diagnosis_id = _run_diagnosis(client)
    resp = client.post("/api/reviews", json={
        "diagnosis_id": diagnosis_id, "decision": "edited", "reviewer": "tester",
    })
    assert resp.status_code == 400  # missing corrected_response


def test_edit_review_success(client):
    diagnosis_id = _run_diagnosis(client)
    resp = client.post("/api/reviews", json={
        "diagnosis_id": diagnosis_id, "decision": "edited", "reviewer": "tester",
        "corrected_response": '{"root_cause": "corrected"}',
    })
    assert resp.status_code == 200
    assert resp.json()["decision"] == "edited"


def test_reject_review_requires_reason(client):
    diagnosis_id = _run_diagnosis(client)
    resp = client.post("/api/reviews", json={
        "diagnosis_id": diagnosis_id, "decision": "rejected", "reviewer": "tester",
    })
    assert resp.status_code == 400  # missing reason


def test_reject_review_success(client):
    diagnosis_id = _run_diagnosis(client)
    resp = client.post("/api/reviews", json={
        "diagnosis_id": diagnosis_id, "decision": "rejected", "reviewer": "tester",
        "reason": "AI missed the ACL evidence.",
    })
    assert resp.status_code == 200
    assert resp.json()["decision"] == "rejected"


def test_review_of_unknown_diagnosis_404(client):
    resp = client.post("/api/reviews", json={
        "diagnosis_id": 9999, "decision": "accepted", "reviewer": "tester",
    })
    assert resp.status_code == 404


def test_list_reviews(client):
    diagnosis_id = _run_diagnosis(client)
    client.post("/api/reviews", json={
        "diagnosis_id": diagnosis_id, "decision": "accepted", "reviewer": "tester",
    })
    resp = client.get("/api/reviews")
    assert resp.status_code == 200
    assert len(resp.json()) >= 1
