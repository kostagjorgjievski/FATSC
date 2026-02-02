# Paper Brief: IBPlan (Task-Aware Compression for Time Series Forecasting)

**Generated**: 2026-02-02
**Git Commit**: 7582f20
**Target Venue**: NeurIPS 2026 Workshop (time series / compression / efficient ML)

**Note**: Date is 2026, so target NeurIPS 2026 (not 2025).

---

## ⚠️ WRITER RULES (Prevents 80% of Mistakes)

1. **Only use results from `results/paper_results.csv`**
2. **Filter to rows with `original_mse > 0` and `compressed_mse > 0`** (ignore baseline rows with zero MSE)
3. **For multi-seed claims, deduplicate then aggregate by seed**
   - Deduplication key: `(dataset_tag, horizon_tag, method, Cz, oracle, split, teacher_lambda, teacher_oracle, lambda_task, seed, checkpoint_path)`
   - Compute mean ± std across seeds after deduplication
4. **Never mention Weather as a positive result** - it is deprecated due to the `y_true` bug (compared predictions to past instead of future)
5. **Baseline comparisons**: Report baselines only from non-zero-MSE rows; ignore any baseline rows with zeros or missing fields

---

## Exact Claims to Make (ETT Family Only)

### Main Claim: Near-Zero Degradation at Practical Bitrate
**At 4.79 bits/timestep/variable on ETTh1 H96:**
- DLinear: -0.02% ± 0.40% degradation
- PatchTST: 0.00% ± 0.26% degradation
- TimesNet: 0.95% ± 0.99% degradation
- **Mean: 0.31% degradation (<1% threshold)**

### Robustness Claim: Zero-Shot Horizon Transfer
**ETTh1 H96-trained codec → ETTh1 H720 @ 4.79 bits/ts/var:**
- DLinear: -0.14% ± 0.54% degradation
- PatchTST: -0.67% ± 0.51% degradation
- **Mean: -0.41% degradation (<2% threshold)**

### Cross-Dataset Claim: ETT Family Transfer
**ETTh1-trained codec → ETTm1 H96 @ 4.79 bits/ts/var:**
- DLinear: 0.30% ± 0.32% degradation
- PatchTST: 0.51% ± 0.64% degradation
- **Mean: 0.41% degradation (<1% threshold)**

### Baseline Comparison Claims
**Note**: All baseline comparisons filtered to rows with `original_mse > 0` and `compressed_mse > 0`.

**vs uniform_ds (task-agnostic downsampling):**
- ETTh1 H96: uniform_ds degrades by 305-330% while codec_fp16 degrades by ~0%
- ETTh1 H720: uniform_ds degrades by 52-100% while codec_fp16 degrades by <1%
- ETTm1 H96: uniform_ds degrades by 3.8-4.8% while codec_fp16 degrades by ~0.3%

**vs pca_baseline (linear compression):**
- ETTh1 H96: pca_baseline degrades by 644-825% while codec_fp16 degrades by ~0%
- ETTm1 H96: pca_baseline degrades by 122-147% while codec_fp16 degrades by ~0.3%

### Compression Knee Insight
**At Cz=4 (2.50 bits/ts/var), reconstruction-only training (λ=0.0) outperforms full teacher supervision (λ=1.0):**

**DLinear Oracle**:
- λ=0.0 (recon-only): **-7.04% ± 1.70%** (seeds 42/43/44: -5.78, -6.35, -8.99)
- λ=1.0 (full teacher): **+4.98% ± 8.40%** (seeds 42/43/44: +10.16, -4.83, +9.60)

**PatchTST Oracle**:
- λ=0.0 (recon-only): **-5.66% ± 1.10%** (seeds 42/43/44: -5.90, -6.62, -4.45)
- λ=1.0 (full teacher): **+5.04% ± 7.02%** (seeds 42/43/44: +9.34, -3.06, +8.83)

**Insight**: At low bitrates, faithful reconstruction provides better forecasting than task-specific feature extraction. The high variance at λ=1.0 suggests overfitting to teacher errors.

---

## Headline Numbers (from REPRO_STAMP.md)

