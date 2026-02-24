#!/usr/bin/env python3
"""Train H96 oracles for all datasets using Time-Series-Library run.py.

This wrapper:
- stages datasets into TSL layout (data/tsl)
- builds per-dataset training commands
- runs each model (DLinear, PatchTST, TimesNet)
- validates that MSE/MAE are present in logs
- records results in runs/results/oracle_leaderboard.csv

Use --dry-run to only print commands and validate inputs.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import List

import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent

TSL_DEFAULT = PROJECT_ROOT / "third_party" / "Time-Series-Library"

DATASET_CONFIG = {
    "ETTh1": {"data": "ETTh1", "root": "data/tsl/ETT-small", "data_path": "ETTh1.csv", "freq": "h"},
    "ETTh2": {"data": "ETTh2", "root": "data/tsl/ETT-small", "data_path": "ETTh2.csv", "freq": "h"},
    "ETTm1": {"data": "ETTm1", "root": "data/tsl/ETT-small", "data_path": "ETTm1.csv", "freq": "t"},
    "ETTm2": {"data": "ETTm2", "root": "data/tsl/ETT-small", "data_path": "ETTm2.csv", "freq": "t"},
    "electricity": {"data": "custom", "root": "data/tsl/ECL", "data_path": "ECL.csv", "freq": "h"},
    "traffic": {"data": "custom", "root": "data/tsl/Traffic", "data_path": "Traffic.csv", "freq": "h"},
    "weather": {"data": "custom", "root": "data/tsl/weather", "data_path": "weather.csv", "freq": "h"},
    "exchange": {"data": "custom", "root": "data/tsl/Exchange", "data_path": "Exchange.csv", "freq": "h"},
    "ILI": {"data": "custom", "root": "data/tsl/ILI", "data_path": "ILI.csv", "freq": "w"},
}

DEFAULT_MODELS = ["DLinear", "PatchTST", "TimesNet", "iTransformer"]


@dataclass
class TrainResult:
    dataset: str
    model: str
    mse: float | None
    mae: float | None
    run_dir: Path
    status: str


def infer_dim(csv_path: Path) -> int:
    df = pd.read_csv(csv_path, nrows=1)
    return max(1, len(df.columns) - 1)


def parse_metrics(stdout: str) -> tuple[float | None, float | None]:
    # TSL often prints: "mse: 0.1234, mae: 0.5678"
    mse = None
    mae = None
    m = re.search(r"mse\s*[:=]\s*([0-9.eE+-]+)", stdout)
    if m:
        mse = float(m.group(1))
    m = re.search(r"mae\s*[:=]\s*([0-9.eE+-]+)", stdout)
    if m:
        mae = float(m.group(1))
    return mse, mae


def build_command(tsl_root: Path, cfg: dict, model: str, dim: int, allow_missing: bool, batch_size: int = 32, gpu: int = 0) -> List[str]:
    run_py = tsl_root / "run.py"
    if not run_py.exists() and not allow_missing:
        raise FileNotFoundError(f"Missing TSL run.py at {run_py}")

    return [
        "python",
        str(run_py),
        "--task_name", "long_term_forecast",
        "--is_training", "1",
        "--model_id", f"{cfg['data']}_96_96",
        "--model", model,
        "--data", cfg["data"],
        "--root_path", str(PROJECT_ROOT / cfg["root"]),
        "--data_path", cfg["data_path"],
        "--features", "M",
        "--target", "OT",
        "--freq", cfg["freq"],
        "--seq_len", "96",
        "--label_len", "48",
        "--pred_len", "96",
        "--enc_in", str(dim),
        "--dec_in", str(dim),
        "--c_out", str(dim),
        "--itr", "1",
        "--batch_size", str(batch_size),
        "--gpu", "0",
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--datasets", nargs="*", default=list(DATASET_CONFIG.keys()))
    parser.add_argument("--models", nargs="*", default=DEFAULT_MODELS)
    parser.add_argument("--tsl-root", default=str(TSL_DEFAULT))
    parser.add_argument("--runs-root", default="runs")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--batch-size", type=int, default=32, help="Batch size (default: 32)")
    parser.add_argument("--gpu-start", type=int, default=0, help="Starting GPU index (default: 0)")
    args = parser.parse_args()

    tsl_root = Path(args.tsl_root)
    runs_root = Path(args.runs_root)
    runs_root.mkdir(parents=True, exist_ok=True)
    results_path = runs_root / "results" / "oracle_leaderboard.csv"
    results_path.parent.mkdir(parents=True, exist_ok=True)

    results: List[TrainResult] = []

    for dataset in args.datasets:
        cfg = DATASET_CONFIG.get(dataset)
        if not cfg:
            print(f"[skip] unknown dataset: {dataset}")
            continue

        data_path = PROJECT_ROOT / cfg["root"] / cfg["data_path"]
        if not data_path.exists():
            raise FileNotFoundError(
                f"Missing staged dataset {data_path}. Run scripts/04_stage_tsl_datasets.py"
            )

        dim = infer_dim(data_path)

        gpu_idx = args.gpu_start
        for model in args.models:
            ts = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H%M%S")
            run_id = f"{ts}_{dataset}_h96_{model}_seed42"
            run_dir = runs_root / run_id
            run_dir.mkdir(parents=True, exist_ok=True)
            (run_dir / "artifacts").mkdir(exist_ok=True)

            cmd = build_command(tsl_root, cfg, model, dim, allow_missing=args.dry_run,
                               batch_size=args.batch_size, gpu=gpu_idx)
            gpu_idx = (gpu_idx + 1) % 10  # Cycle through GPUs 0-9
            (run_dir / "config.yaml").write_text(json.dumps({
                "dataset": dataset,
                "model": model,
                "cmd": cmd,
                "dim": dim,
            }, indent=2))

            if args.dry_run:
                (run_dir / "DONE.txt").write_text("DRY RUN ONLY\n")
                print("[dry-run]", " ".join(cmd))
                results.append(TrainResult(dataset, model, None, None, run_dir, "dry-run"))
                continue

            proc = subprocess.run(cmd, capture_output=True, text=True, cwd=tsl_root)
            (run_dir / "stdout.log").write_text(proc.stdout + "\n" + proc.stderr)
            mse, mae = parse_metrics(proc.stdout + "\n" + proc.stderr)

            status = "done" if proc.returncode == 0 and mse is not None else "failed"
            marker = "DONE.txt" if status == "done" else "FAILED.txt"
            (run_dir / marker).write_text(status + "\n")
            results.append(TrainResult(dataset, model, mse, mae, run_dir, status))

    if results:
        rows = [
            {
                "dataset": r.dataset,
                "model": r.model,
                "mse": r.mse,
                "mae": r.mae,
                "run_dir": str(r.run_dir),
                "status": r.status,
            }
            for r in results
        ]
        df = pd.DataFrame(rows)
        if results_path.exists():
            df.to_csv(results_path, mode="a", header=False, index=False)
        else:
            df.to_csv(results_path, index=False)
        print(f"Wrote {len(df)} rows to {results_path}")


if __name__ == "__main__":
    main()
