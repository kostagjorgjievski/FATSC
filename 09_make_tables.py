#!/usr/bin/env python3
"""Generate LaTeX tables from aggregated FATSC results.

This script reads the aggregated results CSV and generates the following LaTeX tables:
1. Main cross-oracle table at 4.79 bits
2. Cross-horizon transfer table
3. Teacher leaderboard summary

Usage:
    python scripts/09_make_tables.py --results-path runs/results/cross_oracle_results.csv
    python scripts/09_make_tables.py --results-path runs/results/cross_oracle_results.csv --output-dir tables/
"""

from __future__ import annotations

import argparse
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, List, Optional
import warnings

# Suppress warnings
warnings.filterwarnings("ignore")


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Generate LaTeX tables from aggregated FATSC results"
    )
    parser.add_argument(
        "--results-path",
        type=str,
        default="runs/results/cross_oracle_results.csv",
        help="Path to aggregated results CSV (default: runs/results/cross_oracle_results.csv)",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="tables",
        help="Output directory for LaTeX tables (default: tables/)",
    )
    parser.add_argument(
        "--target-bits",
        type=float,
        default=4.79,
        help="Target bitrate for cross-oracle table (default: 4.79)",
    )
    parser.add_argument(
        "--bits-tolerance",
        type=float,
        default=0.1,
        help="Tolerance for matching target bitrate (default: 0.1)",
    )
    parser.add_argument(
        "--teacher-leaderboard-path",
        type=str,
        default="runs/results/teacher_leaderboard.csv",
        help="Path to teacher leaderboard CSV (default: runs/results/teacher_leaderboard.csv)",
    )
    return parser.parse_args()


