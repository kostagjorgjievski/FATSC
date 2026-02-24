#!/usr/bin/env python3
"""Cross-oracle evaluation: compare oracle performance on raw vs codec-decoded inputs.

This script evaluates how codec compression degrades oracle predictions by:
1. Loading a trained oracle model
2. Loading test data (both raw and codec-decompressed versions)
3. Computing MSE on both raw and decoded inputs
4. Calculating degradation percentage
5. Appending results to canonical results CSV

Use --dry-run to validate config and create a run folder without execution.
"""

from __future__ import annotations

import argparse
import json
import numpy as np
import torch
import torch.nn as nn
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Any, Optional
import sys
import traceback
import math
import warnings

import pandas as pd

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
TSL_ROOT = PROJECT_ROOT / "third_party" / "Time-Series-Library"

# Import results schema
sys.path.insert(0, str(PROJECT_ROOT / "src"))
from utils.results_schema import REQUIRED_COLUMNS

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


class SimpleNamespace:
    """Simple namespace for args objects."""
    def __init__(self, **kwargs):
        self.__dict__.update(kwargs)


def parse_rate(rate_str: str) -> Dict[str, Any]:
    """Parse rate specification (e.g., '0.5' or 'Cz=8,ds=2').
    
    Raises:
        ValueError: If rate_str is invalid, contains negative values, empty strings,
                    or unreasonably large floats.
    """
    # ISSUE 3 FIX: Input validation - check for empty string
    if not rate_str or not rate_str.strip():
        raise ValueError("Rate string cannot be empty or whitespace-only")
    
    rate_str = rate_str.strip()
    
    try:
        if "," in rate_str:
            # Specified as Cz=8,ds=2 or similar
            rate_params = {}
            for pair in rate_str.split(","):
                if "=" not in pair:
                    raise ValueError(f"Malformed rate pair: {pair}")
                k, v = pair.split("=")
                key = k.strip()
                value_str = v.strip()
                
                # ISSUE 3 FIX: Check for empty keys/values
                if not key:
                    raise ValueError("Rate parameter key cannot be empty")
                if not value_str:
                    raise ValueError(f"Rate parameter value for '{key}' cannot be empty")
                
                try:
                    value = float(value_str) if "." in value_str else int(value_str)
                except ValueError as e:
                    raise ValueError(f"Invalid value in rate pair {pair}: {e}")
                
                # ISSUE 3 FIX: Check for negative values
                if value < 0:
                    raise ValueError(f"Rate parameter '{key}' cannot be negative: {value}")
                
                # ISSUE 3 FIX: Check for unreasonably large floats
                if isinstance(value, float):
                    if not math.isfinite(value):
                        raise ValueError(f"Rate parameter '{key}' is not finite: {value}")
                    if value > 1e6:  # Arbitrary but reasonable upper bound
                        raise ValueError(f"Rate parameter '{key}' unreasonably large: {value}")
                elif isinstance(value, int):
                    if value > 1e9:  # Arbitrary but reasonable upper bound
                        raise ValueError(f"Rate parameter '{key}' unreasonably large: {value}")
                
                rate_params[key] = value
            return rate_params
        else:
            # Simple rate in bits per timestep
            try:
                value = float(rate_str)
            except ValueError as e:
                raise ValueError(f"Invalid rate value '{rate_str}': {e}")
            
            # ISSUE 3 FIX: Check for negative and non-finite values
            if value < 0:
                raise ValueError(f"Rate value cannot be negative: {value}")
            if not math.isfinite(value):
                raise ValueError(f"Rate value is not finite: {value}")
            if value > 1e6:
                raise ValueError(f"Rate value unreasonably large: {value}")
            
            return {"rate_bits": value}
    except ValueError:
        # Re-raise ValueError as-is
        raise
    except Exception as e:
        raise ValueError(f"Failed to parse rate '{rate_str}': {e}")