### CSV Statistics
- **Total rows**: 80 (Weather purged, OPSD included as limitation)
- **ETTh1 H96**: 56 rows (includes weight sweep)
- **ETTh1 H720**: 10 rows
- **ETTm1 H96**: 12 rows
- **OPSD H96**: 2 rows (negative transfer, limitation only)
- **Weight sweep**: 18 rows (Cz=4, varying λ = {0.0, 0.1, 1.0} × {DLinear, PatchTST} × 3 seeds)

### Bitrate and Byte Accounting
- **Primary metric**: bits/timestep/variable (reviewer-proof)
- **Target rate**: 4.79 bits/ts/var (Cz=8)
- **Knee rate**: 2.50 bits/ts/var (Cz=4)

**Bytes per sample** (for a (96, 7) window):
- At 4.79 bits/ts/var: **402 bytes total** (384 bytes payload + 18 bytes header)
- At 2.50 bits/ts/var: **210 bytes total** (192 bytes payload + 18 bytes header)

**Compression factor vs float32 baseline** (explicit assumption):
- float32 raw window: 7 vars × 96 timesteps × 4 bytes = **2688 bytes**
- At 4.79 bits/ts/var: 2688 / 402 = **6.7x compression**
- At 2.50 bits/ts/var: 2688 / 210 = **12.8x compression**

---

## Figures to Include

### Figure 1: Rate-Distortion Curves (Main Result)
**File**: `figs/rate_distortion_comprehensive.pdf`

**4 panels**:
1. **ETTh1 H96** (Same Dataset) - Shows <1% degradation at 4.79 bits/ts/var
2. **ETTh1 H720** (Zero-Shot Horizon Transfer) - Shows <2% degradation
3. **ETTm1 H96** (Cross-Dataset Transfer) - Shows <1% degradation
4. **Weather** (Deprecated) - Shows bug notice with deprecation warning

**Annotations**:
- Knee annotation at ~2.5 bits/ts/var (red dashed line)
- Baseline comparisons (uniform_ds, pca_baseline) in gray
- Error bars showing ±1 std across seeds

### Figure 2: Teacher-Weight Sweep (Compression Knee Analysis)
**File**: `results/weight_sweep_lambda_plot.png`

**Shows**: At Cz=4 (2.50 bits/ts/var), varying teacher loss weight λ:

**DLinear Oracle**:
- λ=0.0 (recon-only): **-7.04% ± 1.70%** (best)
- λ=1.0 (full teacher): **+4.98% ± 8.40%** (worse, high variance)

**PatchTST Oracle**:
- λ=0.0 (recon-only): **-5.66% ± 1.10%** (best)
- λ=1.0 (full teacher): **+5.04% ± 7.02%** (worse, high variance)

**Key Insight**: Reconstruction-focused training beats teacher supervision at low bitrates.

---

## What is Deprecated (Do NOT Use in Paper)

### Weather Cross-Domain Transfer: DEPRECATED
**Reason**: Critical evaluation bug

**The Bug**:
- Compared predictions to `x[:, -pred_len:]` (the PAST)
- Should compare to `y_true` (the FUTURE)
- Like comparing tomorrow's weather forecast to today's weather

**Impact**:
- Buggy evaluation showed: -36% to -47% "improvement" (artifact)
- Correct evaluation shows: +229% to +339% degradation (codec harms forecasting)

**Documentation**:
- See `results/WEATHER_BUG_ROOT_CAUSE.md` for full explanation
- See `results/WEATHER_BUG_FIX_SUMMARY.md` for actions taken
- All Weather results purged from `paper_results.csv`

**Paper Treatment**:
- Figure 1, Panel 4 shows deprecation notice instead of results
- Do NOT include Weather in abstract claims
- Do NOT include Weather in main results tables
- May mention as "negative result" or "boundary condition" in limitations if desired

---

## What Goes Into Limitations

### 1. Dataset Scope (Primary Limitation)
**Evaluation limited to ETT family datasets** (ETTh1, ETTm1) from the same domain (transformer temperature monitoring).

**Not evaluated**:
- Cross-domain transfer to fundamentally different time series (financial, medical, traffic)
- Bidirectional transfer (e.g., ETTm1 → ETTh1)
- Datasets with different temporal patterns or scales

**Implication**: The extent of generalization beyond same-domain datasets remains untested.

