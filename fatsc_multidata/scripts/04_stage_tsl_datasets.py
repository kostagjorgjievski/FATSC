#!/usr/bin/env python3
"""Stage datasets into a TSL-compatible layout and filenames.

This creates data/tsl/<dataset_group>/ with canonical filenames.
"""

import argparse
from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[1]

DATASET_MAP = {
    "ETTh1": ("ETT-small", "ETTh1.csv"),
    "ETTh2": ("ETT-small", "ETTh2.csv"),
    "ETTm1": ("ETT-small", "ETTm1.csv"),
    "ETTm2": ("ETT-small", "ETTm2.csv"),
    "electricity": ("ECL", "ECL.csv"),
    "traffic": ("Traffic", "Traffic.csv"),
    "weather": ("weather", "weather.csv"),
    "exchange": ("Exchange", "Exchange.csv"),
    "ILI": ("ILI", "ILI.csv"),
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-root", default=str(ROOT / "data" / "raw"))
    parser.add_argument("--out-root", default=str(ROOT / "data" / "tsl"))
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    raw_root = Path(args.raw_root)
    out_root = Path(args.out_root)
    out_root.mkdir(parents=True, exist_ok=True)

    for name, (group, target_name) in DATASET_MAP.items():
        src_dir = raw_root / name
        if not src_dir.exists():
            print(f"[skip] {name}: missing raw directory")
            continue
        csvs = sorted(src_dir.glob("*.csv"))
        if not csvs:
            print(f"[skip] {name}: no CSVs")
            continue
        src = csvs[0]
        dst_dir = out_root / group
        dst_dir.mkdir(parents=True, exist_ok=True)
        dst = dst_dir / target_name
        if dst.exists() and not args.force:
            print(f"[skip] {dst} exists")
            continue
        shutil.copy2(src, dst)
        print(f"[ok] {name} -> {dst}")


if __name__ == "__main__":
    main()
