"""
Open Power System Data (OPSD) time series dataset adapter.

This provides a simple interface to load OPSD hourly time series data
for electricity load, wind, and solar generation across Europe.

Dataset: https://data.open-power-system-data.org/time_series/
"""
import os
import pandas as pd
import numpy as np
import torch
from torch.utils.data import Dataset, DataLoader


OPSD_URL = "https://data.open-power-system-data.org/time_series/2020-10-06/time_series_60min_singleindex.csv"

# Scale parameters file (shared across train/val/test)
SCALE_PARAMS_FILE = "opsd_scale_params.npz"

# Feature set definitions
FEATURE_SETS = {
    'germany_3c': [  # 3 channels: Germany load + wind + solar
        'DE_load_actual_entsoe_transparency',
        'DE_wind_onshore_generation_actual',
        'DE_solar_generation_actual',
    ],
    'load_7c': [  # 7 channels: Load from 7 major European countries
        'DE_load_actual_entsoe_transparency',  # Germany
        'FR_load_actual_entsoe_transparency',  # France
        'GB_UKM_load_actual_entsoe_transparency',  # United Kingdom
        'IT_load_actual_entsoe_transparency',  # Italy
        'ES_load_actual_entsoe_transparency',  # Spain
        'PL_load_actual_entsoe_transparency',  # Poland
        'NL_load_actual_entsoe_transparency',  # Netherlands
    ],
}


class OPSDDataset(Dataset):
    """
    Open Power System Data time series dataset.

    Compatible with ETTh1 codec when using 7-channel feature sets.
    Hourly resolution.
    """

    def __init__(
        self,
        root='data/opsd',
        feature_set='load_7c',  # Changed default to 7 channels for ETTh1 compatibility
        features=None,  # Override feature_set with custom list
        seq_len=96,
        pred_len=96,
        label_len=48,
        split='train',
        scale=True,
        return_targets=True
    ):
        """
        Args:
            root: Root directory for data
            feature_set: Predefined feature set ('load_7c', 'germany_3c')
            features: Custom list of column names (overrides feature_set)
            seq_len: Input sequence length
            pred_len: Prediction length
            label_len: Label length for decoder
            split: 'train', 'val', or 'test'
            scale: Whether to scale data
            return_targets: Whether to return (x, y) tuples
        """
        self.seq_len = seq_len
        self.pred_len = pred_len
        self.label_len = label_len
        self.return_targets = return_targets
        self.root = root
        self.scale = scale

        # Select features
        if features is not None:
            self.features = features
        elif feature_set in FEATURE_SETS:
            self.features = FEATURE_SETS[feature_set]
        else:
            raise ValueError(f"Unknown feature_set: {feature_set}. Use {list(FEATURE_SETS.keys())} or provide custom features list")

        self.n_vars = len(self.features)
        print(f"OPSD Dataset: feature_set={feature_set}, n_vars={self.n_vars}")

        # Load data
        data_path = os.path.join(root, os.path.basename(OPSD_URL))
        if not os.path.exists(data_path):
            self._download_data(root, data_path)

        # Load and process
        self._load_and_process(data_path)

        # Split data
        self._split_data(split)

    def _download_data(self, root, data_path):
        """Download OPSD data if not present."""
        os.makedirs(root, exist_ok=True)
        print(f"Downloading OPSD time series data from {OPSD_URL}...")
        print(f"This may take a few minutes (file size ~500MB)...")

        try:
            df = pd.read_csv(OPSD_URL)
            df.to_csv(data_path, index=False)
            print(f"✓ Downloaded to {data_path}")
        except Exception as e:
            print(f"✗ Download failed: {e}")
            print("\nAlternative: Manual download")
            print(f"  1. Visit: {OPSD_URL}")
            print(f"  2. Download the CSV file")
            print(f"  3. Save to: {data_path}")
            raise

    def _load_and_process(self, data_path):
        """Load and process OPSD data."""
        print(f"Loading OPSD data from {data_path}...")

        # Load CSV
        df = pd.read_csv(data_path, parse_dates=['utc_timestamp'])

        # Filter to selected features and timestamp
        cols = ['utc_timestamp'] + self.features
        df = df[cols].copy()

        # Remove missing values
        n_before = len(df)
        df = df.dropna()
        n_after = len(df)
        if n_before > n_after:
            print(f"  Dropped {n_before - n_after} rows with NaN values")

        # Sort by timestamp
        df = df.sort_values('utc_timestamp').reset_index(drop=True)

        # Extract features
        data = df[self.features].values.astype(np.float32)

        # Scale if requested
        if self.scale:
            print(f"  Scaling data (fit on train split only)")

        print(f"  Loaded {len(data)} timesteps")
        print(f"  Features: {self.features}")
        print(f"  Shape: {data.shape}")

        # Store both df (for reference) and data (for actual use)
        self.df = df
        self.data = data

    def _split_data(self, split):
        """Split data into train/val/test."""
        # Use temporal split: 70% train, 10% val, 20% test
        n = len(self.data)
        train_end = int(0.7 * n)
        val_end = int(0.8 * n)

        # Path for scale parameters
        scale_path = os.path.join(self.root, SCALE_PARAMS_FILE)

        # Fit scaler on train split only
        if self.scale and split == 'train':
            data_train = self.data[:train_end]
            median = np.median(data_train, axis=0)
            q75 = np.percentile(data_train, 75, axis=0)
            q25 = np.percentile(data_train, 25, axis=0)
            iqr = q75 - q25

            # Avoid division by zero
            iqr[iqr < 1e-6] = 1.0

            self.scale_params = {'median': median, 'iqr': iqr}

            # Save scale parameters for val/test to use
            np.savez(scale_path, median=median, iqr=iqr)
            print(f"  Saved scale parameters to {scale_path}")

            # Apply scaling to full dataset
            self.data = (self.data - median) / iqr
            print(f"  Fitted scaler on train split: median={median[:3]}..., iqr={iqr[:3]}...")
        elif self.scale:
            # Load pre-fitted scaler from train split
            if not os.path.exists(scale_path):
                raise ValueError(
                    f"Scale parameters not found at {scale_path}. "
                    "Please create train dataset first to fit the scaler."
                )

            scale_data = np.load(scale_path)
            median = scale_data['median']
            iqr = scale_data['iqr']
            self.scale_params = {'median': median, 'iqr': iqr}

            # Apply scaling
            self.data = (self.data - median) / iqr
            print(f"  Loaded scale parameters from train split")

        # Split
        if split == 'train':
            self.data = self.data[:train_end]
        elif split == 'val':
            self.data = self.data[train_end:val_end]
        else:  # test
            self.data = self.data[val_end:]

        print(f"  {split} split: {len(self.data)} timesteps")

    def __len__(self):
        # Number of samples we can extract
        # Need room for seq_len + label_len + pred_len
        return max(0, len(self.data) - self.seq_len - self.label_len - self.pred_len)

    def __getitem__(self, idx):
        """
        Get a single sample.

        Returns:
            If return_targets=True: (x, y) where
                - x: Input sequence (seq_len, n_features)
                - y: Decoder input (label_len + pred_len, n_features)

            If return_targets=False: x only
        """
        # Extract input sequence
        x = self.data[idx:idx + self.seq_len]

        if self.return_targets:
            # Extract target sequence (label_len + pred_len after x)
            y_start = idx + self.seq_len
            y_end = y_start + self.label_len + self.pred_len
            y = self.data[y_start:y_end]

            # Convert to torch tensors
            x = torch.from_numpy(x).float()
            y = torch.from_numpy(y).float()

            return x, y
        else:
            return torch.from_numpy(x).float()

    def inverse_transform(self, data):
        """Inverse transform scaled data."""
        if not self.scale or not hasattr(self, 'scale_params'):
            return data

        median = self.scale_params['median']
        iqr = self.scale_params['iqr']
        return data * iqr + median