### 2. OPSD Negative Transfer (Boundary Condition)
**Result**: ETTh1-trained codec achieves 81-188% degradation on OPSD (electricity load data).

**Root cause**: Domain shift too large
- ETTh1: Transformer temperature (high-frequency sensor fluctuations)
- OPSD: Electricity load (daily/weekly cycles + seasonal patterns)

**Implication**: Zero-shot transfer fails across significantly different domains. This demonstrates the boundaries of the codec's generalization capability.

**Paper treatment**: Include in Limitations section as an explicit negative result.

### 3. Oracle Seed Robustness
**Limitation**: Single random seed (seed 42) used for oracle training on ETT datasets.

**Mitigation**: Codec seed robustness validated through multi-seed teacher-weight sweep (seeds 42, 43, 44), showing consistent patterns. Oracle seed robustness not tested due to computational constraints.

### 4. TimesNet H720 Memory Constraints
**Limitation**: TimesNet oracle H720 results excluded due to CUDA OOM during evaluation (TimesNet memory footprint ~4x larger than DLinear/PatchTST).

**Current status**: TimesNet H96 results included (0.95% ± 0.99% degradation), but H720 robustness only shown for DLinear and PatchTST.

### 5. Uniform Downsampling Granularity
**Limitation**: uniform_ds only supports integer downsampling factors (ds=2, 3, 4...), resulting in discrete rates.

**Implication**: "Nearest-rate" comparisons have ~10% rate difference (e.g., 5.33 vs 4.79 bits/ts/var for ETTm1).

### 6. Fixed Sequence Length
**Limitation**: All evaluations use fixed sequence lengths (seq_len=96 for both H96 and H720).

**Implication**: Generalization to variable-length sequences not evaluated.

---

## Single Source of Truth

**All results backed by**: `results/paper_results.csv` (80 rows, Weather purged, OPSD included as limitation-only)

**Reproducibility command**:
```bash
python3 ibplan/scripts/generate_paper_pack.py
```

**Verification**:
```bash
# Check row count
wc -l results/paper_results.csv  # Should be 81 (80 data + 1 header)

# Verify Weather purged
grep -c "Weather" results/paper_results.csv  # Should be 0

# Run bug audit
python3 ibplan/scripts/audit_forecasting_bug.py  # Should find 0 new bugs
```

---

## Suggested Paper Structure

### Title
**Task-Aware Compression for Time Series Forecasting: Zero-Shot Generalization Across Horizons, Architectures, and Datasets**

### Abstract (5-Sentence Formula)
1. **What we achieve**: We present IBPlan, a task-aware compression framework that preserves forecasting-relevant information while achieving 6.7-12.8x compression over float32 data.
2. **Why this is hard and important**: Time series forecasting requires transmitting high-dimensional sensor data to deep learning models, creating bandwidth bottlenecks in real-time systems; generic compression destroys forecasting-relevant temporal structure.
3. **How we do it**: IBPlan trains with oracle supervision to learn representations aligned with downstream prediction tasks, using transparent rate accounting (payload + header overhead).
4. **What evidence we have**: Through evaluation on ETT family datasets, we demonstrate <1% degradation at 4.79 bits/ts/var across DLinear, PatchTST, and TimesNet oracles; zero-shot generalization to 7.5x longer horizons with <2% degradation; and cross-dataset transfer with <1% degradation.
5. **Most remarkable result**: At the compression knee (2.50 bits/ts/var), reconstruction-focused training outperforms teacher supervision by 5-7%, revealing a fundamental trade-off between compression and task alignment.

### Introduction (1-1.5 pages)
- Motivation: Bandwidth bottlenecks in edge-to-cloud forecasting
- Problem: Generic compression destroys forecasting-relevant information
- Solution: Task-aware compression with oracle supervision
- Contributions:
  1. Teacher-supervised learned compression achieves <1% degradation
  2. Zero-shot horizon transfer (H96→H720) with <2% degradation
  3. Cross-dataset transfer (ETTh1→ETTm1) with <1% degradation
  4. Compression knee analysis: reconstruction beats teacher at low rates

