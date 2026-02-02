#!/usr/bin/env python3
"""
Evaluate PCA baseline for time series compression.

This script evaluates the PCA compression/decompression pipeline
on test data using pre-fitted PCA models.

Usage:
    python eval_pca_baseline.py --dataset ETTh1 --oracle DLinear --k 8
"""
import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader

SCRIPT_DIR = os.path.dirname(__file__)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

# Add TSL to path for PatchTST model
PROJECT_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
TSL_PATH = os.path.join(PROJECT_ROOT, 'Time-Series-Library')
if TSL_PATH not in sys.path:
    sys.path.insert(0, TSL_PATH)

from data_utils import make_dataset, IndexedDataset
import oracle_utils


def load_patchtst_ettm1_oracle(checkpoint_path, device='cuda'):
    """Load PatchTST ETTm1 H96 oracle with correct architecture (d_model=512)."""
    from models.PatchTST import Model

    class PatchTST_ETTm1_H96_Configs:
        def __init__(self):
            self.enc_in = 7
            self.dec_in = 7
            self.seq_len = 96
            self.pred_len = 96
            self.d_model = 512
            self.d_ff = 2048
            self.e_layers = 2
            self.d_layers = 1
            self.n_heads = 8
            self.top_k = 5
            self.factor = 3
            self.individual = False
            self.activation = 'gelu'
            self.embed = 'timeF'
            self.freq = 'h'
            self.dropout = 0.1
            self.num_kernels = 6
            self.task_name = 'long_term_forecast'
            self.label_len = 48
            self.c_out = 7
            self.moving_avg = 25
            self.distil = True
            self.p_hidden_dims = [128, 128]
            self.p_hidden_layers = 2
            self.patch_len = 16
            self.stride = 8
            self.padding_patch = None
            self.revin = 1
            self.affine = 0
            self.subtract_last = 0
            self.decomposition = 0
            self.kernel_size = 25
            self.fc_dropout = 0.1
            self.head_dropout = 0.0

    configs = PatchTST_ETTm1_H96_Configs()
    model = Model(configs)

    payload = torch.load(checkpoint_path, map_location="cpu")
    if isinstance(payload, dict) and "model_state_dict" in payload:
        state_dict = payload["model_state_dict"]
    else:
        state_dict = payload

    model.load_state_dict(state_dict)
    model.eval()
    return model.to(device)


def load_pca_model(dataset, k, pred_len=96):
    """
    Load pre-fitted PCA model.

    Args:
        dataset: Dataset name (ETTh1, ETTm1, ETTm2)
        k: Number of PCA components
        pred_len: Prediction length

    Returns:
        PCA checkpoint
    """
    checkpoint_path = f"ibplan/checkpoints/pca/{dataset}/pca_k{k}_h{pred_len}.pth"

    if not os.path.exists(checkpoint_path):
        raise FileNotFoundError(f"PCA checkpoint not found: {checkpoint_path}")

    checkpoint = torch.load(checkpoint_path, map_location='cpu')

    print(f"Loaded PCA checkpoint from: {checkpoint_path}")
    print(f"  n_components: {checkpoint['n_components']}")
    print(f"  Rate: {checkpoint['bits_per_timestep_per_var']:.4f} bits/ts/var")
    print(f"  Total bytes: {checkpoint['total_bytes']}")

    return checkpoint


def compress_decompress_pca(x, pca_checkpoint):
    """
    Compress and decompress using PCA.

    The compression scheme:
    - Fit PCA on training data (flattened [N, T*C])
    - For each sample, encode to k coefficients per timestep
    - Decode by reconstructing from coefficients

    Args:
        x: Input tensor [B, T, C]
        pca_checkpoint: PCA checkpoint dictionary

    Returns:
        x_hat: Reconstructed tensor [B, T, C]
    """
    B, T, C = x.shape
    device = x.device

    # Get PCA components and move to same device as x
    components = pca_checkpoint['components'].float().to(device)  # [k, T*C]
    mean = pca_checkpoint['mean'].float().to(device)  # [T*C]
    k = pca_checkpoint['n_components']

    # Flatten input: [B, T*C]
    x_flat = x.reshape(B, -1)

    # Center
    x_centered = x_flat - mean.unsqueeze(0)

    # Encode: project onto components
    # coefficients = x_centered @ components.T  -> [B, k]
    coefficients = torch.mm(x_centered, components.t())

    # Decode: reconstruct from coefficients
    # x_reconstructed = coefficients @ components + mean  -> [B, T*C]
    x_recon_flat = torch.mm(coefficients, components) + mean.unsqueeze(0)

    # Reshape back: [B, T, C]
    x_hat = x_recon_flat.reshape(B, T, C)

    return x_hat


