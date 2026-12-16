"""
NetSage AI - ClaudeAIService.

Calls the real Anthropic API. Handles missing key, timeouts, rate limits,
and malformed JSON gracefully - the backend must never crash because
Claude returned something unexpected. The full prompt (with worked
examples) lives in prompts/diagnose_prompt.md and is built out in Phase 5;
this file loads it rather than duplicating prompt text.
"""
import json
import logging

import anthropic
from pydantic import ValidationError

from config import settings
from services.ai_service import AIService
from schemas import AIDiagnosisSchema
from models import Case

logger = logging.getLogger("netsage.claude")

FALLBACK_RESPONSE = AIDiagnosisSchema(
    root_cause="Insufficient evidence to determine the root cause (AI call failed).",
    confidence=0,
    osi_layer="Unknown",
    evidence=[],
    next_command="show ip interface brief",
    fix_steps=["Re-run diagnosis once the AI service is reachable."],
    verification_steps=["N/A - AI diagnosis unavailable."],
    alternative_causes=[],
)


class ClaudeAIService(AIService):
    def __init__(self):
        if not settings.ANTHROPIC_API_KEY:
            # Fail fast with a clear message rather than deferring to a cryptic
            # 401 from the API on the first request. In normal app usage this
            # branch is never hit - services/ai_service.py's get_ai_service()
            # factory already routes to MockAIService when no key is present -
            # but ClaudeAIService may also be constructed directly (e.g. in
            # tests or scripts), so it must handle its own missing-key case.
            raise RuntimeError(
                "ClaudeAIService requires ANTHROPIC_API_KEY to be set (in .env or "
                "the environment). Use AI_PROVIDER=mock, or leave ANTHROPIC_API_KEY "
                "unset with AI_PROVIDER=claude, to run without a real API key - "
                "get_ai_service() will then return MockAIService instead."
            )
        self.client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        self.model = settings.CLAUDE_MODEL
        self.max_tokens = settings.CLAUDE_MAX_TOKENS
        self._prompt_template = self._load_prompt_template()

    def diagnose(self, case: Case) -> AIDiagnosisSchema:
        return self._run(
            symptom=case.symptom,
            topology=case.topology,
            device=case.device,
            show_output=case.show_output,
        )

    def diagnose_custom(self, symptom: str, topology: str, device: str, show_output: str) -> AIDiagnosisSchema:
        return self._run(symptom=symptom, topology=topology, device=device, show_output=show_output)

    # ---- internals ----

    def _load_prompt_template(self) -> str:
        try:
            return settings.PROMPTS_DIR.joinpath("diagnose_prompt.md").read_text()
        except FileNotFoundError:
            logger.warning("diagnose_prompt.md not found - using minimal inline prompt.")
            return (
                "You are a Cisco network troubleshooting assistant. "
                "Return ONLY valid JSON matching this schema: "
                "{root_cause, confidence(0-100), osi_layer, evidence[], "
                "next_command, fix_steps[], verification_steps[], alternative_causes[]}. "
                "Never invent evidence not present in the supplied show output."
            )

    def _run(self, symptom: str, topology: str, device: str, show_output: str) -> AIDiagnosisSchema:
        user_message = (
            f"SYMPTOM:\n{symptom}\n\nTOPOLOGY:\n{topology}\n\n"
            f"DEVICE:\n{device}\n\nSHOW OUTPUT:\n{show_output}\n\n"
            "Respond with JSON only."
        )
        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=self.max_tokens,
                system=self._prompt_template,
                messages=[{"role": "user", "content": user_message}],
                timeout=30.0,
            )
        except anthropic.APITimeoutError:
            logger.error("Claude API timeout.")
            return FALLBACK_RESPONSE
        except anthropic.RateLimitError:
            logger.error("Claude API rate limited.")
            return FALLBACK_RESPONSE
        except anthropic.APIError as e:
            logger.error(f"Claude API error: {e}")
            return FALLBACK_RESPONSE

        raw_text = "".join(
            block.text for block in response.content if getattr(block, "type", None) == "text"
        ).strip()

        return self._parse(raw_text)

    def _parse(self, raw_text: str) -> AIDiagnosisSchema:
        cleaned = raw_text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        try:
            data = json.loads(cleaned)
            return AIDiagnosisSchema(**data)
        except (json.JSONDecodeError, ValidationError) as e:
            # Best-effort recovery: the prompt instructs Claude to return only
            # JSON, but models occasionally add a stray sentence before/after
            # it despite instructions. Try extracting the outermost {...}
            # block before giving up - this is a fallback, not a substitute
            # for the prompt's own "return valid JSON and nothing else" rule.
            extracted = self._extract_json_object(cleaned)
            if extracted is not None:
                try:
                    return AIDiagnosisSchema(**extracted)
                except ValidationError:
                    pass
            logger.error(f"Malformed AI response, could not parse: {e}")
            return FALLBACK_RESPONSE

    @staticmethod
    def _extract_json_object(text: str) -> "dict | None":
        """Extract the first balanced {...} substring and parse it as JSON,
        or return None if no balanced JSON object is found."""
        start = text.find("{")
        if start == -1:
            return None
        depth = 0
        for i, ch in enumerate(text[start:], start=start):
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    candidate = text[start:i + 1]
                    try:
                        return json.loads(candidate)
                    except json.JSONDecodeError:
                        return None
        return None
