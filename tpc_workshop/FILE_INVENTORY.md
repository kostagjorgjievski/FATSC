# TPC Workshop Package: File Inventory

Complete list of files copied to `../tpc_workshop/` for independent replication.

---

## Summary

**Total Size**: ~10MB
**Total Files**: 80+ files

This is a **COPY** - all original files remain in the ibplan repository.

---

## Scripts (9 files, ~40KB)

### Main Generation
- `generate_paper_pack.py` - Main paper results generator (H96 + H720)

### Core Utilities
- `codec_utils.py` - FP16 codec serialization
- `oracle_utils.py` - Oracle model loading utilities
- `data_utils.py` - ETTh1 data loading

### H720 Evaluation Scripts (Fixed)
- `evaluate_h720_zeroshot_fixed.py` - Zero-shot transfer evaluation
- `eval_h720_baseline_fixed.py` - Uniform downsampling baseline
- `eval_h720_recon_only_fixed.py` - Reconstruction-only ablation
- `integrate_h720_manual.py` - H720 integration into paper_results.csv

---

## Checkpoints (6 oracle + 12 compressor + 6 recon_only = 24 files, ~9.5MB)

### H96 Oracles (3 files)
- `ibplan/checkpoints/dlinear/oracle_h96.pth` (76KB)
- `ibplan/checkpoints/patchtst/oracle_h96.pth` (435KB)
- `ibplan/checkpoints/timesnet/oracle_h96.pth` (4.5GB) - Large file!

### H720 Oracles (2 files)
- `ibplan/checkpoints/dlinear/oracle_h720.pth` (549KB)
- `ibplan/checkpoints/patchtst/oracle_h720.pth` (39MB)

### H96-Trained Compressors (6 files)
- `compressor_best_ae_ds2_latent8_DLinear_runmultiseed_cz8_seed42.pth`
- `compressor_best_ae_ds2_latent8_DLinear_runmultiseed_cz8_seed43.pth`
- `compressor_best_ae_ds2_latent8_DLinear_runmultiseed_cz8_seed44.pth`
- `compressor_best_ae_ds2_latent16_DLinear_runmultiseed_cz16_seed42.pth`
- `compressor_best_ae_ds2_latent16_DLinear_runmultiseed_cz16_seed43.pth`
- `compressor_best_ae_ds2_latent16_DLinear_runmultiseed_cz16_seed44.pth`

### Recon-Only Ablation (6 files)
- `checkpoints/recon_only/recon_only_Cz8_seed42.pth`
- `checkpoints/recon_only/recon_only_Cz8_seed43.pth`
- `checkpoints/recon_only/recon_only_Cz8_seed44.pth`
- `checkpoints/recon_only/recon_only_Cz16_seed42.pth`
- `checkpoints/recon_only/recon_only_Cz16_seed43.pth`
- `checkpoints/recon_only/recon_only_Cz16_seed44.pth`

---

## Results (9 CSV files, ~50KB)

### Single Source of Truth
- `results/paper_results.csv` (5.2KB) - **40 rows: 30 H96 + 10 H720**

### H720 Raw Evaluation Results (8 files)
- `codec_fp16_h720_DLinear_test_fixed.csv`
- `codec_fp16_h720_DLinear_cz16_test_fixed.csv`
- `codec_fp16_h720_PatchTST_test_fixed.csv`
- `codec_fp16_h720_PatchTST_cz16_test_fixed.csv`
- `uniform_ds_h720_DLinear_test_fixed.csv`
- `uniform_ds_h720_PatchTST_test_fixed.csv`
- `recon_only_h720_DLinear_cz8_test_fixed.csv`
- `recon_only_h720_PatchTST_cz8_test_fixed.csv`

---

## Figures (1 file, 30KB)

- `figs/rate_distortion_horizon_comparison.pdf` - 2-panel H96 vs H720 comparison

---

## Documentation (6 files, ~60KB)

- `docs/manuscript_scaffolding.md` - Complete paper writing scaffolding
- `docs/DELIVERABLES.md` - Summary of all deliverables
- `docs/H720_RESULTS_SUMMARY.md` - H720 detailed results
- `docs/PAPER_MAIN_RESULTS.md` - Camera-ready main results table
- `docs/PAPER_RESULTS.md` - Comprehensive paper results
- `docs/outline.md` - Paper outline and structure

---

## Models (2 files, ~15KB)

### IBPlan Models
- `ibplan/models/ae_checkpoint.py` - Autoencoder compressor model

### Time-Series-Library Models (Minimal set for oracle loading)
- `Time-Series-Library/exp/exp_long_term_forecasting.py` - Experiment class
- `Time-Series-Library/models/DLinear.py` - DLinear oracle
- `Time-Series-Library/models/PatchTST.py` - PatchTST oracle
- `Time-Series-Library/models/TimesNet.py` - TimesNet oracle
- `Time-Series-Library/layers/Conv_Blocks.py` - Convolution layers
- `Time-Series-Library/layers/Embed.py` - Embedding layers
- `Time-Series-Library/data_provider/data_loader.py` - Data loader
- `Time-Series-Library/utils/tools.py` - Utility functions

---

## Key Files for Replication

**To regenerate all results**:
```bash
cd tpc_workshop
python scripts/generate_paper_pack.py
```

**To verify everything works**:
```bash
cd tpc_workshop
./replicate_results.sh
```

**To understand the results**:
1. Read `README.md` - Quick overview and claims
2. Read `docs/DELIVERABLES.md` - Complete deliverables summary
3. View `figs/rate_distortion_horizon_comparison.pdf` - Horizon comparison
4. Explore `results/paper_results.csv` - Raw data for all results

---

## What's NOT Included

The following are **NOT** included to keep the package minimal:

1. **Full Time-Series-Library** - Only essential model files included
2. **Training scripts** - Only evaluation scripts included (compressors pre-trained)
3. **Dataset** - ETTh1 dataset not included (download separately)
4. **Development logs** - Only final results included
5. **Git history** - This is a snapshot, not a git repository

---

## Independent Replication

This package allows **complete independent replication** of:

1. **Main Results (H96)**: All H96 results tables and figures
2. **Robustness Results (H720)**: Zero-shot transfer evaluation
3. **Baseline Comparisons**: Uniform downsampling at matched rates
4. **Ablation Studies**: Teacher supervision vs reconstruction-only

**No need to access the original ibplan repository** for result generation.

---

## Data Flow

```
generate_paper_pack.py
    ↓
reads: results/paper_results.csv (40 rows)
    ↓
generates: Coverage matrix, H96 table, H720 table
    ↓
saves: figs/rate_distortion_horizon_comparison.pdf
```

All results backed by CSV, all numbers reproducible from one command.
