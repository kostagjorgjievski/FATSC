#!/usr/bin/env python3
"""
Evaluate compressor checkpoints with real fp16 codec serialization.

Supports two modes:
- memory: current behavior (no serialization)
- codec_fp16: serialize/deserialize latent through fp16

Results saved to: ibplan/results/eval_<mode>_<oracle>_<split>.csv
"""
import os
import sys
import argparse
import json
import pandas as pd
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader
from tqdm import tqdm
from datetime import datetime

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from data_utils import make_etth1_dataset
from oracle_utils import add_tsl_to_path, load_oracle_model
from ibplan.models.ae_checkpoint import AECompressorV0
from codec_utils import encode_with_codec, decode_with_codec, get_codec_from_compressor

add_tsl_to_path()


def evaluate_checkpoint_codec(checkpoint_path, oracle, oracle_name, split='val',
                             data_source='raw', mode='memory',
                             seq_len=96, label_len=48, pred_len=96, batch_size=64):
    """
    Evaluate a single checkpoint with specified mode.

    Args:
        mode: 'memory' or 'codec_fp16'

    Returns dict with metrics.
    """
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

    # Load compressor
    if 'ds2' in checkpoint_path:
        ds = 2
    elif 'ds4' in checkpoint_path:
        ds = 4
    elif 'ds8' in checkpoint_path:
        ds = 8
    else:
        ds = 2

    # Load checkpoint to determine latent_channels
    state_dict_raw = torch.load(checkpoint_path, map_location='cpu', weights_only=False)
    if isinstance(state_dict_raw, dict) and 'model_state_dict' in state_dict_raw:
        state_dict = state_dict_raw['model_state_dict']
    else:
        state_dict = state_dict_raw

    # Extract latent_channels
    final_enc_layer = None
    for key in state_dict:
        if 'encoder.' in key and '.weight' in key:
            layer_idx = int(key.split('.')[1])
            final_enc_layer = layer_idx
    latent_channels = state_dict[f'encoder.{final_enc_layer}.weight'].shape[0]

    compressor = AECompressorV0(in_channels=7, latent_channels=latent_channels, ds=ds).to(device)

    # Move state_dict to device
    for key in state_dict:
        if isinstance(state_dict[key], torch.Tensor):
            state_dict[key] = state_dict[key].to(device)

    compressor.load_state_dict(state_dict)
    compressor.eval()

    # Load dataset
    dataset = make_etth1_dataset(split, data_source, seq_len, label_len, pred_len, return_targets=True)
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=False)

    # Get codec if needed
    if mode == 'codec_fp16':
        codec = get_codec_from_compressor(compressor)

    # Metrics
    teacher_match_mse_sum = 0
    original_mse_sum = 0
    compressed_mse_sum = 0
    original_mae_sum = 0
    compressed_mae_sum = 0
    num_batches = 0

    # Bytes accounting (for codec mode)
    bytes_payload_sum = 0
    bytes_overhead_sum = 0
    bytes_total_sum = 0
    total_samples = 0

    oracle.eval()
    for p in oracle.parameters():
        p.requires_grad_(False)

    with torch.no_grad():
        for x, y_true in tqdm(loader, desc=f"Evaluating {mode}"):
            x = x.to(device)
            y_true = y_true.to(device)

            # Oracle on original input
            dec_inp_orig = torch.cat([x[:, :label_len, :], torch.zeros_like(x[:, -pred_len:, :])], dim=1)
            pred_original = oracle(x, None, dec_inp_orig, None)

            if mode == 'memory':
                # Current behavior: no serialization
                x_compressed, _, _ = compressor(x)
                serialized = None

            elif mode == 'codec_fp16':
                # Real codec: serialize -> deserialize
                x_compressed, serialized = encode_with_codec(compressor, x)
                x_compressed = decode_with_codec(compressor, serialized)

                # Verify shape
                if x_compressed.shape != x.shape:
                    raise ValueError(f"Shape mismatch after codec: {x.shape} -> {x_compressed.shape}")

                # Get bytes info (compute per-sample values directly)
                # For accurate per-sample accounting, we compute from codec params:
                # bytes_payload = latent_channels * latent_len * 2 (fp16)
                # bytes_header = 18 (fixed per sample)
                # bytes_total = bytes_payload + bytes_header
                latent_len = 24 if ds == 2 else (12 if ds == 4 else 6)
                bytes_payload_per_sample = latent_channels * latent_len * 2  # fp16
                bytes_header_per_sample = 18  # Fixed header size
                bytes_total_per_sample = bytes_payload_per_sample + bytes_header_per_sample

                bytes_payload_sum += bytes_payload_per_sample * x.shape[0]
                bytes_overhead_sum += bytes_header_per_sample * x.shape[0]
                bytes_total_sum += bytes_total_per_sample * x.shape[0]
                total_samples += x.shape[0]

            # Oracle on compressed input
            dec_inp_comp = torch.cat([x_compressed[:, :label_len, :], torch.zeros_like(x_compressed[:, -pred_len:, :])], dim=1)
            pred_compressed = oracle(x_compressed, None, dec_inp_comp, None)

            # Metrics
            teacher_match_mse_sum += F.mse_loss(pred_compressed, pred_original).item()
            original_mse_sum += F.mse_loss(pred_original, y_true).item()
            compressed_mse_sum += F.mse_loss(pred_compressed, y_true).item()
            original_mae_sum += F.l1_loss(pred_original, y_true).item()
            compressed_mae_sum += F.l1_loss(pred_compressed, y_true).item()
            num_batches += 1

    # Compute averages
    teacher_match_mse = teacher_match_mse_sum / num_batches
    original_mse = original_mse_sum / num_batches
    compressed_mse = compressed_mse_sum / num_batches
    original_mae = original_mae_sum / num_batches
    compressed_mae = compressed_mae_sum / num_batches
    delta_mse = compressed_mse - original_mse
    pct_degradation = (delta_mse / original_mse) * 100 if original_mse > 0 else 0

    # Build result dict
    result = {
        'checkpoint': os.path.basename(checkpoint_path),
        'teacher': oracle_name,
        'ds': ds,
        'mode': mode,
        'split': split,
        'data_source': data_source,
        'latent_channels': latent_channels,
        'latent_len': 24 if ds == 2 else (12 if ds == 4 else 6),
        'effective_downsample': 4.0 if ds == 2 else (8.0 if ds == 4 else 16.0),
        'latent_dtype_bytes': 2 if mode == 'codec_fp16' else 4,  # fp16 vs fp32
        'teacher_match_mse': teacher_match_mse,
        'original_mse': original_mse,
        'compressed_mse': compressed_mse,
        'original_mae': original_mae,
        'compressed_mae': compressed_mae,
        'delta_mse': delta_mse,
        'pct_degradation': pct_degradation,
        'seq_len': seq_len,
        'label_len': label_len,
        'pred_len': pred_len,
        'batch_size': batch_size,
        'num_batches': num_batches,
        'commit': 'ce86b3caa525fa0dd9c874f2b3dc2f97821c8e73',
    }

    # Add bytes accounting for codec mode
    if mode == 'codec_fp16':
        # Compute per-sample bytes (total bytes / total samples)
        # Note: serialized bytes contains entire batch, so we divide by total_samples
        result['bytes_payload'] = bytes_payload_sum / total_samples
        result['bytes_overhead'] = bytes_overhead_sum / total_samples
        result['bytes_total'] = bytes_total_sum / total_samples
        result['bits_per_timestep_per_var'] = 8 * result['bytes_total'] / (seq_len * 7)

    return result


