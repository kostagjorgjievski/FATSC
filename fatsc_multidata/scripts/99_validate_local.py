#!/usr/bin/env python3
"""Local validation gates: datasets staged, schema definitions, and rate checks."""

from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.utils.validation import (
    validate_dataset_csv,
    validate_expected_datasets,
    validate_rate_accounting,
)

EXPECTED_DATASETS = [
    "ETTh1",
    "ETTh2",
    "ETTm1",
    "ETTm2",
    "electricity",
    "traffic",
    "weather",
    "exchange",
    "ILI",
]


def main() -> None:
    raw_root = ROOT / "data" / "raw"
    validate_expected_datasets(raw_root, EXPECTED_DATASETS)

    stats = {}
    for name in EXPECTED_DATASETS:
        csvs = sorted((raw_root / name).glob("*.csv"))
        if not csvs:
            raise FileNotFoundError(f"No CSV for {name}")
        stats[name] = validate_dataset_csv(csvs[0]).__dict__

    # Rate accounting sanity (known example from plan/paper)
    validate_rate_accounting(T=96, D=7, Cz=8, ds=4, expected_bits=4.79, tol=0.05)

    print(json.dumps({"datasets": stats, "rate_check": "ok"}, indent=2))


if __name__ == "__main__":
    main()
