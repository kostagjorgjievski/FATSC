"""
Shared dataset utilities for ibplan training and precomputation scripts.

This module provides a single source of truth for dataset loading to ensure
consistency between training, precomputation, and evaluation.
"""
import os
import sys
import numpy as np
import torch
from torch.utils.data import Dataset


SCRIPT_DIR = os.path.dirname(__file__)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)


def add_tsl_to_path():
    """Add Time-Series-Library to path."""
    tsl_path = os.path.abspath(os.path.join(SCRIPT_DIR, "..", "..", "Time-Series-Library"))
    if os.path.isdir(tsl_path) and tsl_path not in sys.path:
        sys.path.insert(0, tsl_path)


def make_etth1_dataset(split='train', data_source='tsl', seq_len=96, label_len=48, pred_len=96, return_targets=False):
    """
    Create an ETTh1 dataset with canonical split boundaries and scaling.

    This is the shared dataset builder used by all ibplan scripts to ensure
    consistency of splits, scaling, and indexing.

    Args:
        split: 'train', 'val', or 'test'
        data_source: 'tsl' (scaled, requires internet), 'local_tsl' (scaled, local), or 'raw' (unscaled)
        seq_len: Input sequence length
        label_len: Label length for decoder
        pred_len: Prediction length
        return_targets: If True, return (x, y) tuple; else return x only

    Returns:
        Dataset instance with __len__ and __getitem__
    """
    if data_source == 'local_tsl':
        return ETTh1LocalTSLDataset(split, seq_len, label_len, pred_len, return_targets)
    elif data_source == 'tsl':
        return ETTh1TSLDataset(split, seq_len, label_len, pred_len, return_targets)
    else:
        return ETTh1RawDataset(split, seq_len, pred_len, return_targets)


class ETTh1TSLDataset(Dataset):
    """
    ETTh1 dataset using TSL's data_provider with standard scaling.

    This matches the canonical data space used for oracle evaluation.
    """
    def __init__(self, split='train', seq_len=96, label_len=48, pred_len=96, return_targets=False):
        add_tsl_to_path()
        from data_provider.data_factory import data_provider

        class Args:
            def __init__(self):
                self.task_name = 'long_term_forecast'
                self.is_training = 1
                self.model_id = 'dataset_loader'
                self.model_type = 'dataset_loader'
                self.root_path = "./datasets/"
                self.data_path = "ETTh1.csv"
                self.data = "ETTh1"
                self.features = "M"
                self.target = "OT"
                self.freq = "h"
                self.embed = "timeF"
                self.seq_len = seq_len
                self.label_len = label_len
                self.pred_len = pred_len
                self.batch_size = 1
                self.num_workers = 0
                self.seasonal_patterns = 'Monthly'
                self.augmentation_ratio = 0
                self.patch_len = None
                self.stride = None
                self.padding = None

        self.data, _ = data_provider(Args(), split)
        self.seq_len = seq_len
        self.label_len = label_len
        self.pred_len = pred_len
        self.return_targets = return_targets
        self.split = split

    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        if self.return_targets:
            # TSL returns (x, y) where x is [seq_len, features] and y is [pred_len, features]
            # But we need to handle the case where TSL returns a different format
            item = self.data[idx]
            if isinstance(item, (list, tuple)) and len(item) == 2:
                x, y = item
                return torch.from_numpy(x).float(), torch.from_numpy(y).float()
            else:
                # Single output, assume it's the full sequence
                data = torch.from_numpy(item).float()
                return data[:self.seq_len], data[self.seq_len:self.seq_len + self.pred_len]
        else:
            # Return only input
            item = self.data[idx]
            if isinstance(item, (list, tuple)):
                # TSL returns (x, y, ...) - take first element
                x = item[0]
                return torch.from_numpy(x).float()
            else:
                data = torch.from_numpy(item).float()
                return data[:self.seq_len]