def main():
    parser = argparse.ArgumentParser(description='Evaluate compressor with real fp16 codec')
    parser.add_argument('--checkpoints', type=str, nargs='+', required=True,
                       help='Paths to compressor checkpoints')
    parser.add_argument('--oracle', type=str, required=True,
                       choices=['DLinear', 'PatchTST', 'TimesNet'])
    parser.add_argument('--oracle-checkpoint', type=str, required=True,
                       help='Path to oracle checkpoint')
    parser.add_argument('--split', type=str, default='val', choices=['train', 'val', 'test'])
    parser.add_argument('--data-source', type=str, default='raw', choices=['tsl', 'local_tsl', 'raw'])
    parser.add_argument('--mode', type=str, default='codec_fp16', choices=['memory', 'codec_fp16'],
                       help='Evaluation mode')
    parser.add_argument('--batch-size', type=int, default=64)
    parser.add_argument('--output', type=str, required=True,
                       help='Output CSV file')
    args = parser.parse_args()

    print("="*80)
    print(f"AE COMPRESSOR EVALUATION (mode={args.mode})")
    print("="*80)
    print(f"Oracle: {args.oracle}")
    print(f"Split: {args.split}")
    print(f"Mode: {args.mode}")
    print(f"Checkpoints: {len(args.checkpoints)}")
    print("="*80)

    # Load oracle
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    oracle = load_oracle_model(
        model_type=args.oracle,
        checkpoint_path=args.oracle_checkpoint,
        seq_len=96, pred_len=96, label_len=48,
        device=device
    )
    oracle.eval()

    # Evaluate all checkpoints
    results = []
    for checkpoint_path in args.checkpoints:
        print(f"\nEvaluating: {os.path.basename(checkpoint_path)}")
        print("-"*80)

        result = evaluate_checkpoint_codec(
            checkpoint_path=checkpoint_path,
            oracle=oracle,
            oracle_name=args.oracle,
            split=args.split,
            data_source=args.data_source,
            mode=args.mode,
            batch_size=args.batch_size,
        )

        results.append(result)

        print(f"Teacher Match MSE: {result['teacher_match_mse']:.6f}")
        print(f"Original MSE: {result['original_mse']:.6f}")
        print(f"Compressed MSE: {result['compressed_mse']:.6f}")
        print(f"Delta MSE: {result['delta_mse']:.6f}")
        print(f"Percent Degradation: {result['pct_degradation']:.4f}%")

        if args.mode == 'codec_fp16':
            print(f"\nBytes accounting (per batch):")
            print(f"  Payload: {result['bytes_payload']:.0f} bytes")
            print(f"  Overhead: {result['bytes_overhead']:.0f} bytes")
            print(f"  Total: {result['bytes_total']:.0f} bytes")
            print(f"  Bits/timestep/var: {result['bits_per_timestep_per_var']:.4f}")
            print(f"  Compression factor: {result['bytes_total'] / (96*7*4):.4f}x (fp16 baseline)")

    # Save results
    df = pd.DataFrame(results)
    os.makedirs(os.path.dirname(args.output) or '.', exist_ok=True)
    df.to_csv(args.output, index=False)

    print("\n" + "="*80)
    print(f"Results saved to: {args.output}")
    print("="*80)

    # Print summary table
    print("\nSummary Table:")
    display_cols = ['checkpoint', 'mode', 'split', 'original_mse', 'compressed_mse', 'delta_mse', 'pct_degradation']
    if args.mode == 'codec_fp16':
        display_cols.extend(['bytes_total', 'bits_per_timestep_per_var'])
    print(df[display_cols].to_string(index=False))

    return 0


if __name__ == '__main__':
    sys.exit(main())
