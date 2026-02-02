#!/usr/bin/env python3
"""
Evaluate uniform downsample baseline.

Matches byte budget of Cz=8 (384 bytes) and Cz=16 (768 bytes).
"""
import os
import sys
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from data_utils import make_etth1_dataset
from oracle_utils import add_tsl_to_path, load_oracle_model

add_tsl_to_path()


def evaluate_uniform_downsample(oracle, oracle_name, split='val', timesteps_list=[14, 28]):
    """
    Evaluate uniform downsample at specified timesteps.

    Args:
        oracle: Loaded oracle model
        oracle_name: Name of oracle (for reporting)
        split: 'val' or 'test'
        timesteps_list: List of timestep counts to evaluate
    """
    device = next(oracle.parameters()).device

    # Load dataset
    dataset = make_etth1_dataset(split, 'raw', 96, 48, 96, return_targets=True)
    loader = DataLoader(dataset, batch_size=64, shuffle=False)

    # Initialize accumulators for each timestep configuration
    accumulators = {ts: {
        'teacher_match_mse_sum': 0.0,
        'original_mse_sum': 0.0,
        'compressed_mse_sum': 0.0,
        'delta_mse_sum': 0.0,
        'pct_degradation_sum': 0.0,
        'num_batches': 0,
    } for ts in timesteps_list}

    oracle.eval()
    for p in oracle.parameters():
        p.requires_grad_(False)

    with torch.no_grad():
        for x, y_true in loader:
            x = x.to(device)
            y_true = y_true.to(device)
            B = x.shape[0]

            # Oracle on original input
            dec_inp_orig = torch.cat([x[:, :48, :], torch.zeros_like(x[:, -48:, :])], dim=1)
            pred_original = oracle(x, None, dec_inp_orig, None)

            for timesteps in timesteps_list:
                # Uniform downsample: take every Nth timestep
                step = 96 // timesteps
                x_downsampled = x[:, ::step, :]  # (B, timesteps, 7)

                # Zero-pad back to 96 timesteps
                if x_downsampled.shape[1] < 96:
                    padding = torch.zeros(B, 96 - x_downsampled.shape[1], 7).to(device)
                    x_padded = torch.cat([x_downsampled, padding], dim=1)
                else:
                    x_padded = x_downsampled[:, :96, :]

                # Oracle on downsampled input
                dec_inp_comp = torch.cat([x_padded[:, :48, :], torch.zeros_like(x_padded[:, -48:, :])], dim=1)
                pred_compressed = oracle(x_padded, None, dec_inp_comp, None)

                # Metrics
                teacher_match_mse = F.mse_loss(pred_compressed, pred_original).item()
                original_mse = F.mse_loss(pred_original, y_true).item()
                compressed_mse = F.mse_loss(pred_compressed, y_true).item()

                delta_mse = compressed_mse - original_mse
                pct_degradation = (delta_mse / original_mse) * 100 if original_mse > 0 else 0

                # Accumulate
                accumulators[timesteps]['teacher_match_mse_sum'] += teacher_match_mse
                accumulators[timesteps]['original_mse_sum'] += original_mse
                accumulators[timesteps]['compressed_mse_sum'] += compressed_mse
                accumulators[timesteps]['delta_mse_sum'] += delta_mse
                accumulators[timesteps]['pct_degradation_sum'] += pct_degradation
                accumulators[timesteps]['num_batches'] += 1

    # Compute averages and create results
    results = []
    for timesteps in timesteps_list:
        acc = accumulators[timesteps]
        n = acc['num_batches']

        # Byte accounting
        bytes_per_sample = timesteps * 7 * 4  # fp32
        bits_per_timestep_per_var = (bytes_per_sample * 8) / (96 * 7)

        results.append({
            'method': 'uniform_ds',
            'timesteps': timesteps,
            'bytes_per_sample': bytes_per_sample,
            'bits_per_timestep_per_var': bits_per_timestep_per_var,
            'teacher': oracle_name,
            'split': split,
            'teacher_match_mse': acc['teacher_match_mse_sum'] / n,
            'original_mse': acc['original_mse_sum'] / n,
            'compressed_mse': acc['compressed_mse_sum'] / n,
            'delta_mse': acc['delta_mse_sum'] / n,
            'pct_degradation': acc['pct_degradation_sum'] / n,
        })

    return results


def main():
    import argparse
    parser = argparse.ArgumentParser(description='Evaluate uniform downsample baseline')
    parser.add_argument('--oracle', type=str, required=True, choices=['DLinear', 'PatchTST', 'TimesNet'])
    parser.add_argument('--oracle-checkpoint', type=str, required=True)
    parser.add_argument('--split', type=str, default='val', choices=['train', 'val', 'test'])
    parser.add_argument('--output', type=str, required=True)
    args = parser.parse_args()

    print(f"Evaluating uniform downsample baseline")
    print(f"Oracle: {args.oracle}")
    print(f"Split: {args.split}")
    print(f"Timesteps: [14, 28] (matching Cz=8, Cz=16 byte budgets)")

    # Load oracle
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    oracle = load_oracle_model(
        model_type=args.oracle,
        checkpoint_path=args.oracle_checkpoint,
        seq_len=96, pred_len=96, label_len=48,
        device=device
    )
    oracle.eval()

    # Evaluate
    results = evaluate_uniform_downsample(oracle, args.oracle, args.split, [14, 28])

    # Save results
    import pandas as pd
    df = pd.DataFrame(results)
    os.makedirs(os.path.dirname(args.output) or '.', exist_ok=True)
    df.to_csv(args.output, index=False)

    print(f"\nResults saved to: {args.output}")
    print(df.to_string(index=False))

    return 0


if __name__ == '__main__':
    sys.exit(main())
