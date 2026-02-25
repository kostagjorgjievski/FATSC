#!/usr/bin/env python3
"""Train H720 oracles for all datasets using Time-Series-Library run.py."""
import subprocess
import sys
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
TSL_ROOT = PROJECT_ROOT / "third_party" / "Time-Series-Library"
RUN_PY = TSL_ROOT / "run.py"

DATASETS = {
    "ETTh1": {"data": "ETTh1", "root": "data/tsl/ETT-small", "data_path": "ETTh1.csv", "freq": "h", "dim": 7, "bs": 16},
    "ETTh2": {"data": "ETTh2", "root": "data/tsl/ETT-small", "data_path": "ETTh2.csv", "freq": "h", "dim": 7, "bs": 16},
    "ETTm1": {"data": "ETTm1", "root": "data/tsl/ETT-small", "data_path": "ETTm1.csv", "freq": "t", "dim": 7, "bs": 16},
    "ETTm2": {"data": "ETTm2", "root": "data/tsl/ETT-small", "data_path": "ETTm2.csv", "freq": "t", "dim": 7, "bs": 16},
    "electricity": {"data": "custom", "root": "data/tsl/ECL", "data_path": "ECL.csv", "freq": "h", "dim": 321, "bs": 8},
    "traffic": {"data": "custom", "root": "data/tsl/Traffic", "data_path": "Traffic.csv", "freq": "h", "dim": 862, "bs": 4},
    "weather": {"data": "custom", "root": "data/tsl/weather", "data_path": "weather.csv", "freq": "h", "dim": 21, "bs": 16},
    "exchange": {"data": "custom", "root": "data/tsl/Exchange", "data_path": "Exchange.csv", "freq": "h", "dim": 8, "bs": 16},
}

MODELS = ["DLinear", "PatchTST", "iTransformer"]
HORIZON = 720

def build_cmd(dataset, model, cfg, gpu):
    model_id = f"{dataset}_h720_{model}"
    root_path = str(PROJECT_ROOT / cfg["root"])
    return [
        sys.executable, str(RUN_PY),
        "--task_name", "long_term_forecast",
        "--is_training", "1",
        "--model_id", model_id,
        "--model", model,
        "--data", cfg["data"],
        "--root_path", root_path,
        "--data_path", cfg["data_path"],
        "--features", "M",
        "--target", "OT",
        "--freq", cfg["freq"],
        "--seq_len", str(HORIZON),
        "--label_len", str(HORIZON // 2),
        "--pred_len", str(HORIZON),
        "--enc_in", str(cfg["dim"]),
        "--dec_in", str(cfg["dim"]),
        "--c_out", str(cfg["dim"]),
        "--itr", "1",
        "--batch_size", str(cfg["bs"]),
        "--train_epochs", "10",
        "--patience", "3",
        "--learning_rate", "0.0001",
        "--gpu", "0",
    ]

def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", nargs="+", default=MODELS)
    ap.add_argument("--datasets", nargs="+", default=list(DATASETS.keys()))
    ap.add_argument("--gpu-start", type=int, default=0)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    gpu = args.gpu_start
    procs = []
    log_dir = PROJECT_ROOT / "logs"
    log_dir.mkdir(exist_ok=True)
    
    for model in args.models:
        for ds in args.datasets:
            cfg = DATASETS[ds]
            cmd = build_cmd(ds, model, cfg, gpu)
            
            if args.dry_run:
                print(f"GPU {gpu}: {ds} {model}")
            else:
                print(f"Starting: {ds} {model} on GPU {gpu}")
                env_full = os.environ.copy()
                env_full["CUDA_VISIBLE_DEVICES"] = str(gpu)
                log_file = open(str(log_dir / f"{ds}_{model}_h720.log"), "w")
                p = subprocess.Popen(cmd, cwd=str(TSL_ROOT), env=env_full,
                                     stdout=log_file, stderr=subprocess.STDOUT)
                procs.append((p, log_file))
            gpu = (gpu + 1) % 10
    
    if not args.dry_run:
        print(f"Waiting for {len(procs)} processes...")
        for p, log_file in procs:
            p.wait()
            log_file.close()
        print("All done.")

if __name__ == "__main__":
    main()
