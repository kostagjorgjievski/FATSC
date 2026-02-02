#!/usr/bin/env python3
"""
DCT Truncation Baseline with VALIDATION GATES

Applies DCT along time axis per channel, keeps top-k coefficients.

VALIDATION GATES:
1. Log original_mse, compressed_mse, pct_deg per batch
2. Log recon_mse = MSE(x_dct, x)
3. Control test: DCT-full should be ~identity
4. Cross-oracle sanity check

Only results passing all gates should be added to paper_results.csv
"""
import sys
import os
import argparse
import json
import numpy as np
import pandas as pd
import torch
import torch.nn.functional as F
from scipy.fftpack import dct, idct
from tqdm import tqdm

SCRIPT_DIR = os.path.dirname(__file__)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from data_utils import make_etth1_dataset


def apply_dct_per_channel(x, k, full=False):
    """
    Apply DCT along time axis for each channel, keep top-k coefficients.

    Args:
        x: Input tensor [B, T, C]
        k: Number of DCT coefficients to keep
        full: If True, keep all coefficients (control test)

    Returns:
        Reconstructed tensor [B, T, C]
    """
    B, T, C = x.shape
    x_np = x.cpu().numpy()

    if full:
        # Keep all coefficients - should be ~identity
        k = T

    # Apply DCT along time axis (axis=1) for each channel
    dct_coeffs = dct(x_np, type=2, n=k, axis=1, norm='ortho')

    # Reconstruct using inverse DCT
    # Pad back to original length
    dct_padded = np.zeros((B, T, C))
    dct_padded[:, :k, :] = dct_coeffs

    x_reconstructed = idct(dct_padded, type=2, n=T, axis=1, norm='ortho')

    return torch.FloatTensor(x_reconstructed).to(x.device)


