#!/usr/bin/env python3
"""Data utilities for FATSC codec training.

Provides dataset classes and utilities compatible with train_compressor.py.
"""
import json
import os
from pathlib import Path
from typing import Optional, Dict, Any

import numpy as np
import pandas as pd
import torch
from torch.utils.data import Dataset, DataLoader


class ETTh1Dataset(Dataset):
    """ETTh1 dataset for codec training.
    
    Returns sequences suitable for codec training with optional ground truth targets.
    """
    
    def __init__(
        self,
        split: str = "train",
        data_source: str = "local_tsl",
        seq_len: int = 96,
        label_len: int = 48,
        pred_len: int = 96,
        use_ground_truth: bool = False,
    ):
        """Initialize ETTh1 dataset.
        
        Args:
            split: Data split ('train', 'val', 'test')
            data_source: Data source type ('local_tsl', 'tsl', 'raw')
            seq_len: Input sequence length
            label_len: Label length for decoder input
            pred_len: Prediction length
            use_ground_truth: Whether to return ground truth targets
        """
        self.seq_len = seq_len
        self.label_len = label_len
        self.pred_len = pred_len
        self.use_ground_truth = use_ground_truth
        
        # Determine data path based on data_source
        if data_source == "local_tsl":
            base_path = Path("/home/kosta/projects/FATSC/fatsc_multidata/data/tsl/ETT-small")
        elif data_source == "tsl":
            base_path = Path("data/tsl/ETT-small")
        elif data_source == "raw":
            base_path = Path("data")
        else:
            raise ValueError(f"Unknown data_source: {data_source}")
        
        data_path = base_path / "ETTh1.csv"
        
        if not data_path.exists():
            raise FileNotFoundError(f"Data file not found: {data_path}")
        
        # Load data - skip date column (first column)
        df = pd.read_csv(data_path)
        if 'date' in df.columns:
            df = df.drop('date', axis=1)
        # Also drop any non-numeric columns
        df = df.select_dtypes(include=[np.number])
        
        # Split train/val/test (standard ETTh1 splits)
        n = len(df)
        train_end = int(n * 0.7)
        val_end = int(n * 0.8)
        
        if split == "train":
            self.data = df.values[:train_end]
        elif split == "val":
            self.data = df.values[train_end:val_end]
        else:  # test
            self.data = df.values[val_end:]
        
        self.data = self.data.astype(np.float32)
    
    def __len__(self) -> int:
        return max(0, len(self.data) - self.seq_len - self.pred_len + 1)
    
    def __getitem__(self, idx: int):
        """
        Returns:
            If use_ground_truth=False: seq_x (tensor)
            If use_ground_truth=True: (seq_x, seq_y) tuple
        """
        s_begin = idx
        s_end = s_begin + self.seq_len
        r_begin = s_end - self.label_len
        r_end = s_end + self.pred_len
        
        seq_x = self.data[s_begin:s_end]
        seq_y = self.data[r_begin:r_end]
        
        if self.use_ground_truth:
            return seq_x, seq_y
        else:
            return seq_x


def make_etth1_dataset(
    split: str = "train",
    data_source: str = "local_tsl",
    seq_len: int = 96,
    label_len: int = 48,
    pred_len: int = 96,
    use_ground_truth: bool = False,
) -> ETTh1Dataset:
    """Create ETTh1 dataset for codec training.
    
    Args:
        split: Data split ('train', 'val', 'test')
        data_source: Data source type
        seq_len: Input sequence length
        label_len: Label length
        pred_len: Prediction length
        use_ground_truth: Whether to return ground truth targets
    
    Returns:
        ETTh1Dataset instance
    """
    return ETTh1Dataset(
        split=split,
        data_source=data_source,
        seq_len=seq_len,
        label_len=label_len,
        pred_len=pred_len,
        use_ground_truth=use_ground_truth,
    )


def verify_cache_compatibility(cache_path: str, config: Dict[str, Any]) -> bool:
    """Verify that cached data is compatible with current config.
    
    Args:
        cache_path: Path to cache directory
        config: Current configuration dict
    
    Returns:
        True if cache is compatible, False otherwise
    """
    cache_file = Path(cache_path) / "config.json"
    if not cache_file.exists():
        return False
    
    try:
        with open(cache_file) as f:
            cached_config = json.load(f)
    except (json.JSONDecodeError, IOError):
        return False
    
    keys_to_check = ["seq_len", "pred_len", "data_path", "data_source"]
    for key in keys_to_check:
        if key in config and key in cached_config:
            if config[key] != cached_config[key]:
                return False
    
    return True
