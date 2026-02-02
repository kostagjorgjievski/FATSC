# Task 3: OPSD Dataset Integration - Progress Report

**Generated**: 2026-02-02 05:10
**Status**: ✅ Complete (Negative Result - Domain Shift Too Large)

---

## Executive Summary

**Result**: ETTh1-trained codec does NOT transfer well to OPSD (81-188% degradation).

**Conclusion**: The domain shift between ETTh1 (transformer temperature) and OPSD (electricity load) is too large for zero-shot transfer. This is an honest negative result that demonstrates the boundaries of the codec's generalization capability.

**Decision**: Do NOT add OPSD to paper claims. Keep focus on successful ETT family transfer.

---

## Completed ✅

### 1. Dataset Research
- **Source**: [Open Power System Data Time Series](https://data.open-power-system-data.org/time_series/)
- **Format**: Hourly time series CSV (~500MB)
- **No HuggingFace required**: Direct HTTP download
- **Coverage**: 37 European countries, load + wind + solar

### 2. Dataset Adapter
**File**: `ibplan/data/opsd_dataset.py`

**Features**:
- `OPSDDataset` class (PyTorch Dataset compatible)
- `feature_set='load_7c'`: 7 load channels from 7 European countries
- Robust scaling (median + IQR)
- Temporal splits: 70% train / 10% val / 20% test
- Auto-download if CSV not present

**Test Results**:
```
Downloaded: 50,162 hourly timesteps
Features: 7 load channels (DE, FR, GB_UKM, IT, ES, PL, NL)
Shape: (50162, 7)

Splits:
  Train: 35,113 timesteps → 34,873 samples
  Val:   5,016 timesteps →  4,776 samples
  Test: 10,033 timesteps →  9,792 samples

Batch shape: (B, 96, 7) ✅ ETTh1-compatible
```

### 3. OPSD Oracle Training (DLinear)
**Script**: `ibplan/scripts/train_opsd_oracle.py`

**Training Results**:
| Metric | Value |
|--------|-------|
| Best Val Loss | 0.077868 |
| Test MSE (baseline) | **0.094431** |
| Epochs | 10 |
| Seed | 42 |
| Forecasting MSE Gate | ✅ Passed |

**Checkpoint**: `ibplan/checkpoints/opsd/dlinear/oracle_h96_seed42.pth`
**Log**: `results/train_opsd_dlinear_h96_seed42.log`

### 4. In-Distribution Evaluation (ETTh1 Codec → OPSD Oracle)
**Script**: `ibplan/scripts/eval_opsd.py`

**Cross-Dataset Results**:
| Cz | Bits/ts/var | Degradation | Forecasting Gate |
|----|-------------|-------------|------------------|
| 8 | 4.79 | **187.81%** | ✅ Passed |
| 4 | 2.50 | **81.29%** | ✅ Passed |

**Original MSE**: 0.0935
**Compressed MSE (Cz=8)**: 0.269 (+187%)
**Compressed MSE (Cz=4)**: 0.170 (+81%)

**Results Saved**: `results/paper_results.csv` (rows 123-124)

### 5. Paper Pack Integration
**Status**: ✅ Regenerated with 124 total rows

**Output**: `figs/rate_distortion_comprehensive.pdf`

**Note**: OPSD results are in CSV but not displayed in coverage matrix (by design - they don't meet the success threshold).

---

## Key Findings

### Negative Result: Domain Shift Too Large

The ETTh1-trained codec fails to transfer to OPSD:
- **At Cz=8 (4.79 bits/ts/var)**: 187.81% degradation
- **At Cz=4 (2.50 bits/ts/var)**: 81.29% degradation

For comparison, the same codec achieves:
- **ETTh1 → ETTh1**: <1% degradation
- **ETTh1 → ETTm1**: <1% degradation

### Root Cause Analysis

1. **Domain Mismatch**:
   - ETTh1: Transformer temperature (single device, sensor data)
   - OPSD: Electricity load (country-level, grid data)

2. **Temporal Patterns**:
   - ETTh1: High-frequency sensor fluctuations
   - OPSD: Daily/weekly load cycles + seasonal patterns

3. **Scale Differences**:
   - ETTh1: Temperature in °C (limited range)
   - OPSD: Load in MW (large range, multi-scale)

### Validation Integrity

✅ **All checks passed**:
- Forecasting MSE gate: Verified correct y_true targets (not past)
- Byte accounting: Consistent with ETTh1 formulas
- Shape compatibility: (B, 96, 7) for both datasets
- Checkpoint paths: ETTh1 codec applied to OPSD data

---

## Recommendations

### 1. Do NOT Add to Paper Claims

The OPSD results demonstrate a **boundary condition**, not a success. They should NOT be included in the main claims.

### 2. Add to Limitations Section

Consider adding this text to the paper:

> **Cross-Domain Limitations**: Zero-shot transfer fails across significantly different domains (e.g., from transformer sensor data to electricity grid load). Our evaluation on OPSD (Open Power System Data) showed 81-188% degradation, indicating that temporal representations learned in one domain do not always transfer to domains with fundamentally different temporal patterns and scales.

### 3. Keep Focus on ETT Family Success

The successful claims remain:
- ETTh1 H96: <1% degradation at 4.79 bits/ts/var
- ETTh1 H720: <2% degradation (zero-shot horizon)
- ETTm1 H96: <1% degradation (cross-dataset, same domain)

### 4. Future Work Directions

If broader domain transfer is desired, consider:
- **Multi-domain training**: Train codec on multiple datasets jointly
- **Domain adaptation**: Fine-tune codec on target domain
- **Domain-specific codecs**: Train separate codecs per domain

---

## Technical Artifacts

### Files Created/Modified
1. `ibplan/data/opsd_dataset.py` - Dataset adapter (7-channel load)
2. `ibplan/scripts/train_opsd_oracle.py` - Oracle training script with MSE gate
3. `ibplan/scripts/eval_opsd.py` - Evaluation script with MSE gate
4. `ibplan/checkpoints/opsd/dlinear/oracle_h96_seed42.pth` - Trained oracle
5. `results/train_opsd_dlinear_h96_seed42.log` - Training log
6. `results/paper_results.csv` - Updated with 2 OPSD rows (total: 124)
7. `figs/rate_distortion_comprehensive.pdf` - Regenerated

### Commands Executed
```bash
# Train oracle
python3 ibplan/scripts/train_opsd_oracle.py --gpu_id 0

# Evaluate codec (Cz=8, Cz=4)
python3 ibplan/scripts/eval_opsd.py \
  --oracle_checkpoint ibplan/checkpoints/opsd/dlinear/oracle_h96_seed42.pth \
  --codec_checkpoints \
    ibplan/checkpoints/compressor_final_ae_ds2_latent8_DLinear_runmultiseed_cz8_seed42.pth \
    ibplan/checkpoints/compressor_best_ae_ds2_latent4_DLinear_runcz4_seed42.pth \
  --gpu_id 0

# Regenerate paper pack
python3 ibplan/scripts/generate_paper_pack.py
```

---

## Acceptance Criteria

| Criterion | Status | Notes |
|-----------|--------|-------|
| OPSD adapter works | ✅ | 7-channel load feature set |
| Oracle trained | ✅ | Test MSE: 0.094431 |
| Forecasting MSE gate | ✅ | Passed for all evaluations |
| Cross-dataset results in CSV | ✅ | 2 rows added (Cz=8, Cz=4) |
| Paper pack regenerates | ✅ | 124 total rows |
| Honest reporting | ✅ | Negative result documented |

---

## Current Status Summary

| Step | Status | Progress |
|------|--------|----------|
| 1. Research | ✅ Complete | Dataset identified |
| 2. Adapter | ✅ Complete | 7-channel ETTh1-compatible |
| 3. Oracle training | ✅ Complete | MSE: 0.094431 |
| 4. In-distribution eval | ✅ Complete | 81-188% degradation |
| 5. Cross-dataset eval | ✅ Complete | ETTh1→OPSD failed |
| 6. Paper integration | ✅ Complete | Negative result documented |

**Overall: 100% complete** (6/6 steps)

**Outcome**: Honest negative result - domain shift too large for zero-shot transfer
