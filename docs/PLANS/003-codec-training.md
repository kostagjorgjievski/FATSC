# Plan 003: Codec Training

**Status**: ⏳ PENDING
**Created**: 2026-02-25
**Blocked By**: Plan 002 (H720 oracles)

## Objective

Train FATSC codec on H96 horizon using selected teachers.

## Scope

For each dataset:
- Train codec with teacher T* (selected from H96 oracles)
- Test rates: Cz ∈ {2, 4, 8}
- Test lambdas: λ ∈ {0.0, 0.1, 1.0}

| Datasets | Rates | Lambdas | Total Runs |
|----------|-------|---------|------------|
| 8 | 3 | 3 | 72 |

## Configuration

```python
{
    "horizon": 96,
    "seq_len": 96,
    "label_len": 48,
    "Cz": [2, 4, 8],
    "ds": 4,
    "quant": "fp16",
    "lambda": [0.0, 0.1, 1.0],
    "epochs": 50,
    "batch_size": 16,
    "learning_rate": 1e-3,
    "seed": 42
}
```

## Loss Function

```
L = λ * L_task + (1 - λ) * L_recon

where:
- L_task = MSE(oracle(x_raw), oracle(x_decoded))
- L_recon = MSE(x_raw, x_decoded)
```

## Timeline

| Phase | Duration | Total |
|-------|----------|-------|
| Per run | ~30 min | - |
| All runs (parallel) | ~4 hours | 72 runs |

## Success Criteria

- [ ] All 72 codec runs complete
- [ ] Rate-distortion curves generated
- [ ] Knee regime identified for each dataset
- [ ] Checkpoints saved for best configurations

## Dependencies

- ✅ H96 oracles complete
- ✅ Teachers selected
- ⏳ H720 oracles (for evaluation)

## Output Files

```
runs/<timestamp>_<dataset>_h96_codec_Cz<2|4|8>_lambda<0.0|0.1|1.0>/
├── checkpoint.pth
├── config.json
├── metrics.json
└── rate_distortion.csv
```

## Next Steps

After completion:
1. Cross-oracle evaluation (Plan 004)
2. Cross-horizon evaluation (Plan 004)
3. Figure/table generation

---

**Est. Duration**: 4-6 hours
**Est. GPU Hours**: 8-12
