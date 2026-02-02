#!/usr/bin/env python3
"""
Evaluate multi-seed teacher-weight sweep results and append to paper_results.csv.

Trains: 9 models (lambdas {0.0, 0.1, 1.0} × seeds {42, 43, 44})
Evaluates each on: DLinear and PatchTST oracles
Appends to paper_results.csv with teacher_lambda and teacher_oracle columns
"""
import sys
import os
import pandas as pd
import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader
from tqdm import tqdm

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
IBPLAN_ROOT = os.path.join(PROJECT_ROOT, 'ibplan')
TSL_PATH = os.path.join(PROJECT_ROOT, 'Time-Series-Library')

# Add SCRIPT_DIR and IBPLAN_ROOT for imports (NOT TSL yet - causes conflict)
for p in [SCRIPT_DIR, IBPLAN_ROOT]:
    if p and p not in sys.path:
        sys.path.append(p)

from data_utils import make_etth1_dataset
# NOTE: Don't import models or oracle_utils at top level - TSL path conflicts


def evaluate_weight_sweep_checkpoint(checkpoint_path, lambda_task, seed, oracle_name,
                                      seq_len=96, label_len=48, pred_len=96, device='cuda'):
    """Evaluate a weight sweep checkpoint."""
    print(f"\nEvaluating: {os.path.basename(checkpoint_path)}")
    print(f"  lambda={lambda_task}, seed={seed}, oracle={oracle_name}")

    # Clear module cache before each evaluation
    for mod in list(sys.modules.keys()):
        if 'models' in mod or 'oracle_utils' in mod:
            sys.modules.pop(mod, None)

    # Load checkpoint
    state_dict_raw = torch.load(checkpoint_path, map_location='cpu', weights_only=False)
    if isinstance(state_dict_raw, dict) and 'model_state_dict' in state_dict_raw:
        state_dict = state_dict_raw['model_state_dict']
    else:
        state_dict = state_dict_raw

    # Get latent_channels
    final_enc_layer = None
    for key in state_dict:
        if 'encoder.' in key and '.weight' in key:
            layer_idx = int(key.split('.')[1])
            final_enc_layer = max(final_enc_layer, layer_idx) if final_enc_layer else layer_idx
    latent_channels = state_dict[f'encoder.{final_enc_layer}.weight'].shape[0]

    ds = 2  # All weight sweep models use ds=2

    # Save sys.path and add TSL for oracle loading
    original_sys_path = sys.path.copy()
    TSL_PATH = os.path.join(PROJECT_ROOT, 'Time-Series-Library')

    # Add TSL at position 0
    if TSL_PATH in sys.path:
        sys.path.remove(TSL_PATH)
    sys.path.insert(0, TSL_PATH)

    # Import oracle_utils AFTER TSL is in path
    import importlib
    oracle_utils = importlib.import_module('oracle_utils')

    # Load oracle
    oracle_checkpoint_map = {
        'DLinear': 'ibplan/checkpoints/dlinear/oracle_h96_best.pth',
        'PatchTST': 'ibplan/checkpoints/patchtst/oracle_h96_best.pth',
    }

    oracle = oracle_utils.load_oracle_model(
        oracle_name,
        oracle_checkpoint_map[oracle_name],
        seq_len=seq_len, pred_len=pred_len, label_len=label_len,
        device=device
    )
    oracle.eval()

    # Restore sys.path for compressor (remove TSL from position 0)
    sys.path[:] = original_sys_path

    # Clear TSL models from module cache
    sys.modules.pop('models', None)
    sys.modules.pop('models.DLinear', None)
    sys.modules.pop('oracle_utils', None)

    # Import AECompressorV0 from ibplan.models (after TSL is removed)
    models_module = importlib.import_module('models.ae_checkpoint')
    AECompressorV0 = models_module.AECompressorV0

    # Load compressor
    compressor = AECompressorV0(in_channels=7, latent_channels=latent_channels, ds=ds).to(device)

    # Move state_dict to device
    for key in state_dict:
        if isinstance(state_dict[key], torch.Tensor):
            state_dict[key] = state_dict[key].to(device)

    compressor.load_state_dict(state_dict)
    compressor.eval()

    # Load dataset
    dataset = make_etth1_dataset('test', data_source='local_tsl', seq_len=seq_len,
                                label_len=label_len, pred_len=pred_len, return_targets=True)
    loader = DataLoader(dataset, batch_size=64, shuffle=False)

    # Metrics
    original_mse_sum = 0
    compressed_mse_sum = 0
    total_samples = 0

    # Byte accounting
    latent_len = 24  # ds=2
    bytes_payload = latent_channels * latent_len * 2
    bytes_header = 18
    bytes_total = bytes_payload + bytes_header
    bits_per_timestep_per_var = 8 * bytes_total / (seq_len * 7)

    with torch.no_grad():
        for batch in tqdm(loader, desc=f'{oracle_name}'):
            if isinstance(batch, (list, tuple)):
                batch_x = batch[0]
            else:
                batch_x = batch

            x = batch_x.to(device)

            # Encode-decode
            x_compressed, _, _ = compressor(x)

            # Original prediction
            dec_inp_orig = torch.cat([x[:, :label_len, :], torch.zeros_like(x[:, -pred_len:, :])], dim=1)
            pred_original = oracle(x, None, dec_inp_orig, None)
            original_mse = F.mse_loss(pred_original, x[:, -pred_len:, :])

            # Compressed prediction
            dec_inp_comp = torch.cat([x_compressed[:, :label_len, :], torch.zeros_like(x_compressed[:, -pred_len:, :])], dim=1)
            pred_compressed = oracle(x_compressed, None, dec_inp_comp, None)
            compressed_mse = F.mse_loss(pred_compressed, x_compressed[:, -pred_len:, :])

            batch_size = x.shape[0]
            original_mse_sum += original_mse.item() * batch_size
            compressed_mse_sum += compressed_mse.item() * batch_size
            total_samples += batch_size

    original_mse = original_mse_sum / total_samples
    compressed_mse = compressed_mse_sum / total_samples
    delta_mse = compressed_mse - original_mse
    pct_degradation = 100 * delta_mse / original_mse

    print(f"  Degradation: {pct_degradation:.2f}%")

    return {
        'lambda_task': lambda_task,
        'seed': seed,
        'oracle': oracle_name,
        'original_mse': original_mse,
        'compressed_mse': compressed_mse,
        'pct_degradation': pct_degradation,
        'bytes_total': bytes_total,
        'bits_per_timestep_per_var': bits_per_timestep_per_var,
    }


