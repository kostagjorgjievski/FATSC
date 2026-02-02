#!/usr/bin/env python3
"""
Evaluate codec on OPSD data (in-distribution and cross-dataset).

This script:
1. Loads ETTh1-trained codec checkpoints
2. Evaluates on OPSD test split with OPSD oracle
3. Applies forecasting_mse_gate() to prevent Weather-style bugs
4. Saves results to paper_results.csv

Usage:
    python3 ibplan/scripts/eval_opsd.py --gpu_id 0
"""
import os
import sys
import argparse
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

# Add paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ibplan.data.opsd_dataset import make_opsd_dataloader
from ibplan.scripts.oracle_utils import add_tsl_to_path
from ibplan.scripts.forecasting_mse_gate import forecasting_mse_gate, ForecastingMSEError
from ibplan.models.ae_checkpoint import AECompressorV0
from ibplan.scripts.codec_utils import encode_with_codec, decode_with_codec, get_codec_from_compressor

add_tsl_to_path()
from models.DLinear import Model as DLinear_Model


# Configs class (local)
class Configs:
    def __init__(self, enc_in=7, seq_len=96, pred_len=96, label_len=48, individual=False):
        self.enc_in = enc_in
        self.dec_in = enc_in
        self.seq_len = seq_len
        self.pred_len = pred_len
        self.label_len = label_len
        self.individual = individual
        self.activation = 'gelu'
        self.embed = 'timeF'
        self.freq = 'h'
        self.dropout = 0.1
        self.task_name = 'long_term_forecast'
        self.c_out = enc_in
        self.moving_avg = 25
        self.kernels = [3,5,7,9]


def load_opsd_oracle(checkpoint_path, device='cuda'):
    """Load OPSD DLinear oracle."""
    configs = Configs(enc_in=7)
    model = DLinear_Model(configs).to(device)

    state_dict = torch.load(checkpoint_path, map_location=device)
    model.load_state_dict(state_dict)
    model.eval()

    return model


def evaluate_codec_on_opsd(codec_checkpoint, oracle, Cz, device='cuda',
                             seq_len=96, label_len=48, pred_len=96, batch_size=64):
    """
    Evaluate codec on OPSD test data.

    Returns dict with evaluation metrics.
    """
    # Get latent_channels from checkpoint
    state_dict = torch.load(codec_checkpoint, map_location='cpu')
    if isinstance(state_dict, dict) and 'model_state_dict' in state_dict:
        state_dict = state_dict['model_state_dict']

    # Find latent_channels
    final_enc_layer = None
    for key in state_dict:
        if 'encoder.' in key and '.weight' in key:
            layer_idx = int(key.split('.')[1])
            final_enc_layer = layer_idx
    latent_channels = state_dict[f'encoder.{final_enc_layer}.weight'].shape[0]

    # Get ds (downsampling factor)
    if 'ds2' in codec_checkpoint:
        ds = 2
    elif 'ds4' in codec_checkpoint:
        ds = 4
    elif 'ds8' in codec_checkpoint:
        ds = 8
    elif 'ds16' in codec_checkpoint:
        ds = 16
    else:
        ds = 8  # default

    latent_len = 24 if ds == 2 else (12 if ds == 4 else 6)

    # Load compressor
    compressor = AECompressorV0(in_channels=7, latent_channels=latent_channels, ds=ds).to(device)
    compressor.load_state_dict(state_dict)
    compressor.eval()

    # Get codec
    codec = get_codec_from_compressor(compressor)

    # Load test data
    test_loader = make_opsd_dataloader(
        split='test', batch_size=batch_size, shuffle=False,
        seq_len=seq_len, pred_len=pred_len, label_len=label_len,
        feature_set='load_7c'
    )

    # Metrics
    original_mse_sum = 0
    compressed_mse_sum = 0
    total_samples = 0

    # Byte accounting
    bytes_payload = latent_channels * latent_len * 2  # fp16
    bytes_header = 18
    bytes_total = bytes_payload + bytes_header

    oracle.eval()
    with torch.no_grad():
        for x, y in test_loader:
            x = x.to(device)
            y = y.to(device)
            B = x.shape[0]

            # Extract y_true (future values)
            y_true = y[:, label_len:label_len + pred_len, :]

            # Oracle on original input
            zeros = torch.zeros(B, pred_len, 7, device=device)
            dec_inp_orig = torch.cat([x[:, :label_len, :], zeros], dim=1)
            pred_original = oracle(x, None, dec_inp_orig, None)

            # Encode/decode
            x_compressed, serialized = encode_with_codec(compressor, x)
            x_compressed = decode_with_codec(compressor, serialized)

            # Oracle on compressed input
            dec_inp_comp = torch.cat([x_compressed[:, :label_len, :], zeros], dim=1)
            pred_compressed = oracle(x_compressed, None, dec_inp_comp, None)

            # VALIDATION GATE (Step 2 requirement) - call once with both predictions
            # Only validate on first batch to avoid overhead
            if total_samples == 0:
                try:
                    forecasting_mse_gate(
                        x=x, y_true=y_true,
                        pred_original=pred_original,
                        pred_compressed=pred_compressed,
                        label_len=label_len,
                        pred_len=pred_len,
                        context="opsd_evaluation"
                    )
                except ForecastingMSEError as e:
                    print(f"❌ VALIDATION GATE FAILED: {e}")
                    raise

            # MSE
            original_mse = nn.MSELoss()(pred_original, y_true)
            compressed_mse = nn.MSELoss()(pred_compressed, y_true)

            original_mse_sum += original_mse.item() * B
            compressed_mse_sum += compressed_mse.item() * B
            total_samples += B

    # Compute metrics
    avg_original_mse = original_mse_sum / total_samples
    avg_compressed_mse = compressed_mse_sum / total_samples

    delta_mse = avg_compressed_mse - avg_original_mse
    pct_degradation = (delta_mse / avg_original_mse) * 100

    bits_per_timestep_per_var = bytes_total * 8 / (seq_len * 7)

    return {
        'dataset_tag': 'OPSD',
        'method': 'codec_fp16',
        'Cz': Cz,
        'ds': ds,
        'latent_channels': latent_channels,
        'oracle': 'DLinear',
        'split': 'test',
        'bytes_payload': bytes_payload,
        'bytes_header': bytes_header,
        'bytes_total': bytes_total,
        'bits_total_per_timestep_per_var': bits_per_timestep_per_var,
        'pct_deg_mean': pct_degradation,
        'pct_deg_std': 0.0,  # Single seed
        'compressed_mse': avg_compressed_mse,
        'original_mse': avg_original_mse,
        'seq_len': seq_len,
        'label_len': label_len,
        'pred_len': pred_len,
        'horizon_tag': 'H96',
        'total_samples': total_samples,
        'checkpoint_path': codec_checkpoint,
    }


