#!/usr/bin/env python3
"""
Evaluate zero-shot horizon transfer: H96-trained compressors on H720 oracles.

FIXED VERSION with proper assertions and correct tensor creation.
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
from ibplan.models.ae_checkpoint import AECompressorV0
from codec_utils import encode_with_codec, decode_with_codec, get_codec_from_compressor

add_tsl_to_path()


def load_compressor(checkpoint_path, device='cuda'):
    """Load trained compressor checkpoint using AECompressorV0."""
    if 'ds2' in checkpoint_path:
        ds = 2
    elif 'ds4' in checkpoint_path:
        ds = 4
    elif 'ds8' in checkpoint_path:
        ds = 8
    else:
        ds = 2

    state_dict_raw = torch.load(checkpoint_path, map_location='cpu', weights_only=False)
    if isinstance(state_dict_raw, dict) and 'model_state_dict' in state_dict_raw:
        state_dict = state_dict_raw['model_state_dict']
    else:
        state_dict = state_dict_raw

    final_enc_layer = None
    for key in state_dict:
        if 'encoder.' in key and '.weight' in key:
            layer_idx = int(key.split('.')[1])
            final_enc_layer = layer_idx
    if final_enc_layer is None:
        raise ValueError(f"Could not determine latent_channels from checkpoint: {checkpoint_path}")
    Cz = state_dict[f'encoder.{final_enc_layer}.weight'].shape[0]

    compressor = AECompressorV0(in_channels=7, latent_channels=Cz, ds=ds).to(device)

    for key in state_dict:
        if isinstance(state_dict[key], torch.Tensor):
            state_dict[key] = state_dict[key].to(device)

    compressor.load_state_dict(state_dict)
    compressor.eval()
    return compressor, Cz


def evaluate_h720_zeroshot(compressor, Cz, oracle, oracle_name, split='test',
                           device='cuda', batch_size=32):
    """
    Evaluate H96-trained compressor on H720 oracle.

    FIXED: Proper tensor creation and assertions for H720 evaluation.
    """
    compressor.eval()
    oracle.eval()
    for p in oracle.parameters():
        p.requires_grad_(False)

    codec = get_codec_from_compressor(compressor)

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

    with torch.no_grad():
        for x, y_true in loader:
            x = x.to(device)
            y_true = y_true.to(device)
            B, seq_len_actual, C = x.shape

            # CRITICAL ASSERTIONS
            assert x.shape == (B, seq_len, C), f"x shape wrong: {x.shape}, expected ({B}, {seq_len}, {C})"
            assert y_true.shape == (B, pred_len, C), f"y_true shape wrong: {y_true.shape}, expected ({B}, {pred_len}, {C})"

            # Oracle on original input
            # FIXED: Create zeros with explicit pred_len size
            zeros = torch.zeros(B, pred_len, C, device=x.device, dtype=x.dtype)
            dec_inp_orig = torch.cat([x[:, :label_len, :], zeros], dim=1)
            assert dec_inp_orig.shape == (B, label_len + pred_len, C), f"dec_inp_orig shape wrong: {dec_inp_orig.shape}"

            pred_original = oracle(x, None, dec_inp_orig, None)
            assert pred_original.shape == (B, pred_len, C), f"pred_original shape wrong: {pred_original.shape}, expected ({B}, {pred_len}, {C})"

            # Compress-decompress using codec_fp16 mode
            x_compressed, serialized = encode_with_codec(compressor, x)
            x_compressed = decode_with_codec(compressor, serialized)

            # Verify shape
            if x_compressed.shape != x.shape:
                raise ValueError(f"Shape mismatch after codec: {x.shape} -> {x_compressed.shape}")

            # Oracle on compressed input
            zeros_comp = torch.zeros(B, pred_len, C, device=x.device, dtype=x.dtype)
            dec_inp_comp = torch.cat([x_compressed[:, :label_len, :], zeros_comp], dim=1)
            assert dec_inp_comp.shape == (B, label_len + pred_len, C), f"dec_inp_comp shape wrong: {dec_inp_comp.shape}"

            pred_compressed = oracle(x_compressed, None, dec_inp_comp, None)
            assert pred_compressed.shape == (B, pred_len, C), f"pred_compressed shape wrong: {pred_compressed.shape}, expected ({B}, {pred_len}, {C})"

            # MSE (only prediction horizon)
            mse_orig = nn.MSELoss()(pred_original, y_true)
            mse_comp = nn.MSELoss()(pred_compressed, y_true)

            # FIXED: Accumulate with actual batch size
            total_mse_orig += mse_orig.item() * B
            total_mse_comp += mse_comp.item() * B
            total_samples += B

    # FIXED: Proper averaging using accumulated total_samples
    avg_mse_orig = total_mse_orig / total_samples
    avg_mse_comp = total_mse_comp / total_samples
    delta_mse = avg_mse_comp - avg_mse_orig
    pct_degradation = (delta_mse / avg_mse_orig) * 100

    # Byte accounting (same as H96)
    bytes_payload = Cz * 24 * 2  # fp16 latent: Cz * latent_len * 2 bytes
    bytes_header = 18
    bytes_total = bytes_payload + bytes_header

    # Rate calculation (bits per timestep per variable)
    bits_per_timestep_per_var = 8 * bytes_total / (seq_len * C)

    return {
        'seq_len': seq_len,
        'label_len': label_len,
        'pred_len': pred_len,
        'horizon': pred_len,
        'Cz': Cz,
        'latent_channels': Cz,
        'latent_len': 24,
        'teacher': oracle_name,
        'split': split,
        'original_mse': avg_mse_orig,
        'compressed_mse': avg_mse_comp,
        'delta_mse': delta_mse,
        'pct_degradation': pct_degradation,
        'bytes_payload': bytes_payload,
        'bytes_header': bytes_header,
        'bytes_total': bytes_total,
        'bits_payload_per_timestep_per_var': 8 * bytes_payload / (seq_len * C),
        'bits_total_per_timestep_per_var': bits_per_timestep_per_var,
        'total_samples': total_samples,
    }


def main():
    parser = argparse.ArgumentParser(description='Evaluate zero-shot horizon transfer (H96->H720) - FIXED')
    parser.add_argument('--compressors', type=str, nargs='+', required=True,
                       help='Paths to H96-trained compressor checkpoints')
    parser.add_argument('--oracle', type=str, required=True,
                       choices=['DLinear', 'PatchTST'],
                       help='Oracle model type (H720)')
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
    print(f"ZERO-SHOT HORIZON TRANSFER: H96 Compressor → H720 Oracle (FIXED)")
    print(f"{'='*80}")
    print(f"Oracle: {args.oracle} H720")
    print(f"Split: {args.split}")
    print(f"Compressors: {len(args.compressors)} checkpoints")
    print(f"Device: {device}")
    print(f"CRITICAL FIXES: pred_len={720} zeros, total_samples accumulation")
    print()

    # Load H720 oracle
    print(f"Loading H720 oracle: {args.oracle}")

    if args.oracle == 'PatchTST':
        # PatchTST H720 uses d_model=512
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
        if isinstance(payload, dict) and "model_state_dict" in payload:
            state_dict = payload["model_state_dict"]
        else:
            state_dict = payload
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
    for i, ckpt_path in enumerate(args.compressors):
        print(f"[{i+1}/{len(args.compressors)}] Evaluating {os.path.basename(ckpt_path)}")

        try:
            compressor, Cz = load_compressor(ckpt_path, device)
            result = evaluate_h720_zeroshot(
                compressor, Cz, oracle, args.oracle,
                split=args.split, device=device
            )
            result['checkpoint'] = os.path.basename(ckpt_path)
            result['seed'] = ckpt_path.split('seed')[-1].replace('.pth', '') if 'seed' in ckpt_path else '42'
            results.append(result)

            print(f"  Cz={Cz}: {result['pct_degradation']:.2f}% degradation")
            print(f"  original_mse={result['original_mse']:.4f}, compressed_mse={result['compressed_mse']:.4f}")
            print(f"  total_samples={result['total_samples']}")

        except Exception as e:
            print(f"  ✗ Error: {e}")
            import traceback
            traceback.print_exc()
            continue

    # Save results
    if results:
        df = pd.DataFrame(results)
        os.makedirs(os.path.dirname(args.output), exist_ok=True)
        df.to_csv(args.output, index=False)
        print(f"\n{'='*80}")
        print(f"Saved {len(results)} results to: {args.output}")
        print(f"{'='*80}")

        # Print summary
        agg = df.groupby('Cz').agg({
            'pct_degradation': ['mean', 'std'],
            'compressed_mse': 'mean',
            'original_mse': 'mean',
            'total_samples': 'first',
        })
        print("\nAggregated by Cz:")
        print(agg)
    else:
        print("No results saved!")


if __name__ == '__main__':
    main()
