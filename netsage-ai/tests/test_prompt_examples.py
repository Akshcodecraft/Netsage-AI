"""
NetSage AI - validates prompts/diagnose_prompt.md's worked examples.

Extracts every JSON block that follows an "**Expected output:**" marker and
checks it (a) parses as valid JSON and (b) actually conforms to
AIDiagnosisSchema - the same schema ClaudeAIService validates real model
output against. This turns "manually review the worked examples" into an
automated check: if a future prompt edit introduces a schema-invalid
example, this test catches it immediately.
"""
import json
import re
from pathlib import Path

import pytest

from schemas import AIDiagnosisSchema

PROMPT_PATH = Path(__file__).resolve().parent.parent / "prompts" / "diagnose_prompt.md"

# Matches a "**Expected output:**" marker followed by a ```json ... ``` block.
EXAMPLE_BLOCK_RE = re.compile(
    r"\*\*Expected output:?\*\*\s*```json\s*(.*?)```", re.DOTALL
)


def _load_worked_example_jsons() -> list[str]:
    text = PROMPT_PATH.read_text(encoding="utf-8")
    return EXAMPLE_BLOCK_RE.findall(text)


def test_prompt_file_has_at_least_three_worked_examples():
    examples = _load_worked_example_jsons()
    assert len(examples) >= 3, (
        f"diagnose_prompt.md must include at least 3 worked examples "
        f"(project spec requirement); found {len(examples)}"
    )


def test_every_worked_example_is_valid_json():
    for i, raw in enumerate(_load_worked_example_jsons(), start=1):
        try:
            json.loads(raw)
        except json.JSONDecodeError as e:
            pytest.fail(f"Worked example #{i} is not valid JSON: {e}")


def test_every_worked_example_matches_ai_diagnosis_schema():
    for i, raw in enumerate(_load_worked_example_jsons(), start=1):
        data = json.loads(raw)
        try:
            AIDiagnosisSchema(**data)
        except Exception as e:
            pytest.fail(f"Worked example #{i} does not match AIDiagnosisSchema: {e}")


def test_insufficient_evidence_example_has_low_confidence():
    """Rule 5 requires confidence under 30 when evidence is insufficient -
    verify the worked example that demonstrates this rule actually follows
    it, so the prompt doesn't contradict its own stated rule."""
    examples = _load_worked_example_jsons()
    insufficient = [
        AIDiagnosisSchema(**json.loads(raw)) for raw in examples
        if "insufficient" in raw.lower()
    ]
    assert insufficient, "expected at least one worked example demonstrating the insufficient-evidence case"
    for ex in insufficient:
        assert ex.confidence < 30, (
            f"insufficient-evidence example has confidence={ex.confidence}, "
            f"but Rule 5 requires it be under 30"
        )
