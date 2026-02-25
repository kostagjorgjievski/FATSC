# Oracle Training Status Report
**Generated:** 2026-02-24
**Task:** Train 24 missing oracle models for H96 leaderboard
**Timeout:** 3 hours (10800 seconds)

## Summary

**Successfully Completed (from previous runs):**
- ETTh1, ETTh2, ETTm1, ETTm2: DLinear, PatchTST (8 models)
- electricity, traffic, weather, exchange: DLinear (4 models)
**Total:** 12 models

**Completed Today (Feb 24, 2026):**
- ETT TimesNet: ETTh1, ETTh2, ETTm1, ETTm2 (4 models) ✓
- ETT iTransformer: ETTh1, ETTh2 (2 models) ✓
**Total:** 6 models today

**Currently Training:**
- ETT iTransformer: ETTm1, ETTm2 (2 models)
- Non-ETT PatchTST: electricity, traffic, weather, exchange (4 models)

**Still Pending:**
- Non-ETT TimesNet: electricity, traffic, weather, exchange (4 models)
- Non-ETT iTransformer: electricity, traffic, weather, exchange (4 models)
- ILI models (4 models) - skipped due to data loading issue

## Issues Encountered

1. **ILI Dataset Data Loading Issue:**
   - Error: TypeError: DataLoader collation failed with object types
   - Cause: PyTorch DataLoader incompatibility with ILI data format
   - Status: SKIPPED - requires investigation

2. **GPU Memory Constraints:**
   - Issue: Some models ran out of 12GB GPU memory
   - Fix: Reduced batch sizes based on model/dataset:
     - Traffic PatchTST/TimesNet/iTransformer: batch_size=4 (862 dimensions)
     - Electricity PatchTST/TimesNet/iTransformer: batch_size=8 (321 dimensions)
     - Other models: batch_size=8-16

3. **PyTorch Device Mapping Bug:**
   - Issue: RuntimeError when loading models (device mismatch)
   - Cause: Script passed physical GPU number instead of 0
   - Fix: Modified script to always use --gpu 0 (since CUDA_VISIBLE_DEVICES maps to device 0)

## Training Configuration

**GPU Allocation:**
- GPU 0: ILI models (sequential) - SKIPPED
- GPUs 1-4: Non-ETT datasets (electricity, traffic, weather, exchange)
- GPUs 5-9: ETT family (ETTh1, ETTh2, ETTm1, ETTm2)

**Batch Size Strategy:**
- Low dimensionality datasets (exchange, weather, ETT): batch_size=16
- Medium dimensionality (electricity): batch_size=8
- High dimensionality (traffic): batch_size=4

## Expected Results

**Total Models to Train:** 24 (excluding ILI)
**Completed:** 18 (12 previous + 6 today)
**In Progress:** 6 (2 ETT iTransformer + 4 non-ETT PatchTST)
**Pending:** 12 (8 non-ETT TimesNet/iTransformer + 4 ILI)

**Estimated Completion:** ~2-3 hours from start time

## Output Files

- Leaderboard: runs/results/oracle_leaderboard.csv
- Training logs: logs/training_simple.log
- Individual logs: logs/{dataset}_{model}.log

## Recommendations

1. **Investigate ILI dataset data loading issue** - root cause analysis needed
2. **Monitor training progress** - check logs/training_simple.log for updates
3. **Review GPU utilization** - ensure efficient use of 10 GPUs
4. **Validate completed models** - verify MSE/MAE scores in leaderboard