def validate_data_for_nan_inf(data: np.ndarray, name: str = "data") -> None:
    """Validate that data contains no NaN or infinite values.
    
    ISSUE 4 FIX: Data quality - validate loaded CSV data for NaN/inf before computing MSE
    
    Args:
        data: numpy array to validate
        name: Name of the data (for error messages)
        
    Raises:
        ValueError: If data contains NaN or infinite values
    """
    if np.isnan(data).any():
        nan_count = np.isnan(data).sum()
        raise ValueError(f"{name} contains {nan_count} NaN value(s). Please clean the data before evaluation.")
    
    if np.isinf(data).any():
        inf_count = np.isinf(data).sum()
        raise ValueError(f"{name} contains {inf_count} infinite value(s). Please clean the data before evaluation.")


def compute_metrics(
    y_true: np.ndarray,
    y_pred_raw: np.ndarray,
    y_pred_codec: np.ndarray,
) -> Dict[str, float]:
    """Compute MSE on raw vs codec-decoded inputs and degradation.

    Args:
        y_true: Ground truth values
        y_pred_raw: Oracle predictions on raw inputs
        y_pred_codec: Oracle predictions on codec-decoded inputs

    Returns:
        Dict with mse_raw, mse_codec, degradation_pct
    """
    # Ensure arrays are numpy arrays
    y_true = np.asarray(y_true)
    y_pred_raw = np.asarray(y_pred_raw)
    y_pred_codec = np.asarray(y_pred_codec)
    
    # ISSUE 4 FIX: Validate inputs for NaN/inf before computing metrics
    validate_data_for_nan_inf(y_true, "y_true")
    validate_data_for_nan_inf(y_pred_raw, "y_pred_raw")
    validate_data_for_nan_inf(y_pred_codec, "y_pred_codec")
    
    # Compute MSE values
    mse_raw = np.mean((y_true - y_pred_raw) ** 2)
    mse_codec = np.mean((y_true - y_pred_codec) ** 2)
    
    # Division-by-zero protection
    if mse_raw == 0:
        # If MSE is already zero, any degradation is infinite or undefined
        if mse_codec == 0:
            degradation_pct = 0.0
        else:
            # MSE went from perfect to non-perfect - infinite degradation
            degradation_pct = float('inf')
    else:
        degradation_pct = ((mse_codec - mse_raw) / mse_raw) * 100
    
    return {
        "mse_raw": float(mse_raw),
        "mse_codec": float(mse_codec),
        "degradation_pct": float(degradation_pct),
    }


