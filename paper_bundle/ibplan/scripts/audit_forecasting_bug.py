#!/usr/bin/env python3
"""
Repo-wide audit for the forecasting MSE bug.

Scans all Python files for the bug pattern:
    F.mse_loss(..., x[:, -pred_len:, :])

This bug compares predictions to the PAST instead of the FUTURE.
"""
import os
import re
import sys
from pathlib import Path


# Bug patterns to search for (simplified for speed)
BUG_PATTERNS = [
    # Primary pattern: mse_loss with x[:, -pred_len:]
    (r'mse_loss\([^,]+,\s*x\[:,\s*-pred_len:\]',
     'mse_loss with x[:, -pred_len:]'),

    # Variant: F.mse_loss
    (r'F\.mse_loss\([^,]+,\s*x\[:,\s*-pred_len:\]',
     'F.mse_loss with x[:, -pred_len:]'),

    # Variant: x[:, -96:] (hardcoded pred_len=96)
    (r'mse_loss\([^,]+,\s*x\[:,\s*-96:\]',
     'mse_loss with x[:, -96:]'),

    # Generic: any mse_loss with x[:, -N:
    (r'mse_loss\([^,]+,\s*x\[:,\s*-\d+:',
     'mse_loss with x[:, -N:]'),
]

# Skip directories
SKIP_DIRS = {
    '__pycache__', '.git', 'venv', 'env', '.conda',
    'checkpoints', 'figs', 'results', 'data',
    'Time-Series-Library', 'build', 'dist', '.ipynb_checkpoints',
    'node_modules', '.pytest_cache',
}

# Known safe files (exclude from audit)
KNOWN_SAFE = {
    'forecasting_validation.py',
    'forecasting_mse_gate.py',
    'audit_forecasting_bug.py',
    'test_forecasting_validation.py',
}


def scan_file(filepath):
    """Scan a single Python file for bug patterns."""
    issues = []

    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
            lines = content.split('\n')
    except Exception as e:
        return [{'file': filepath, 'line': 0, 'pattern': 'ERROR', 'content': str(e)}]

    # Check each bug pattern
    for pattern, description in BUG_PATTERNS:
        for match in re.finditer(pattern, content, re.MULTILINE):
            # Find line number
            line_num = content[:match.start()].count('\n') + 1
            line_content = lines[line_num - 1].strip()

            issues.append({
                'file': filepath,
                'line': line_num,
                'pattern': description,
                'content': line_content,
            })

    return issues


def audit_repo(root_dir):
    """Audit entire repository for bug patterns."""
    root_path = Path(root_dir)

    print("="*100)
    print("REPO-WIDE AUDIT: Forecasting MSE Bug Pattern")
    print("="*100)
    print(f"\nScanning: {root_dir}")
    print(f"Skip dirs: {', '.join(SKIP_DIRS)}")
    print(f"Known safe files: {', '.join(KNOWN_SAFE)}")
    print("\nSearching for bug patterns:")
    for i, pattern in enumerate(BUG_PATTERNS, 1):
        print(f"  {i}. {pattern}")

    all_issues = []
    scanned_count = 0

    for py_file in root_path.rglob('*.py'):
        # Skip files in skip directories
        if any(skip in py_file.parts for skip in SKIP_DIRS):
            continue

        # Skip known safe files
        if py_file.name in KNOWN_SAFE:
            continue

        scanned_count += 1
        issues = scan_file(py_file)

        if issues:
            all_issues.extend(issues)

    print(f"\n{'='*100}")
    print(f"AUDIT RESULTS")
    print(f"{'='*100}")
    print(f"Files scanned: {scanned_count}")
    print(f"Issues found: {len(all_issues)}")

    if all_issues:
        print(f"\n⚠️  BUG PATTERNS FOUND:\n")
        for issue in all_issues:
            rel_path = os.path.relpath(issue['file'], root_dir)
            print(f"  🐛 {rel_path}:{issue['line']}")
            print(f"     Pattern: {issue['pattern'][:60]}...")
            print(f"     Code: {issue['content'][:80]}")
            print()

        print("RECOMMENDATIONS:")
        print("  1. Review each file above for the forecasting MSE bug")
        print("  2. Replace x[:, -pred_len:, :] with y_true from dataset")
        print("  3. Use forecasting_validation.get_y_true_from_batch() for safe extraction")
        print("  4. Add forecasting_mse_gate.forecasting_mse_gate() to enforce correctness")
        return 1
    else:
        print("\n✅ No bug patterns found!")
        print("All files are clean or use correct targets (y_true).")
        return 0


def main():
    # Default to project root
    if len(sys.argv) > 1:
        root_dir = sys.argv[1]
    else:
        script_dir = Path(__file__).parent
        root_dir = script_dir.parent.parent  # Go up to project root

    return audit_repo(root_dir)


if __name__ == '__main__':
    sys.exit(main())