def evaluate_pca_baseline(dataset='ETTh1', oracle_name='DLinear', k=8,
                         seq_len=96, label_len=48, pred_len=96,
                         split='test', batch_size=128, device='cuda'):
    """
    Evaluate PCA baseline on test split.

    Args:
        dataset: Dataset name (ETTh1, ETTm1, ETTm2)
        oracle_name: Oracle model name (DLinear, PatchTST, TimesNet)
        k: Number of PCA components
        seq_len: Input sequence length
        label_len: Label length
        pred_len: Prediction length
        split: Data split to evaluate
        batch_size: Batch size
        device: Device to use

    Returns:
        Results dictionary
    """
    print(f"\n{'='*60}")
    print(f"Evaluating PCA Baseline")
    print(f"{'='*60}")
    print(f"Dataset: {dataset}")
    print(f"Oracle: {oracle_name}")
    print(f"PCA components (k): {k}")
    print(f"Split: {split}")
    print(f"Horizon: H{pred_len}")
    print(f"Device: {device}")
    print(f"{'='*60}\n")

    # Load PCA model
    pca_checkpoint = load_pca_model(dataset, k, pred_len)

    # Load oracle
    checkpoint_path = f"checkpoints/{oracle_name.lower()}/"
    if dataset == 'ETTm1':
        checkpoint_path += f"oracle_ettm1_h{pred_len}.pth"
    else:
        checkpoint_path += f"oracle_h{pred_len}.pth"

    print(f"\nLoading {oracle_name} oracle from: {checkpoint_path}")

    # Special handling for PatchTST ETTm1 (different architecture)
    if oracle_name == 'PatchTST' and dataset == 'ETTm1':
        print(f"  Using PatchTST ETTm1-specific loader (d_model=512)")
        oracle = load_patchtst_ettm1_oracle(checkpoint_path, device)
    else:
        oracle = oracle_utils.load_oracle_model(
            model_type=oracle_name,
            checkpoint_path=checkpoint_path,
            seq_len=seq_len, pred_len=pred_len, label_len=label_len,
            device=device
        )

    oracle.eval()

    # Load test data
    test_data = make_dataset(
        split=split,
        dataset=dataset,
        data_source='local_tsl',
        seq_len=seq_len,
        label_len=label_len,
        pred_len=pred_len,
        return_targets=True
    )

    test_loader = DataLoader(test_data, batch_size=batch_size, shuffle=False)

    print(f"\nTest set size: {len(test_data)} samples")
    print(f"Batch size: {batch_size}")
    print(f"Number of batches: {len(test_loader)}\n")

    # Evaluate
    total_mse_orig = 0.0
    total_mse_comp = 0.0
    total_samples = 0

    # Get number of variables from first sample
    x_sample, y_sample = test_data[0]
    C = x_sample.shape[1]

    with torch.no_grad():
        for batch_idx, (x, y) in enumerate(test_loader):
            B = x.shape[0]
            x = x.to(device)
            y = y.to(device)

            # Construct decoder input for TSL models
            zeros = torch.zeros(B, pred_len, C, device=x.device, dtype=x.dtype)
            dec_inp_orig = torch.cat([x[:, :label_len, :], zeros], dim=1)

            # Original prediction (no compression)
            # Handle both wrapped (has predict) and TSL-trained (direct call) models
            if hasattr(oracle, 'predict'):
                pred_orig = oracle.predict(x, return_loss=False).y_hat
            else:
                pred_orig = oracle(x, None, dec_inp_orig, None)

            # Compressed-decompressed x
            x_hat = compress_decompress_pca(x, pca_checkpoint)

            # Construct decoder input for compressed data
            zeros_comp = torch.zeros(B, pred_len, C, device=x.device, dtype=x.dtype)
            dec_inp_comp = torch.cat([x_hat[:, :label_len, :], zeros_comp], dim=1)

            # Prediction on compressed data
            if hasattr(oracle, 'predict'):
                pred_comp = oracle.predict(x_hat, return_loss=False).y_hat
            else:
                pred_comp = oracle(x_hat, None, dec_inp_comp, None)

            # Compute MSE against ground truth y
            mse_orig = F.mse_loss(pred_orig, y)
            mse_comp = F.mse_loss(pred_comp, y)

            # Accumulate
            total_mse_orig += mse_orig.item() * B
            total_mse_comp += mse_comp.item() * B
            total_samples += B

            if (batch_idx + 1) % 20 == 0:
                print(f"  Processed {batch_idx + 1}/{len(test_loader)} batches")

    # Average MSE
    avg_mse_orig = total_mse_orig / total_samples
    avg_mse_comp = total_mse_comp / total_samples

    # Percent degradation
    pct_deg = ((avg_mse_comp - avg_mse_orig) / avg_mse_orig) * 100

    print(f"\n{'='*60}")
    print(f"Results")
    print(f"{'='*60}")
    print(f"Total samples: {total_samples}")
    print(f"Original MSE: {avg_mse_orig:.6f}")
    print(f"Compressed MSE: {avg_mse_comp:.6f}")
    print(f"Percent degradation: {pct_deg:+.2f}%")
    print(f"{'='*60}\n")

    # Compile results
    results = {
        'method': 'pca_baseline',
        'Cz': k,
        'oracle': oracle_name,
        'split': split,
        'bytes_payload': pca_checkpoint['payload_bytes'],
        'bytes_header': pca_checkpoint['header_bytes'],
        'bytes_total': pca_checkpoint['total_bytes'],
        'bits_total_per_timestep_per_var': pca_checkpoint['bits_per_timestep_per_var'],
        'bits_per_timestep_per_var': pca_checkpoint['bits_per_timestep_per_var'],
        'pct_deg_mean': pct_deg,
        'pct_deg_std': 0.0,  # Not computed for single run
        'compressed_mse': avg_mse_comp,
        'original_mse': avg_mse_orig,
        'seq_len': seq_len,
        'label_len': label_len,
        'pred_len': pred_len,
        'horizon_tag': f'H{pred_len}',
        'dataset_tag': dataset,
        'train_dataset_tag': dataset,  # PCA is fit on same dataset
        'n_vars': 7,
    }

    return results


