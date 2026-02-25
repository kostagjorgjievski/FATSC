#!/usr/bin/env python3
"""Validate documentation freshness and structure."""

import os
import json
from pathlib import Path
from datetime import datetime, timedelta

REPO_ROOT = Path(__file__).resolve().parent.parent
DOCS_DIR = REPO_ROOT / "docs"
PLANS_DIR = DOCS_DIR / "PLANS"

MAX_AGE_DAYS = {
    "PROTOCOL.md": 30,
    "ARCHITECTURE.md": 30,
    "QUALITY.md": 7,
    "BELIEFS.md": 30,
}

def get_file_age_days(filepath):
    """Get age of file in days."""
    mtime = os.path.getmtime(filepath)
    age = datetime.now() - datetime.fromtimestamp(mtime)
    return age.days

def validate_docs():
    """Validate all documentation."""
    errors = []
    warnings = []
    
    # Check AGENTS.md exists
    agents_md = REPO_ROOT / "AGENTS.md"
    if not agents_md.exists():
        errors.append("AGENTS.md missing at repo root")
    else:
        # Check AGENTS.md size (< 150 lines)
        with open(agents_md) as f:
            lines = len(f.readlines())
        if lines > 150:
            warnings.append(f"AGENTS.md too long ({lines} lines, should be <100)")
    
    # Check docs directory
    if not DOCS_DIR.exists():
        errors.append("docs/ directory missing")
        return errors, warnings
    
    # Check required docs
    for doc, max_age in MAX_AGE_DAYS.items():
        doc_path = DOCS_DIR / doc
        if not doc_path.exists():
            errors.append(f"docs/{doc} missing")
        else:
            age = get_file_age_days(doc_path)
            if age > max_age:
                warnings.append(f"docs/{doc} is stale ({age} days old, max {max_age})")
    
    # Check PLANS directory
    if not PLANS_DIR.exists():
        errors.append("docs/PLANS/ directory missing")
    else:
        plans = list(PLANS_DIR.glob("*.md"))
        if len(plans) == 0:
            warnings.append("No execution plans in docs/PLANS/")
    
    return errors, warnings

def main():
    errors, warnings = validate_docs()
    
    print("=== Documentation Validation ===\n")
    
    if errors:
        print("ERRORS:")
        for e in errors:
            print(f"  ❌ {e}")
    
    if warnings:
        print("\nWARNINGS:")
        for w in warnings:
            print(f"  ⚠️  {w}")
    
    if not errors and not warnings:
        print("✅ All documentation valid and fresh")
    
    # Output JSON for CI
    result = {
        "errors": errors,
        "warnings": warnings,
        "passed": len(errors) == 0
    }
    
    with open(REPO_ROOT / "docs" / "validation_result.json", "w") as f:
        json.dump(result, f, indent=2)
    
    return 0 if result["passed"] else 1

if __name__ == "__main__":
    exit(main())
