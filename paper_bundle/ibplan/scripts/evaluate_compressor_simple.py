#!/usr/bin/env python3
"""
Evaluate compressor performance on forecasting task - Simplified version.

Loads checkpoints directly and evaluates without architecture matching issues.
"""
import os
import sys
import argparse
import json
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import DataLoader
from tqdm import tqdm
import numpy as np

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from data_utils import make_etth1_dataset
from oracle_utils import add_tsl_to_path, load_oracle_model

# Add TSL to path
add_tsl_to_path()


class CheckpointCompressor(nn.Module):
    """Wrapper that loads a checkpoint and provides forward pass."""
    def __init__(self, checkpoint_path, device):
        super().__init__()
        self.device = device

        # Load checkpoint
        checkpoint_data = torch.load(checkpoint_path, map_location='cpu', weights_only=False)

        if isinstance(checkpoint_data, dict) and 'model_state_dict' in checkpoint_data:
            state_dict = checkpoint_data['model_state_dict']
        else:
            state_dict = checkpoint_data

        # Move state_dict to device
        for key in state_dict:
            if isinstance(state_dict[key], torch.Tensor):
                state_dict[key] = state_dict[key].to(device)

        # Extract architecture info from state_dict
        # Build modules directly from state_dict
        enc_modules = []
        dec_modules = []

        # Encoder layers
        for idx in sorted(set([int(k.split('.')[1]) for k in state_dict if 'encoder.' in k and '.weight' in k])):
            weight = state_dict[f'encoder.{idx}.weight']
            bias = state_dict[f'encoder.{idx}.bias']
            out_ch, in_ch, kernel = weight.shape

            # Determine stride from kernel size and position
            stride = 2 if kernel == 3 and idx < max([int(k2.split('.')[1]) for k2 in state_dict if 'encoder.' in k2]) else 1

            conv = nn.Conv1d(in_ch, out_ch, kernel_size=kernel, stride=stride, padding=1).to(device)
            conv.weight.data = weight
            conv.bias.data = bias
            enc_modules.append(conv)
            enc_modules.append(nn.ReLU(inplace=True))

        # Remove last ReLU
        if enc_modules and isinstance(enc_modules[-1], nn.ReLU):
            enc_modules.pop()

        # Decoder layers
        for idx in sorted(set([int(k.split('.')[1]) for k in state_dict if 'decoder.' in k and '.weight' in k])):
            weight = state_dict[f'decoder.{idx}.weight']
            bias = state_dict[f'decoder.{idx}.bias']
            out_ch, in_ch, kernel = weight.shape

            # Check if ConvTranspose1d or Conv1d based on dimension change
            if idx < max([int(k2.split('.')[1]) for k2 in state_dict if 'decoder.' in k2]):
                # Intermediate layer - ConvTranspose1d
                if idx > 0:
                    dec_modules.append(nn.ReLU(inplace=True))

                conv = nn.ConvTranspose1d(in_ch, out_ch, kernel_size=kernel, stride=2, padding=1, output_padding=1).to(device)
                conv.weight.data = weight
                conv.bias.data = bias
                dec_modules.append(conv)
            else:
                # Last layer - Conv1d
                if idx > 0:
                    dec_modules.append(nn.ReLU(inplace=True))

                conv = nn.Conv1d(in_ch, out_ch, kernel_size=kernel, stride=2, padding=1).to(device)
                conv.weight.data = weight
                conv.bias.data = bias
                dec_modules.append(conv)

        self.encoder = nn.Sequential(*enc_modules)
        self.decoder = nn.Sequential(*dec_modules)
        self.latent_channels = list(self.encoder.parameters())[-1].shape[0]

    def forward(self, x):
        x = x.transpose(1, 2)
        z = self.encoder(x)
        output = self.decoder(z)
        output = output.transpose(1, 2)
        return output, 0.0, 1.0


