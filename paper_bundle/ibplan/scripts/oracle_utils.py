#!/usr/bin/env python3
"""Oracle utilities for FATSC codec training.

Provides functions for loading oracle models and computing metrics.
Compatible with train_compressor.py interface.
"""
import os
import sys
from pathlib import Path
from typing import List, Tuple, Dict, Any, Optional
from dataclasses import dataclass

import torch
import torch.nn as nn
import torch.nn.functional as F
import numpy as np


# Default oracle checkpoint directory
DEFAULT_ORACLE_DIR = "/home/kosta/projects/FATSC/fatsc_multidata/third_party/Time-Series-Library/checkpoints"


@dataclass
class OracleConfig:
    """Configuration for oracle models."""
    task_name: str = "long_term_forecast"
    seq_len: int = 96
    label_len: int = 48
    pred_len: int = 96
    enc_in: int = 7
    dec_in: int = 7
    c_out: int = 7
    d_model: int = 512
    n_heads: int = 8
    e_layers: int = 2
    d_layers: int = 1
    d_ff: int = 2048
    moving_avg: int = 25
    factor: int = 1
    distil: bool = True
    dropout: float = 0.1
    embed: str = "timeF"
    activation: str = "gelu"
    output_attention: bool = False
    num_class: int = 1
    class_strategy: str = "projection"
    channel_independence: int = 1
    decomp_method: str = "moving_avg"
    use_norm: int = 1
    down_sampling_layers: int = 0
    down_sampling_window: int = 1
    down_sampling_method: str = "avg"
    seg_len: int = 96
    num_nodes: int = 1


def add_tsl_to_path() -> str:
    """Add Time-Series-Library to Python path."""
    tsl_paths = [
        "/home/kosta/projects/FATSC/fatsc_multidata/third_party/Time-Series-Library",
        "third_party/Time-Series-Library",
        "fatsc_multidata/third_party/Time-Series-Library",
    ]
    for tsl_path in tsl_paths:
        if os.path.exists(tsl_path):
            if tsl_path not in sys.path:
                sys.path.insert(0, tsl_path)
            return tsl_path
    raise RuntimeError("Time-Series-Library not found")


def resolve_oracle_names(
    pred_len: int,
    oracle_set: Optional[str] = None,
    oracle_list: Optional[str] = None,
    exclude: Optional[str] = None,
    config_path: Optional[str] = None,
) -> List[str]:
    """Resolve oracle names based on provided filters.
    
    Args:
        pred_len: Prediction length (used for default set)
        oracle_set: Predefined oracle set name
        oracle_list: Comma-separated list of oracle names
        exclude: Comma-separated list of oracle names to exclude
        config_path: Path to config file (not currently used)
    
    Returns:
        List of oracle model names
    """
    # Default set of competent oracles
    default_oracles = ["DLinear", "PatchTST", "iTransformer", "TimesNet"]
    
    # Handle oracle_list
    if oracle_list:
        names = [n.strip() for n in oracle_list.split(",")]
    elif oracle_set:
        # Could support different sets here
        names = default_oracles
    else:
        names = default_oracles
    
    # Handle excludes
    if exclude:
        exclude_names = set(n.strip() for n in exclude.split(","))
        names = [n for n in names if n not in exclude_names]
    
    return names


def filter_existing_oracles(
    oracle_names: List[str],
    pred_len: int,
    oracle_dir: Optional[str] = None,
    dataset: str = "ETTh1",
) -> Tuple[List[Tuple[str, str]], List[Tuple[str, str]]]:
    """Filter oracle names to only those with existing checkpoints.
    
    Args:
        oracle_names: List of oracle model names
        pred_len: Prediction length
        oracle_dir: Base directory for checkpoints
        dataset: Dataset name
    
    Returns:
        Tuple of (existing, missing) where each is a list of (name, path) tuples
    """
    import re
    
    if oracle_dir is None:
        oracle_dir = DEFAULT_ORACLE_DIR
    
    oracle_dir = Path(oracle_dir)
    existing = []
    missing = []
    
    for name in oracle_names:
        # Checkpoint directory pattern from Time-Series-Library
        # e.g., long_term_forecast_ETTh1_96_96_DLinear_ETTh1_ftM_sl96_ll48_pl96_...
        # The pattern is: long_term_forecast_{dataset}_{seq_len}_{pred_len}_{Model}_...
        # We need to match the exact pred_len in the right position
        
        found = False
        
        # Look for directories matching the pattern with the correct pred_len
        # The pred_len appears twice in the name: once after seq_len, and in "pl{pred_len}"
        for ckpt_dir in oracle_dir.glob(f"long_term_forecast_{dataset}_*_{name}_*"):
            if ckpt_dir.is_dir():
                # Parse the directory name to extract seq_len and pred_len
                # Pattern: long_term_forecast_ETTh1_{seq_len}_{pred_len}_{Model}_...
                parts = ckpt_dir.name.split("_")
                if len(parts) >= 5:
                    try:
                        # parts[0:3] = ['long', 'term', 'forecast']
                        # parts[3] = dataset (e.g., 'ETTh1')
                        # parts[4] = seq_len (e.g., '96')
                        # parts[5] = pred_len (e.g., '96')
                        ckpt_pred_len = int(parts[5])
                        if ckpt_pred_len == pred_len:
                            ckpt_file = ckpt_dir / "checkpoint.pth"
                            if ckpt_file.exists():
                                existing.append((name, str(ckpt_dir)))
                                found = True
                                break
                    except (ValueError, IndexError):
                        continue
        
        if not found:
            missing.append((name, str(oracle_dir / f"*{name}*")))
    
    return existing, missing


