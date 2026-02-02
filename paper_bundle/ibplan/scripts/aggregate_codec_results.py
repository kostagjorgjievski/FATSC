#!/usr/bin/env python3
"""
Aggregate codec_fp16 evaluation results into 2x3x2 table.

The byte accounting in the evaluation script had a bug (multiplying by batch size).
This script recalculates the correct byte metrics.
"""
import pandas as pd
import numpy as np

# Load all results
files = [
    'ibplan/results/codec_fp16_DLinear_val.csv',
    'ibplan/results/codec_fp16_DLinear_test.csv',
    'ibplan/results/codec_fp16_PatchTST_val.csv',
    'ibplan/results/codec_fp16_PatchTST_test.csv',
    'ibplan/results/codec_fp16_TimesNet_val.csv',
    'ibplan/results/codec_fp16_TimesNet_test.csv',
]

all_results = []
for f in files:
    df = pd.read_csv(f)
    all_results.append(df)

# Combine
combined = pd.concat(all_results, ignore_index=True)

# Calculate correct byte metrics
# For each row:
# - Latent per sample: latent_channels * latent_len * 2 (fp16)
# - bits_per_timestep_per_var: (latent_channels * latent_len * 2 * 8) / (96 * 7)
combined['latent_bytes_per_sample'] = combined['latent_channels'] * combined['latent_len'] * 2  # fp16
combined['bits_per_timestep_per_var_correct'] = (combined['latent_bytes_per_sample'] * 8) / (96 * 7)

# Aggregate by config, oracle, split
agg = combined.groupby(['latent_channels', 'teacher', 'split']).agg({
    'pct_degradation': ['mean', 'std'],
    'compressed_mse': 'mean',
    'original_mse': 'mean',
    'latent_bytes_per_sample': 'first',
    'bits_per_timestep_per_var_correct': 'first',
}).reset_index()

agg.columns = ['Cz', 'oracle', 'split', 'pct_deg_mean', 'pct_deg_std', 'compressed_mse', 'original_mse', 'bytes_per_sample', 'bits_per_timestep_per_var']

# Print 2x3x2 table
print("="*80)
print("CODEC FP16 EVALUATION RESULTS (2x3x2 Table)")
print("="*80)
print(f"{'Config':<10} {'Oracle':<10} {'Split':<6} {'% Degradation':<20} {'bits/timestep/var':<20}")
print("-"*80)

for _, row in agg.iterrows():
    config_label = f"Cz={int(row['Cz'])}"
    deg_str = f"{row['pct_deg_mean']:.2f}% ± {row['pct_deg_std']:.2f}%"
    bits_str = f"{row['bits_per_timestep_per_var']:.2f}"
    print(f"{config_label:<10} {row['oracle']:<10} {row['split']:<6} {deg_str:<20} {bits_str:<20}")

print("="*80)
print("\nDetailed Results:")
print(agg.to_string(index=False))

# Also calculate compression ratio
print("\n" + "="*80)
print("COMPRESSION METRICS")
print("="*80)
print(f"Original: 96 timesteps * 7 variables * 4 bytes (fp32) = 2688 bytes/sample")
print(f"  = 2688 * 8 = 21504 bits/sample")
print(f"  = 21504 / (96 * 7) = 32 bits/timestep/variable")
print()
print(f"Cz=8: {int(agg[agg['Cz']==8]['bytes_per_sample'].iloc[0])} bytes/sample (fp16 latent)")
print(f"  = {int(agg[agg['Cz']==8]['bytes_per_sample'].iloc[0])} * 8 = {int(agg[agg['Cz']==8]['bytes_per_sample'].iloc[0])*8} bits/sample")
print(f"  = {int(agg[agg['Cz']==8]['bytes_per_sample'].iloc[0])*8 / (96*7):.2f} bits/timestep/variable")
print(f"  Compression ratio: {2688 / int(agg[agg['Cz']==8]['bytes_per_sample'].iloc[0]):.2f}x")
print()
print(f"Cz=16: {int(agg[agg['Cz']==16]['bytes_per_sample'].iloc[0])} bytes/sample (fp16 latent)")
print(f"  = {int(agg[agg['Cz']==16]['bytes_per_sample'].iloc[0])} * 8 = {int(agg[agg['Cz']==16]['bytes_per_sample'].iloc[0])*8} bits/sample")
print(f"  = {int(agg[agg['Cz']==16]['bytes_per_sample'].iloc[0])*8 / (96*7):.2f} bits/timestep/variable")
print(f"  Compression ratio: {2688 / int(agg[agg['Cz']==16]['bytes_per_sample'].iloc[0]):.2f}x")
