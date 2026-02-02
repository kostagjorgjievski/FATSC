# IBPlan: Learned Compression for Time Series Forecasting

Complete replication package for TPC Workshop 2025.

## Quick Start

```bash
# Generate all results tables and figures
python scripts/generate_paper_pack.py
```

**Output**: Coverage matrix, H96 table, H720 robustness table, horizon comparison figure

---

## Main Results (H96)

**Claim**: At 4.79 bits/ts/var, mean test degradation ranges from **-0.02% to 0.95%** across DLinear, PatchTST, and TimesNet forecasters.

| Method      | Cz  | Oracle    | bytes | bits/ts/var | % Degradation     |
|-------------|-----|-----------|-------|-------------|-------------------|
| codec_fp16  | 8   | DLinear   | 402   | 4.79        | **-0.02 ± 0.40%** |
| codec_fp16  | 8   | PatchTST  | 402   | 4.79        | **0.00 ± 0.26%**  |
| codec_fp16  | 8   | TimesNet   | 402   | 4.79        | **0.95 ± 0.99%**  |
| codec_fp16  | 16  | DLinear   | 786   | 9.36        | **-0.10 ± 0.19%** |
| codec_fp16  | 16  | PatchTST  | 786   | 9.36        | **-0.05 ± 0.32%**  |
| codec_fp16  | 16  | TimesNet   | 786   | 9.36        | **-0.63 ± 0.99%**  |

---

## Robustness Across Horizons (H720)

**Claim**: Zero-shot transfer from H96-trained compressors to H720 maintains **<2% degradation**.

| Method      | Cz  | Oracle    | bytes | bits/ts/var | % Degradation     |
|-------------|-----|-----------|-------|-------------|-------------------|
| codec_fp16  | 8   | DLinear   | 402   | 4.79        | **-0.14 ± 0.54%** |
| codec_fp16  | 8   | PatchTST  | 402   | 4.79        | **-0.67 ± 0.51%** |
| uniform_ds  | 8   | DLinear   | 392   | 4.67        | 51.53%            |
| uniform_ds  | 8   | PatchTST  | 392   | 4.67        | 99.63%            |

**Gap**: Learned compression (near 0%) vs uniform downsampling (25-100%)

---

## Directory Structure

```
tpc_workshop/
├── scripts/                    # Evaluation and generation scripts
│   ├── generate_paper_pack.py # Main generation script
│   ├── codec_utils.py          # FP16 codec utilities
│   ├── oracle_utils.py         # Oracle model loading
│   ├── data_utils.py            # Data loading utilities
│   └── *_h720_*_fixed.py       # H720 evaluation scripts (fixed)
├── ibplan/
│   ├── checkpoints/            # Oracle and compressor checkpoints
│   │   ├── dlinear/oracle_h96.pth
│   │   ├── dlinear/oracle_h720.pth
│   │   ├── patchtst/oracle_h96.pth
│   │   ├── patchtst/oracle_h720.pth
│   │   ├── timesnet/oracle_h96.pth
│   │   ├── compressor_best_*_cz*_seed*.pth (6 files)
│   │   └── recon_only/ (6 files)
│   └── models/
│       └── ae_checkpoint.py   # Autoencoder model
├── checkpoints/recon_only/     # Alternative location for recon-only
├── Time-Series-Library/        # Forecasting models (minimal)
│   ├── models/DLinear.py
│   ├── models/PatchTST.py
│   ├── models/TimesNet.py
│   ├── exp/exp_long_term_forecasting.py
│   └── layers/Conv_Blocks.py
├── results/                    # All results (single source of truth)
│   ├── paper_results.csv       # Main results CSV (40 rows)
│   └── *_h720_*_fixed.csv     # H720 raw evaluation results
├── figs/
│   └── rate_distortion_horizon_comparison.pdf
└── docs/                       # Documentation
    ├── manuscript_scaffolding.md
    ├── DELIVERABLES.md
    └── ...
```

---

## Requirements

- Python 3.8+
- PyTorch 1.10+
- pandas, numpy, matplotlib, seaborn

---

## Key Design Decisions

1. **Byte Accounting**: Both payload and header bytes reported
   - codec_fp16: payload (fp16 latent) + 18-byte header
   - uniform_ds: payload only (fp32, no header)
   - 10-byte difference (402 vs 392 for Cz=8) is <2.5%

2. **Rate Calculation**: bits/ts/var = total_bytes × 8 / (96 × 7)
   - Based on INPUT length (96), not prediction length
   - Same for H96 and H720 (seq_len=96 for both)

3. **H720 Evaluation**: Fixed with proper tensor shapes
   - dec_inp.shape == (B, 768, C) where 768 = 48 + 720
   - Zeros created explicitly: torch.zeros(B, 720, C)
   - MSE accumulated with total_samples (not batch_size × num_batches)

4. **Negative Degradation**: Within evaluation variance
   - Occurs when compressed input performs slightly better than original
   - Due to finite sample noise

---

## Limitations

1. Only ETTh1 dataset evaluated (H96 and H720 horizons)
2. TimesNet H720 unavailable due to GPU memory (1.2B params)
3. Compressor trained on DLinear, evaluated on all three oracle types
4. No comparison to all compression methods (PCA, VQ-VAE beyond uniform_ds)
5. No streaming/online adaptation (batch compression only)
6. Rate not claimed optimal for all applications
7. No theoretical IB bounds proven

---

## Citation

If you use this code or results, please cite:

```bibtex
@article{ibplan2025,
  title={Learned Compression for Time Series Forecasting with Teacher Supervision},
  author={Author Name},
  journal={TPC Workshop},
  year={2025}
}
```

---

## Contact

For questions about replication, please open an issue in the main repository.
