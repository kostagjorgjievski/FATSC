#!/usr/bin/env python3
"""
Evaluate compressor checkpoints with ground-truth forecasting metrics.

Evaluates:
1. Teacher matching: MSE(oracle(compressed), oracle(original))
2. Ground truth: MSE(oracle(compressed), y_true) and MSE(oracle(original), y_true)

Results saved to: ibplan/results/eval_<date>_<teacher>.csv

Usage:
    python3 evaluate_compressor.py --checkpoints <checkpoint_paths> --oracle DLinear --data-source raw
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

# Add TSL to path
add_tsl_to_path()


def evaluate_checkpoint(checkpoint_path, oracle, oracle_name, split='val', data_source='raw',
                       seq_len=96, label_len=48, pred_len=96, batch_size=64, latent_dtype_bytes=4):
    """
    Evaluate a single checkpoint.

    Returns dict with metrics for both teacher-matching and ground-truth forecasting.
    """
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

    # Load compressor (V0 architecture for existing checkpoints)
    # Determine ds from checkpoint path
    if 'ds2' in checkpoint_path:
        ds = 2
    elif 'ds4' in checkpoint_path:
        ds = 4
    elif 'ds8' in checkpoint_path:
        ds = 8
    else:
        ds = 2

    # Load checkpoint first to determine latent_channels
    state_dict_raw = torch.load(checkpoint_path, map_location='cpu', weights_only=False)
    if isinstance(state_dict_raw, dict) and 'model_state_dict' in state_dict_raw:
        state_dict = state_dict_raw['model_state_dict']
    else:
        state_dict = state_dict_raw

    # Extract latent_channels from state_dict (encoder output channels)
    # For ds=2, encoder.4 is the final layer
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

    # Load dataset with targets for ground truth evaluation
    dataset = make_etth1_dataset(split, data_source, seq_len, label_len, pred_len, return_targets=True)
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=False)

    # Metrics
    teacher_match_mse_sum = 0
    original_mse_sum = 0
    compressed_mse_sum = 0
    original_mae_sum = 0
    compressed_mae_sum = 0
    num_batches = 0

    oracle.eval()
    for p in oracle.parameters():
        p.requires_grad_(False)

    # Print compression info for first batch
    first_batch = True
    latent_shape = None

    with torch.no_grad():
        for x, y_true in tqdm(loader, desc=f"Evaluating ds={ds}"):
            x = x.to(device)
            y_true = y_true.to(device)

            # Capture latent shape on first batch
            if first_batch:
                print(f"\n{'='*60}")
                print(f"DS={ds} Compression Analysis:")
                print(f"{'='*60}")
                print(f"Input shape: {x.shape}")  # Should be (B, 96, 7)

                # Get latent by calling encoder directly
                x_transposed = x.transpose(1, 2)  # (B, 7, 96) -> (B, 96, 7)
                latent = compressor.encoder(x_transposed)
                latent_shape = latent.shape  # (B, latent_channels, latent_len)
                print(f"Latent shape: {latent_shape}")
                print(f"  Batch: {latent_shape[0]}, Channels: {latent_shape[1]}, Length: {latent_shape[2]}")

                # Compute sizes
                bytes_original = 96 * 7 * 4
                bytes_compressed = latent_shape[1] * latent_shape[2] * latent_dtype_bytes
                effective_downsample = 96 / latent_shape[2]

                print(f"\nBytes calculation (latent dtype = {latent_dtype_bytes} bytes):")
                print(f"  Original: {bytes_original} bytes ({96} x {7} x 4)")
                print(f"  Compressed: {bytes_compressed} bytes ({latent_shape[1]} x {latent_shape[2]} x {latent_dtype_bytes})")
                print(f"  Effective downsample: {effective_downsample:.1f}x")

                compression_factor = bytes_original / bytes_compressed
                expansion_factor = bytes_compressed / bytes_original

                print(f"\nCompression metrics:")
                if compression_factor > 1:
                    print(f"  Compression Factor: {compression_factor:.4f}x (compresses {compression_factor:.2f}x)")
                else:
                    print(f"  Expansion Factor: {expansion_factor:.4f}x (EXPANDS {expansion_factor:.2f}x)")
                print(f"  Note: 'ds' in filename != effective downsample!")

                # Test forward output shape
                x_compressed, _, _ = compressor(x)
                print(f"\nCompressor output shape: {x_compressed.shape}")
                if x_compressed.shape[1] != 96:
                    print(f"  WARNING: Expected 96 timesteps, got {x_compressed.shape[1]}!")
                else:
                    print(f"  OK: Output has correct 96 timesteps")
                print(f"{'='*60}\n")

                first_batch = False

            # Oracle on original input
            dec_inp_orig = torch.cat([x[:, :label_len, :], torch.zeros_like(x[:, -pred_len:, :])], dim=1)
            with torch.no_grad():
                pred_original = oracle(x, None, dec_inp_orig, None)

            # Compress
            x_compressed, vq_loss, perplexity = compressor(x)

            # Oracle on compressed input
            dec_inp_comp = torch.cat([x_compressed[:, :label_len, :], torch.zeros_like(x_compressed[:, -pred_len:, :])], dim=1)
            pred_compressed = oracle(x_compressed, None, dec_inp_comp, None)

            # Teacher matching: oracle(compressed) vs oracle(original)
            teacher_match_mse = F.mse_loss(pred_compressed, pred_original).item()

            # Ground truth metrics
            original_mse = F.mse_loss(pred_original, y_true).item()
            compressed_mse = F.mse_loss(pred_compressed, y_true).item()
            original_mae = F.l1_loss(pred_original, y_true).item()
            compressed_mae = F.l1_loss(pred_compressed, y_true).item()

            teacher_match_mse_sum += teacher_match_mse
            original_mse_sum += original_mse
            compressed_mse_sum += compressed_mse
            original_mae_sum += original_mae
            compressed_mae_sum += compressed_mae
            num_batches += 1

    # Compute averages
    teacher_match_mse = teacher_match_mse_sum / num_batches
    original_mse = original_mse_sum / num_batches
    compressed_mse = compressed_mse_sum / num_batches
    original_mae = original_mae_sum / num_batches
    compressed_mae = compressed_mae_sum / num_batches

    # Compute degradation
    delta_mse = compressed_mse - original_mse
    pct_degradation = (delta_mse / original_mse) * 100 if original_mse > 0 else 0

    # Use actual latent shape for compression ratio
    bytes_original = 96 * 7 * 4
    latent_len = latent_shape[2]
    bytes_compressed = latent_shape[1] * latent_len * latent_dtype_bytes
    compression_factor = bytes_original / bytes_compressed  # >1 means compression
    expansion_factor = bytes_compressed / bytes_original  # <1 means compression
    effective_downsample = 96 / latent_len

    return {
        'teacher': oracle_name,
        'ds': ds,
        'latent_channels': latent_channels,
        'latent_len': latent_len,
        'effective_downsample': effective_downsample,
        'latent_dtype_bytes': latent_dtype_bytes,
        'bytes_original': bytes_original,
        'bytes_compressed': bytes_compressed,
        'compression_factor': compression_factor,  # Original/Compressed (>1 means compression)
        'expansion_factor': expansion_factor,  # Compressed/Original (<1 means compression)
        'teacher_match_mse': teacher_match_mse,
        'original_mse': original_mse,
        'compressed_mse': compressed_mse,
        'original_mae': original_mae,
        'compressed_mae': compressed_mae,
        'delta_mse': delta_mse,
        'pct_degradation': pct_degradation,
        'split': split,
        'data_source': data_source,
        'checkpoint': os.path.basename(checkpoint_path),
    }


def main():
    parser = argparse.ArgumentParser(description='Evaluate compressor checkpoints')
    parser.add_argument('--checkpoints', nargs='+', required=True, help='Paths to checkpoint files')
    parser.add_argument('--oracle', type=str, default='DLinear', help='Oracle name')
    parser.add_argument('--oracle-checkpoint', type=str, default='ibplan/checkpoints/dlinear/oracle_h96.pth',
                       help='Path to oracle checkpoint')
    parser.add_argument('--split', type=str, default='val', choices=['train', 'val', 'test'])
    parser.add_argument('--data-source', type=str, default='raw', choices=['tsl', 'local_tsl', 'raw'])
    parser.add_argument('--batch-size', type=int, default=64)
    parser.add_argument('--latent-dtype-bytes', type=int, default=4, choices=[1, 2, 4],
                       help='Bytes per latent value: 1=int8, 2=fp16, 4=fp32 (default: 4)')
    parser.add_argument('--output', type=str, default=None)
    args = parser.parse_args()

    # Get commit hash
    import subprocess
    try:
        commit_hash = subprocess.check_output(['git', 'rev-parse', 'HEAD'],
                                          cwd='/home/kosta/projects/ibplan').decode().strip()
    except:
        commit_hash = 'unknown'

    # Load oracle
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    oracle = load_oracle_model(
        model_type=args.oracle,
        checkpoint_path=args.oracle_checkpoint,
        seq_len=96, pred_len=96, label_len=48,
        device=device
    )
    oracle.eval()
    for p in oracle.parameters():
        p.requires_grad_(False)

    # Evaluate all checkpoints
    results = []
    for checkpoint_path in args.checkpoints:
        print(f"\n{'='*60}")
        print(f"Evaluating: {checkpoint_path}")
        print(f"{'='*60}")

        try:
            metrics = evaluate_checkpoint(
                checkpoint_path=checkpoint_path,
                oracle=oracle,
                oracle_name=args.oracle,
                split=args.split,
                data_source=args.data_source,
                batch_size=args.batch_size,
                latent_dtype_bytes=args.latent_dtype_bytes,
            )
            metrics['commit'] = commit_hash
            results.append(metrics)

            print(f"\nResults:")
            print(f"  Teacher Match MSE: {metrics['teacher_match_mse']:.4f}")
            print(f"  Original MSE: {metrics['original_mse']:.4f}")
            print(f"  Compressed MSE: {metrics['compressed_mse']:.4f}")
            print(f"  Delta MSE: {metrics['delta_mse']:.4f}")
            print(f"  Percent Degradation: {metrics['pct_degradation']:.2f}%")
            print(f"  Compression Factor: {metrics['compression_factor']:.4f}x")
            print(f"  Expansion Factor: {metrics['expansion_factor']:.4f}x")

        except Exception as e:
            print(f"ERROR evaluating {checkpoint_path}: {e}")
            import traceback
            traceback.print_exc()

    # Save results
    if results:
        # Generate output filename
        date_str = datetime.now().strftime('%Y%m%d')
        if args.output is None:
            output_path = f'ibplan/results/eval_{date_str}_{args.oracle}.csv'
        else:
            output_path = args.output

        df = pd.DataFrame(results)
        os.makedirs(os.path.dirname(output_path) or '.', exist_ok=True)
        df.to_csv(output_path, index=False)

        print(f"\n{'='*60}")
        print(f"Evaluation Results saved to: {output_path}")
        print(f"{'='*60}")
        print("\nSummary Table:")
        print(df[['teacher', 'ds', 'latent_len', 'effective_downsample', 'compression_factor',
                 'expansion_factor', 'teacher_match_mse', 'original_mse', 'compressed_mse',
                 'delta_mse', 'pct_degradation']].to_string(index=False))


if __name__ == '__main__':
    main()