def load_oracle_model(
    name: str,
    ckpt_path: str,
    seq_len: int = 96,
    pred_len: int = 96,
    label_len: int = 48,
    device: torch.device = torch.device("cpu"),
) -> nn.Module:
    """Load oracle model from checkpoint.
    
    Args:
        name: Model name (DLinear, PatchTST, iTransformer, TimesNet)
        ckpt_path: Path to checkpoint directory
        seq_len: Input sequence length
        pred_len: Prediction length
        label_len: Label length
        device: Device to load model on
    
    Returns:
        Loaded model
    """
    add_tsl_to_path()
    
    # Create config
    config = OracleConfig(
        task_name="long_term_forecast",
        seq_len=seq_len,
        pred_len=pred_len,
        label_len=label_len,
    )
    
    # Import model class
    if name == "DLinear":
        from models.DLinear import Model
    elif name == "PatchTST":
        from models.PatchTST import Model
    elif name == "iTransformer":
        from models.iTransformer import Model
    elif name == "TimesNet":
        from models.TimesNet import Model
    else:
        raise ValueError(f"Unknown model: {name}")
    
    # Create model
    model = Model(config).float()
    
    # Attach config to model for external access
    model.configs = config
    
    # Load checkpoint
    ckpt_file = Path(ckpt_path) / "checkpoint.pth"
    if ckpt_file.exists():
        state_dict = torch.load(ckpt_file, map_location=device)
        model.load_state_dict(state_dict)
    else:
        raise FileNotFoundError(f"Checkpoint not found at {ckpt_file}")
    
    model.to(device)
    model.eval()
    return model


def compute_oracle_metrics(
    pred_len: int,
    split: str = "val",
    seq_len: int = 96,
    label_len: int = 48,
    num_samples: int = 500,
    data_source: str = "local_tsl",
    oracle_names: Optional[List[str]] = None,
    config_path: Optional[str] = None,
    device: torch.device = torch.device("cuda"),
) -> Tuple[Dict[str, Dict[str, float]], str]:
    """Compute oracle quality metrics for filtering.
    
    Args:
        pred_len: Prediction length
        split: Data split to use
        seq_len: Input sequence length
        label_len: Label length
        num_samples: Number of samples to use for evaluation
        data_source: Data source type
        oracle_names: List of oracle names to evaluate
        config_path: Path to config file
        device: Device to use
    
    Returns:
        Tuple of (metrics dict, mse_space indicator)
    """
    from data_utils import make_etth1_dataset
    
    if oracle_names is None:
        oracle_names = ["DLinear", "PatchTST", "iTransformer", "TimesNet"]
    
    # Get existing oracles
    existing, missing = filter_existing_oracles(oracle_names, pred_len)
    
    if not existing:
        raise RuntimeError(f"No oracle checkpoints found for pred_len={pred_len}")
    
    # Load dataset
    dataset = make_etth1_dataset(split, data_source, seq_len, label_len, pred_len, use_ground_truth=True)
    
    # Sample data
    indices = np.random.choice(len(dataset), min(num_samples, len(dataset)), replace=False)
    
    metrics_results = {}
    mse_space = "raw"  # Indicates we're computing in raw MSE space
    
    for name, path in existing:
        # Load oracle
        oracle = load_oracle_model(name, path, seq_len, pred_len, label_len, device)
        oracle.eval()
        
        mse_values = []
        
        with torch.no_grad():
            for idx in indices:
                seq_x, seq_y = dataset[idx]
                x = torch.from_numpy(seq_x).unsqueeze(0).float().to(device)
                target = torch.from_numpy(seq_y).unsqueeze(0).float().to(device)
                
                # Prepare decoder input (same as train_compressor.py)
                dec_inp = torch.zeros(1, pred_len, x.shape[-1]).to(device)
                dec_inp = torch.cat([x[:, :label_len, :].clone(), dec_inp], dim=1)
                
                # Forward pass
                pred = oracle(x, None, dec_inp, None)
                
                # Compute MSE (prediction vs ground truth)
                mse = F.mse_loss(pred, target[:, -pred_len:, :]).item()
                mse_values.append(mse)
        
        metrics_results[name] = {
            "mse_mean": float(np.mean(mse_values)),
            "mse_std": float(np.std(mse_values)),
        }
        
        # Move oracle back to CPU to free GPU memory
        oracle.cpu()
        del oracle
    
    return metrics_results, mse_space