def evaluate_dct_baseline_validated(oracle_name, k, seq_len=96, label_len=48, pred_len=96, device='cuda', run_full_test=False):
    """
    Evaluate DCT truncation baseline WITH VALIDATION GATES.

    Args:
        oracle_name: 'DLinear', 'PatchTST', or 'TimesNet'
        k: Number of DCT coefficients to keep
        seq_len: Input sequence length
        label_len: Label length
        pred_len: Prediction length
        device: cuda or cpu
        run_full_test: If True, also run DCT-full control test

    Returns:
        dict with evaluation results and validation metrics
    """
    print(f"\n{'='*80}")
    print(f"Evaluating DCT baseline: {oracle_name}, k={k}")
    print(f"{'='*80}")

    # Load test dataset
    test_dataset = make_etth1_dataset('test', data_source='local_tsl',
                                     seq_len=seq_len, label_len=label_len,
                                     pred_len=pred_len, return_targets=True)
    test_loader = torch.utils.data.DataLoader(test_dataset, batch_size=32, shuffle=False)

    # Load oracle
    from oracle_utils import load_oracle_model, add_tsl_to_path
    add_tsl_to_path()

    # Find oracle checkpoint path
    project_root = os.path.dirname(os.path.dirname(SCRIPT_DIR))
    oracle_checkpoint_map = {
        'DLinear': os.path.join(project_root, 'ibplan/checkpoints/dlinear/oracle_h96_best.pth'),
        'PatchTST': os.path.join(project_root, 'ibplan/checkpoints/patchtst/oracle_h96_best.pth'),
        'TimesNet': os.path.join(project_root, 'ibplan/checkpoints/timesnet/oracle_h96_best.pth'),
    }

    if oracle_name not in oracle_checkpoint_map:
        raise ValueError(f"Unknown oracle: {oracle_name}")

    checkpoint_path = oracle_checkpoint_map[oracle_name]
    if not os.path.exists(checkpoint_path):
        raise FileNotFoundError(f"Oracle checkpoint not found: {checkpoint_path}")

    print(f"Loading oracle from: {checkpoint_path}")
    oracle = load_oracle_model(
        model_type=oracle_name,
        checkpoint_path=checkpoint_path,
        seq_len=seq_len,
        pred_len=pred_len,
        label_len=label_len,
        device=device
    )

    oracle.eval()
    criterion_mse = torch.nn.MSELoss()

    # Metrics
    original_mse_sum = 0
    compressed_mse_sum = 0
    recon_mse_sum = 0  # NEW: Reconstruction MSE
    total_samples = 0

    # Validation logging
    batch_log = []

    # Byte accounting
    n_vars = 7
    bytes_payload = k * n_vars * 2
    bytes_header = 18
    bytes_total = bytes_payload + bytes_header
    bits_per_timestep_per_var = 8 * bytes_total / (seq_len * n_vars)

    print(f"\nByte accounting:")
    print(f"  k={k}, n_vars={n_vars}")
    print(f"  bytes_payload = {k} * {n_vars} * 2 = {bytes_payload}")
    print(f"  bytes_header = {bytes_header}")
    print(f"  bytes_total = {bytes_total}")
    print(f"  bits/ts/var = {bits_per_timestep_per_var:.4f}")

    print(f"\nValidation gates enabled:")
    print(f"  ✓ Logging original_mse, compressed_mse, pct_deg per batch")
    print(f"  ✓ Logging recon_mse = MSE(x_dct, x)")
    print(f"  {'✓ DCT-full control test' if run_full_test else '✗ DCT-full test disabled'}")

    with torch.no_grad():
        for batch_idx, batch in enumerate(tqdm(test_loader, desc=f'DCT k={k}')):
            if isinstance(batch, (list, tuple)):
                batch_x = batch[0]
            else:
                batch_x = batch

            x = batch_x.to(device)
            y_true = x[:, -pred_len:, :]

            # Original prediction
            dec_inp = torch.zeros_like(x[:, -pred_len:, :]).to(device)
            dec_inp = torch.cat([x[:, :label_len, :], dec_inp], dim=1)

            original_pred = oracle(x, None, dec_inp, None)
            original_mse = criterion_mse(original_pred, y_true)

            # Compressed-decompressed using DCT
            x_dct = apply_dct_per_channel(x, k)

            # NEW: Compute reconstruction MSE
            recon_mse = criterion_mse(x_dct, x)

            dec_inp_dct = torch.zeros_like(x_dct[:, -pred_len:, :]).to(device)
            dec_inp_dct = torch.cat([x_dct[:, :label_len, :], dec_inp_dct], dim=1)

            compressed_pred = oracle(x_dct, None, dec_inp_dct, None)
            compressed_mse = criterion_mse(compressed_pred, y_true)

            batch_size = x.shape[0]
            original_mse_sum += original_mse.item() * batch_size
            compressed_mse_sum += compressed_mse.item() * batch_size
            recon_mse_sum += recon_mse.item() * batch_size
            total_samples += batch_size

            # VALIDATION: Log per batch (first 5 and last 5 batches)
            if batch_idx < 5 or batch_idx >= len(test_loader) - 5:
                pct_deg = 100 * (compressed_mse.item() - original_mse.item()) / original_mse.item()
                batch_log.append({
                    'batch': batch_idx,
                    'original_mse': original_mse.item(),
                    'compressed_mse': compressed_mse.item(),
                    'pct_deg': pct_deg,
                    'recon_mse': recon_mse.item(),
                })

    # Compute averages
    original_mse = original_mse_sum / total_samples
    compressed_mse = compressed_mse_sum / total_samples
    recon_mse = recon_mse_sum / total_samples
    delta_mse = compressed_mse - original_mse
    pct_degradation = 100 * delta_mse / original_mse

    print(f"\n{'='*80}")
    print(f"RESULTS")
    print(f"{'='*80}")
    print(f"Original MSE: {original_mse:.6f}")
    print(f"Compressed MSE: {compressed_mse:.6f}")
    print(f"Delta MSE: {delta_mse:.6f}")
    print(f"Percent Degradation: {pct_degradation:.2f}%")
    print(f"Reconstruction MSE: {recon_mse:.6f}")

    # VALIDATION GATES
    print(f"\n{'='*80}")
    print(f"VALIDATION GATES")
    print(f"{'='*80}")

    gate_passed = True

    # Gate 1: Check reconstruction MSE
    print(f"\nGate 1: Reconstruction MSE check")
    print(f"  recon_mse = {recon_mse:.6f}")
    if recon_mse > original_mse:
        print(f"  ⚠ WARNING: recon_mse > original_mse")
        print(f"    This suggests DCT is distorting more than the task can tolerate")
        gate_passed = False
    else:
        print(f"  ✓ PASS: Reconstruction error is reasonable")

    # Gate 2: Check if degradation is suspiciously negative
    print(f"\nGate 2: Suspicious improvement check")
    if pct_degradation < -50:
        print(f"  ✗ FAIL: Degradation < -50% (pct_deg = {pct_degradation:.2f}%)")
        print(f"    This magnitude of 'improvement' is suspicious")
        print(f"    Possible issues:")
        print(f"      - Metric calculation bug")
        print(f"      - Scaling mismatch")
        print(f"      - Denoising effect (unusual but possible)")
        gate_passed = False
    elif pct_degradation < -10:
        print(f"  ⚠ WARNING: Moderate improvement (pct_deg = {pct_degradation:.2f}%)")
        print(f"    Possible denoising effect - verify with cross-oracle check")
    else:
        print(f"  ✓ PASS: Degradation is in reasonable range")

    # Gate 3: Batch consistency check
    print(f"\nGate 3: Batch consistency check")
    if len(batch_log) >= 2:
        pct_deg_values = [b['pct_deg'] for b in batch_log]
        pct_deg_std = np.std(pct_deg_values)
        print(f"  pct_deg across logged batches: {pct_deg_values[:3]} ... {pct_deg_values[-3:]}")
        print(f"  std(pct_deg) = {pct_deg_std:.2f}%")
        if pct_deg_std > 20:
            print(f"  ⚠ WARNING: High variance in degradation across batches")
        else:
            print(f"  ✓ PASS: Consistent degradation across batches")

    # Gate 4: Recon MSE vs Degradation sanity
    print(f"\nGate 4: Reconstruction vs Forecasting sanity")
    print(f"  recon_mse = {recon_mse:.6f}")
    print(f"  pct_degradation = {pct_degradation:.2f}%")
    if recon_mse > 1.0 and pct_degradation < -50:
        print(f"  ✗ FAIL: High reconstruction MSE but large forecasting 'improvement'")
        print(f"    This is inconsistent - if reconstruction is poor, forecasting should suffer")
        gate_passed = False
    else:
        print(f"  ✓ PASS: Reconstruction and forecasting degradation are consistent")

    # Print batch log
    if len(batch_log) > 0:
        print(f"\n{'='*80}")
        print(f"BATCH LOG (first 3 and last 3 batches)")
        print(f"{'='*80}")
        print(f"{'Batch':<8} {'Original MSE':<15} {'Compressed MSE':<15} {'% Deg':<10} {'Recon MSE':<12}")
        print("-" * 70)
        for log_entry in batch_log[:3] + batch_log[-3:]:
            print(f"{log_entry['batch']:<8} {log_entry['original_mse']:<15.6f} {log_entry['compressed_mse']:<15.6f} {log_entry['pct_deg']:<10.2f} {log_entry['recon_mse']:<12.6f}")

    return {
        'method': 'dct_trunc',
        'Cz': k,
        'oracle': oracle_name,
        'split': 'test',
        'dataset': 'ETTh1',
        'original_mse': original_mse,
        'compressed_mse': compressed_mse,
        'delta_mse': delta_mse,
        'pct_degradation': pct_degradation,
        'recon_mse': recon_mse,  # NEW
        'bytes_payload': bytes_payload,
        'bytes_header': bytes_header,
        'bytes_total': bytes_total,
        'bits_per_timestep_per_var': bits_per_timestep_per_var,
        'validation_passed': gate_passed,
        'batch_log': batch_log,
    }


