#!/usr/bin/env python3
"""Fix OOM issues for PatchTST H720 on electricity and traffic."""
import subprocess
import sys
import os
from pathlib import Path

PROJECT_ROOT = Path("/home/kosta/projects/FATSC/fatsc_multidata")
TSL_ROOT = PROJECT_ROOT / "third_party" / "Time-Series-Library"
RUN_PY = TSL_ROOT / "run.py"

FIXES = [
    {"dataset": "electricity", "data": "custom", "root": "data/tsl/ECL", "data_path": "ECL.csv", "freq": "h", "dim": 321, "bs": 4},
    {"dataset": "traffic", "data": "custom", "root": "data/tsl/Traffic", "data_path": "Traffic.csv", "freq": "h", "dim": 862, "bs": 2},
]

HORIZON = 720

def build_cmd(cfg, gpu):
    model_id = f"{cfg['dataset']}_h720_PatchTST_fix"
    root_path = str(PROJECT_ROOT / cfg["root"])
    return [
        sys.executable, str(RUN_PY),
        "--task_name", "long_term_forecast",
        "--is_training", "1",
        "--model_id", model_id,
        "--model", "PatchTST",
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
    log_dir = PROJECT_ROOT / "logs"
    log_dir.mkdir(exist_ok=True)
    
    procs = []
    for i, cfg in enumerate(FIXES):
        gpu = i
        cmd = build_cmd(cfg, gpu)
        print(f"Starting: {cfg['dataset']} PatchTST (bs={cfg['bs']}) on GPU {gpu}")
        
        env_full = os.environ.copy()
        env_full["CUDA_VISIBLE_DEVICES"] = str(gpu)
        log_file = open(str(log_dir / f"{cfg['dataset']}_PatchTST_h720_fix.log"), "w")
        
        p = subprocess.Popen(cmd, cwd=str(TSL_ROOT), env=env_full,
                             stdout=log_file, stderr=subprocess.STDOUT)
        procs.append((p, log_file, cfg['dataset']))
    
    print(f"Waiting for {len(procs)} processes...")
    for p, log_file, ds in procs:
        p.wait()
        log_file.close()
        print(f"Done: {ds}")
    
    print("All fixes complete.")

if __name__ == "__main__":
    main()
