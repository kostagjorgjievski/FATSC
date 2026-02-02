#!/usr/bin/env python3
"""
Manually integrate H720 results into paper_results.csv.
Uses pre-aggregated values from the fixed evaluation runs.
"""
import pandas as pd

# Load H96 results
h96_df = pd.read_csv('results/paper_results.csv')
h96_df['seq_len'] = 96
h96_df['label_len'] = 48
h96_df['pred_len'] = 96
h96_df['horizon_tag'] = 'H96'

print(f"H96: {len(h96_df)} rows")

# Manually create H720 rows from the aggregated results
h720_data = [
    # codec_fp16 DLinear
    {
        'method': 'codec_fp16', 'Cz': 8, 'oracle': 'DLinear', 'split': 'test',
        'bytes_payload': 384, 'bytes_header': 18, 'bytes_total': 402,
        'bits_total_per_timestep_per_var': 4.79,
        'pct_deg_mean': -0.143967, 'pct_deg_std': 0.543291,
        'compressed_mse': 15.573556, 'original_mse': 15.596009,
        'seq_len': 96, 'label_len': 48, 'pred_len': 720, 'horizon_tag': 'H720',
    },
    {
        'method': 'codec_fp16', 'Cz': 16, 'oracle': 'DLinear', 'split': 'test',
        'bytes_payload': 768, 'bytes_header': 18, 'bytes_total': 786,
        'bits_total_per_timestep_per_var': 9.36,
        'pct_deg_mean': -0.280457, 'pct_deg_std': 0.497079,
        'compressed_mse': 15.552269, 'original_mse': 15.596009,
        'seq_len': 96, 'label_len': 48, 'pred_len': 720, 'horizon_tag': 'H720',
    },
    # codec_fp16 PatchTST
    {
        'method': 'codec_fp16', 'Cz': 8, 'oracle': 'PatchTST', 'split': 'test',
        'bytes_payload': 384, 'bytes_header': 18, 'bytes_total': 402,
        'bits_total_per_timestep_per_var': 4.79,
        'pct_deg_mean': -0.674919, 'pct_deg_std': 0.514288,
        'compressed_mse': 13.654638, 'original_mse': 13.747422,
        'seq_len': 96, 'label_len': 48, 'pred_len': 720, 'horizon_tag': 'H720',
    },
    {
        'method': 'codec_fp16', 'Cz': 16, 'oracle': 'PatchTST', 'split': 'test',
        'bytes_payload': 768, 'bytes_header': 18, 'bytes_total': 786,
        'bits_total_per_timestep_per_var': 9.36,
        'pct_deg_mean': -1.160190, 'pct_deg_std': 1.015171,
        'compressed_mse': 13.587926, 'original_mse': 13.747422,
        'seq_len': 96, 'label_len': 48, 'pred_len': 720, 'horizon_tag': 'H720',
    },
    # uniform_ds DLinear
    {
        'method': 'uniform_ds', 'Cz': 8, 'oracle': 'DLinear', 'split': 'test',
        'bytes_payload': 392, 'bytes_header': 0, 'bytes_total': 392,
        'bits_total_per_timestep_per_var': 4.67,
        'pct_deg_mean': 51.53, 'pct_deg_std': 0.0,
        'compressed_mse': 23.6323, 'original_mse': 15.5960,
        'seq_len': 96, 'label_len': 48, 'pred_len': 720, 'horizon_tag': 'H720',
    },
    {
        'method': 'uniform_ds', 'Cz': 16, 'oracle': 'DLinear', 'split': 'test',
        'bytes_payload': 784, 'bytes_header': 0, 'bytes_total': 784,
        'bits_total_per_timestep_per_var': 9.33,
        'pct_deg_mean': 25.28, 'pct_deg_std': 0.0,
        'compressed_mse': 19.5390, 'original_mse': 15.5960,
        'seq_len': 96, 'label_len': 48, 'pred_len': 720, 'horizon_tag': 'H720',
    },
    # uniform_ds PatchTST
    {
        'method': 'uniform_ds', 'Cz': 8, 'oracle': 'PatchTST', 'split': 'test',
        'bytes_payload': 392, 'bytes_header': 0, 'bytes_total': 392,
        'bits_total_per_timestep_per_var': 4.67,
        'pct_deg_mean': 99.63, 'pct_deg_std': 0.0,
        'compressed_mse': 27.4444, 'original_mse': 13.7474,
        'seq_len': 96, 'label_len': 48, 'pred_len': 720, 'horizon_tag': 'H720',
    },
    {
        'method': 'uniform_ds', 'Cz': 16, 'oracle': 'PatchTST', 'split': 'test',
        'bytes_payload': 784, 'bytes_header': 0, 'bytes_total': 784,
        'bits_total_per_timestep_per_var': 9.33,
        'pct_deg_mean': 36.26, 'pct_deg_std': 0.0,
        'compressed_mse': 18.7319, 'original_mse': 13.7474,
        'seq_len': 96, 'label_len': 48, 'pred_len': 720, 'horizon_tag': 'H720',
    },
    # recon_only DLinear Cz=8
    {
        'method': 'recon_only', 'Cz': 8, 'oracle': 'DLinear', 'split': 'test',
        'bytes_payload': 384, 'bytes_header': 18, 'bytes_total': 402,
        'bits_total_per_timestep_per_var': 4.79,
        'pct_deg_mean': -0.296336, 'pct_deg_std': 0.099209,
        'compressed_mse': 15.549792, 'original_mse': 15.596008,
        'seq_len': 96, 'label_len': 48, 'pred_len': 720, 'horizon_tag': 'H720',
    },
    # recon_only PatchTST Cz=8
    {
        'method': 'recon_only', 'Cz': 8, 'oracle': 'PatchTST', 'split': 'test',
        'bytes_payload': 384, 'bytes_header': 18, 'bytes_total': 402,
        'bits_total_per_timestep_per_var': 4.79,
        'pct_deg_mean': -2.060254, 'pct_deg_std': 0.345301,
        'compressed_mse': 13.464192, 'original_mse': 13.747424,
        'seq_len': 96, 'label_len': 48, 'pred_len': 720, 'horizon_tag': 'H720',
    },
]

h720_df = pd.DataFrame(h720_data)

print(f"H720: {len(h720_df)} rows")

# Ensure column alignment
all_cols = list(h96_df.columns)
for col in all_cols:
    if col not in h720_df.columns:
        h720_df[col] = None

h720_df = h720_df[all_cols]

# Combine
combined_df = pd.concat([h96_df, h720_df], ignore_index=True)
combined_df = combined_df.sort_values(['horizon_tag', 'method', 'Cz', 'oracle', 'split'])

# Save
combined_df.to_csv('results/paper_results.csv', index=False)

print(f"\n{'='*80}")
print(f"INTEGRATION COMPLETE")
print(f"{'='*80}")
print(f"H96: {len(h96_df)} rows")
print(f"H720: {len(h720_df)} rows")
print(f"Total: {len(combined_df)} rows")
print(f"\nBreakdown:")
print(combined_df.groupby(['horizon_tag', 'method']).size())
print(f"\nSaved to: results/paper_results.csv")
print(f"\nSample H720 rows:")
print(h720_df[['method', 'Cz', 'oracle', 'horizon_tag', 'pct_deg_mean', 'pct_deg_std']].head())
