#!/usr/bin/env python3
"""
Evaluate uniform downsampling baseline for H720 horizon - FIXED VERSION.

CRITICAL FIXES:
- Create zeros with explicit pred_len size
- Accumulate with total_samples not total_batches * batch_size_curr
- Add shape assertions
"""
import os
import sys
import argparse
import pandas as pd
import torch
import torch.nn as nn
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


def evaluate_uniform_downsample_h720(oracle, oracle_name, timesteps, split='test',
                                     device='cuda', batch_size=64):
    """
    Evaluate uniform downsampling for H720 - FIXED.
    """
    oracle.eval()
    for p in oracle.parameters():
        p.requires_grad_(False)

    seq_len = 96
    label_len = 48
    pred_len = 720

    # Load H720 dataset
    dataset = make_etth1_dataset(
        split=split, data_source='raw',
        seq_len=seq_len, label_len=label_len, pred_len=pred_len,
        return_targets=True
    )
    loader = DataLoader(dataset, batch_size=batch_size, shuffle=False)

    # Metrics
    total_mse_orig = 0.0
    total_mse_comp = 0.0
    total_samples = 0

    # Calculate stride to uniformly sample timesteps
    stride = seq_len // timesteps

    with torch.no_grad():
        for x, y_true in loader:
            x = x.to(device)
            y_true = y_true.to(device)
            B, seq_len_actual, C = x.shape

            # CRITICAL ASSERTIONS
            assert x.shape == (B, seq_len, C), f"x shape wrong: {x.shape}"
            assert y_true.shape == (B, pred_len, C), f"y_true shape wrong: {y_true.shape}"

            # Oracle on original input
            # FIXED: Create zeros with explicit pred_len size
            zeros = torch.zeros(B, pred_len, C, device=x.device, dtype=x.dtype)
            dec_inp_orig = torch.cat([x[:, :label_len, :], zeros], dim=1)
            assert dec_inp_orig.shape == (B, label_len + pred_len, C)

            pred_original = oracle(x, None, dec_inp_orig, None)
            assert pred_original.shape == (B, pred_len, C), f"pred_original shape wrong: {pred_original.shape}"

            # Uniform downsampling: take every stride-th timestep
            x_downsampled = x[:, ::stride, :]  # Shape: (B, timesteps, 7)

            # Pad back to 96 timesteps (repeat the downsampled values)
            x_compressed = torch.zeros_like(x)
            for t in range(timesteps):
                x_compressed[:, t*stride:(t+1)*stride, :] = x_downsampled[:, t:t+1, :]

            # Oracle on compressed input
            zeros_comp = torch.zeros(B, pred_len, C, device=x.device, dtype=x.dtype)
            dec_inp_comp = torch.cat([x_compressed[:, :label_len, :], zeros_comp], dim=1)
            assert dec_inp_comp.shape == (B, label_len + pred_len, C)

            pred_compressed = oracle(x_compressed, None, dec_inp_comp, None)
            assert pred_compressed.shape == (B, pred_len, C), f"pred_compressed shape wrong: {pred_compressed.shape}"

            # MSE
            mse_orig = nn.MSELoss()(pred_original, y_true)
            mse_comp = nn.MSELoss()(pred_compressed, y_true)

            # FIXED: Accumulate with actual batch size
            total_mse_orig += mse_orig.item() * B
            total_mse_comp += mse_comp.item() * B
            total_samples += B

    # FIXED: Proper averaging
    avg_mse_orig = total_mse_orig / total_samples
    avg_mse_comp = total_mse_comp / total_samples
    delta_mse = avg_mse_comp - avg_mse_orig
    pct_degradation = (delta_mse / avg_mse_orig) * 100

    # Byte accounting
    bytes_per_sample = timesteps * 7 * 4  # fp32

    return {
        'seq_len': seq_len,
        'label_len': label_len,
        'pred_len': pred_len,
        'horizon': pred_len,
        'method': 'uniform_ds',
        'timesteps': timesteps,
        'teacher': oracle_name,
        'split': split,
        'original_mse': avg_mse_orig,
        'compressed_mse': avg_mse_comp,
        'delta_mse': delta_mse,
        'pct_degradation': pct_degradation,
        'bytes_per_sample': bytes_per_sample,
        'bytes_header': 0,
        'bytes_total': bytes_per_sample,
        'bits_per_timestep_per_var': bytes_per_sample * 8 / (seq_len * 7),
        'total_samples': total_samples,
    }


def main():
    parser = argparse.ArgumentParser(description='Evaluate uniform downsampling baseline for H720 - FIXED')
    parser.add_argument('--oracle', type=str, required=True,
                       choices=['DLinear', 'PatchTST'],
                       help='Oracle model type')
    parser.add_argument('--oracle_checkpoint', type=str, required=True,
                       help='Path to H720 oracle checkpoint')
    parser.add_argument('--split', type=str, default='test', choices=['val', 'test'],
                       help='Dataset split')
    parser.add_argument('--output', type=str, required=True,
                       help='Output CSV path')
    parser.add_argument('--device', type=str, default='cuda',
                       help='Device (default: cuda)')

    args = parser.parse_args()

    device = torch.device(args.device if torch.cuda.is_available() else 'cpu')

    print(f"\n{'='*80}")
    print(f"UNIFORM DOWNSAMPLING BASELINE: H720 Horizon (FIXED)")
    print(f"{'='*80}")
    print(f"Oracle: {args.oracle} H720")
    print(f"Split: {args.split}")
    print(f"Device: {device}")
    print(f"CRITICAL FIXES: pred_len={720} zeros, total_samples accumulation")
    print()

    # Load H720 oracle
    print(f"Loading H720 oracle: {args.oracle}")
    if args.oracle == 'PatchTST':
        from models.PatchTST import Model

        class PatchTST_H720_Configs:
            def __init__(self):
                self.enc_in = 7
                self.dec_in = 7
                self.seq_len = 96
                self.pred_len = 720
                self.d_model = 512
                self.d_ff = 2048
                self.e_layers = 1
                self.d_layers = 1
                self.n_heads = 16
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

        configs = PatchTST_H720_Configs()
        oracle = Model(configs)
        payload = torch.load(args.oracle_checkpoint, map_location="cpu")
        state_dict = payload.get("model_state_dict", payload) if isinstance(payload, dict) else payload
        oracle.load_state_dict(state_dict)
    else:
        oracle = load_oracle_model(
            model_type=args.oracle,
            checkpoint_path=args.oracle_checkpoint,
            seq_len=96, pred_len=720, label_len=48,
            device=device
        )

    oracle.eval()
    oracle = oracle.to(device)
    print(f"✓ Loaded {args.oracle} H720 oracle")
    print()

    results = []
    # Match codec_fp16 byte rates: Cz=8 (402 bytes), Cz=16 (786 bytes)
    for timesteps in [14, 28]:
        print(f"Evaluating uniform downsampling: {timesteps} timesteps")
        result = evaluate_uniform_downsample_h720(
            oracle, args.oracle, timesteps,
            split=args.split, device=device
        )
        results.append(result)
        print(f"  {timesteps} timesteps: {result['pct_degradation']:.2f}% degradation")
        print(f"  original_mse={result['original_mse']:.4f}, compressed_mse={result['compressed_mse']:.4f}")

    # Save results
    if results:
        df = pd.DataFrame(results)
        os.makedirs(os.path.dirname(args.output), exist_ok=True)
        df.to_csv(args.output, index=False)
        print(f"\n{'='*80}")
        print(f"Saved {len(results)} results to: {args.output}")
        print(f"{'='*80}")


if __name__ == '__main__':
    main()
