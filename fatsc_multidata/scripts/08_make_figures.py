#!/usr/bin/env python3
"""Generate figures from aggregated FATSC results.

This script reads the aggregated results CSV and generates the following figures:
1. Rate-distortion curves across datasets
2. Cross-oracle heatmap (degradation across oracles/horizons)
3. Weight sweep at knee (lambda vs degradation)
4. Feature loss correlation plot

Usage:
    python scripts/08_make_figures.py --results-path runs/results/cross_oracle_results.csv
    python scripts/08_make_figures.py --results-path runs/results/cross_oracle_results.csv --output-dir figs/
"""

from __future__ import annotations

import argparse
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import warnings

# Set style
sns.set_style("whitegrid")
plt.rcParams["figure.figsize"] = (10, 6)
plt.rcParams["font.size"] = 10

# Suppress warnings
warnings.filterwarnings("ignore")


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Generate figures from aggregated FATSC results"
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
        default="figs",
        help="Output directory for figures (default: figs/)",
    )
    parser.add_argument(
        "--dpi",
        type=int,
        default=300,
        help="Figure DPI (default: 300)",
    )
    parser.add_argument(
        "--format",
        type=str,
        default="png",
        choices=["png", "pdf", "svg"],
        help="Figure format (default: png)",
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


def plot_rate_distortion_curves(
    df: pd.DataFrame,
    output_dir: Path,
    dpi: int,
    format: str,
) -> None:
    """Generate rate-distortion curves across datasets.

    Plots degradation_pct vs rate_bits for each dataset.

    Args:
        df: DataFrame with results
        output_dir: Path to output directory
        dpi: Figure DPI
        format: Figure format
    """
    fig, ax = plt.subplots(figsize=(12, 7))

    # Filter rows with rate_bits available
    df_rd = df[df["rate_bits"].notna()].copy()
    df_rd["rate_bits"] = df_rd["rate_bits"].astype(float)

    if df_rd.empty:
        print("[warn] No rate-distortion data available (rate_bits column missing or empty)")
        plt.close(fig)
        return

    # Plot each dataset
    datasets = sorted(df_rd["dataset"].unique())
    colors = sns.color_palette("husl", len(datasets))

    for dataset, color in zip(datasets, colors):
        df_subset = df_rd[df_rd["dataset"] == dataset]
        # Sort by rate_bits for smooth curves
        df_subset = df_subset.sort_values("rate_bits")

        # Plot degradation vs rate
        ax.plot(
            df_subset["rate_bits"],
            df_subset["degradation_pct"],
            "o-",
            label=dataset,
            color=color,
            linewidth=2,
            markersize=6,
            alpha=0.8,
        )

    ax.set_xlabel("Rate (bits/timestep)", fontsize=12, fontweight="bold")
    ax.set_ylabel("Degradation (%)", fontsize=12, fontweight="bold")
    ax.set_title("Rate-Distortion Curves Across Datasets", fontsize=14, fontweight="bold")
    ax.legend(bbox_to_anchor=(1.05, 1), loc="upper left", fontsize=10)
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    output_path = output_dir / f"rate_distortion_curves.{format}"
    plt.savefig(output_path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    print(f"[saved] Rate-distortion curves: {output_path}")


def plot_cross_oracle_heatmap(
    df: pd.DataFrame,
    output_dir: Path,
    dpi: int,
    format: str,
) -> None:
    """Generate cross-oracle heatmap (degradation across oracles/horizons).

    Creates a heatmap showing degradation percentage for each oracle-horizon pair,
    averaged across datasets.

    Args:
        df: DataFrame with results
        output_dir: Path to output directory
        dpi: Figure DPI
        format: Figure format
    """
    # Group by oracle_name and horizon, compute mean degradation
    if "oracle_name" not in df.columns or "horizon" not in df.columns:
        print("[warn] Missing oracle_name or horizon columns, skipping heatmap")
        return

    df_heatmap = df.groupby(["oracle_name", "horizon"])["degradation_pct"].mean().unstack()

    if df_heatmap.empty:
        print("[warn] No data available for cross-oracle heatmap")
        return

    fig, ax = plt.subplots(figsize=(10, 8))

    # Create heatmap
    sns.heatmap(
        df_heatmap,
        annot=True,
        fmt=".2f",
        cmap="YlOrRd",
        cbar_kws={"label": "Degradation (%)"},
        linewidths=0.5,
        ax=ax,
    )

    ax.set_xlabel("Horizon", fontsize=12, fontweight="bold")
    ax.set_ylabel("Oracle", fontsize=12, fontweight="bold")
    ax.set_title("Cross-Oracle Degradation Heatmap", fontsize=14, fontweight="bold")

    plt.tight_layout()
    output_path = output_dir / f"cross_oracle_heatmap.{format}"
    plt.savefig(output_path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    print(f"[saved] Cross-oracle heatmap: {output_path}")


def plot_weight_sweep(
    df: pd.DataFrame,
    output_dir: Path,
    dpi: int,
    format: str,
) -> None:
    """Generate weight sweep plot (lambda vs degradation).

    Shows how degradation varies with lambda weighting parameter,
    typically at the knee point of the rate-distortion curve.

    Args:
        df: DataFrame with results
        output_dir: Path to output directory
        dpi: Figure DPI
        format: Figure format
    """
    # Filter rows with lambda available
    if "lambda" not in df.columns:
        print("[warn] Lambda column not found, skipping weight sweep plot")
        return

    df_lambda = df[df["lambda"].notna()].copy()
    df_lambda["lambda"] = df_lambda["lambda"].astype(float)

    if df_lambda.empty:
        print("[warn] No lambda data available, skipping weight sweep plot")
        return

    fig, ax = plt.subplots(figsize=(10, 6))

    # Group by dataset and plot
    datasets = sorted(df_lambda["dataset"].unique())
    colors = sns.color_palette("husl", len(datasets))

    for dataset, color in zip(datasets, colors):
        df_subset = df_lambda[df_lambda["dataset"] == dataset]
        df_subset = df_subset.sort_values("lambda")

        ax.plot(
            df_subset["lambda"],
            df_subset["degradation_pct"],
            "o-",
            label=dataset,
            color=color,
            linewidth=2,
            markersize=6,
            alpha=0.8,
        )

    ax.set_xlabel("Lambda (weight)", fontsize=12, fontweight="bold")
    ax.set_ylabel("Degradation (%)", fontsize=12, fontweight="bold")
    ax.set_title("Weight Sweep: Lambda vs Degradation at Knee", fontsize=14, fontweight="bold")
    ax.legend(fontsize=10)
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    output_path = output_dir / f"weight_sweep_lambda.{format}"
    plt.savefig(output_path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    print(f"[saved] Weight sweep plot: {output_path}")


def plot_feature_loss_correlation(
    df: pd.DataFrame,
    output_dir: Path,
    dpi: int,
    format: str,
) -> None:
    """Generate feature loss correlation plot.

    Correlates degradation_pct with feature loss metrics (acf_l2, pacf_l2, etc.).

    Args:
        df: DataFrame with results
        output_dir: Path to output directory
        dpi: Figure DPI
        format: Figure format
    """
    feature_cols = ["acf_l2", "pacf_l2", "psd_l2", "xcorr_l2", "diff_dist_kl"]
    available_features = [col for col in feature_cols if col in df.columns]

    if not available_features:
        print("[warn] No feature loss columns found, skipping correlation plot")
        return

    # Filter rows where feature metrics are available
    df_features = df[df[available_features].notna().all(axis=1)].copy()

    if df_features.empty:
        print("[warn] No data with feature loss metrics, skipping correlation plot")
        return

    # Compute correlation matrix
    cols_to_correlate = ["degradation_pct"] + available_features
    corr_matrix = df_features[cols_to_correlate].corr()

    # Plot correlation with degradation
    n_features = len(available_features)
    fig, axes = plt.subplots(1, n_features, figsize=(4 * n_features, 4))
    if n_features == 1:
        axes = [axes]

    for i, feature in enumerate(available_features):
        ax = axes[i]
        df_sub = df_features[[feature, "degradation_pct"]].dropna()

        ax.scatter(
            df_sub[feature],
            df_sub["degradation_pct"],
            alpha=0.6,
            edgecolors="black",
            linewidth=0.5,
        )

        # Add trend line
        if len(df_sub) > 2:
            z = np.polyfit(df_sub[feature], df_sub["degradation_pct"], 1)
            p = np.poly1d(z)
            x_line = np.linspace(df_sub[feature].min(), df_sub[feature].max(), 100)
            ax.plot(x_line, p(x_line), "r--", alpha=0.8, linewidth=2)

        ax.set_xlabel(feature, fontsize=10, fontweight="bold")
        ax.set_ylabel("Degradation (%)", fontsize=10, fontweight="bold")
        ax.grid(True, alpha=0.3)

        # Add correlation coefficient to title
        corr = corr_matrix.loc["degradation_pct", feature]
        ax.set_title(f"{feature}\n(r={corr:.3f})", fontsize=11)

    plt.suptitle("Feature Loss vs Degradation Correlation", fontsize=14, fontweight="bold")
    plt.tight_layout()
    output_path = output_dir / f"feature_loss_correlation.{format}"
    plt.savefig(output_path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    print(f"[saved] Feature loss correlation: {output_path}")


def main() -> None:
    """Main execution."""
    args = parse_args()

    print("=" * 60)
    print("FATSC Figure Generation Script")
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

    # Prepare output directory
    output_dir = prepare_output_dir(Path(args.output_dir))

    # Generate figures
    print("\n[step 1/4] Generating rate-distortion curves...")
    plot_rate_distortion_curves(df, output_dir, args.dpi, args.format)

    print("\n[step 2/4] Generating cross-oracle heatmap...")
    plot_cross_oracle_heatmap(df, output_dir, args.dpi, args.format)

    print("\n[step 3/4] Generating weight sweep plot...")
    plot_weight_sweep(df, output_dir, args.dpi, args.format)

    print("\n[step 4/4] Generating feature loss correlation...")
    plot_feature_loss_correlation(df, output_dir, args.dpi, args.format)

    print("\n" + "=" * 60)
    print(f"[done] All figures saved to {output_dir}")
    print("=" * 60)


if __name__ == "__main__":
    main()