def compute_compression_ratio(latent_channels, ds):
    """Compute compression ratio from checkpoint architecture."""
    in_channels = 7
    seq_len = 96
    original_bytes = in_channels * seq_len * 4
    compressed_bytes = latent_channels * (seq_len // ds) * 4
    return compressed_bytes / original_bytes


def evaluate_checkpoint(checkpoint_path, oracle_name, oracle_checkpoint_path,
                      split='val', data_source='local_tsl', seq_len=96, label_len=48, pred_len=96,
                      device=None, batch_size=32):
    """Evaluate a compressor checkpoint."""
    if device is None:
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

    # Extract run_id
    import re
    match = re.search(r'run([a-f0-9]+)\.pth$', checkpoint_path)
    run_id = match.group(1) if match else checkpoint_path.split('_')[-1].replace('.pth', '')

    # Load compressor
    compressor = CheckpointCompressor(checkpoint_path, device)
    compressor.eval()
    latent_channels = compressor.latent_channels

    # Determine ds from checkpoint name
    if 'ds2' in checkpoint_path:
        ds = 2
    elif 'ds4' in checkpoint_path:
        ds = 4
    elif 'ds8' in checkpoint_path:
        ds = 8
    else:
        ds = 2  # default

    # Load oracle
    oracle = load_oracle_model(
        model_type=oracle_name,
        checkpoint_path=oracle_checkpoint_path,
        seq_len=seq_len, pred_len=pred_len, label_len=label_len,
        device=device
    )
    oracle.eval()
    for p in oracle.parameters():
        p.requires_grad_(False)

    # Load dataset
    dataset = make_etth1_dataset(split, data_source, seq_len, label_len, pred_len, return_targets=True)
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=False)

    # Evaluate
    original_mse_sum = 0
    compressed_mse_sum = 0
    original_mae_sum = 0
    compressed_mae_sum = 0
    num_batches = 0

    with torch.no_grad():
        for x, y_true in tqdm(loader, desc=f"Evaluating {oracle_name} ds={ds}"):
            x = x.to(device)
            y_true = y_true.to(device)

            # Oracle on original input
            dec_inp_orig = torch.cat([x[:, :label_len, :], torch.zeros_like(x[:, -pred_len:, :])], dim=1)
            pred_original = oracle(x, None, dec_inp_orig, None)

            # Compress
            x_compressed, _, _ = compressor(x)

            # Oracle on compressed input
            dec_inp_comp = torch.cat([x_compressed[:, :label_len, :], torch.zeros_like(x_compressed[:, -pred_len:, :])], dim=1)
            pred_compressed = oracle(x_compressed, None, dec_inp_comp, None)

            # Metrics
            original_mse_sum += F.mse_loss(pred_original, y_true).item()
            compressed_mse_sum += F.mse_loss(pred_compressed, y_true).item()
            original_mae_sum += F.l1_loss(pred_original, y_true).item()
            compressed_mae_sum += F.l1_loss(pred_compressed, y_true).item()
            num_batches += 1

    # Compute averages
    original_mse = original_mse_sum / num_batches
    compressed_mse = compressed_mse_sum / num_batches
    original_mae = original_mae_sum / num_batches
    compressed_mae = compressed_mae_sum / num_batches
    delta_mse = compressed_mse - original_mse
    pct_degradation = (delta_mse / original_mse) * 100 if original_mse > 0 else 0
    compression_ratio = compute_compression_ratio(latent_channels, ds)

    return {
        'original_mse': original_mse,
        'compressed_mse': compressed_mse,
        'original_mae': original_mae,
        'compressed_mae': compressed_mae,
        'delta_mse': delta_mse,
        'pct_degradation': pct_degradation,
        'compression_ratio': compression_ratio,
        'ds': ds,
        'latent_channels': latent_channels,
        'run_id': run_id,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--checkpoints', nargs='+', required=True)
    parser.add_argument('--oracle', type=str, default='DLinear')
    parser.add_argument('--oracle-checkpoint', type=str, default='ibplan/checkpoints/dlinear/oracle_h96.pth')
    parser.add_argument('--split', type=str, default='val', choices=['train', 'val', 'test'])
    parser.add_argument('--data-source', type=str, default='local_tsl', choices=['tsl', 'local_tsl', 'raw'])
    parser.add_argument('--output', type=str, default='ibplan/results/compressor_evaluation.csv')
    parser.add_argument('--batch-size', type=int, default=32)
    args = parser.parse_args()

    # Get commit hash
    import subprocess
    try:
        commit_hash = subprocess.check_output(['git', 'rev-parse', 'HEAD'],
                                          cwd='/home/kosta/projects/ibplan').decode().strip()
    except:
        commit_hash = 'unknown'

    results = []
    for checkpoint_path in args.checkpoints:
        print(f"\n{'='*60}")
        print(f"Evaluating: {checkpoint_path}")
        print(f"{'='*60}")

        try:
            metrics = evaluate_checkpoint(
                checkpoint_path=checkpoint_path,
                oracle_name=args.oracle,
                oracle_checkpoint_path=args.oracle_checkpoint,
                split=args.split,
                data_source=args.data_source,
                batch_size=args.batch_size,
            )

            results.append({
                'teacher': args.oracle,
                'ds': metrics['ds'],
                'latent_channels': metrics['latent_channels'],
                'compression_ratio': metrics['compression_ratio'],
                'original_mse': metrics['original_mse'],
                'compressed_mse': metrics['compressed_mse'],
                'original_mae': metrics['original_mae'],
                'compressed_mae': metrics['compressed_mae'],
                'delta_mse': metrics['delta_mse'],
                'pct_degradation': metrics['pct_degradation'],
                'run_id': metrics['run_id'],
                'split': args.split,
                'data_source': args.data_source,
                'commit': commit_hash,
                'checkpoint': os.path.basename(checkpoint_path),
            })

            print(f"\nResults:")
            print(f"  Original MSE: {metrics['original_mse']:.4f}")
            print(f"  Compressed MSE: {metrics['compressed_mse']:.4f}")
            print(f"  Delta MSE: {metrics['delta_mse']:.4f}")
            print(f"  Percent Degradation: {metrics['pct_degradation']:.2f}%")
            print(f"  Compression Ratio: {metrics['compression_ratio']:.4f}")

        except Exception as e:
            print(f"Error evaluating {checkpoint_path}: {e}")
            import traceback
            traceback.print_exc()

    # Save results
    if results:
        df = pd.DataFrame(results)
        os.makedirs(os.path.dirname(args.output), exist_ok=True)
        df.to_csv(args.output, index=False)
        print(f"\n{'='*60}")
        print(f"Results saved to: {args.output}")
        print(f"{'='*60}")
        print("\nSummary Table:")
        print(df[['teacher', 'ds', 'compression_ratio', 'original_mse', 'compressed_mse',
                 'delta_mse', 'pct_degradation']].to_string(index=False))


if __name__ == '__main__':
    main()
