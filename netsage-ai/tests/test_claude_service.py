"""
NetSage AI - tests for ClaudeAIService.

Mocks the Anthropic client entirely, so these run without a real API key
and without network access. Covers every error-handling path Phase 6
requires: missing key, timeout, rate limit, generic API error, malformed
JSON, schema-invalid JSON, and the stray-prose recovery fallback - the
backend must not crash on any of these.
"""
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
import anthropic

from services.claude_service import ClaudeAIService, FALLBACK_RESPONSE
from models import Case


def _make_case(**overrides) -> Case:
    defaults = dict(
        case_id="PT-TEST", title="t", category="Routing", symptom="s",
        topology="t", device="R1", show_output="show ip route\nC 10.0.0.0/24",
        expected_fault="f", osi_layer="Layer 3", concept="c", severity="High",
        expected_next_command="show ip route", expected_fix="fix", verification="v",
    )
    defaults.update(overrides)
    return Case(**defaults)


def _fake_text_response(text: str):
    """Builds an object shaped like anthropic's Message response enough for
    ClaudeAIService._run to extract text from it."""
    block = SimpleNamespace(type="text", text=text)
    return SimpleNamespace(content=[block])


@pytest.fixture()
def service(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-not-real")
    from config import settings
    settings.ANTHROPIC_API_KEY = "test-key-not-real"
    svc = ClaudeAIService()
    svc.client = MagicMock()
    return svc


# ---------- missing API key ----------

def test_missing_api_key_raises_clear_error(monkeypatch):
    from config import settings
    monkeypatch.setattr(settings, "ANTHROPIC_API_KEY", None)
    with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
        ClaudeAIService()


# ---------- happy path ----------

def test_valid_json_response_parses_correctly(service):
    valid_json = (
        '{"root_cause": "ACL blocking traffic", "confidence": 90, '
        '"osi_layer": "Layer 3/4", "evidence": ["deny ip any any"], '
        '"next_command": "show access-lists", "fix_steps": ["remove the deny"], '
        '"verification_steps": ["re-test"], "alternative_causes": []}'
    )
    service.client.messages.create.return_value = _fake_text_response(valid_json)
    result = service.diagnose(_make_case())
    assert result.root_cause == "ACL blocking traffic"
    assert result.confidence == 90


def test_response_wrapped_in_markdown_fences_still_parses(service):
    fenced = (
        '```json\n{"root_cause": "x", "confidence": 50, "osi_layer": "L3", '
        '"evidence": [], "next_command": "show ip route", "fix_steps": [], '
        '"verification_steps": [], "alternative_causes": []}\n```'
    )
    service.client.messages.create.return_value = _fake_text_response(fenced)
    result = service.diagnose(_make_case())
    assert result.root_cause == "x"


# ---------- API failures - must not crash, must return FALLBACK_RESPONSE ----------

def test_timeout_returns_fallback(service):
    service.client.messages.create.side_effect = anthropic.APITimeoutError(request=MagicMock())
    result = service.diagnose(_make_case())
    assert result == FALLBACK_RESPONSE


def test_rate_limit_returns_fallback(service):
    service.client.messages.create.side_effect = anthropic.RateLimitError(
        message="rate limited", response=MagicMock(status_code=429), body=None
    )
    result = service.diagnose(_make_case())
    assert result == FALLBACK_RESPONSE


def test_generic_api_error_returns_fallback(service):
    service.client.messages.create.side_effect = anthropic.APIError(
        message="boom", request=MagicMock(), body=None
    )
    result = service.diagnose(_make_case())
    assert result == FALLBACK_RESPONSE


# ---------- malformed responses - must not crash ----------

def test_invalid_json_returns_fallback(service):
    service.client.messages.create.return_value = _fake_text_response("this is not json at all")
    result = service.diagnose(_make_case())
    assert result == FALLBACK_RESPONSE


def test_schema_invalid_json_returns_fallback(service):
    """Valid JSON, but missing required fields / wrong types for AIDiagnosisSchema."""
    bad_schema = '{"root_cause": "x", "confidence": "not-a-number"}'
    service.client.messages.create.return_value = _fake_text_response(bad_schema)
    result = service.diagnose(_make_case())
    assert result == FALLBACK_RESPONSE


def test_confidence_out_of_range_returns_fallback(service):
    out_of_range = (
        '{"root_cause": "x", "confidence": 150, "osi_layer": "L3", '
        '"evidence": [], "next_command": "show ip route", "fix_steps": [], '
        '"verification_steps": [], "alternative_causes": []}'
    )
    service.client.messages.create.return_value = _fake_text_response(out_of_range)
    result = service.diagnose(_make_case())
    assert result == FALLBACK_RESPONSE


def test_stray_prose_around_json_is_recovered(service):
    """Regression coverage for the Phase 6 hardening: Claude occasionally
    adds a sentence despite the prompt's 'JSON only' instruction. This
    should still be recovered rather than falling back."""
    prose_wrapped = (
        "Sure, here is the diagnosis:\n"
        '{"root_cause": "x", "confidence": 60, "osi_layer": "L3", '
        '"evidence": [], "next_command": "show ip route", "fix_steps": [], '
        '"verification_steps": [], "alternative_causes": []}\n'
        "Let me know if you need anything else!"
    )
    service.client.messages.create.return_value = _fake_text_response(prose_wrapped)
    result = service.diagnose(_make_case())
    assert result.root_cause == "x"
    assert result.confidence == 60


def test_empty_response_returns_fallback(service):
    service.client.messages.create.return_value = _fake_text_response("")
    result = service.diagnose(_make_case())
    assert result == FALLBACK_RESPONSE


# ---------- custom diagnosis path ----------

def test_diagnose_custom_uses_same_pipeline(service):
    valid_json = (
        '{"root_cause": "custom case cause", "confidence": 70, "osi_layer": "L3", '
        '"evidence": [], "next_command": "show ip route", "fix_steps": [], '
        '"verification_steps": [], "alternative_causes": []}'
    )
    service.client.messages.create.return_value = _fake_text_response(valid_json)
    result = service.diagnose_custom(
        symptom="s", topology="t", device="d", show_output="show ip route"
    )
    assert result.root_cause == "custom case cause"
