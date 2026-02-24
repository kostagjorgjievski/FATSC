#!/usr/bin/env python3
"""Aggregate evaluation results from individual runs into canonical CSV.

This script reads all results.json files from completed runs and aggregates
them into a single CSV file matching the REQUIRED_COLUMNS schema.

Usage:
    python scripts/07_aggregate_results.py
    python scripts/07_aggregate_results.py --output-path custom_output.csv
    python scripts/07_aggregate_results.py --runs-root /path/to/runs
"""

from __future__ import annotations

import argparse
import json
import sys
import warnings
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List, Optional

import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent

# Import results schema
sys.path.insert(0, str(PROJECT_ROOT / "src"))
from utils.results_schema import REQUIRED_COLUMNS, OPTIONAL_COLUMNS


def parse_args() -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Aggregate evaluation results from individual runs into canonical CSV",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Default: aggregate all runs in project's runs/ directory
  python scripts/07_aggregate_results.py

  # Specify custom runs root directory
  python scripts/07_aggregate_results.py --runs-root /path/to/runs

  # Specify custom output path
  python scripts/07_aggregate_results.py --output-path /path/to/output.csv

  # Combine both options
  python scripts/07_aggregate_results.py --runs-root /path/to/runs --output-path results.csv
        """
    )
    
    parser.add_argument(
        "--runs-root",
        type=Path,
        default=PROJECT_ROOT / "runs",
        help="Path to directory containing run subdirectories (default: %(default)s)",
    )
    
    parser.add_argument(
        "--output-path",
        type=Path,
        default=None,
        help="Path to output CSV file (default: runs_root/results/aggregated_results.csv)",
    )
    
    return parser.parse_args()


def find_results_files(runs_root: Path) -> List[Path]:
    """Find all results.json files in run directories.
    
    Args:
        runs_root: Path to directory containing run subdirectories
        
    Returns:
        List of paths to results.json files
    """
    if not runs_root.exists():
        raise FileNotFoundError(f"Runs root directory not found: {runs_root}")
    
    if not runs_root.is_dir():
        raise NotADirectoryError(f"Runs root is not a directory: {runs_root}")
    
    # Find all results.json files in immediate subdirectories
    results_files = list(runs_root.glob("*/results.json"))
    
    return sorted(results_files)


def load_result_file(results_path: Path) -> Optional[Dict[str, Any]]:
    """Load a single results.json file.
    
    Args:
        results_path: Path to results.json file
        
    Returns:
        Dictionary with result data, or None if loading fails
    """
    try:
        data = json.loads(results_path.read_text())
        return data
    except (json.JSONDecodeError, IOError) as e:
        warnings.warn(f"Failed to load {results_path}: {e}")
        return None
    except Exception as e:
        warnings.warn(f"Unexpected error loading {results_path}: {e}")
        return None


def validate_row(row: Dict[str, Any], source: str) -> bool:
    """Validate that a row contains all required columns.
    
    Args:
        row: Dictionary of result values
        source: Source identifier (for error messages)
        
    Returns:
        True if valid, False otherwise
    """
    missing = [col for col in REQUIRED_COLUMNS if col not in row]
    
    if missing:
        warnings.warn(f"Skipping {source}: missing required columns: {missing}")
        return False
    
    return True


def aggregate_results(results_files: List[Path]) -> pd.DataFrame:
    """Aggregate results from all results.json files.
    
    Args:
        results_files: List of paths to results.json files
        
    Returns:
        DataFrame with aggregated results
    """
    if not results_files:
        print("[warn] No results.json files found in runs directories")
        return pd.DataFrame(columns=REQUIRED_COLUMNS)
    
    rows = []
    skipped = 0
    
    for results_path in results_files:
        row = load_result_file(results_path)
        
        if row is None:
            skipped += 1
            continue
        
        # Add source path for debugging
        source = f"{results_path.parent.name}"
        
        if not validate_row(row, source):
            skipped += 1
            continue
        
        # Add run_id as metadata (not part of schema)
        row["_run_id"] = source
        rows.append(row)
    
    if rows:
        print(f"[info] Loaded {len(rows)} valid result(s) from {len(results_files)} run(s)")
        if skipped > 0:
            print(f"[warn] Skipped {skipped} run(s) due to errors or missing data")
        
        df = pd.DataFrame(rows)
        
        # Move _run_id to first column for reference
        cols = ["_run_id"] + [c for c in df.columns if c != "_run_id"]
        df = df[cols]
        
        return df
    else:
        print(f"[warn] No valid results found (skipped {skipped} runs)")
        return pd.DataFrame(columns=REQUIRED_COLUMNS)


def write_results(df: pd.DataFrame, output_path: Path) -> None:
    """Write aggregated results to CSV file.
    
    Args:
        df: DataFrame with results
        output_path: Path to output CSV file
    """
    # Create output directory if needed
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Drop _run_id column if present (it's metadata, not part of schema)
    if "_run_id" in df.columns:
        df_export = df.drop(columns=["_run_id"])
    else:
        df_export = df
    
    # Ensure all required columns exist (even if empty)
    for col in REQUIRED_COLUMNS:
        if col not in df_export.columns:
            df_export[col] = None
    
    # Reorder columns to match schema
    # Include required columns first, then any optional columns present
    columns_to_export = REQUIRED_COLUMNS.copy()
    for col in df_export.columns:
        if col not in columns_to_export and col in OPTIONAL_COLUMNS:
            columns_to_export.append(col)
    
    # Filter to only columns that exist
    columns_to_export = [c for c in columns_to_export if c in df_export.columns]
    df_export = df_export[columns_to_export]
    
    # Write CSV
    df_export.to_csv(output_path, index=False)
    print(f"[done] Results written to {output_path}")
    
    # Print summary statistics
    print(f"\n[summary] Total rows: {len(df_export)}")
    print(f"[summary] Columns: {len(df_export.columns)}")
    
    if len(df_export) > 0:
        print(f"\n[summary] Results by dataset:")
        if "dataset" in df_export.columns:
            print(df_export.groupby("dataset").size().to_string())


def main() -> None:
    """Main entry point."""
    args = parse_args()
    
    # Determine output path
    if args.output_path is None:
        output_path = args.runs_root / "results" / "aggregated_results.csv"
    else:
        output_path = args.output_path
    
    print(f"[info] Aggregating results from: {args.runs_root}")
    print(f"[info] Output path: {output_path}")
    print()
    
    try:
        # Find all results files
        results_files = find_results_files(args.runs_root)
        print(f"[info] Found {len(results_files)} results.json file(s)")
        
        if not results_files:
            print("[warn] No results.json files found. Nothing to aggregate.")
            # Create empty CSV with headers
            output_path.parent.mkdir(parents=True, exist_ok=True)
            pd.DataFrame(columns=REQUIRED_COLUMNS).to_csv(output_path, index=False)
            print(f"[done] Empty CSV created at {output_path}")
            return
        
        # Aggregate results
        df = aggregate_results(results_files)
        
        # Write results
        write_results(df, output_path)
        
    except FileNotFoundError as e:
        print(f"[error] {e}")
        sys.exit(1)
    except NotADirectoryError as e:
        print(f"[error] {e}")
        sys.exit(1)
    except Exception as e:
        print(f"[error] Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