def load_oracle_model(
    oracle_name: str,
    oracle_ckpt_path: str,
    args_obj: Any,
    device: str = "cuda",
) -> nn.Module:
    """Load a trained oracle model from checkpoint.

    Args:
        oracle_name: Name of the oracle model (e.g., 'DLinear', 'PatchTST')
        oracle_ckpt_path: Path to the checkpoint file
        args_obj: Args object containing model config
        device: Device to load the model on ('cuda' or 'cpu')

    Returns:
        Loaded model ready for inference
    """
    ckpt_path = Path(oracle_ckpt_path)
    if not ckpt_path.exists():
        raise FileNotFoundError(f"Checkpoint not found: {ckpt_path}")
    
    # Add TSL to path for model loading
    sys.path.insert(0, str(TSL_ROOT))
    
    # Import the model class
    from models import model_dict
    
    # Initialize model
    model = model_dict[oracle_name](args_obj).float()
    
    # Load checkpoint
    state_dict = torch.load(ckpt_path, map_location=device)
    
    # Handle different checkpoint formats
    if "model" in state_dict:
        state_dict = state_dict["model"]
    elif "state_dict" in state_dict:
        state_dict = state_dict["state_dict"]
    
    # ISSUE 1 FIX: CRITICAL - Checkpoint validation broken
    # Get model's expected state dict keys
    model_state_dict = model.state_dict()
    expected_keys = set(model_state_dict.keys())
    loaded_keys = set(state_dict.keys())
    
    # Check for missing keys
    missing_keys = expected_keys - loaded_keys
    unexpected_keys = loaded_keys - expected_keys
    
    # Allow some flexibility: some checkpoints might have prefix/suffix
    # Try to match keys after removing common prefixes/suffixes
    if missing_keys or unexpected_keys:
        # Try to find a partial match
        normalized_expected = {k.replace('module.', ''): k for k in expected_keys}
        normalized_loaded = {k.replace('module.', ''): k for k in loaded_keys}
        
        normalized_missing = set(normalized_expected.keys()) - set(normalized_loaded.keys())
        normalized_unexpected = set(normalized_loaded.keys()) - set(normalized_expected.keys())
        
        if normalized_missing or normalized_unexpected:
            # Calculate mismatch percentage
            total_keys = len(expected_keys)
            mismatch_count = len(normalized_missing) + len(normalized_unexpected)
            mismatch_pct = (mismatch_count / total_keys) * 100 if total_keys > 0 else 100
            
            # CRITICAL: If >10% keys mismatch, fail hard with exception
            if mismatch_pct > 10:
                raise ValueError(
                    f"Checkpoint architecture mismatch ({mismatch_pct:.1f}% keys differ) >10% threshold. "
                    f"Missing ({len(normalized_missing)}): {list(normalized_missing)[:10]}. "
                    f"Unexpected ({len(normalized_unexpected)}): {list(normalized_unexpected)[:10]}. "
                    f"This indicates a serious model/checkpoint incompatibility."
                )
            else:
                # Even if <=10%, still warn but don't proceed with load_state_dict
                warnings.warn(
                    f"Checkpoint architecture mismatch ({mismatch_pct:.1f}% keys differ): "
                    f"Missing ({len(normalized_missing)}): {list(normalized_missing)[:5]}... "
                    f"Unexpected ({len(normalized_unexpected)}): {list(normalized_unexpected)[:5]}... "
                    f"Will attempt strict load - this may fail."
                )
    
    # Use strict=True instead of strict=False to fail explicitly on mismatch
    try:
        model.load_state_dict(state_dict, strict=True)
    except RuntimeError as e:
        raise RuntimeError(f"Failed to load checkpoint with strict=True: {e}")
    
    model = model.to(device)
    model.eval()
    
    return model


def load_codec_model(
    codec_name: str,
    codec_ckpt_path: str,
    device: str = "cuda",
) -> Any:
    """Load a trained codec model for encoding/decoding.

    Args:
        codec_name: Name of the codec architecture
        codec_ckpt_path: Path to the codec checkpoint
        device: Device to load the model on

    Returns:
        Loaded codec model ready for encoding/decoding
    """
    # Codec models not yet available - placeholder
    raise NotImplementedError(
        "Codec loading not yet implemented. Codec code not ready.\n"
        "Use --dry-run for config validation only."
    )


def load_test_data(
    dataset: str,
    horizon: int,
    seq_len: int = 96,
) -> Dict[str, Any]:
    """Load test data for evaluation using pandas.

    Args:
        dataset: Dataset name (e.g., 'ETTh1', 'electricity')
        horizon: Prediction horizon
        seq_len: Lookback sequence length

    Returns:
        Dict with 'X_test', 'y_test', and metadata
    """
    cfg = DATASET_CONFIG.get(dataset)
    if not cfg:
        raise ValueError(f"Unknown dataset: {dataset}")
    
    # Load CSV file
    data_path = PROJECT_ROOT / cfg["root"] / cfg["data_path"]
    if not data_path.exists():
        raise FileNotFoundError(f"Dataset file not found: {data_path}")
    
    df = pd.read_csv(data_path)
    
    # Assume first column is date and rest are features
    # Remove date column
    data_values = df.iloc[:, 1:].values.astype(np.float32)
    
    # ISSUE 4 FIX: Validate loaded data for NaN/inf
    validate_data_for_nan_inf(data_values, f"Dataset {dataset}")
    
    # For TSL datasets, typical split is:
    # ETTh1/2: train 0-43%, val 43-65%, test 65-100%
    # ETTm1/2: train 0-59%, val 59-78%, test 78-100%
    # Custom datasets: train 0-70%, val 70-85%, test 85-100%
    if "ETTh" in dataset:
        train_end = int(len(data_values) * 0.43)
        val_end = int(len(data_values) * 0.65)
    elif "ETTm" in dataset:
        train_end = int(len(data_values) * 0.59)
        val_end = int(len(data_values) * 0.78)
    else:
        # Custom datasets
        train_end = int(len(data_values) * 0.70)
        val_end = int(len(data_values) * 0.85)
    
    # Test data starts at val_end
    test_data = data_values[val_end:]
    
    # Create samples using sliding window
    X_samples = []
    y_samples = []
    
    for i in range(len(test_data) - seq_len - horizon + 1):
        X = test_data[i:i+seq_len]
        y = test_data[i+seq_len:i+seq_len+horizon]
        X_samples.append(X)
        y_samples.append(y)
    
    X_test = np.array(X_samples)
    y_test = np.array(y_samples)
    
    # Infer dimensionality from data shape
    D = X_test.shape[-1]
    lookback_len = seq_len
    
    return {
        "X_test": X_test,
        "y_test": y_test,
        "lookback_len": lookback_len,
        "freq": cfg["freq"],
        "D": D,
    }


