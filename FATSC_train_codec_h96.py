#!/usr/bin/env python3
"""Train FATSC codec for all datasets using selected teachers.

This script trains the FATSC codec with task-aware reconstruction:
    L = λ L_task + (1-λ) L_recon

Usage:
    python scripts/train_codec_h96.py --dry-run  # Validate config
    python scripts/train_codec_h96.py            # Train all
    python scripts/train_codec_h96.py --datasets ETTh1 ETTh2  # Train specific
"""
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TEACHER_CSV = PROJECT_ROOT / "runs" / "results" / "teacher_leaderboard.csv"
LOG_DIR = PROJECT_ROOT / "logs"
CHECKPOINT_DIR = PROJECT_ROOT / "checkpoints"

# Codec hyperparameter grid
LATENT_CHANNELS = [2, 4, 8]  # Cz
LAMBDA_TASK = [0.0, 0.1, 1.0]  # λ
DOWNSAMPLING = 4  # ds (fixed)

DATASET_CONFIG = {
    "ETTh1": {"dim": 7, "freq": "h", "root": "data/tsl/ETT-small", "data_path": "ETTh1.csv"},
    "ETTh2": {"dim": 7, "freq": "h", "root": "data/tsl/ETT-small", "data_path": "ETTh2.csv"},
    "ETTm1": {"dim": 7, "freq": "t", "root": "data/tsl/ETT-small", "data_path": "ETTm1.csv"},
    "ETTm2": {"dim": 7, "freq": "t", "root": "data/tsl/ETT-small", "data_path": "ETTm2.csv"},
    "electricity": {"dim": 321, "freq": "h", "root": "data/tsl/ECL", "data_path": "ECL.csv"},
    "traffic": {"dim": 862, "freq": "h", "root": "data/tsl/Traffic", "data_path": "Traffic.csv"},
    "weather": {"dim": 21, "freq": "h", "root": "data/tsl/weather", "data_path": "weather.csv"},
    "exchange": {"dim": 8, "freq": "h", "root": "data/tsl/Exchange", "data_path": "Exchange.csv"},
}


def load_teachers():
    """Load teacher leaderboard."""
    if not TEACHER_CSV.exists():
        raise FileNotFoundError(f"Teacher leaderboard not found: {TEACHER_CSV}")
    return pd.read_csv(TEACHER_CSV)


def build_training_command(dataset, teacher_info, cz, lam, gpu):
    """Build command for codec training.

    For now, this is a scaffold. The actual implementation would call
    the codec training script from paper_bundle/ibplan/scripts/.
    """
    cfg = DATASET_CONFIG[dataset]

    # This is a placeholder - actual implementation would use train_compressor.py
    # with the appropriate arguments for multi-oracle supervision

    return {
        "dataset": dataset,
        "teacher": teacher_info["teacher_name"],
        "teacher_ckpt": teacher_info["teacher_run_dir"],
        "teacher_val_mse": teacher_info["teacher_val_mse"],
        "cz": cz,
        "lambda_task": lam,
        "ds": DOWNSAMPLING,
        "dim": cfg["dim"],
        "gpu": gpu,
    }


def main():
    parser = argparse.ArgumentParser(description="Train FATSC codec")
    parser.add_argument("--datasets", nargs="+", default=list(DATASET_CONFIG.keys()))
    parser.add_argument("--cz", nargs="+", type=int, default=LATENT_CHANNELS)
    parser.add_argument("--lambda", dest="lambdas", nargs="+", type=float, default=LAMBDA_TASK)
    parser.add_argument("--gpu-start", type=int, default=0)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    # Load teachers
    teachers = load_teachers()
    print(f"Loaded {len(teachers)} teachers from leaderboard")

    # Build all training configs
    configs = []
    for dataset in args.datasets:
        teacher_row = teachers[teachers["dataset"] == dataset]
        if len(teacher_row) == 0:
            print(f"WARNING: No teacher for {dataset}, skipping")
            continue

        teacher_info = teacher_row.iloc[0].to_dict()

        for cz in args.cz:
            for lam in args.lambdas:
                configs.append({
                    "dataset": dataset,
                    "teacher": teacher_info,
                    "cz": cz,
                    "lambda": lam,
                })

    print(f"\nTotal training configs: {len(configs)}")
    print(f"  Datasets: {len(args.datasets)}")
    print(f"  Cz values: {args.cz}")
    print(f"  Lambda values: {args.lambdas}")

    if args.dry_run:
        print("\n=== DRY RUN ===")
        for i, cfg in enumerate(configs[:5]):
            print(f"  {i+1}. {cfg['dataset']}: Cz={cfg['cz']}, λ={cfg['lambda']}, "
                  f"teacher={cfg['teacher']['teacher_name']}")
        print(f"  ... and {len(configs)-5} more")
        return

    # Create output directories
    LOG_DIR.mkdir(exist_ok=True)
    CHECKPOINT_DIR.mkdir(exist_ok=True)

    # Run training
    # NOTE: This is a scaffold. Actual implementation would:
    # 1. Load teacher model from checkpoint
    # 2. Create compressor model
    # 3. Train with task-aware loss
    # 4. Save checkpoints and metrics

    print("\n=== CODEC TRAINING SCAFFOLD ===")
    print("Actual training requires:")
    print("  1. Working train_compressor.py integration")
    print("  2. Multi-oracle supervision implementation")
    print("  3. Teacher model loading from TSL checkpoints")
    print("\nFor now, this script validates the configuration.")
    print(f"\nReady to train {len(configs)} codec configurations.")


if __name__ == "__main__":
    main()
