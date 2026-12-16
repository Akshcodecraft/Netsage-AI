"""
NetSage AI - AIService abstraction.

ClaudeAIService and MockAIService both implement this interface so the
rest of the app (routes) never needs to know which one is active.
"""
from abc import ABC, abstractmethod

from schemas import AIDiagnosisSchema
from models import Case


class AIService(ABC):
    @abstractmethod
    def diagnose(self, case: Case) -> AIDiagnosisSchema:
        """
        Given a Case (seeded) or case-like evidence, return a structured
        AIDiagnosisSchema. Must never raise on malformed AI output - it
        must catch and convert into a low-confidence 'insufficient
        evidence' response instead.
        """
        raise NotImplementedError

    @abstractmethod
    def diagnose_custom(self, symptom: str, topology: str, device: str, show_output: str) -> AIDiagnosisSchema:
        """Same contract, for a user-submitted (non-seeded) scenario."""
        raise NotImplementedError


def get_ai_service() -> AIService:
    """Factory: returns the configured AIService implementation."""
    from config import using_mock_ai
    if using_mock_ai():
        from services.mock_ai_service import MockAIService
        return MockAIService()
    from services.claude_service import ClaudeAIService
    return ClaudeAIService()
