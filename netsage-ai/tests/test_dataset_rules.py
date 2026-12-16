"""
NetSage AI - dataset-level rule checker regression guard.

Runs the deterministic rule checker against every case in data/cases.csv
and asserts the FAIL set matches a pinned, hand-verified baseline. This
locks in the "zero false positives across the full dataset" property from
Phase 4's QA sweep - if a future rule change or dataset edit introduces a
new unexpected FAIL (or silently loses a true-positive detection), this
test catches it immediately instead of requiring another manual sweep.

If you intentionally add a new case whose evidence SHOULD trip a rule,
add it to EXPECTED_FAILS below (verify the fail message against that
case's expected_fault first - a fail is only "expected" if it actually
matches the case's documented fault, not just any fail).
"""
import csv
from pathlib import Path

from rule_checker.checker import run_all_checks

CASES_CSV = Path(__file__).resolve().parent.parent / "data" / "cases.csv"

# case_id -> sorted list of rule names that SHOULD fail for that case,
# each one verified by hand to match the case's expected_fault.
EXPECTED_FAILS = {
    "PT-003": ["wrong_subnet_mask"],
    "PT-004": ["missing_vlan"],
    "PT-005": ["interface_down"],
    "PT-006": ["missing_route"],
    "PT-030": ["missing_vlan"],
    "PT-036": ["gateway_mismatch"],
    "PT-039": ["duplicate_ip"],
}


def _load_cases():
    with open(CASES_CSV, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_no_unexpected_rule_failures_across_dataset():
    cases = _load_cases()
    assert len(cases) >= 30, "dataset should have at least 30 cases"

    unexpected = {}
    for row in cases:
        results = run_all_checks(row["show_output"], row["topology"])
        fails = sorted(r["rule"] for r in results if r["status"] == "FAIL")
        expected = sorted(EXPECTED_FAILS.get(row["case_id"], []))
        if fails != expected:
            unexpected[row["case_id"]] = {"got": fails, "expected": expected}

    assert not unexpected, f"Unexpected rule-check results: {unexpected}"


def test_all_expected_fails_still_fire():
    """The inverse check: every case we've hand-verified SHOULD fail a rule
    still does (catches a rule change that silently becomes too lenient)."""
    cases = {row["case_id"]: row for row in _load_cases()}
    for case_id, expected_rules in EXPECTED_FAILS.items():
        row = cases[case_id]
        results = run_all_checks(row["show_output"], row["topology"])
        fails = sorted(r["rule"] for r in results if r["status"] == "FAIL")
        assert fails == sorted(expected_rules), f"{case_id}: got {fails}, expected {expected_rules}"