def save_results_csv(results, output_path):
    """Save results to CSV file."""
    import pandas as pd

    # Check if file exists
    if os.path.exists(output_path):
        df = pd.read_csv(output_path)
        df = pd.concat([df, pd.DataFrame([results])], ignore_index=True)
    else:
        df = pd.DataFrame([results])

    df.to_csv(output_path, index=False)
    print(f"Saved results to: {output_path}")


def main():
    parser = argparse.ArgumentParser(description='Evaluate PCA baseline')
    parser.add_argument('--dataset', type=str, default='ETTh1', choices=['ETTh1', 'ETTm1', 'ETTm2'],
                        help='Dataset name')
    parser.add_argument('--oracle', type=str, default='DLinear', choices=['DLinear', 'PatchTST', 'TimesNet'],
                        help='Oracle model name')
    parser.add_argument('--k', type=int, default=8,
                        help='Number of PCA components')
    parser.add_argument('--seq_len', type=int, default=96,
                        help='Input sequence length')
    parser.add_argument('--label_len', type=int, default=48,
                        help='Label length')
    parser.add_argument('--pred_len', type=int, default=96,
                        help='Prediction length')
    parser.add_argument('--split', type=str, default='test',
                        help='Split to evaluate')
    parser.add_argument('--batch_size', type=int, default=128,
                        help='Batch size')
    parser.add_argument('--device', type=str, default='cuda',
                        help='Device to use')
    parser.add_argument('--output_csv', type=str, default=None,
                        help='Output CSV path (default: auto-generate)')

    args = parser.parse_args()

    # Determine output path
    if args.output_csv is None:
        output_dir = Path('ibplan/results')
        output_dir.mkdir(parents=True, exist_ok=True)
        args.output_csv = str(output_dir / f'pca_baseline_{args.dataset}_{args.oracle.lower()}_k{args.k}_{args.split}.csv')

    # Evaluate
    results = evaluate_pca_baseline(
        dataset=args.dataset,
        oracle_name=args.oracle,
        k=args.k,
        seq_len=args.seq_len,
        label_len=args.label_len,
        pred_len=args.pred_len,
        split=args.split,
        batch_size=args.batch_size,
        device=args.device
    )

    # Save results
    save_results_csv(results, args.output_csv)

    print("\nDone!")


if __name__ == '__main__':
    main()