def make_opsd_dataloader(
    batch_size=32,
    seq_len=96,
    pred_len=96,
    label_len=48,
    split='train',
    shuffle=True,
    num_workers=0,
    feature_set='load_7c',  # Default to 7 channels for ETTh1 compatibility
    features=None,
    **kwargs
):
    """
    Create OPSD DataLoader.

    Args:
        batch_size: Batch size
        seq_len: Input sequence length
        pred_len: Prediction length
        label_len: Label length for decoder
        split: 'train', 'val', or 'test'
        shuffle: Whether to shuffle data
        num_workers: Number of workers for data loading
        feature_set: Predefined feature set ('load_7c', 'germany_3c')
        features: Custom list of column names (overrides feature_set)
        **kwargs: Additional arguments for OPSDDataset

    Returns:
        DataLoader
    """
    dataset = OPSDDataset(
        seq_len=seq_len,
        pred_len=pred_len,
        label_len=label_len,
        split=split,
        feature_set=feature_set,
        features=features,
        **kwargs
    )

    dataloader = DataLoader(
        dataset,
        batch_size=batch_size,
        shuffle=shuffle,
        num_workers=num_workers,
        drop_last=True
    )

    return dataloader


if __name__ == '__main__':
    # Test the dataset with 7-channel feature set
    print("="*100)
    print("OPSD Dataset Adapter Test (7-Channel Load Feature Set)")
    print("="*100)

    print("\nCreating datasets with feature_set='load_7c'...")
    train_loader = make_opsd_dataloader(feature_set='load_7c', split='train', batch_size=4, shuffle=False)
    val_loader = make_opsd_dataloader(feature_set='load_7c', split='val', batch_size=4, shuffle=False)
    test_loader = make_opsd_dataloader(feature_set='load_7c', split='test', batch_size=4, shuffle=False)

    print(f"\nTrain samples: {len(train_loader.dataset)}")
    print(f"Val samples: {len(val_loader.dataset)}")
    print(f"Test samples: {len(test_loader.dataset)}")

    print("\nTesting batch access...")
    for batch_x, batch_y in train_loader:
        print(f"  batch_x shape: {batch_x.shape}")
        print(f"  batch_y shape: {batch_y.shape}")
        print(f"  n_vars: {train_loader.dataset.n_vars}")
        assert batch_x.shape == (4, 96, 7), f"Expected (4, 96, 7), got {batch_x.shape}"
        assert batch_y.shape == (4, 144, 7), f"Expected (4, 144, 7), got {batch_y.shape}"
        print(f"  ✅ Shape compatible with ETTh1 codec!")
        break

    print("\n✓ OPSD dataset adapter working with 7 channels!")
