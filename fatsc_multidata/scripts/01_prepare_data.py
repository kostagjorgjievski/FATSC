#!/usr/bin/env python3
"""Prepare datasets (identity pass-through) with basic validation and logs."""

import argparse
from pathlib import Path
import json
from datetime import datetime
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.utils.validation import validate_dataset_csv


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--raw-root", default="data/raw")
    parser.add_argument("--processed-root", default="data/processed")
    args = parser.parse_args()

    raw_root = Path(args.raw_root)
    processed_root = Path(args.processed_root)
    dataset_dir = raw_root / args.dataset

    if not dataset_dir.exists():
        raise FileNotFoundError(dataset_dir)

    processed_dir = processed_root / args.dataset
    processed_dir.mkdir(parents=True, exist_ok=True)

    # Choose the first CSV as the canonical raw file.
    csv_files = sorted(dataset_dir.glob("*.csv"))
    if not csv_files:
        raise FileNotFoundError(f"No CSVs in {dataset_dir}")

    stats = validate_dataset_csv(csv_files[0])

    manifest = {
        "dataset": args.dataset,
        "raw_csv": str(csv_files[0]),
        "rows": stats.rows,
        "cols": stats.cols,
        "nan_total": stats.nan_total,
        "prepared_at": datetime.utcnow().isoformat() + "Z",
        "note": "identity preprocessing (no changes)",
    }

    (processed_dir / "MANIFEST.json").write_text(json.dumps(manifest, indent=2))
    (processed_dir / "PROCESSING.md").write_text(
        """# Processing\n\nIdentity preprocessing (no changes).\n"""
    )

    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
