#!/usr/bin/env python3
"""Oracle utilities for FATSC codec training.

Provides functions for loading oracle models and computing metrics.
"""
import os
import sys
from pathlib import Path

import torch
import torch.nn as nn


def add_tsl_to_path():
    """Add Time-Series-Library to Python path."""
    tsl_paths = [
        "/home/kosta/projects/FATSC/fatsc_multidata/third_party/Time-Series-Library",
        "third_party/Time-Series-Library",
    ]
    for tsl_path in tsl_paths:
        if os.path.exists(tsl_path):
            if tsl_path not in sys.path:
                sys.path.insert(0, tsl_path)
            return tsl_path
    raise RuntimeError("Time-Series-Library not found")


def filter_existing_oracles(oracle_names, oracle_dir):
    """Filter oracle names to only those with existing checkpoints."""
    existing = []
    for name in oracle_names:
        # Check for checkpoint files
        ckpt_pattern = f"*{name}*"
        for f in Path(oracle_dir).glob(ckpt_pattern):
            if f.is_dir() and (f / "checkpoint.pth").exists():
                existing.append(name)
                break
    return existing


def resolve_oracle_names(oracle_names, dataset):
    """Resolve oracle names to checkpoint paths."""
    # Map short names to full names
    name_map = {
        "DLinear": f"long_term_forecast_{dataset}_96_96_DLinear",
        "PatchTST": f"long_term_forecast_{dataset}_96_96_PatchTST",
        "iTransformer": f"long_term_forecast_{dataset}_96_96_iTransformer",
        "TimesNet": f"long_term_forecast_{dataset}_96_96_TimesNet",
    }

    resolved = []
    for name in oracle_names:
        if name in name_map:
            resolved.append(name_map[name])
        else:
            resolved.append(name)
    return resolved


def compute_oracle_metrics(oracle, x_raw, x_decoded, device="cuda"):
    """Compute oracle metrics on raw vs decoded inputs.

    Args:
        oracle: Oracle model
        x_raw: Raw input tensor (B, L, D)
        x_decoded: Decoded input tensor (B, L, D)
        device: Device to use

    Returns:
        dict with mse_raw, mse_decoded, degradation
    """
    oracle.eval()
    with torch.no_grad():
        x_raw = x_raw.to(device)
        x_decoded = x_decoded.to(device)

        # Get predictions
        pred_raw = oracle(x_raw)
        pred_decoded = oracle(x_decoded)

        # Compute MSE
        mse_raw = torch.mean((pred_raw - pred_raw) ** 2).item()  # Baseline
        mse_decoded = torch.mean((pred_decoded - pred_raw) ** 2).item()

        degradation = (mse_decoded - mse_raw) / max(mse_raw, 1e-8) * 100

    return {
        "mse_raw": mse_raw,
        "mse_decoded": mse_decoded,
        "degradation_pct": degradation,
    }


def load_oracle_model(model_name, ckpt_path, args, device="cuda"):
    """Load oracle model from checkpoint.

    Args:
        model_name: Name of model (DLinear, PatchTST, iTransformer, TimesNet)
        ckpt_path: Path to checkpoint directory
        args: Model arguments
        device: Device to load model on

    Returns:
        Loaded model
    """
    add_tsl_to_path()

    # Import model class
    if model_name == "DLinear":
        from models.DLinear import Model
    elif model_name == "PatchTST":
        from models.PatchTST import Model
    elif model_name == "iTransformer":
        from models.iTransformer import Model
    elif model_name == "TimesNet":
        from models.TimesNet import Model
    else:
        raise ValueError(f"Unknown model: {model_name}")

    # Create model
    model = Model(args).float()

    # Load checkpoint
    ckpt_file = Path(ckpt_path) / "checkpoint.pth"
    if ckpt_file.exists():
        state_dict = torch.load(ckpt_file, map_location=device)
        model.load_state_dict(state_dict)
    else:
        print(f"WARNING: Checkpoint not found at {ckpt_file}")

    model.to(device)
    model.eval()
    return model


class OracleEnsemble(nn.Module):
    """Ensemble of oracle models for multi-oracle supervision."""

    def __init__(self, oracles):
        super().__init__()
        self.oracles = nn.ModuleList(oracles)

    def forward(self, x):
        """Get predictions from all oracles."""
        preds = []
        for oracle in self.oracles:
            pred = oracle(x)
            preds.append(pred)
        return torch.stack(preds, dim=0)  # (num_oracles, B, L, D)

    def compute_loss(self, x_raw, x_decoded):
        """Compute task loss across all oracles."""
        pred_raw = self.forward(x_raw)
        pred_decoded = self.forward(x_decoded)

        # MSE between predictions
        loss = torch.mean((pred_raw - pred_decoded) ** 2)
        return loss
