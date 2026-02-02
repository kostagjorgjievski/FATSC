# OPSD Integration Execution Plan - Status Report

**Generated**: 2026-02-02
**Status**: Step 0 Complete, Step 1 Ready to Execute

---

## Step 0: Make OPSD Compatible with ETTh1 Codec ✅ COMPLETE

**Goal**: OPSD dataset variant with 7 variables to apply ETTh1 codec without hacks.

**Implementation**:
- Updated `ibplan/data/opsd_dataset.py`
- Added `feature_set='load_7c'` with 7 European country load columns:
  - DE (Germany), FR (France), GB (UK), IT (Italy), ES (Spain), PL (Poland), NL (Netherlands)
- Fixed scaling logic to fit on train only, save params for val/test

**Acceptance Results**:
```
✅ DataLoader yields (batch, 96, 7) on train/val/test splits
   Train: 34,921 samples
   Val:   4,824 samples
   Test:  9,841 samples

✅ No NaNs after preprocessing
   Dropped 239 rows with NaN values

✅ Scaling fit on train only
   Scale parameters saved to data/opsd/opsd_scale_params.npz
   Val/test load pre-fitted parameters
```

**Test Command**:
```bash
python3 -m ibplan.data.opsd_dataset
```

---

## Step 1: Train OPSD Oracle (DLinear) 🔄 READY

**Goal**: OPSD in-distribution oracle for H96 to define baseline MSE.

**Script Created**: `ibplan/scripts/train_opsd_oracle.py`

**Acceptance Criteria**:
- [ ] Training completes and produces checkpoint
- [ ] Report test MSE for uncompressed baseline

**Command to Execute**:
```bash
python3 ibplan/scripts/train_opsd_oracle.py \
    --epochs 10 \
    --batch_size 32 \
    --lr 0.001 \
    --gpu_id 0 \
    --save_path checkpoints/dlinear/opsd_oracle_h96.pth
```

**Estimated Time**: 1-2 hours on GPU

**Expected Output**:
```
Using GPU 0: <GPU_NAME>
Loading OPSD data (feature_set='load_7c')...
Train samples: 34921
Val samples: 4824

Creating DLinear model (enc_in=7)...
Starting training for 10 epochs...

[Training progress...]

Test MSE (uncompressed baseline): X.XXXXXX
Model saved to: checkpoints/dlinear/opsd_oracle_h96.pth
```

---

## Step 2: Add Forecasting MSE Gate to OPSD Scripts ⏳ PENDING

**Goal**: Guarantee we never repeat the Weather bug.

**Implementation Pattern**:
```python
# In any new OPSD eval script
from ibplan.scripts.forecasting_mse_gate import forecasting_mse_gate

# After getting x, y_true, pred
forecasting_mse_gate(
    x=x,
    y_true=y_true,
    pred_original=pred_original,
    pred_compressed=pred_compressed,
    label_len=48,
    pred_len=96,
    context="opsd_evaluation"
)
# Only proceeds if gate passes
```

**Will be implemented in Step 3 scripts.**

---

## Step 3: In-Distribution OPSD Evaluation ⏳ PENDING

**Goal**: One clean in-distribution rate-distortion point on OPSD.

**Script to Create**: `ibplan/scripts/eval_opsd_indistribution.py`

**Requirements**:
- Use `forecasting_mse_gate()` before computing MSE
- Evaluate uncompressed vs compressed MSE
- Test Cz=8 and Cz=4
- Compute % degradation

**Template** (to be completed after Step 1):
```python
#!/usr/bin/env python3
"""
Evaluate codec_fp16 on OPSD in-distribution.
"""
# Load OPSD oracle from Step 1
# Load ETTh1-trained codec
# Evaluate with forecasting_mse_gate()
# Save results to CSV
```

---

## Step 4: Cross-Dataset Evaluation (ETTh1 → OPSD) ⏳ PENDING

**Goal**: Test "beyond ETT" generalization.

**Script to Create**: `ibplan/scripts/eval_opsd_cross_dataset.py`

