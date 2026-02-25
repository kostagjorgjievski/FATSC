# Plan 002: H720 Oracle Training

**Status**: 🔄 IN PROGRESS
**Created**: 2026-02-25 08:35
**Started**: 2026-02-25 10:25

## Objective

Train H720 oracles to test one-shot transfer of H96 codec to extreme horizon (7.5x).

## Rationale

Before training codec at H96, we need H720 oracles to evaluate whether the codec generalizes to longer horizons without retraining.

## Scope

| Model | Datasets | Runs |
|-------|----------|------|
| DLinear | 8 | 8 |
| PatchTST | 8 | 8 |
| iTransformer | 8 | 8 |
| **Total** | | **24** |

**Note**: TimesNet excluded due to OOM issues at H96.

## Configuration

```python
{
    "seq_len": 720,
    "label_len": 360,
    "pred_len": 720,
    "train_epochs": 10,
    "patience": 3,
    "batch_size": {
        "ETT": 16,
        "electricity": 8,
        "traffic": 4,
        "weather": 16,
        "exchange": 16
    },
    "learning_rate": 0.0001,
    "seed": 42
}
```

## Timeline

| Phase | Status | ETA |
|-------|--------|-----|
| Script creation | ✅ Complete | 08:45 |
| Job sign-off | ✅ Complete | 08:42 |
| Training start | ✅ Complete | 10:25 |
| DLinear complete | 🔄 Running | ~11:30 |
| PatchTST complete | ⏳ Pending | ~12:15 |
| iTransformer complete | ⏳ Pending | ~13:00 |
| Report delivery | ⏳ Scheduled | On completion |

## GPU Allocation

| GPU | Phase 1 (DLinear) | Phase 2 (PatchTST) | Phase 3 (iTransformer) |
|-----|-------------------|--------------------|-----------------------|
| 0 | ETTh1 | ETTm1 | electricity |
| 1 | ETTh2 | ETTm2 | traffic |
| 2 | ETTm1 | electricity | weather |
| 3 | ETTm2 | traffic | exchange |
| 4 | electricity | weather | - |
| 5 | traffic | exchange | - |
| 6 | weather | - | - |
| 7 | exchange | - | - |

## Issues Encountered

| Issue | Time | Resolution |
|-------|------|------------|
| First attempt failed | 00:50 | Script ran from wrong directory |
| Model not found | 00:50 | Fixed cwd to TSL_ROOT |
| Restart required | 10:25 | Created new script with correct cwd |

## Progress Log

| Time | Event |
|------|-------|
| 08:35 | Sign-off request sent |
| 08:42 | Human signed off |
| 00:50 | First attempt started (failed) |
| 10:25 | Second attempt started (success) |
| 10:30 | GPUs 0-9 active, training in progress |

## Success Criteria

- [ ] All 24 runs complete without OOM
- [ ] MSE/MAE logged for each run
- [ ] Results added to oracle_leaderboard.csv
- [ ] Report delivered to #research-updates

## Dependencies

- ✅ Datasets staged in TSL format
- ✅ H96 oracles complete (for comparison)
- ✅ GPU server available

## Next Steps

After completion:
1. Analyze H720 vs H96 performance
2. Decide on H192/H336 training
3. Proceed to codec training (Plan 003)

---

**Job ID**: job-005-h720-oracles
**GPU Server**: sp-1
**Tracking**: heartbeat-state.json
