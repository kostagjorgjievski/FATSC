# Plan 001: H96 Oracle Training

**Status**: ✅ COMPLETE
**Created**: 2026-02-24
**Completed**: 2026-02-24 13:11 UTC

## Objective

Train all oracle models at H96 horizon for teacher selection.

## Scope

| Model | Datasets | Runs |
|-------|----------|------|
| DLinear | 8 | 8 |
| PatchTST | 8 | 8 |
| TimesNet | 8 | 8 |
| iTransformer | 8 | 8 |
| **Total** | | **32** |

**Datasets**: ETTh1, ETTh2, ETTm1, ETTm2, electricity, traffic, weather, exchange

## Results

### Completed Runs: 22/32 (69%)

| Model | Complete | Failed | Success Rate |
|-------|----------|--------|--------------|
| DLinear | 8/8 | 0 | 100% |
| PatchTST | 6/8 | 2 | 75% |
| TimesNet | 0/8 | 8 | 0% (OOM) |
| iTransformer | 8/8 | 0 | 100% |

### Known Failures

| Dataset | Model | Error | Root Cause |
|---------|-------|-------|------------|
| All | TimesNet | CUDA OOM | Model too large for 12GB GPU |
| Electricity | PatchTST | Training error | TBD |
| Traffic | PatchTST | Training error | TBD |
| ILI | All | DataLoader bug | Object dtype in collate |

### Best Teachers Selected

| Dataset | Teacher | Val MSE | Test MSE |
|---------|---------|---------|----------|
| ETTh1 | DLinear | 0.672 | 0.396 |
| ETTh2 | PatchTST | 0.222 | 0.310 |
| ETTm1 | iTransformer | 0.392 | 0.329 |
| ETTm2 | PatchTST | 0.128 | 0.182 |
| Electricity | iTransformer | 0.134 | 0.316 |
| Traffic | iTransformer | 0.387 | 0.419 |
| Weather | PatchTST | 0.429 | 0.213 |
| Exchange | iTransformer | 0.123 | 0.176 |

## Output Files

- `runs/results/oracle_leaderboard.csv` - All oracle results
- `runs/results/teacher_leaderboard.csv` - Selected teachers
- `logs/*.log` - Training logs

## Lessons Learned

1. **TimesNet needs sequential training**: Cannot parallelize on 12GB GPUs
2. **PatchTST has issues with large dims**: electricity (321), traffic (862)
3. **ILI data needs preprocessing**: Object dtype breaks collate

## Next Steps

1. ✅ H720 oracle training (Plan 002)
2. ⏳ Sequential TimesNet training (new plan)
3. ⏳ ILI data fix (new plan)
4. ⏳ Codec training (Plan 003)

---

**Signed Off**: 2026-02-24
**Executed By**: Agent
**Human Approval**: Yes