**Setup**:
- Codec: ETTh1-trained `checkpoints/etth1_h96/codec_fp16_Cz=8_seed=42.pth`
- Oracle: OPSD-trained from Step 1
- Dataset: OPSD test split (7 channels)

**Requirements**:
- Use `forecasting_mse_gate()` to enforce y_true
- Report degradation honestly (positive or negative)
- No shape mismatches (both use 7 channels)

---

## Step 5: Append to paper_results.csv + Regenerate Pack ⏳ PENDING

**Goal**: Paper pack rebuilds with OPSD in coverage matrix.

**Schema Requirements**:
```csv
dataset_tag,method,Cz,oracle,split,...
OPSD,codec_fp16,8,DLinear,test,...
OPSD,codec_fp16,4,DLinear,test,...
```

**Byte Accounting**:
```
bytes_payload = Cz * latent_len * 2  # fp16 latent
bytes_header = 18
bytes_total = bytes_payload + bytes_header
bits_total_per_timestep_per_var = bytes_total * 8 / (96 * 7)
```

**Command**:
```bash
python3 ibplan/scripts/generate_paper_pack.py
# Should show OPSD in coverage matrix
```

---

## Progress Summary

| Step | Status | Progress |
|------|--------|----------|
| Step 0: OPSD 7-channel adapter | ✅ COMPLETE | 100% |
| Step 1: Train OPSD oracle | 🔄 READY | 0% (ready to execute) |
| Step 2: Add MSE gate to scripts | ⏳ PENDING | Blocked by Step 1 |
| Step 3: In-distribution eval | ⏳ PENDING | Blocked by Step 1 |
| Step 4: Cross-dataset eval | ⏳ PENDING | Blocked by Step 1 |
| Step 5: CSV + paper pack | ⏳ PENDING | Blocked by Steps 3-4 |

**Overall**: 20% complete (1/5 steps done, 1 ready to execute)

---

## Blockers and Next Steps

### Immediate Action Required
**Step 1 needs to be executed** (requires GPU time):
```bash
python3 ibplan/scripts/train_opsd_oracle.py --gpu_id 0
```

### After Step 1 Completes
1. Step 2: Gate will be added to eval scripts
2. Step 3: Create `eval_opsd_indistribution.py`
3. Step 4: Create `eval_opsd_cross_dataset.py`
4. Step 5: Append to CSV and regenerate pack

### Files Created This Session
- `ibplan/data/opsd_dataset.py` - Updated with 7-channel support ✅
- `ibplan/scripts/train_opsd_oracle.py` - Training script ✅
- `results/OPSD_EXECUTION_PLAN.md` - This document

### Dependencies
- ✅ OPSD data downloaded (50,162 hourly timesteps)
- ✅ 7-channel feature set working
- ⏳ OPSD oracle checkpoint (needs training)

---

## Acceptance Checklist

### Step 0 ✅
- [x] DataLoader yields (batch, 96, 7)
- [x] No NaNs after preprocessing
- [x] Scaling fit on train only

### Step 1 (Ready to Execute)
- [ ] Training completes
- [ ] Checkpoint saved to `checkpoints/dlinear/opsd_oracle_h96.pth`
- [ ] Test MSE < 0.5 (reasonable baseline)

### Step 2-5 (Blocked by Step 1)
- [ ] Gates pass in all eval scripts
- [ ] In-distribution results in CSV
- [ ] Cross-dataset results in CSV
- [ ] Paper pack regenerates with OPSD

---

## Notes

1. **Time Estimate**: Steps 1-5 require ~3-4 hours total (mostly training time)
2. **Compute**: GPU required for Steps 1, 3, 4
3. **Priority**: Execute Step 1 first to unblock remaining steps
4. **Risk**: Cross-dataset transfer may fail (domain mismatch) - report honestly if so

---

**Sources**:
- [Open Power System Data Time Series](https://data.open-power-system-data.org/time_series/)
- [OPSD GitHub Repository](https://github.com/Open-Power-System-Data/time_series/)
