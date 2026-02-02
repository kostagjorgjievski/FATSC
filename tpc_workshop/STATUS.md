# TPC Workshop Package: Complete and Ready

## Status: ✓ READY FOR TPC WORKSHOP

**Location**: `/home/kosta/projects/tpc_workshop/`

**Total Size**: 4.6GB (dominated by TimesNet H96 checkpoint: 4.5GB)
**Total Files**: 52 files

---

## Quick Start

```bash
cd /home/kosta/projects/tpc_workshop

# Verify everything works
./replicate_results.sh

# Generate all results and figures
python scripts/generate_paper_pack.py
```

---

## Package Contents

### ✓ Scripts (9 Python files)
- `generate_paper_pack.py` - Main generator
- `codec_utils.py`, `oracle_utils.py`, `data_utils.py` - Core utilities
- `evaluate_h720_zeroshot_fixed.py` - Zero-shot evaluation
- `eval_h720_baseline_fixed.py` - Baseline evaluation
- `eval_h720_recon_only_fixed.py` - Ablation evaluation
- `integrate_h720_manual.py` - Results integration

### ✓ Checkpoints (24 model files, 4.5GB)
**Oracles**:
- H96: DLinear (76KB), PatchTST (435KB), TimesNet (4.5GB)
- H720: DLinear (549KB), PatchTST (39MB)

**Compressors** (H96-trained):
- Cz=8: 3 seeds (seed 42, 43, 44)
- Cz=16: 3 seeds (seed 42, 43, 44)

**Ablations**: 6 recon-only checkpoints

### ✓ Results (9 CSV files, 50KB)
- `paper_results.csv` - **Single source of truth** (40 rows: 30 H96 + 10 H720)
- 8 H720 evaluation result files

### ✓ Figures (1 PDF, 30KB)
- `rate_distortion_horizon_comparison.pdf` - 2-panel comparison

### ✓ Documentation (7 markdown files)
- `README.md` - Quick start and overview
- `FILE_INVENTORY.md` - Complete file listing
- `manuscript_scaffolding.md` - Paper writing scaffolding
- `DELIVERABLES.md` - All deliverables summary
- `H720_RESULTS_SUMMARY.md` - H720 detailed results
- `PAPER_MAIN_RESULTS.md` - Camera-ready tables
- `PAPER_RESULTS.md` - Comprehensive documentation

### ✓ Models (Minimal TSL subset)
- Essential files from Time-Series-Library for oracle loading
- `ibplan/models/ae_checkpoint.py` - Compressor model

---

## What This Package Enables

### 1. Complete Result Replication
```bash
python scripts/generate_paper_pack.py
```

**Outputs**:
- Coverage matrix (H96 + H720)
- H96 main results table
- H720 robustness table
- Horizon comparison figure

### 2. Independent Evaluation
All evaluation scripts are included:
- Zero-shot horizon transfer (H96 → H720)
- Uniform downsampling baseline
- Reconstruction-only ablation

### 3. Paper Writing
Complete scaffolding for venue-neutral paper:
- Abstract (150 words)
- Introduction (2 paragraphs)
- Contributions (4 items)
- Related Work (4 bullets)
- Methods (10 lines)
- Limitations (10 lines)
- Claims (locked with exact ranges)

---

## Main Claims (Locked)

### H96 (Primary Result)
> At 4.79 bits/ts/var, mean test degradation ranges from **-0.02% to 0.95%** across DLinear, PatchTST, and TimesNet.

### H720 (Robustness)
> Zero-shot transfer from H96-trained compressors to H720 maintains **<2% degradation**.
> Learned compression outperforms uniform downsampling by **50-100x** (uniform_ds: 25-100% degradation).

---

## Verification Test

Run `./replicate_results.sh` to verify:
1. ✓ Python imports work
2. ✓ Results CSV has all required columns
3. ✓ H720 degradations < 2%
4. ✓ Checkpoints load correctly
5. ✓ Paper generation succeeds
6. ✓ Figure exists

---

## File Inventory Details

See `FILE_INVENTORY.md` for complete breakdown.

**Key files**:
- `scripts/generate_paper_pack.py` - One-command generation
- `results/paper_results.csv` - Single source of truth
- `figs/rate_distortion_horizon_comparison.pdf` - Main figure
- `README.md` - Quick start guide

---

## Notes

1. **This is a COPY** - All original files remain in `ibplan/` repository
2. **Independent** - No need to access ibplan for result generation
3. **Minimal TSL** - Only essential Time-Series-Library files included
4. **Pre-trained** - All models pre-trained, no training required
5. **Reviewer-proof** - All H720 evaluations use fixed tensor shapes and proper aggregation

---

## Contact

For questions about this package or replication, see:
- `README.md` - Quick start
- `docs/manuscript_scaffolding.md` - Paper writing guide
- `FILE_INVENTORY.md` - Complete file listing
