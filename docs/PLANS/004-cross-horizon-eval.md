# Plan 004: Cross-Horizon Evaluation

**Status**: ⏳ PENDING
**Created**: 2026-02-25
**Blocked By**: Plan 002, Plan 003

## Objective

Evaluate H96-trained codec on H720 horizon (one-shot transfer).

## Research Question

Does a codec trained on H96 generalize to H720 without retraining?

## Methodology

1. Load codec trained on H96 (from Plan 003)
2. Load oracle trained on H720 (from Plan 002)
3. Compress H720 inputs with H96 codec
4. Evaluate oracle on decoded inputs
5. Compare to raw H720 performance

## Scope

| Codec | Oracles | Datasets | Evaluations |
|-------|---------|----------|-------------|
| 1 (H96) | 3 models × 8 datasets | 8 | 24 |

**Note**: This is the one-shot transfer experiment - codec never sees H720 during training.

## Metrics

| Metric | Description |
|--------|-------------|
| mse_raw | Oracle MSE on raw H720 inputs |
| mse_codec | Oracle MSE on decoded H720 inputs |
| degradation_pct | (mse_codec - mse_raw) / mse_raw × 100 |
| rate_bits | Compression rate |

## Expected Outcomes

### Success (Proceed to Paper)
- degradation_pct < 5% at reasonable rates
- Rate-distortion curves show clear tradeoffs
- Knee regime identifiable

### Failure (Need More Work)
- degradation_pct > 10% at all rates
- No clear knee regime
- Codec doesn't transfer

## Timeline

| Phase | Duration |
|-------|----------|
| Evaluation script | 1 hour |
| Run all evaluations | 2 hours |
| Analysis and plots | 1 hour |
| **Total** | 4 hours |

## Output Files

```
results/
├── cross_horizon_h96_to_h720.csv
├── figures/
│   ├── rate_distortion_h720.png
│   ├── degradation_vs_rate.png
│   └── transfer_summary.png
└── tables/
    └── cross_horizon_results.tex
```

## Success Criteria

- [ ] All 24 evaluations complete
- [ ] degradation_pct computed for all
- [ ] Figures generated
- [ ] Table for paper ready

## Decision Point

After this evaluation:
- **If successful**: Proceed to H192, H336 evaluation (optional)
- **If failed**: Investigate why codec doesn't transfer, may need multi-horizon training

## Dependencies

- ✅ H96 codec (Plan 003)
- ✅ H720 oracles (Plan 002)
- ✅ Evaluation script ready

---

**Est. Duration**: 4 hours
**Critical Path**: Yes (determines paper scope)
