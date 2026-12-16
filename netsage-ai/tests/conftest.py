"""
Makes both the repo root (for rule_checker/) and backend/ (for main, models,
etc.) importable when running `pytest` from the repo root.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKEND = ROOT / "backend"

for p in (str(ROOT), str(BACKEND)):
    if p not in sys.path:
        sys.path.insert(0, p)