class ETTh1RawDataset(Dataset):
    """
    ETTh1 dataset with raw (unscaled) values.

    Uses pandas to load CSV and creates sliding window samples.
    """
    def __init__(self, split='train', seq_len=96, pred_len=96, return_targets=False):
        import pandas as pd

        # Load CSV - use absolute paths
        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(os.path.dirname(script_dir))

        csv_path = os.path.join(project_root, 'Time-Series-Library', 'dataset', 'ETT-small', 'ETTh1.csv')
        if not os.path.exists(csv_path):
            csv_path = os.path.join(project_root, 'ibplan', 'data', 'ETTh1.csv')
        if not os.path.exists(csv_path):
            csv_path = os.path.join(project_root, 'data', 'ETTh1.csv')

        df = pd.read_csv(csv_path)
        df['date'] = pd.to_datetime(df['date'])

        # Split based on time (same as TSL: 70%/7.5%/22.5%)
        n = len(df)
        train_end = int(n * 0.7)
        val_end = int(n * 0.775)

        if split == 'train':
            data_df = df[:train_end]
        elif split == 'val':
            data_df = df[train_end:val_end]
        else:  # test
            data_df = df[val_end:]

        # Create sliding window samples (excluding date column)
        data = []
        for i in range(len(data_df) - seq_len - pred_len + 1):
            sample = data_df.iloc[i:i+seq_len+pred_len].values[:, 1:]  # Exclude date, include all features
            data.append(sample)

        self.data = np.array(data).astype(np.float32)
        self.seq_len = seq_len
        self.pred_len = pred_len
        self.return_targets = return_targets

    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        sample = torch.from_numpy(self.data[idx])
        if self.return_targets:
            return sample[:self.seq_len], sample[self.seq_len:]
        else:
            return sample[:self.seq_len]


class ETTh1LocalTSLDataset(Dataset):
    """
    ETTh1 dataset with local TSL-style scaling (no internet required).

    Computes mean/std on train split once, then applies the same scaling
    to train/val/test splits. This matches the distribution that oracles
    were trained on, without requiring TSL's data_provider which tries
    to download from HuggingFace.
    """
    # Class-level storage for computed scaling statistics
    _train_stats = {}

    def __init__(self, split='train', seq_len=96, label_len=48, pred_len=96, return_targets=False):
        import pandas as pd

        # Use absolute paths
        script_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(os.path.dirname(script_dir))

        csv_path = os.path.join(project_root, 'Time-Series-Library', 'dataset', 'ETT-small', 'ETTh1.csv')
        if not os.path.exists(csv_path):
            csv_path = os.path.join(project_root, 'ibplan', 'data', 'ETTh1.csv')
        if not os.path.exists(csv_path):
            csv_path = os.path.join(project_root, 'data', 'ETTh1.csv')

        df = pd.read_csv(csv_path)
        df['date'] = pd.to_datetime(df['date'])

        # Split based on time (same as TSL: 70%/7.5%/22.5%)
        n = len(df)
        train_end = int(n * 0.7)
        val_end = int(n * 0.775)

        # Get training data for computing statistics
        df_train = df[:train_end].iloc[:, 1:].values  # Exclude date column
        key = (seq_len, pred_len)

        # Compute and cache train statistics
        if key not in self._train_stats:
            self._train_stats[key] = {
                'mean': df_train.mean(axis=0).astype(np.float32),
                'std': df_train.std(axis=0).astype(np.float32),
            }

        # Get data for this split
        if split == 'train':
            data_df = df[:train_end]
        elif split == 'val':
            data_df = df[train_end:val_end]
        else:  # test
            data_df = df[val_end:]

        # Create sliding window samples (excluding date column)
        data = []
        for i in range(len(data_df) - seq_len - pred_len + 1):
            sample = data_df.iloc[i:i+seq_len+pred_len].values[:, 1:]
            data.append(sample)

        data = np.array(data).astype(np.float32)

        # Apply TSL-style scaling using train statistics
        # (x - train_mean) / train_std
        for i in range(len(data)):
            data[i] = (data[i] - self._train_stats[key]['mean']) / self._train_stats[key]['std']

        self.data = data
        self.seq_len = seq_len
        self.label_len = label_len
        self.pred_len = pred_len
        self.return_targets = return_targets
        self.split = split

    def __len__(self):
        return len(self.data)

    def __getitem__(self, idx):
        item = self.data[idx]
        if self.return_targets:
            # Return (seq_len features, pred_len features) like TSL does
            return torch.from_numpy(item[:self.seq_len]), torch.from_numpy(item[self.seq_len:self.seq_len + self.pred_len])
        else:
            return torch.from_numpy(item[:self.seq_len])


