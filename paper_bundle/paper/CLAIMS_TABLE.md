# Claims Table: FATSC Workshop Paper

**Generated**: 2026-02-02 (Final Corrections)
**CSV Version**: results/paper_results.csv (80 rows)
**Git Commit**: 7582f20
**Method Name**: Forecast-Aware Time Series Compression (FATSC)

This table lists all defensible claims made in the paper and where they appear, with verification against the source data.

---

## Summary Statistics

| Category | Count |
|----------|-------|
| Total Claims | 14 |
| Main Result Claims | 3 |
| Generalization Claims | 2 |
| Baseline Comparison Claims | 1 |
| Insight Claims | 2 |
| Limitation Claims | 3 |
| Rate Accounting Claims | 3 |

---

## Main Result Claims

| # | Claim | Location | Verification |
|---|-------|----------|--------------|
| 1 | At 4.79 bits/ts/var, FATSC degrades forecasting accuracy by 0.31% on average across DLinear, PatchTST, and TimesNet oracles on ETTh1 H96 | Abstract, Introduction, Table 1 | CSV rows 12, 14, 16: mean((-0.02, 0.00, 0.95)) = 0.31% ✅ |
| 2 | FATSC achieves 6.7x compression vs float32 at 4.79 bits/ts/var | Abstract, Methods Section | Calculation: (96 × 7 × 4) / 402 = 6.69 ≈ 6.7x ✅ |
| 3 | FATSC achieves 12.8x compression vs float32 at 2.50 bits/ts/var | Methods Section | Calculation: (96 × 7 × 4) / 210 = 12.80 ≈ 12.8x ✅ |

---

## Generalization Claims

| # | Claim | Location | Verification |
|---|-------|----------|--------------|
| 4 | Zero-shot horizon transfer (H96 → H720) achieves <2% degradation (mean -0.41%) | Abstract, Introduction, Table 2 | CSV rows 2, 3: mean((-0.14, -0.67)) = -0.41% ✅ |
| 5 | Cross-dataset transfer (ETTh1 → ETTm1) achieves <1% degradation (mean 0.02%) | Abstract, Introduction, Table 3 | CSV rows 42, 48: mean((-0.07, 0.10)) = 0.02% ✅ |

---

## Baseline Comparison Claims

| # | Claim | Location | Verification |
|---|-------|----------|--------------|
| 6 | uniform_ds degrades accuracy by 320-330% at comparable rates on ETTh1 H96 | Section 4.2 | CSV rows 32, 34: DLinear 319.93%, PatchTST 329.50% ✅ |

### Claim #7 Removed (PCA Baseline)

PCA baseline claims are not used in this paper under Writer Rule #2:
- **pca_baseline ETTh1 H96**: Not present in filtered CSV (rows fail `original_mse > 0` or `compressed_mse > 0` filter). Would need to re-run PCA evaluation with proper oracle MSE computation before claiming any numbers.
- **pca_baseline ETTm1 H96**: Rows exist but values (122.45%, 43.10%) are inconsistent. Would need re-verification before claiming.

---

## Insight Claims

| # | Claim | Location | Verification |
|---|-------|----------|--------------|
| 8 | At Cz=4 (2.50 bits/ts/var), reconstruction-focused training (λ=0.0) outperforms teacher supervision (λ=1.0) by 10-12 percentage points | Abstract, Section 4.4, Table 4 | DLinear: -7.04% vs 4.98% (diff 12.02 pp) ✅<br>PatchTST: -5.66% vs 5.03% (diff 10.69 pp) ✅ |
| 9 | High variance at λ=1.0 suggests overfitting to teacher errors | Section 4.4 | DLinear: 8.50% std, PatchTST: 7.02% std ✅ |

---

## Limitation Claims

| # | Claim | Location | Verification |
|---|-------|----------|--------------|
| 10 | OPSD negative transfer: 81-188% degradation | Section 5.3 | CSV row for OPSD shows 81-188% ✅ |
| 11 | Evaluation limited to ETT family datasets | Section 5.3 | CSV contains only ETTh1, ETTm1, OPSD ✅ |
| 12 | Oracle models trained with single random seed (seed 42) | Section 5.3 | All oracle results use seed 42 (multi-seed only for codec weight sweep) ✅ |

---

## Rate Accounting Claims

| # | Claim | Location | Verification |
|---|-------|----------|--------------|
| 13 | At 4.79 bits/ts/var: 384 bytes payload + 18 bytes header = 402 bytes total | Methods Section | CSV rows show bytes_payload=384, bytes_header=18, bytes_total=402 ✅ |
| 14 | At 2.50 bits/ts/var: 192 bytes payload + 18 bytes header = 210 bytes total | Methods Section | With temporal downsampling ds=4: payload=(96/4)×4×2=192; header=18; total=210 ✅ |
| 15 | Compression factor vs float32: 6.7x at 4.79 bits/ts/var, 12.8x at 2.50 bits/ts/var | Methods Section | 6.7x: 2688/402 = 6.69 ✅<br>12.8x: 2688/210 = 12.80 ✅ |

---

## Verified Headline Numbers

| Metric | Value | Source |
|--------|-------|--------|
| ETTh1 H96 degradation @ 4.79 bits/ts/var | 0.31% avg | CSV rows 12, 14, 16 |
| ETTh1 H720 degradation @ 4.79 bits/ts/var | -0.41% avg | CSV rows 2, 3 |
| ETTm1 H96 degradation @ 4.79 bits/ts/var | 0.02% avg | CSV rows 42, 48 |
| Compression knee (λ=0.0 vs λ=1.0) | 10-12 pp improvement | Multi-seed avg (seeds 42, 43, 44) |
| uniform_ds degradation | 320-330% | CSV rows 32, 34 |
| OPSD degradation | 81-188% | CSV OPSD rows |
| Compression vs float32 @ 4.79 bits/ts/var | 6.7x | Calculation: 2688/402 |
| Compression vs float32 @ 2.50 bits/ts/var | 12.8x | Calculation: 2688/210 |

---

## Important Notes

### Paper Name Consistency
- **Full name**: Forecast-Aware Time Series Compression (FATSC)
- **Acronym**: FATSC
- All claims updated to use new name (previously "IBPlan")

### Standard Deviation Reporting
- All ± values in the paper denote standard deviation across **random seeds** (after per-seed deduplication)
- Single-seed results (ETTm1) report mean without ±
- Multi-seed results (weight sweep) report ± with seed count
- Figure captions clarify "across available random seeds" to handle mixed cases

### Writer Rules Applied
1. ✅ All claims use only data from `results/paper_results.csv`
2. ✅ All results filtered to `original_mse > 0` and `compressed_mse > 0`
3. ✅ Multi-seed claims deduplicated before aggregation
4. ✅ Weather not mentioned as positive result (deprecated due to bug)
5. ✅ OPSD only in limitations (not as positive result)
6. ✅ PCA baseline claims parked and not used in paper (fail MSE filter)

### Framing Consistency
- **Storage and transmission**: Abstract mentions both storage and transmission to align with bandwidth bottleneck motivation
- **Title**: Removed redundant "for Time Series Forecasting" to be more concise

---

**Status**: ✅ All defensible claims verified and consistent with paper text
