"""Utility to load and validate the SOP JSON file."""

import json
import os
import sys


def load_sop(path: str) -> dict:
    """Load the SOP JSON file. Exits with a clear error if not found."""
    if not os.path.exists(path):
        print(f"[ERROR] SOP file not found at: {path}", file=sys.stderr)
        sys.exit(1)
    with open(path, "r", encoding="utf-8") as f:
        sop = json.load(f)
    _validate(sop)
    return sop


def _validate(sop: dict):
    required_keys = ["business", "hours", "services", "booking", "escalation_triggers"]
    missing = [k for k in required_keys if k not in sop]
    if missing:
        print(f"[WARNING] SOP is missing expected keys: {missing}", file=sys.stderr)