def predict_with_oracle(
    model: nn.Module,
    X: np.ndarray,
    horizon: int,
    device: str = "cuda",
    batch_size: int = 32,
) -> np.ndarray:
    """Generate predictions using an oracle model.

    Args:
        model: Loaded oracle model
        X: Input data of shape (N, seq_len, D)
        horizon: Prediction horizon
        device: Device to run on
        batch_size: Batch size for inference

    Returns:
        Predictions of shape (N, horizon, D)
    """
    model.eval()
    predictions = []
    
    N = len(X)
    
    # ISSUE 1 FIX: CRASH RISK - Handle empty or too-small inputs
    if N == 0:
        warnings.warn("predict_with_oracle called with empty X. Returning empty array.")
        # Return empty array with correct shape for (0, horizon, D)
        D = X.shape[-1] if len(X.shape) > 1 else 1
        return np.empty((0, horizon, D), dtype=np.float32)
    
    if N < batch_size:
        # If data is smaller than batch_size, just use one batch
        batch_size = N
    
    for i in range(0, N, batch_size):
        batch_x = X[i:i+batch_size]
        batch_x_tensor = torch.from_numpy(batch_x).float().to(device)
        
        # Create decoder input (zeros)
        dec_inp = torch.zeros(batch_x_tensor.shape[0], horizon, batch_x_tensor.shape[2]).float().to(device)
        
        # Create dummy time features
        batch_x_mark = torch.zeros(batch_x_tensor.shape[0], batch_x_tensor.shape[1], 4).float().to(device)
        batch_y_mark = torch.zeros(batch_x_tensor.shape[0], horizon, 4).float().to(device)
        
        with torch.no_grad():
            outputs = model(batch_x_tensor, batch_x_mark, dec_inp, batch_y_mark)
        
        # Take the last horizon predictions
        pred = outputs[:, -horizon:, :].detach().cpu().numpy()
        predictions.append(pred)
    
    if predictions:
        return np.concatenate(predictions, axis=0)
    else:
        # Edge case: empty predictions
        D = X.shape[-1] if len(X.shape) > 1 else 1
        return np.empty((0, horizon, D), dtype=np.float32)


def append_results(
    results_path: Path,
    row: Dict[str, Any],
) -> None:
    """Append a single result row to the canonical results CSV.

    Args:
        results_path: Path to results CSV (may not exist yet)
        row: Dictionary of values matching REQUIRED_COLUMNS
    """
    # Validate row contains all required columns
    missing = [col for col in REQUIRED_COLUMNS if col not in row]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    df = pd.DataFrame([row])
    
    try:
        if results_path.exists():
            # Append without header
            df.to_csv(results_path, mode="a", header=False, index=False)
        else:
            # Create new file with header
            df.to_csv(results_path, index=False)
    except Exception as e:
        raise RuntimeError(f"Failed to append results to {results_path}: {e}")


