from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

import pandas as pd

from .results_schema import REQUIRED_COLUMNS


@dataclass
class DatasetStats:
    rows: int
    cols: int
    nan_total: int


def validate_dataset_csv(path: Path) -> DatasetStats:
    if not path.exists():
        raise FileNotFoundError(path)
    if path.stat().st_size == 0:
        raise ValueError(f"Empty file: {path}")

    df = pd.read_csv(path)
    if df.shape[0] == 0 or df.shape[1] == 0:
        raise ValueError(f"No data in: {path}")

    nan_total = int(df.isna().sum().sum())
    return DatasetStats(rows=int(df.shape[0]), cols=int(df.shape[1]), nan_total=nan_total)


def validate_results_schema(csv_path: Path) -> None:
    df = pd.read_csv(csv_path)
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")


def rate_bits_per_timestep(
    *,
    T: int,
    D: int,
    Cz: int,
    ds: int,
    bytes_per_latent: int = 2,
    header_bytes: int = 18,
) -> float:
    if T <= 0 or D <= 0 or Cz <= 0 or ds <= 0:
        raise ValueError("T, D, Cz, ds must be positive")
    payload_bytes = (T // ds) * Cz * bytes_per_latent
    total_bytes = payload_bytes + header_bytes
    return (total_bytes * 8.0) / (T * D)


def validate_rate_accounting(
    *,
    T: int,
    D: int,
    Cz: int,
    ds: int,
    expected_bits: float,
    tol: float = 1e-2,
) -> None:
    computed = rate_bits_per_timestep(T=T, D=D, Cz=Cz, ds=ds)
    if abs(computed - expected_bits) > tol:
        raise ValueError(
            f"Rate mismatch: computed {computed:.4f} vs expected {expected_bits:.4f}"
        )


def validate_expected_datasets(raw_root: Path, expected: Iterable[str]) -> None:
    missing = [name for name in expected if not (raw_root / name).exists()]
    if missing:
        raise FileNotFoundError(f"Missing datasets in {raw_root}: {missing}")
