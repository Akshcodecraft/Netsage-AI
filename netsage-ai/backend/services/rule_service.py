"""
NetSage AI - RuleService.

Bridges the pure-Python rule_checker module with the database: runs all
rules for a case and persists a fresh RuleResult row per rule.
"""
from sqlalchemy.orm import Session

from rule_checker.checker import run_all_checks
from models import Case, RuleResult


def run_and_store(db: Session, case: Case) -> list[RuleResult]:
    raw_results = run_all_checks(case.show_output, case.topology)

    stored = []
    for r in raw_results:
        row = RuleResult(
            case_id=case.case_id,
            rule=r["rule"],
            status=r["status"],
            severity=r["severity"],
            message=r["message"],
            evidence=r["evidence"],
        )
        db.add(row)
        stored.append(row)

    db.commit()
    for row in stored:
        db.refresh(row)
    return stored