def main():
    print("="*80)
    print("MULTI-SEED TEACHER-WEIGHT SWEEP EVALUATION")
    print("="*80)

    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

    # Check for all checkpoints
    required_checkpoints = []
    for lambda_task in [0.0, 0.1, 1.0]:
        for seed in [42, 43, 44]:
            ckpt_path = f'ibplan/checkpoints/compressor_lambda{lambda_task}_cz4_seed{seed}.pth'
            if not os.path.exists(ckpt_path):
                print(f"ERROR: Missing checkpoint: {ckpt_path}")
                print("Please wait for training to complete or check logs:")
                print(f"  tail /tmp/train_lambda{lambda_task}_seed{seed}.log")
                return 1
            required_checkpoints.append(ckpt_path)

    print(f"Found all {len(required_checkpoints)} checkpoints")

    # Evaluate all checkpoints
    results = []
    for ckpt_path in required_checkpoints:
        # Extract lambda and seed from filename
        basename = os.path.basename(ckpt_path).replace('.pth', '')
        lambda_task = float(basename.split('_')[1].replace('lambda', ''))
        seed = int(basename.split('_')[3].replace('seed', ''))

        for oracle_name in ['DLinear', 'PatchTST']:  # Evaluate on both oracles
            try:
                result = evaluate_weight_sweep_checkpoint(
                    ckpt_path, lambda_task, seed, oracle_name, device=device
                )
                result['method'] = 'codec_fp16'
                result['Cz'] = 4
                result['split'] = 'test'
                result['dataset_tag'] = 'ETTh1'
                result['horizon_tag'] = 'H96'
                result['train_dataset_tag'] = 'ETTh1'
                result['n_vars'] = 7
                result['seq_len'] = 96
                result['label_len'] = 48
                result['pred_len'] = 96
                result['teacher_lambda'] = lambda_task
                result['teacher_oracle'] = oracle_name  # Use actual oracle name

                # Convert to list format for appending
                result['pct_deg_mean'] = result.pop('pct_degradation')
                result['pct_deg_std'] = 0.0  # Single evaluation
                result['compressed_mse'] = result.pop('compressed_mse')
                result['original_mse'] = result.pop('original_mse')

                results.append(result)
            except Exception as e:
                print(f"  ERROR evaluating {oracle_name}: {e}")
                continue

    # Load existing CSV and append
    df = pd.read_csv('results/paper_results.csv')

    # Ensure new columns exist
    if 'teacher_lambda' not in df.columns:
        df['teacher_lambda'] = None
    if 'teacher_oracle' not in df.columns:
        df['teacher_oracle'] = None

    # Append new results
    df_new = pd.concat([df, pd.DataFrame(results)], ignore_index=True)
    df_new.to_csv('results/paper_results.csv', index=False)

    print(f"\nAppended {len(results)} rows to paper_results.csv")
    print(f"Total rows: {len(df_new)}")

    # Print summary table
    print("\n" + "="*100)
    print("RESULTS SUMMARY")
    print("="*100)
    print(f"{'Lambda':<8} {'Seed':<6} {'Oracle':<10} {'% Deg':<10}")
    print("-" * 40)

    for r in results:
        print(f"{r['lambda_task']:<8.1f} {r['seed']:<6} {r['oracle']:<10} {r['pct_deg_mean']:<10.2f}")

    # Aggregate by lambda
    print("\nAggregated by lambda_task (DLinear oracle):")
    agg = df_new[df_new['method'] == 'codec_fp16'].groupby('teacher_lambda')['pct_deg_mean'].agg(['mean', 'std'])
    print(agg)

    return 0


if __name__ == '__main__':
    sys.exit(main())