def main():
    parser = argparse.ArgumentParser(description='Evaluate codec on OPSD data')
    parser.add_argument('--oracle_checkpoint', type=str, required=True,
                       help='Path to OPSD oracle checkpoint')
    parser.add_argument('--codec_checkpoints', type=str, nargs='+', required=True,
                       help='Paths to ETTh1 codec checkpoints')
    parser.add_argument('--output_csv', type=str, default='results/paper_results.csv',
                       help='Path to paper_results.csv')
    parser.add_argument('--gpu_id', type=int, default=0, help='GPU ID')

    args = parser.parse_args()

    device = torch.device(f'cuda:{args.gpu_id}' if torch.cuda.is_available() else 'cpu')
    print(f"Using device: {device}")

    # Load OPSD oracle
    print(f"\nLoading OPSD oracle from {args.oracle_checkpoint}...")
    oracle = load_opsd_oracle(args.oracle_checkpoint, device)
    print("✓ Oracle loaded")

    # Evaluate each codec checkpoint
    results = []
    for codec_cp in args.codec_checkpoints:
        print(f"\nEvaluating {codec_cp}...")

        # Extract Cz from filename (case-insensitive)
        fn_lower = codec_cp.lower()
        if 'cz16' in fn_lower:
            Cz = 16
        elif 'cz8' in fn_lower:
            Cz = 8
        elif 'cz4' in fn_lower:
            Cz = 4
        elif 'cz2' in fn_lower:
            Cz = 2
        elif 'cz1' in fn_lower:
            Cz = 1
        else:
            print(f"  ⚠️  Could not parse Cz from {codec_cp}, skipping...")
            continue

        try:
            result = evaluate_codec_on_opsd(codec_cp, oracle, Cz, device)
            results.append(result)
            print(f"  ✓ Cz={Cz}: {result['pct_deg_mean']:.2f}% degradation @ {result['bits_total_per_timestep_per_var']:.2f} bits/ts/var")
        except Exception as e:
            print(f"  ✗ Failed: {e}")
            import traceback
            traceback.print_exc()

    # Save to CSV
    if results:
        # Load existing CSV
        df_existing = pd.read_csv(args.output_csv)

        # Append new results
        df_new = pd.DataFrame(results)
        df_combined = pd.concat([df_existing, df_new], ignore_index=True)

        # Save
        df_combined.to_csv(args.output_csv, index=False)
        print(f"\n✓ Saved {len(results)} results to {args.output_csv}")
        print(f"  Total rows: {len(df_combined)}")
    else:
        print("\n⚠️  No results to save")


if __name__ == '__main__':
    main()
