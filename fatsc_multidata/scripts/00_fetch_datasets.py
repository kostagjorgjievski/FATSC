#!/usr/bin/env python3
"""
Fetch Time-Series-Library datasets from Hugging Face and stage into data/raw.

This uses the Hugging Face dataset: thuml/Time-Series-Library
and mirrors common dataset names used in long-term forecasting.
"""

import argparse
import os
import shutil
import sys
from pathlib import Path

try:
    from datasets import load_dataset
except Exception as exc:
    print("ERROR: datasets package not installed. Run: pip install datasets", file=sys.stderr)
    raise

DEFAULT_DATASETS = [
    "ETTh1",
    "ETTh2",
    "ETTm1",
    "ETTm2",
    "electricity",
    "exchange",
    "traffic",
    "weather",
    "ILI",
    "solar",
]

ALIASES = {
    "exchange": "exchange_rate",
    "ILI": "national_illness",
}


def _safe_mkdir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)


def _write_source(target_dir: Path, note: str) -> None:
    source_path = target_dir / "SOURCE.txt"
    if not source_path.exists():
        source_path.write_text(note)


def _stage_file(src_path: Path, dst_dir: Path) -> None:
    _safe_mkdir(dst_dir)
    dst_path = dst_dir / src_path.name
    if dst_path.exists():
        return
    shutil.copy2(src_path, dst_path)


def fetch_one(name: str, out_root: Path, force: bool = False) -> None:
    target_dir = out_root / name
    _safe_mkdir(target_dir)

    source_note = (
        "Source: https://huggingface.co/datasets/thuml/Time-Series-Library\n"
        "Dataset: Time-Series-Library (THUML)\n"
    )
    _write_source(target_dir, source_note)

    if list(target_dir.glob("*.csv")) and not force:
        print(f"[skip] {name}: CSV already staged")
        return

    config_name = ALIASES.get(name, name)
    print(f"[fetch] {name} (config: {config_name})")
    try:
        ds = load_dataset("thuml/Time-Series-Library", config_name)
    except ValueError as exc:
        print(f"[skip] {name}: {exc}")
        return

    # Prefer copying CSV cache files if present; otherwise export to CSV.
    cache_files = []
    for split in ds:
        for cf in ds[split].cache_files:
            cache_files.append(cf.get("filename"))

    cache_files = [Path(p) for p in cache_files if p]
    csv_files = [p for p in cache_files if p.suffix.lower() == ".csv"]

    if csv_files:
        for csv_path in csv_files:
            _stage_file(csv_path, target_dir)
    else:
        for split in ds:
            out_name = f"{name}_{split}.csv" if split else f"{name}.csv"
            out_path = target_dir / out_name
            if out_path.exists() and not force:
                continue
            df = ds[split].to_pandas()
            df.to_csv(out_path, index=False)

    print(f"[done] {name} -> {target_dir}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--datasets",
        nargs="*",
        default=DEFAULT_DATASETS,
        help="Dataset names (as in thuml/Time-Series-Library).",
    )
    parser.add_argument(
        "--out",
        default="data/raw",
        help="Output root for raw datasets.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite if CSV already staged.",
    )
    args = parser.parse_args()

    out_root = Path(args.out)
    _safe_mkdir(out_root)

    for name in args.datasets:
        fetch_one(name, out_root, force=args.force)


if __name__ == "__main__":
    main()
