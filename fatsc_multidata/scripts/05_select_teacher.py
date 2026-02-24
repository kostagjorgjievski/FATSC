#!/usr/bin/env python3
"""Select best oracle (teacher) per dataset based on validation MSE.

This script:
- Reads oracle_leaderboard.csv for all successful runs
- Parses training logs to extract best validation loss
- Selects the oracle with lowest val MSE as teacher per dataset
- Outputs teacher_leaderboard.csv with columns:
  dataset, teacher_name, teacher_val_mse, teacher_test_mse

Usage:
    python scripts/05_select_teacher.py [--runs-root runs]
"""

from __future__ import annotations

import argparse
import os
import logging
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional

import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s: %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class OracleMetrics:
    dataset: str
    model: str
    run_dir: Path
    val_mse: Optional[float]  # Best validation loss across all epochs
    test_mse: Optional[float]  # Final test MSE from oracle leaderboard


def parse_val_loss_from_log(log_path: Path) -> Optional[float]:
    """Parse training log to find best validation loss (minimum across all epochs).

    Args:
        log_path: Path to stdout.log file

    Returns:
        Best validation loss, or None if not found
    """
    if not log_path.exists():
        return None

    try:
        content = log_path.read_text()
    except (IOError, OSError) as e:
        logger.warning(f"Failed to read log file {log_path}: {e}")
        return None

    best_val_loss = None

    # Pattern to match epoch summary lines like:
    # Epoch: 1, Steps: 265 | Train Loss: 0.4338072 Vali Loss: 0.7237915 Test Loss: 0.4356647
    pattern = r"Epoch:\s+\d+,\s+Steps:\s+\d+\s+\|\s+Train Loss:\s+[\d.eE+-]+\s+Vali Loss:\s+([\d.eE+-]+)"

    for match in re.finditer(pattern, content):
        try:
            val_loss = float(match.group(1))
            # Validate val_loss is positive and not NaN
            if not (val_loss > 0 and not pd.isna(val_loss)):
                logger.warning(f"Invalid val_loss {val_loss} in {log_path}, skipping")
                continue
            if best_val_loss is None or val_loss < best_val_loss:
                best_val_loss = val_loss
        except (ValueError, IndexError) as e:
            logger.warning(f"Failed to parse val_loss in {log_path}: {e}")

    return best_val_loss


def load_oracle_leaderboard(runs_root: Path) -> pd.DataFrame:
    """Load oracle leaderboard CSV.

    Args:
        runs_root: Path to runs directory

    Returns:
        DataFrame with oracle results
    """
    leaderboard_path = runs_root / "results" / "oracle_leaderboard.csv"
    if not leaderboard_path.exists():
        raise FileNotFoundError(
            f"Oracle leaderboard not found at {leaderboard_path}. Run scripts/03_train_oracles_h96_all.py first."
        )

    try:
        df = pd.read_csv(leaderboard_path)
        # Validate required columns exist
        required_columns = ['dataset', 'model', 'status', 'run_dir', 'mse']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            raise ValueError(f"Oracle leaderboard missing required columns: {missing_columns}")
        return df
    except (pd.errors.EmptyDataError, IOError, OSError) as e:
        raise RuntimeError(f"Failed to load oracle leaderboard from {leaderboard_path}: {e}") from e


def collect_oracle_metrics(runs_root: Path, oracle_df: pd.DataFrame) -> List[OracleMetrics]:
    """Collect metrics for all successful oracles.

    Args:
        runs_root: Path to runs directory
        oracle_df: Oracle leaderboard DataFrame

    Returns:
        List of OracleMetrics for successful runs
    """
    metrics_list = []

    # Filter for successful runs only
    successful = oracle_df[oracle_df["status"] == "done"].copy()

    for _, row in successful.iterrows():
        dataset = row["dataset"]
        model = row["model"]

        # Robust path handling: strip "runs/" prefix if present, then resolve relative to runs_root
        run_dir_str = str(row["run_dir"])
        if run_dir_str.startswith("runs/"):
            run_dir_str = run_dir_str[len("runs/"):]
        elif run_dir_str.startswith("runs"):
            run_dir_str = run_dir_str[len("runs"):]

        run_dir = runs_root / run_dir_str
        test_mse = row["mse"] if pd.notna(row["mse"]) else None

        # Parse validation loss from stdout.log
        log_path = run_dir / "stdout.log"
        val_mse = parse_val_loss_from_log(log_path)

        metrics = OracleMetrics(
            dataset=dataset,
            model=model,
            run_dir=run_dir,
            val_mse=val_mse,
            test_mse=test_mse
        )
        metrics_list.append(metrics)

    return metrics_list


