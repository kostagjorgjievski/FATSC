#!/usr/bin/env python3
"""Train H720 oracles for all datasets using Time-Series-Library run.py.
Must be run from within the TSL directory for model discovery to work.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import List

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
TSL_ROOT = PROJECT_ROOT / "third_party" / "Time-Series-Library"

DATASET_CONFIG = {
    "ETTh1": {"data": "ETTh1", "root": "../../data/tsl/ETT-small", "data_path": "ETTh1.csv", "freq": "h", "dim": 7},
    "ETTh2": {"data": "ETTh2", "root": "../../data/tsl/ETT-small", "data_path": "ETTh2.csv", "freq": "h", "dim": 7},
    "ETTm1": {"data": "ETTm1", "root": "../../data/tsl/ETT-small", "data_path": "ETTm1.csv", "freq": "t", "dim": 7},
    "ETTm2": {"data": "ETTm2", "root": "../../data/tsl/ETT-small", "data_path": "ETTm2.csv", "freq": "t", "dim": 7},
    "electricity": {"data": "custom", "root": "../../data/tsl/ECL", "data_path": "ECL.csv", "freq": "h", "dim": 321},
    "traffic": {"data": "custom", "root": "../../data/tsl/Traffic", "data_path": "Traffic.csv", "freq": "h", "dim": 862},
    "weather": {"data": "custom", "root": "../../data/tsl/weather", "data_path": "weather.csv", "freq": "h", "dim": 21},
    "exchange": {"data": "custom", "root": "../../data/tsl/Exchange", "data_path": "Exchange.csv", "freq": "h", "dim": 8},
}

DEFAULT_MODELS = ["DLinear", "PatchTST", "iTransformer"]


@dataclass
class TrainResult:
    dataset: str
    model: str
    mse: float | None
    mae: float | None
    status: str


def parse_metrics(stdout: str) -> tuple[float | None, float | None]:
    mse = None
    mae = None
    m = re.search(r"mse:([0-9.eE+-]+)", stdout)
    if m:
        mse = float(m.group(1))
    m = re.search(r"mae:([0-9.eE+-]+)", stdout)
    if m:
        mae = float(m.group(1))
    return mse, mae


def build_command(cfg: dict, model: str, dim: int, pred_len: int, batch_size: int, gpu: int) -> List[str]:
    return [
        "python", "run.py",
        "--task_name", "long_term_forecast",
        "--is_training", "1",
        "--model_id", f"{cfg['data']}_96_{pred_len}",
        "--model", model,
        "--data", cfg["data"],
        "--root_path", cfg["root"],
        "--data_path", cfg["data_path"],
        "--features", "M",
        "--target", "OT",
        "--freq", cfg["freq"],
        "--seq_len", "96",
        "--label_len", "48",
        "--pred_len", str(pred_len),
        "--enc_in", str(dim),
        "--dec_in", str(dim),
        "--c_out", str(dim),
        "--itr", "1",
        "--batch_size", str(batch_size),
        "--train_epochs", "100",
        "--patience", "10",
        "--use_gpu",
        "--gpu", str(gpu),
    ]


def train_single(cfg: dict, model: str, pred_len: int, batch_size: int, gpu: int, dry_run: bool) -> TrainResult:
    dataset = cfg["data"]
    dim = cfg.get("dim", 7)
    
    cmd = build_command(cfg, model, dim, pred_len, batch_size, gpu)
    
    if dry_run:
        print(f"[DRY-RUN] Would run: {' '.join(cmd[:8])}...")
        return TrainResult(dataset, model, None, None, "dry-run")
    
    print(f"Training {model} on {dataset} (H{pred_len}, dim={dim}, gpu={gpu})...")
    
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=3600,
            cwd=str(TSL_ROOT),
        )
        
        mse, mae = parse_metrics(result.stdout + result.stderr)
        status = "ok" if mse is not None else "no-metrics"
        
        return TrainResult(dataset, model, mse, mae, status)
        
    except subprocess.TimeoutExpired:
        return TrainResult(dataset, model, None, None, "timeout")
    except Exception as e:
        return TrainResult(dataset, model, None, None, f"error: {e}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--datasets", nargs="*", default=list(DATASET_CONFIG.keys()))
    parser.add_argument("--models", nargs="*", default=DEFAULT_MODELS)
    parser.add_argument("--pred-len", type=int, default=720)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--gpu-start", type=int, default=0)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    
    for dataset in args.datasets:
        cfg = DATASET_CONFIG.get(dataset)
        if not cfg:
            print(f"Unknown dataset: {dataset}")
            continue
        
        for model in args.models:
            result = train_single(
                cfg, model, args.pred_len, args.batch_size, args.gpu_start, args.dry_run
            )
            print(f"  {result.model}/{result.dataset}: MSE={result.mse}, MAE={result.mae}, status={result.status}")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