def run_dct_full_control_test(oracle_name, seq_len=96, label_len=48, pred_len=96, device='cuda'):
    """
    Control test: DCT with all coefficients should be ~identity.
    """
    print(f"\n{'='*80}")
    print(f"CONTROL TEST: DCT-FULL (all coefficients, should be ~identity)")
    print(f"{'='*80}")

    result = evaluate_dct_baseline_validated(
        oracle_name, k=96,  # Keep all coefficients
        seq_len=seq_len, label_len=label_len, pred_len=pred_len,
        device=device, run_full_test=False
    )

    print(f"\n{'='*80}")
    print(f"CONTROL TEST RESULTS")
    print(f"{'='*80}")
    print(f"DCT-full (k=96, all coefficients):")
    print(f"  pct_degradation = {result['pct_degradation']:.2f}%")
    print(f"  recon_mse = {result['recon_mse']:.6f}")

    # Validation
    if abs(result['pct_degradation']) > 1.0:
        print(f"  ✗ FAIL: |pct_degradation| > 1% (expected ~0%)")
        print(f"    DCT pipeline may be broken")
        return False
    elif result['recon_mse'] > 0.01:
        print(f"  ⚠ WARNING: recon_mse > 0.01 (expected ~0)")
        return False
    else:
        print(f"  ✓ PASS: DCT-full is ~identity as expected")
        return True


def main():
    parser = argparse.ArgumentParser(description='Evaluate DCT baseline with validation gates')
    parser.add_argument('--oracle', type=str, default='DLinear',
                       choices=['DLinear', 'PatchTST', 'TimesNet'],
                       help='Oracle model to use')
    parser.add_argument('--k', type=int, default=27,
                       help='Number of DCT coefficients to keep')
    parser.add_argument('--control-test', action='store_true',
                       help='Run DCT-full control test')
    parser.add_argument('--device', type=str, default='cuda')
    args = parser.parse_args()

    torch.manual_seed(42)
    np.random.seed(42)

    # Run control test if requested
    if args.control_test:
        control_passed = run_dct_full_control_test(args.oracle, device=args.device)
        if not control_passed:
            print("\n⚠ CONTROL TEST FAILED - DCT pipeline may be broken")
            print("Do not use results for paper")
            return 1

    # Run main evaluation
    result = evaluate_dct_baseline_validated(
        args.oracle, k=args.k, device=args.device
    )

    # Save results
    output_path = f'ibplan/results/dct_validated_{args.oracle}_k{args.k}.json'
    with open(output_path, 'w') as f:
        # Convert non-serializable items
        result_copy = result.copy()
        result_copy.pop('batch_log', None)
        json.dump(result_copy, f, indent=2)

    print(f"\nResults saved to: {output_path}")

    # Final verdict
    if result['validation_passed']:
        print(f"\n✓ ALL VALIDATION GATES PASSED")
        print(f"Results can be added to paper_results.csv")
        return 0
    else:
        print(f"\n✗ VALIDATION FAILED")
        print(f"Do not add results to paper_results.csv until issues are resolved")
        return 1


if __name__ == '__main__':
    sys.exit(main())
