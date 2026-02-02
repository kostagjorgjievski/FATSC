#!/usr/bin/env python3
"""
Evaluate recon-only AE models with codec_fp16 pipeline.

Evaluates recon-only checkpoints using the same codec_fp16 evaluation
as the teacher-supervised models for fair comparison.
"""
import os
import sys
import argparse
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader
import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from data_utils import make_etth1_dataset
from codec_utils import encode_with_codec, decode_with_codec, get_codec_from_compressor
from train_recon_only_standalone import AECompressor
from oracle_utils import add_tsl_to_path, load_oracle_model

add_tsl_to_path()


def evaluate_recon_only_model(checkpoint_path, oracle, oracle_name, split='val'):
    """Evaluate a single recon-only checkpoint with codec_fp16."""
    device = next(oracle.parameters()).device

    # Load checkpoint
    checkpoint = torch.load(checkpoint_path, map_location=device)
    latent_channels = checkpoint['latent_channels']
    seed = checkpoint['seed']

    # Create model and load weights
    model = AECompressor(in_channels=7, latent_channels=latent_channels, ds=2).to(device)
    model.load_state_dict(checkpoint['model_state_dict'])
    model.eval()

    # Load dataset
    dataset = make_etth1_dataset(split, 'raw', 96, 48, 96, return_targets=True)
    loader = DataLoader(dataset, batch_size=64, shuffle=False)

    results = []

    for p in model.parameters():
        p.requires_grad_(False)

    with torch.no_grad():
        for x, y_true in loader:
            x = x.to(device)
            y_true = y_true.to(device)
            B = x.shape[0]

            # Oracle on original input
            dec_inp_orig = torch.cat([x[:, :48, :], torch.zeros_like(x[:, -48:, :])], dim=1)
            pred_original = oracle(x, None, dec_inp_orig, None)

            # Encode-decode with codec
            _, serialized = encode_with_codec(model, x)
            x_compressed = decode_with_codec(model, serialized)

            # Verify shape
            if x_compressed.shape != x.shape:
                print(f"  WARNING: Shape mismatch {x.shape} -> {x_compressed.shape}")
                continue

            # Oracle on compressed input
            dec_inp_comp = torch.cat([x_compressed[:, :48, :], torch.zeros_like(x_compressed[:, -48:, :])], dim=1)
            pred_compressed = oracle(x_compressed, None, dec_inp_comp, None)

            # Metrics
            teacher_match_mse = F.mse_loss(pred_compressed, pred_original).item()
            original_mse = F.mse_loss(pred_original, y_true).item()
            compressed_mse = F.mse_loss(pred_compressed, y_true).item()

            delta_mse = compressed_mse - original_mse
            pct_degradation = (delta_mse / original_mse) * 100 if original_mse > 0 else 0

            # Byte accounting
            codec = get_codec_from_compressor(model)
            bytes_info = codec.get_bytes_info(serialized)
            bytes_per_sample = bytes_info['bytes_total'] / B  # Per sample
            bits_per_sample = bytes_per_sample * 8
            bits_per_timestep_per_var = bits_per_sample / (96 * 7)

            results.append({
                'method': 'recon_only',
                'latent_channels': latent_channels,
                'latent_len': (96 // 2 // 2),  # ds=2 with two stride-2 convolutions
                'seed': seed,
                'teacher': oracle_name,
                'split': split,
                'bytes_per_sample': bytes_per_sample,
                'bits_per_timestep_per_var': bits_per_timestep_per_var,
                'teacher_match_mse': teacher_match_mse,
                'original_mse': original_mse,
                'compressed_mse': compressed_mse,
                'delta_mse': delta_mse,
                'pct_degradation': pct_degradation,
            })

    return results


def main():
    parser = argparse.ArgumentParser(description='Evaluate recon-only models')
    parser.add_argument('--oracle', type=str, required=True, choices=['DLinear', 'PatchTST', 'TimesNet'])
    parser.add_argument('--oracle-checkpoint', type=str, required=True)
    parser.add_argument('--checkpoint-dir', type=str, default='checkpoints/recon_only')
    parser.add_argument('--split', type=str, default='val', choices=['train', 'val', 'test'])
    parser.add_argument('--output', type=str, required=True)
    args = parser.parse_args()

    print(f"Evaluating recon-only models")
    print(f"Oracle: {args.oracle}")
    print(f"Checkpoint dir: {args.checkpoint_dir}")
    print(f"Split: {args.split}")

    # Load oracle
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    oracle = load_oracle_model(
        model_type=args.oracle,
        checkpoint_path=args.oracle_checkpoint,
        seq_len=96, pred_len=96, label_len=48,
        device=device
    )
    oracle.eval()

    # Find all recon-only checkpoints
    checkpoints = []
    for fname in os.listdir(args.checkpoint_dir):
        if fname.startswith('recon_only_') and fname.endswith('.pth'):
            checkpoints.append(os.path.join(args.checkpoint_dir, fname))

    if not checkpoints:
        print(f"No recon-only checkpoints found in {args.checkpoint_dir}")
        return 1

    print(f"Found {len(checkpoints)} checkpoints")

    # Evaluate each checkpoint
    all_results = []
    for ckpt_path in sorted(checkpoints):
        print(f"\nEvaluating: {ckpt_path}")
        try:
            results = evaluate_recon_only_model(ckpt_path, oracle, args.oracle, args.split)
            all_results.extend(results)
            print(f"  -> pct_degradation: {results[0]['pct_degradation']:.2f}%")
        except Exception as e:
            print(f"  -> ERROR: {e}")

    # Save results
    df = pd.DataFrame(all_results)
    os.makedirs(os.path.dirname(args.output) or '.', exist_ok=True)
    df.to_csv(args.output, index=False)

    print(f"\nResults saved to: {args.output}")

    # Print summary
    if len(df) > 0:
        print("\nSUMMARY:")
        print(df.groupby(['latent_channels', 'seed'])['pct_degradation'].mean().to_string())
    else:
        print("\nWARNING: No valid results - all evaluations failed")

    return 0


if __name__ == '__main__':
    sys.exit(main())