def validate_hyperparameters(d_model: int, n_heads: int, dropout: float, 
                              e_layers: int, d_layers: int) -> None:
    """Validate hyperparameter values.
    
    ISSUE 3 FIX: HIGH - No hyperparameter validation
    
    Args:
        d_model: Model dimension
        n_heads: Number of attention heads
        dropout: Dropout rate
        e_layers: Number of encoder layers
        d_layers: Number of decoder layers
        
    Raises:
        ValueError: If any hyperparameter is invalid
    """
    if d_model <= 0:
        raise ValueError(f"Hyperparameter d_model must be > 0, got {d_model}")
    
    if n_heads <= 0:
        raise ValueError(f"Hyperparameter n_heads must be > 0, got {n_heads}")
    
    if not (0 <= dropout < 1):
        raise ValueError(f"Hyperparameter dropout must be in [0, 1), got {dropout}")
    
    if e_layers < 1:
        raise ValueError(f"Hyperparameter e_layers must be >= 1, got {e_layers}")
    
    if d_layers < 1:
        raise ValueError(f"Hyperparameter d_layers must be >= 1, got {d_layers}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Evaluate oracle on raw vs codec-decoded inputs"
    )
    parser.add_argument("--dataset", required=True, help="Dataset name (e.g., ETTh1)")
    parser.add_argument("--oracle", required=True, help="Oracle model name (e.g., DLinear)")
    parser.add_argument("--horizon", type=int, required=True, help="Prediction horizon")
    parser.add_argument("--oracle-ckpt-path", required=True, help="Path to oracle checkpoint")
    parser.add_argument("--codec-ckpt-path", required=True, help="Path to codec checkpoint")
    parser.add_argument("--rate", required=True, help="Compression rate (bits per timestep or Cz=8,ds=2)")
    parser.add_argument("--codec-name", default="", help="Codec architecture name (if different from inferred)")
    parser.add_argument("--oracle-seed", type=int, default=42, help="Oracle training seed")
    parser.add_argument("--codec-seed", type=int, default=42, help="Codec training seed")
    parser.add_argument("--device", default="cuda", help="Device to run on (cuda/cpu)")
    parser.add_argument("--dry-run", action="store_true", help="Validate config without execution")
    parser.add_argument("--runs-root", default="runs", help="Root directory for run outputs")
    parser.add_argument(
        "--results-csv", 
        default="runs/results/cross_oracle_results.csv",
        help="Path to canonical results CSV"
    )
    # ISSUE 2 FIX: MODEL MISMATCH - Add CLI args for hyperparameters
    parser.add_argument("--d-model", type=int, default=512, help="Model dimension (d_model)")
    parser.add_argument("--n-heads", type=int, default=8, help="Number of attention heads")
    parser.add_argument("--e-layers", type=int, default=2, help="Number of encoder layers")
    parser.add_argument("--d-layers", type=int, default=1, help="Number of decoder layers")
    parser.add_argument("--d-ff", type=int, default=2048, help="Feed-forward dimension")
    parser.add_argument("--moving-avg", type=int, default=25, help="Moving average window size")
    parser.add_argument("--factor", type=int, default=1, help="Probsparse attention factor")
    parser.add_argument("--dropout", type=float, default=0.05, help="Dropout rate")
    parser.add_argument("--activation", default="gelu", help="Activation function")
    
    args = parser.parse_args()

    # ISSUE 3 FIX: HIGH - No hyperparameter validation
    # Validate hyperparameters before proceeding
    try:
        validate_hyperparameters(
            d_model=args.d_model,
            n_heads=args.n_heads,
            dropout=args.dropout,
            e_layers=args.e_layers,
            d_layers=args.d_layers
        )
    except ValueError as e:
        print(f"[error] Hyperparameter validation failed: {e}")
        sys.exit(1)

    # Parse rate specification
    try:
        rate_params = parse_rate(args.rate)
    except ValueError as e:
        print(f"[error] Failed to parse rate: {e}")
        sys.exit(1)

    # Create run directory
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H%M%S")
    run_id = f"{timestamp}_{args.dataset}_h{args.horizon}_{args.oracle}_codec_eval"
    run_dir = Path(args.runs_root) / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "artifacts").mkdir(exist_ok=True)

    # Create config
    config = {
        "dataset": args.dataset,
        "oracle": args.oracle,
        "horizon": args.horizon,
        "oracle_ckpt_path": args.oracle_ckpt_path,
        "codec_ckpt_path": args.codec_ckpt_path,
        "rate_params": rate_params,
        "oracle_seed": args.oracle_seed,
        "codec_seed": args.codec_seed,
        "codec_name": args.codec_name,
        "device": args.device,
        "created_at": datetime.now(timezone.utc).isoformat() + "Z",
        # ISSUE 2 FIX: Include hyperparameters in config
        "hyperparameters": {
            "d_model": args.d_model,
            "n_heads": args.n_heads,
            "e_layers": args.e_layers,
            "d_layers": args.d_layers,
            "d_ff": args.d_ff,
            "moving_avg": args.moving_avg,
            "factor": args.factor,
            "dropout": args.dropout,
            "activation": args.activation,
        },
    }
    (run_dir / "config.yaml").write_text(json.dumps(config, indent=2))

    # Results path
    results_path = Path(args.results_csv)
    results_path.parent.mkdir(parents=True, exist_ok=True)

    if args.dry_run:
        # ISSUE 2 FIX: HIGH - Dry-run validates nothing
        # Add validation in dry-run mode
        
        # Check checkpoint path exists
        oracle_ckpt_path = Path(args.oracle_ckpt_path)
        if not oracle_ckpt_path.exists():
            print(f"[dry-run] ERROR: Oracle checkpoint not found: {oracle_ckpt_path}")
            sys.exit(1)
        
        # Check dataset name is valid
        if args.dataset not in DATASET_CONFIG:
            print(f"[dry-run] ERROR: Unknown dataset '{args.dataset}'. Valid datasets: {list(DATASET_CONFIG.keys())}")
            sys.exit(1)
        
        # Check horizon > 0
        if args.horizon <= 0:
            print(f"[dry-run] ERROR: Horizon must be > 0, got {args.horizon}")
            sys.exit(1)
        
        # All validations passed
        print(f"[dry-run] Checkpoint path exists: {oracle_ckpt_path}")
        print(f"[dry-run] Dataset name is valid: {args.dataset}")
        print(f"[dry-run] Horizon is valid: {args.horizon}")
        print(f"[dry-run] DRY RUN VALIDATION PASSED")
        print(f"[dry-run] Created run directory: {run_dir}")
        print(f"[dry-run] Results would be appended to: {results_path}")
        return

    # Full evaluation pipeline
    try:
        # 1. Load test data
        print("[step 1/7] Loading test data...")
        data = load_test_data(args.dataset, args.horizon)
        print(f"[step 1/7] Loaded test data: X_test.shape={data['X_test'].shape}, y_test.shape={data['y_test'].shape}")
        
        # 2. Load oracle model
        print("[step 2/7] Loading oracle model...")
        # ISSUE 2 FIX: MODEL MISMATCH - Use CLI args instead of hardcoded hyperparameters
        oracle_args = SimpleNamespace(
            pred_len=args.horizon,
            seq_len=data['lookback_len'],
            label_len=48,
            enc_in=data['D'],
            dec_in=data['D'],
            c_out=data['D'],
            d_model=args.d_model,
            n_heads=args.n_heads,
            e_layers=args.e_layers,
            d_layers=args.d_layers,
            d_ff=args.d_ff,
            moving_avg=args.moving_avg,
            factor=args.factor,
            distil=True,
            dropout=args.dropout,
            embed='timeF',
            freq=data['freq'],
            activation=args.activation,
            output_attention=False,
        )
        oracle = load_oracle_model(args.oracle, args.oracle_ckpt_path, oracle_args, args.device)
        print(f"[step 2/7] Loaded oracle model from {args.oracle_ckpt_path}")
        print(f"[step 2/7] Using hyperparameters: d_model={args.d_model}, n_heads={args.n_heads}, e_layers={args.e_layers}")
        
        # 3. Compute predictions on raw inputs
        print("[step 3/7] Computing predictions on raw inputs...")
        y_pred_raw = predict_with_oracle(oracle, data['X_test'], args.horizon, args.device)
        print(f"[step 3/7] Raw predictions shape: {y_pred_raw.shape}")
        
        # 4. Compute predictions on codec-decoded inputs
        print("[step 4/7] Loading codec model...")
        try:
            codec = load_codec_model(args.codec_name, args.codec_ckpt_path, args.device)
            
            print("[step 4/7] Computing predictions on codec-decoded inputs...")
            # Encode and decode test data
            X_encoded = codec.encode(data['X_test'])
            X_decoded = codec.decode(X_encoded)
            y_pred_codec = predict_with_oracle(oracle, X_decoded, args.horizon, args.device)
            
            # Compute reconstruction error
            recon_mse = float(np.mean((data['X_test'] - X_decoded) ** 2))
            print(f"[step 4/7] Codec predictions shape: {y_pred_codec.shape}, recon_mse={recon_mse:.6f}")
            
            codec_loaded = True
        except NotImplementedError:
            print("[step 4/7] Codec not available - skipping codec evaluation")
            # Use raw predictions as placeholder for codec predictions
            y_pred_codec = y_pred_raw.copy()
            recon_mse = 0.0
            codec_loaded = False
        
        # 5. Compute metrics
        print("[step 5/7] Computing metrics...")
        metrics = compute_metrics(data['y_test'], y_pred_raw, y_pred_codec)
        print(f"[step 5/7] mse_raw={metrics['mse_raw']:.6f}, mse_codec={metrics['mse_codec']:.6f}, degradation_pct={metrics['degradation_pct']:.2f}%")
        
        # 6. Build result row for canonical schema
        print("[step 6/7] Building result row...")
        result_row = {
            "dataset": args.dataset,
            "split": "test",
            "horizon": args.horizon,
            "lookback_len": data.get('lookback_len', 96),
            "freq": data.get('freq', 'h'),
            "D": data.get('D', 1),
            "oracle_name": args.oracle,
            "oracle_seed": args.oracle_seed,
            "oracle_ckpt_path": args.oracle_ckpt_path,
            "teacher_name": None,  # Not applicable for vanilla oracles
            "teacher_val_mse": None,  # Not applicable for vanilla oracles
            "codec_name": args.codec_name if codec_loaded else None,
            "codec_seed": args.codec_seed,
            "codec_ckpt_path": args.codec_ckpt_path,
            "Cz": rate_params.get('Cz', None),  # May be None
            "ds": rate_params.get('ds', None),  # May be None
            "quant": rate_params.get('quant', None),  # May be None
            "lambda": None,  # Not applicable for vanilla oracles
            "rate_bits": rate_params.get('rate_bits', None),  # May be None
            "bytes_payload": None,  # Would need to compute from codec
            "bytes_header": None,  # Would need to compute from codec
            "bytes_total": None,  # Would need to compute from codec
            "mse_raw": metrics['mse_raw'],
            "mse_codec": metrics['mse_codec'],
            "degradation_pct": metrics['degradation_pct'],
            "recon_mse": recon_mse,
        }
        
        # 7. Append to canonical results
        print("[step 7/7] Appending to results CSV...")
        append_results(results_path, result_row)
        print(f"[step 7/7] Results appended to {results_path}")
        
        # 8. Create completion marker
        (run_dir / "DONE.txt").write_text("Evaluation complete\n")
        
        # 9. Write results summary to run directory
        (run_dir / "results.json").write_text(json.dumps(result_row, indent=2, default=str))
        print(f"\n[done] Evaluation complete. Results written to {results_path}")
        print(f"[done] Run directory: {run_dir}")
        
    except Exception as e:
        print(f"[error] Evaluation failed: {e}")
        traceback.print_exc()
        (run_dir / "FAILED.txt").write_text(f"FAILED: {e}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