class IndexedDataset(Dataset):
    """
    Wrapper that returns sample indices along with data.

    This is needed for cached teacher predictions to fetch the correct
    precomputed predictions for each batch.
    """

    def __init__(self, base_dataset):
        """
        Args:
            base_dataset: ETTh1TSLDataset, ETTh1RawDataset, or similar dataset
        """
        self.base_dataset = base_dataset

    def __len__(self):
        return len(self.base_dataset)

    def __getitem__(self, idx):
        """Return (index, data) or (index, x, y) depending on base dataset."""
        item = self.base_dataset[idx]
        if isinstance(item, tuple):
            # base dataset returns (x, y)
            return idx, item[0], item[1]
        else:
            # base dataset returns x only
            return idx, item


def verify_cache_compatibility(cached_preds_path, dataset, pred_len=96, tol=1e-5, num_verify=20):
    """
    Verify that cached predictions are compatible with the dataset.

    Args:
        cached_preds_path: Path to HDF5 file with cached predictions
        dataset: Dataset instance to verify against
        pred_len: Expected prediction length
        tol: Tolerance for value comparison
        num_verify: Number of samples to verify for correctness

    Returns:
        dict with verification results
    """
    import h5py
    import json
    import random

    results = {
        'compatible': True,
        'errors': [],
        'warnings': [],
        'num_samples_match': False,
        'metadata_match': False,
        'value_match': False,
    }

    try:
        with h5py.File(cached_preds_path, 'r') as f:
            # Check metadata
            cache_pred_len = f.attrs['pred_len']
            cache_seq_len = f.attrs['seq_len']
            cache_label_len = f.attrs['label_len']
            cache_data_source = f.attrs['data_source']
            cache_num_samples = f.attrs['num_samples']
            oracle_names = json.loads(f.attrs['oracle_names'])

            # Verify num_samples matches
            dataset_len = len(dataset)
            if cache_num_samples != dataset_len:
                results['errors'].append(
                    f"Sample count mismatch: cache has {cache_num_samples}, dataset has {dataset_len}"
                )
                results['num_samples_match'] = False
                results['compatible'] = False
            else:
                results['num_samples_match'] = True

            # Verify pred_len matches
            if cache_pred_len != pred_len:
                results['errors'].append(
                    f"pred_len mismatch: cache has {cache_pred_len}, expected {pred_len}"
                )
                results['compatible'] = False

            results['metadata'] = {
                'pred_len': cache_pred_len,
                'seq_len': cache_seq_len,
                'label_len': cache_label_len,
                'data_source': cache_data_source,
                'num_samples': cache_num_samples,
                'oracle_names': oracle_names,
            }

            # If basic checks pass, verify a few values
            if results['num_samples_match'] and results['compatible']:
                # Note: Full value verification requires loading oracles and is expensive
                # This is a sanity check that the dataset structure is correct
                results['warnings'].append(
                    f"Value verification skipped (requires oracle loading). "
                    f"Run with --verify flag to enable."
                )
                results['value_match'] = None  # Unknown, not verified

    except Exception as e:
        results['errors'].append(f"Exception during verification: {e}")
        results['compatible'] = False

    return results