def load_results(results_path: Path) -> pd.DataFrame:
    """Load aggregated results CSV.

    Args:
        results_path: Path to results CSV file

    Returns:
        DataFrame with results

    Raises:
        FileNotFoundError: If results file doesn't exist
        ValueError: If required columns are missing
    """
    if not results_path.exists():
        raise FileNotFoundError(f"Results file not found: {results_path}")

    df = pd.read_csv(results_path)
    print(f"[info] Loaded {len(df)} rows from {results_path}")

    # Check for required columns
    required_cols = ["dataset", "horizon", "oracle_name", "mse_raw", "mse_codec", "degradation_pct"]
    missing = [col for col in required_cols if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    return df


def load_teacher_leaderboard(leaderboard_path: Path) -> Optional[pd.DataFrame]:
    """Load teacher leaderboard CSV.

    Args:
        leaderboard_path: Path to teacher leaderboard CSV file

    Returns:
        DataFrame with teacher leaderboard, or None if file doesn't exist
    """
    if not leaderboard_path.exists():
        print(f"[warn] Teacher leaderboard not found: {leaderboard_path}")
        return None

    df = pd.read_csv(leaderboard_path)
    print(f"[info] Loaded {len(df)} rows from {leaderboard_path}")
    return df


def prepare_output_dir(output_dir: Path) -> Path:
    """Create output directory if it doesn't exist.

    Args:
        output_dir: Path to output directory

    Returns:
        Path to output directory
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    print(f"[info] Output directory: {output_dir}")
    return output_dir


def format_value(val: float, precision: int = 4) -> str:
    """Format numeric value for LaTeX.

    Args:
        val: Value to format
        precision: Number of decimal places

    Returns:
        Formatted string
    """
    if pd.isna(val):
        return "--"
    if val == float('inf'):
        return "$\\infty$"
    return f"{val:.{precision}f}"


def make_cross_oracle_table(
    df: pd.DataFrame,
    output_dir: Path,
    target_bits: float,
    bits_tolerance: float,
) -> None:
    """Generate main cross-oracle table at target bitrate.

    Creates a LaTeX table showing degradation across oracles at approximately
    the target bitrate (e.g., 4.79 bits).

    Args:
        df: DataFrame with results
        output_dir: Path to output directory
        target_bits: Target bitrate
        bits_tolerance: Tolerance for matching target bitrate
    """
    # Filter for entries near target bitrate
    if "rate_bits" not in df.columns:
        print("[warn] rate_bits column not found, using all entries")
        df_filtered = df.copy()
    else:
        df_filtered = df[
            (df["rate_bits"].notna()) &
            (abs(df["rate_bits"].astype(float) - target_bits) <= bits_tolerance)
        ].copy()

    if df_filtered.empty:
        print(f"[warn] No data found near {target_bits} bits, skipping cross-oracle table")
        return

    # Group by oracle_name and dataset, compute mean degradation
    pivot = df_filtered.groupby(["oracle_name", "dataset"])["degradation_pct"].mean().unstack()

    if pivot.empty:
        print("[warn] No data available for cross-oracle table")
        return

    # Generate LaTeX table
    latex_table = []

    # Table header
    latex_table.append("\\begin{table}[htbp]")
    latex_table.append("\\centering")
    latex_table.append("\\caption{Cross-Oracle Degradation at ~{:.2f} bits/timestep}".format(target_bits))
    latex_table.append("\\label{tab:cross_oracle}")
    latex_table.append("\\begin{tabular}{l" + "c" * len(pivot.columns) + "}")
    latex_table.append("\\toprule")
    latex_table.append("Oracle & " + " & ".join(pivot.columns) + " \\\\")
    latex_table.append("\\midrule")

    # Table body
    for oracle in pivot.index:
        row = [oracle]
        for dataset in pivot.columns:
            val = pivot.loc[oracle, dataset]
            row.append(format_value(val, precision=2))
        latex_table.append(" & ".join(row) + " \\\\")

    # Table footer
    latex_table.append("\\bottomrule")
    latex_table.append("\\end{tabular}")
    latex_table.append("\\end{table}")

    # Write to file
    output_path = output_dir / "cross_oracle_table.tex"
    with open(output_path, "w") as f:
        f.write("\n".join(latex_table) + "\n")

    print(f"[saved] Cross-oracle table: {output_path}")


def make_cross_horizon_table(
    df: pd.DataFrame,
    output_dir: Path,
) -> None:
    """Generate cross-horizon transfer table.

    Creates a LaTeX table showing how performance transfers across different
    prediction horizons.

    Args:
        df: DataFrame with results
        output_dir: Path to output directory
    """
    # Group by oracle_name and horizon, compute mean degradation
    if "horizon" not in df.columns or "oracle_name" not in df.columns:
        print("[warn] Missing horizon or oracle_name columns, skipping cross-horizon table")
        return

    pivot = df.groupby(["oracle_name", "horizon"])["degradation_pct"].mean().unstack()

    if pivot.empty:
        print("[warn] No data available for cross-horizon table")
        return

    # Sort columns (horizons)
    pivot = pivot.reindex(sorted(pivot.columns), axis=1)

    # Generate LaTeX table
    latex_table = []

    # Table header
    latex_table.append("\\begin{table}[htbp]")
    latex_table.append("\\centering")
    latex_table.append("\\caption{Cross-Horizon Degradation Transfer}")
    latex_table.append("\\label{tab:cross_horizon}")
    latex_table.append("\\begin{tabular}{l" + "c" * len(pivot.columns) + "}")
    latex_table.append("\\toprule")
    latex_table.append("Oracle & " + " & ".join([str(h) for h in pivot.columns]) + " \\\\")
    latex_table.append("\\midrule")

    # Table body
    for oracle in pivot.index:
        row = [oracle]
        for horizon in pivot.columns:
            val = pivot.loc[oracle, horizon]
            row.append(format_value(val, precision=2))
        latex_table.append(" & ".join(row) + " \\\\")

    # Table footer
    latex_table.append("\\bottomrule")
    latex_table.append("\\end{tabular}")
    latex_table.append("\\end{table}")

    # Write to file
    output_path = output_dir / "cross_horizon_table.tex"
    with open(output_path, "w") as f:
        f.write("\n".join(latex_table) + "\n")

    print(f"[saved] Cross-horizon table: {output_path}")


def make_teacher_leaderboard_table(
    df: Optional[pd.DataFrame],
    output_dir: Path,
) -> None:
    """Generate teacher leaderboard summary table.

    Creates a LaTeX table summarizing the best teacher models for each dataset.

    Args:
        df: DataFrame with teacher leaderboard, or None
        output_dir: Path to output directory
    """
    if df is None or df.empty:
        print("[warn] No teacher leaderboard data available, skipping teacher table")
        return

    # Sort by teacher_test_mse and select best per dataset
    if "dataset" not in df.columns or "teacher_test_mse" not in df.columns:
        print("[warn] Missing dataset or teacher_test_mse columns, skipping teacher table")
        return

    df_sorted = df.sort_values(["dataset", "teacher_test_mse"])
    best_teachers = df_sorted.groupby("dataset").first().reset_index()

    # Generate LaTeX table
    latex_table = []

    # Table header
    latex_table.append("\\begin{table}[htbp]")
    latex_table.append("\\centering")
    latex_table.append("\\caption{Best Teacher Models per Dataset}")
    latex_table.append("\\label{tab:teacher_leaderboard}")

    # Determine columns
    cols = ["dataset", "teacher_name", "teacher_test_mse"]
    if "teacher_val_mse" in df.columns:
        cols.append("teacher_val_mse")

    latex_table.append("\\begin{tabular}{" + "l" + "c" * (len(cols) - 1) + "}")
    latex_table.append("\\toprule")
    latex_table.append(" & ".join([c.replace("_", " ").title() for c in cols]) + " \\\\")
    latex_table.append("\\midrule")

    # Table body
    for _, row in best_teachers.iterrows():
        table_row = []
        for col in cols:
            val = row[col]
            if pd.isna(val):
                table_row.append("--")
            elif isinstance(val, float):
                table_row.append(format_value(val, precision=6))
            else:
                table_row.append(str(val))
        latex_table.append(" & ".join(table_row) + " \\\\")

    # Table footer
    latex_table.append("\\bottomrule")
    latex_table.append("\\end{tabular}")
    latex_table.append("\\end{table}")

    # Write to file
    output_path = output_dir / "teacher_leaderboard_table.tex"
    with open(output_path, "w") as f:
        f.write("\n".join(latex_table) + "\n")

    print(f"[saved] Teacher leaderboard table: {output_path}")


def make_mse_comparison_table(
    df: pd.DataFrame,
    output_dir: Path,
    target_bits: float = 4.79,
    bits_tolerance: float = 0.1,
) -> None:
    """Generate MSE comparison table (raw vs codec).

    Creates a LaTeX table comparing MSE on raw vs codec-decoded inputs.

    Args:
        df: DataFrame with results
        output_dir: Path to output directory
        target_bits: Target bitrate
        bits_tolerance: Tolerance for matching target bitrate
    """
    # Filter for entries near target bitrate
    if "rate_bits" not in df.columns:
        print("[warn] rate_bits column not found, using all entries")
        df_filtered = df.copy()
    else:
        df_filtered = df[
            (df["rate_bits"].notna()) &
            (abs(df["rate_bits"].astype(float) - target_bits) <= bits_tolerance)
        ].copy()

    if df_filtered.empty:
        print(f"[warn] No data found near {target_bits} bits, skipping MSE comparison table")
        return

    # Group by oracle_name and dataset
    grouped = df_filtered.groupby(["oracle_name", "dataset"])[["mse_raw", "mse_codec"]].mean()

    if grouped.empty:
        print("[warn] No data available for MSE comparison table")
        return

    # Generate LaTeX table
    latex_table = []

    # Table header
    latex_table.append("\\begin{table}[htbp]")
    latex_table.append("\\centering")
    latex_table.append("\\caption{MSE Comparison: Raw vs Codec at ~{:.2f} bits/timestep}".format(target_bits))
    latex_table.append("\\label{tab:mse_comparison}")

    # Get unique datasets and oracles
    datasets = sorted(df_filtered["dataset"].unique())
    oracles = sorted(df_filtered["oracle_name"].unique())

    latex_table.append("\\begin{tabular}{l" + "cc" * len(datasets) + "}")
    latex_table.append("\\toprule")
    header = ["Oracle"]
    for d in datasets:
        header.extend([d, ""])
    latex_table.append(" & ".join(header) + " \\\\")
    latex_table.append("\\cmidrule(lr){2-" + str(2 + 2 * len(datasets) - 1) + "}")
    subheader = [""]
    for d in datasets:
        subheader.extend(["Raw", "Codec"])
    latex_table.append(" & ".join(subheader) + " \\\\")
    latex_table.append("\\midrule")

    # Table body
    for oracle in oracles:
        row = [oracle]
        for dataset in datasets:
            mse_raw = grouped.loc[(oracle, dataset), "mse_raw"] if (oracle, dataset) in grouped.index else None
            mse_codec = grouped.loc[(oracle, dataset), "mse_codec"] if (oracle, dataset) in grouped.index else None
            row.append(format_value(mse_raw, precision=6))
            row.append(format_value(mse_codec, precision=6))
        latex_table.append(" & ".join(row) + " \\\\")

    # Table footer
    latex_table.append("\\bottomrule")
    latex_table.append("\\end{tabular}")
    latex_table.append("\\end{table}")

    # Write to file
    output_path = output_dir / "mse_comparison_table.tex"
    with open(output_path, "w") as f:
        f.write("\n".join(latex_table) + "\n")

    print(f"[saved] MSE comparison table: {output_path}")


def main() -> None:
    """Main execution."""
    args = parse_args()

    print("=" * 60)
    print("FATSC LaTeX Table Generation Script")
    print("=" * 60)

    # Load data
    results_path = Path(args.results_path)
    try:
        df = load_results(results_path)
    except FileNotFoundError as e:
        print(f"[error] {e}")
        return
    except ValueError as e:
        print(f"[error] {e}")
        return

    # Load teacher leaderboard
    leaderboard_path = Path(args.teacher_leaderboard_path)
    teacher_df = load_teacher_leaderboard(leaderboard_path)

    # Prepare output directory
    output_dir = prepare_output_dir(Path(args.output_dir))

    # Generate tables
    print("\n[step 1/4] Generating cross-oracle table...")
    make_cross_oracle_table(df, output_dir, args.target_bits, args.bits_tolerance)

    print("\n[step 2/4] Generating cross-horizon table...")
    make_cross_horizon_table(df, output_dir)

    print("\n[step 3/4] Generating teacher leaderboard table...")
    make_teacher_leaderboard_table(teacher_df, output_dir)

    print("\n[step 4/4] Generating MSE comparison table...")
    make_mse_comparison_table(df, output_dir, args.target_bits, args.bits_tolerance)

    print("\n" + "=" * 60)
    print(f"[done] All tables saved to {output_dir}")
    print("=" * 60)


if __name__ == "__main__":
    main()