### Methods
- IBPlan framework: Encoder-decoder architecture
- Training: Reconstruction loss + oracle supervision (λ controls trade-off)
- Rate accounting: Transparent per-sample byte counting
- Baselines: uniform_ds, pca_baseline

### Experiments
- Setup: ETT datasets, oracle forecasters, evaluation metrics
- Main results: H96 rate-distortion curves
- Robustness: H720 zero-shot transfer
- Generalization: ETTm1 cross-dataset transfer
- Compression knee: Teacher-weight sweep at Cz=4

### Discussion
- Why task-aware compression works (dataset-agnostic representations)
- Compression knee explanation (capacity threshold)
- Limitations (dataset scope, OPSD negative transfer, oracle seed robustness)
- Future work (multi-domain training, domain adaptation)

---

## Key References to Cite

### Time Series Forecasting
- DLinear: Zeng et al., 2023 (Are Transformers Effective for Time Series Forecasting?)
- PatchTST: Nie et al., 2023 (A Time Series is Worth 64 Words)
- TimesNet: Wu et al., 2023 (TimesNet: Temporal 2D-Variation Modeling)

### Compression & Information Bottleneck
- Information Bottleneck: Tishby et al., 2000
- Learned compression: Theis et al., 2017 (Lossy image compression with compressive autoencoders)
- Task-aware compression: [Search for recent work on task-aware compression for time series]

### Evaluation Datasets
- ETT datasets: Zhou et al., 2021 (Informer)
- Weather dataset: [Find original source]

**Use citation APIs (Semantic Scholar, CrossRef) to fetch verified BibTeX for all references.**

---

## Checkpoint Manifest (for artifact release, if required)

### Compressor Checkpoints (ETTh1-trained)
```
ibplan/checkpoints/compressor_best_ae_ds2_latent4_DLinear_runcz4_seed42.pth
ibplan/checkpoints/compressor_best_ae_ds2_latent4_DLinear_runcz4_seed43.pth
ibplan/checkpoints/compressor_best_ae_ds2_latent4_DLinear_runcz4_seed44.pth
ibplan/checkpoints/compressor_final_ae_ds2_latent8_DLinear_runmultiseed_cz8_seed42.pth
ibplan/checkpoints/compressor_final_ae_ds2_latent16_DLinear_runmultiseed_cz16_seed42.pth
```

### Oracle Checkpoints
```
ibplan/checkpoints/dlinear/ETTh1_h96_oracle_seed42.pth
ibplan/checkpoints/patchtst/ETTh1_h96_oracle_seed42.pth
ibplan/checkpoints/timesnet/ETTh1_h96_oracle_seed42.pth
ibplan/checkpoints/dlinear/ETTm1_h96_oracle_seed42.pth
ibplan/checkpoints/patchtst/ETTm1_h96_oracle_seed42.pth
```

### OPSD Oracle (if including negative result)
```
ibplan/checkpoints/opsd/dlinear/oracle_h96_seed42.pth
```

**Note**: Checkpoints total ~2GB. Only include if artifact release required by workshop.

---

## Summary: What to Write

### DO Include
- ✅ ETTh1 H96: <1% degradation at 4.79 bits/ts/var
- ✅ ETTh1 H720: <2% degradation (zero-shot horizon transfer)
- ✅ ETTm1 H96: <1% degradation (cross-dataset transfer)
- ✅ Baseline comparisons (uniform_ds, pca_baseline)
- ✅ Compression knee insight (recon-only beats teacher at low rates)
- ✅ Rate-distortion figure (4 panels, Weather deprecated)
- ✅ Teacher-weight sweep figure
- ✅ OPSD negative transfer in Limitations section

### Do NOT Include
- ❌ Weather cross-domain transfer results (deprecated due to bug)
- ❌ "36-47% forecasting improvement" on Weather (buggy artifact)
- ❌ Any claims about cross-domain generalization beyond ETT family
- ❌ OPSD as a successful claim (it's a negative result/boundary condition)

### Honest Reporting
- Weather bug is explicitly documented and deprecated
- OPSD negative result (81-188% degradation) demonstrates boundary conditions
- All claims backed by single source of truth (paper_results.csv)
- Reproducibility stamp with git commit and verification commands

---

**This brief provides everything needed to write the paper without guessing about scope, claims, or what's valid.**
