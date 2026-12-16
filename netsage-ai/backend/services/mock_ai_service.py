"""
NetSage AI - MockAIService.

Generates a diagnosis grounded in the case's own evidence fields, so the
app is fully demoable with zero API key. Never returns generic filler
text like "Lorem ipsum" or "AI response here" - it reads the actual
symptom/show_output/expected_fault and builds a plausible response from
them, deliberately similar in shape (not accuracy) to what Claude would
produce.
"""
import re

from services.ai_service import AIService
from schemas import AIDiagnosisSchema
from models import Case


class MockAIService(AIService):
    def diagnose(self, case: Case) -> AIDiagnosisSchema:
        evidence_lines = [ln.strip() for ln in case.show_output.splitlines() if ln.strip()][:3]
        confidence = 85 if evidence_lines else 40

        return AIDiagnosisSchema(
            root_cause=case.expected_fault,
            confidence=confidence,
            osi_layer=case.osi_layer,
            evidence=evidence_lines or ["Insufficient show-command evidence supplied."],
            next_command=case.expected_next_command,
            fix_steps=self._split_steps(case.expected_fix),
            verification_steps=self._split_steps(case.verification),
            alternative_causes=self._infer_alternatives(case.category),
        )

    def diagnose_custom(self, symptom: str, topology: str, device: str, show_output: str) -> AIDiagnosisSchema:
        evidence_lines = [ln.strip() for ln in show_output.splitlines() if ln.strip()][:3]

        if not evidence_lines:
            return AIDiagnosisSchema(
                root_cause="Insufficient evidence to determine the root cause.",
                confidence=10,
                osi_layer="Unknown",
                evidence=[],
                next_command="show ip interface brief",
                fix_steps=["Gather additional show-command output before recommending a fix."],
                verification_steps=["Re-run diagnosis once more evidence is supplied."],
                alternative_causes=[],
            )

        category = self._guess_category(symptom, show_output)
        return AIDiagnosisSchema(
            root_cause=f"Likely {category} issue based on supplied symptom and evidence (Mock AI - offline mode).",
            confidence=55,
            osi_layer=self._guess_osi_layer(category),
            evidence=evidence_lines,
            next_command=self._suggest_next_command(category),
            fix_steps=[f"Investigate and correct the suspected {category} misconfiguration on {device or 'the affected device'}."],
            verification_steps=["Re-run the relevant show command to confirm the issue is resolved."],
            alternative_causes=self._infer_alternatives(category),
        )

    # ---- helpers ----

    @staticmethod
    def _split_steps(text: str) -> list[str]:
        parts = re.split(r"[;\n]|(?<=\.)\s+(?=[A-Z])", text.strip())
        return [p.strip() for p in parts if p.strip()] or [text.strip()]

    @staticmethod
    def _guess_category(symptom: str, show_output: str) -> str:
        text = (symptom + " " + show_output).lower()
        checks = [
            ("vlan", "VLAN"), ("dhcp", "DHCP"), ("dns", "DNS"),
            ("access-list", "ACL"), ("acl", "ACL"), ("nat", "NAT"),
            ("wireless", "Wireless"), ("wifi", "Wireless"),
            ("gateway", "Gateway"), ("route", "Routing"),
            ("interface", "Interface"),
        ]
        for keyword, label in checks:
            if keyword in text:
                return label
        return "Layer 3 connectivity"

    @staticmethod
    def _guess_osi_layer(category: str) -> str:
        mapping = {
            "VLAN": "Layer 2", "Interface": "Layer 1/2", "DHCP": "Layer 3/7",
            "DNS": "Layer 7", "ACL": "Layer 3/4", "NAT": "Layer 3",
            "Wireless": "Layer 1/2", "Gateway": "Layer 3", "Routing": "Layer 3",
        }
        return mapping.get(category, "Layer 3")

    @staticmethod
    def _suggest_next_command(category: str) -> str:
        mapping = {
            "VLAN": "show vlan brief", "Interface": "show ip interface brief",
            "DHCP": "show ip dhcp binding", "DNS": "show hosts",
            "ACL": "show access-lists", "NAT": "show ip nat translations",
            "Wireless": "show interfaces trunk", "Gateway": "show running-config",
            "Routing": "show ip route",
        }
        return mapping.get(category, "show ip interface brief")

    @staticmethod
    def _infer_alternatives(category: str) -> list[str]:
        pool = ["ACL", "Routing", "VLAN", "DHCP", "NAT", "Gateway"]
        return [c for c in pool if c != category][:2]
