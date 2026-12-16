"""
NetSage AI - Rule checker orchestrator.

Runs all deterministic rules against a case's evidence and returns a
uniform list of results. No AI involved - this is the "ground truth"
safety net that runs independently of (and alongside) AI diagnosis.
"""
from rule_checker.rules import (
    check_duplicate_ip,
    check_subnet_mask,
    check_gateway_mismatch,
    check_interface_down,
    check_missing_vlan,
    check_missing_route,
)


def run_all_checks(show_output: str, topology: str = "") -> list[dict]:
    """
    Run every deterministic rule against the given evidence.
    Returns a list of result dicts (see rules.py for the shape).
    """
    results = [
        check_duplicate_ip(show_output),
        check_subnet_mask(show_output),
        check_gateway_mismatch(show_output, topology),
        check_interface_down(show_output),
        check_missing_vlan(show_output, topology),
        check_missing_route(show_output, topology),
    ]
    return results


def summarize(results: list[dict]) -> dict:
    fail_count = sum(1 for r in results if r["status"] == "FAIL")
    return {"total_rules": len(results), "fail_count": fail_count, "pass_count": len(results) - fail_count}
