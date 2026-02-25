#!/usr/bin/env python3
"""Data utilities for FATSC codec training."""
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch.utils.data import Dataset, DataLoader


class ETTh1Dataset(Dataset):
    """ETTh1 dataset for codec training."""

    def __init__(self, split="train", data_source="local_tsl", seq_len=96, label_len=48, pred_len=96, use_ground_truth=False):
        self.seq_len = seq_len
        self.label_len = label_len
        self.pred_len = pred_len
        self.use_ground_truth = use_ground_truth

        # Determine data path based on data_source
        if data_source == "local_tsl":
            base_path = Path("/home/kosta/projects/FATSC/fatsc_multidata/data/tsl/ETT-small")
        elif data_source == "tsl":
            base_path = Path("data/tsl/ETT-small")
        else:
            base_path = Path("data")

        data_path = base_path / "ETTh1.csv"

        # Load data - skip date column (first column)
        df = pd.read_csv(data_path)
        if 'date' in df.columns:
            df = df.drop('date', axis=1)
        # Also drop any non-numeric columns
        df = df.select_dtypes(include=[np.number])

        # Split train/val/test
        n = len(df)
        train_end = int(n * 0.7)
        val_end = int(n * 0.8)

        if split == "train":
            self.data = df.values[:train_end]
        elif split == "val":
            self.data = df.values[train_end:val_end]
        else:
            self.data = df.values[val_end:]

        self.data = self.data.astype(np.float32)

    def __len__(self):
        return max(0, len(self.data) - self.seq_len - self.pred_len)

    def __getitem__(self, idx):
        s_begin = idx
        s_end = s_begin + self.seq_len
        r_begin = s_end - self.label_len
        r_end = s_end + self.pred_len

        seq_x = self.data[s_begin:s_end]
        seq_y = self.data[r_begin:r_end]

        return seq_x, seq_y


def make_etth1_dataset(split="train", data_source="local_tsl", seq_len=96, label_len=48, pred_len=96, use_ground_truth=False):
    """Create ETTh1 dataset for codec training."""
    return ETTh1Dataset(split, data_source, seq_len, label_len, pred_len, use_ground_truth)


def verify_cache_compatibility(cache_path, config):
    """Verify that cached data is compatible with current config."""
    cache_file = Path(cache_path) / "config.json"
    if not cache_file.exists():
        return False

    with open(cache_file) as f:
        cached_config = json.load(f)

    keys_to_check = ["seq_len", "pred_len", "data_path"]
    for key in keys_to_check:
        if key in config and key in cached_config:
            if config[key] != cached_config[key]:
                return False

    return True