def select_teachers(metrics_list: List[OracleMetrics]) -> List[Dict]:
    """Select best teacher per dataset based on lowest validation MSE.

    Args:
        metrics_list: List of OracleMetrics

    Returns:
        List of dicts with teacher selection results
    """
    # Group by dataset
    dataset_metrics: Dict[str, List[OracleMetrics]] = {}
    for metrics in metrics_list:
        if metrics.dataset not in dataset_metrics:
            dataset_metrics[metrics.dataset] = []
        dataset_metrics[metrics.dataset].append(metrics)

    # Select best teacher per dataset
    teacher_results = []
    for dataset, metrics in dataset_metrics.items():
        # Filter to only include oracles with valid val_mse
        valid_metrics = [m for m in metrics if m.val_mse is not None]

        if not valid_metrics:
            logger.warning(f"No oracles with valid val_mse for dataset {dataset}")
            continue

        # Sort by validation MSE, then by model name for deterministic tie-breaking
        valid_metrics.sort(key=lambda m: (m.val_mse, m.model, str(m.run_dir)))
        best = valid_metrics[0]

        teacher_results.append({
            "dataset": dataset,
            "teacher_name": best.model,
            "teacher_val_mse": best.val_mse,
            "teacher_test_mse": best.test_mse,
            "teacher_run_dir": str(best.run_dir),
            "num_candidates": len(valid_metrics),
        })

    # Raise error if no teachers were selected (empty results)
    if not teacher_results:
        raise ValueError(
            "No teachers selected from oracle metrics. "
            "Ensure there are successful runs with valid validation losses."
        )

    return teacher_results


def main() -> None:
    parser = argparse.ArgumentParser(description="Select best oracle teacher per dataset based on validation MSE")
    parser.add_argument(
        "--runs-root",
        default="runs",
        help="Path to runs directory (default: runs)"
    )
    parser.add_argument(
        "--output",
        default="results/teacher_leaderboard.csv",
        help="Output path for teacher leaderboard (default: results/teacher_leaderboard.csv)"
    )
    args = parser.parse_args()

    runs_root = Path(args.runs_root)
    output_path = runs_root / args.output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Verify output directory is writable
    if not os.access(output_path.parent, os.W_OK):
        raise RuntimeError(f"Output directory {output_path.parent} is not writable")

    # Load oracle leaderboard
    logger.info(f"Loading oracle leaderboard from {runs_root / 'results' / 'oracle_leaderboard.csv'}")
    oracle_df = load_oracle_leaderboard(runs_root)
    logger.info(f"  Found {len(oracle_df)} total runs, {len(oracle_df[oracle_df['status'] == 'done'])} successful")

    # Collect metrics for all successful oracles
    metrics_list = collect_oracle_metrics(runs_root, oracle_df)
    logger.info(f"  Collected metrics for {len(metrics_list)} successful oracles")

    # Print summary of validation losses
    logger.info("Validation MSE summary per dataset:")
    for dataset in sorted(set(m.dataset for m in metrics_list)):
        dataset_metrics = [m for m in metrics_list if m.dataset == dataset]
        valid = [m for m in dataset_metrics if m.val_mse is not None]
        if valid:
            logger.info(f"  {dataset}: {len(valid)} oracles with val_mse (best: {min(m.val_mse for m in valid):.6f})")
        else:
            logger.info(f"  {dataset}: No oracles with val_mse")

    # Select teachers
    teacher_results = select_teachers(metrics_list)
    logger.info(f"Selected {len(teacher_results)} teachers")

    # Save teacher leaderboard
    df = pd.DataFrame(teacher_results)
    df = df.sort_values("dataset")

    try:
        df.to_csv(output_path, index=False)
        logger.info(f"Wrote teacher leaderboard to {output_path}")
    except (IOError, OSError) as e:
        raise RuntimeError(f"Failed to write teacher leaderboard to {output_path}: {e}") from e

    # Print results
    logger.info("Selected teachers:")
    print(df[["dataset", "teacher_name", "teacher_val_mse", "teacher_test_mse"]].to_string(index=False))


if __name__ == "__main__":
    main()
