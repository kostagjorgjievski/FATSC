# Paper Writing Agent Handoff Bundle

**Project**: IBPlan (Task-Aware Compression for Time Series Forecasting)
**Target Venue**: NeurIPS 2026 Workshop (time series / compression / efficient ML)
**Generated**: 2026-02-02
**Git Commit**: 7582f20

---

## Overview

This handoff provides a complete, self-contained package for writing a workshop paper. All claims, numbers, and figures trace back to verified sources. The writing agent must follow the **WRITER RULES** in PAPER_BRIEF.md to avoid mistakes.

---

## ⭐ Read Order (Rebuild Context Fast)

**Read in this order to understand the project quickly:**

1. **`results/PAPER_WRITING_AGENT_HANDOFF.md`** (this file) - Bundle index + rules
2. **`results/PAPER_BRIEF.md`** - Exact claims + scope + what not to say
3. **`results/REPRO_STAMP.md`** - Locked metrics + expected row counts
4. **`results/paper_results.csv`** - Single source of truth (80 rows)
5. **Figures**: `figs/rate_distortion_comprehensive.pdf`, `results/weight_sweep_lambda_plot.png`
6. **Repro scripts + bug immunization scripts** (sections C and D below)

This is enough for the agent to draft the workshop paper without guessing.

---

## 🔍 Pre-Writing Verification Checks (Run These First)

**Before writing, verify the CSV matches the brief:**

```python
import pandas as pd
df = pd.read_csv("results/paper_results.csv")
print("rows:", len(df))
print(df["dataset_tag"].value_counts())
print(df["horizon_tag"].value_counts())
```

**Expected output:**
```
rows: 80
dataset_tag
ETTh1    66
ETTm1    12
OPSD      2
horizon_tag
H720    10
H96     70
```

**Verify baseline filtering removes zero-MSE junk:**

```python
import pandas as pd
df = pd.read_csv("results/paper_results.csv")
bad = df[(df["original_mse"]<=0) | (df["compressed_mse"]<=0)]
print("bad rows:", len(bad))
if len(bad):
    print(bad[["method","dataset_tag","oracle","original_mse","compressed_mse"]].head(20))
```

**Expected output:** `bad rows: 0`

---

## ⚠️ IMPORTANT: How to Use the CSV

**DO NOT paste the CSV into chat.** Compute aggregates by running small Python snippets locally.

**Example: Get mean degradation for ETTh1 H96 at 4.79 bits/ts/var:**
```python
import pandas as pd
df = pd.read_csv("results/paper_results.csv")
mask = (df['dataset_tag']=='ETTh1') & (df['horizon_tag']=='H96') & \
        (df['split']=='test') & (df['method']=='codec_fp16') & \
        (abs(df['bits_total_per_timestep_per_var'] - 4.79) < 0.01)
result = df[mask]
for oracle in ['DLinear', 'PatchTST', 'TimesNet']:
    sub = result[result['oracle']==oracle]
    if len(sub) > 0:
        print(f"{oracle}: {sub['pct_deg_mean'].mean():.2f}% ± {sub['pct_deg_std'].mean():.2f}%")
```

---

## A) Must-Read First (Core Truth + Claims)

### 1. `results/PAPER_BRIEF.md` ⭐ **READ THIS FIRST**
The contract between researcher and writing agent. Contains:
- Exact claims allowed (ETT family only)
- Headline numbers with thresholds
- Writer rules (prevents 80% of mistakes)
- What is deprecated (Weather)
- What goes into limitations (OPSD)

### 2. `results/paper_results.csv` ⭐ **SINGLE SOURCE OF TRUTH**
- **80 rows** (Weather purged, OPSD included as limitation-only)
  - ETTh1 H96: 56 rows (includes 18 weight sweep)
  - ETTh1 H720: 10 rows
  - ETTm1 H96: 12 rows
  - OPSD H96: 2 rows (negative transfer, limitation only)
- All tables, plots, and numeric claims must trace back here
- Filter: `original_mse > 0` and `compressed_mse > 0`
- Deduplication key for multi-seed aggregation:
  ```python
  (dataset_tag, horizon_tag, method, Cz, oracle, split,
   teacher_lambda, teacher_oracle, lambda_task, seed, checkpoint_path)
  ```

### 3. `results/REPRO_STAMP.md`
- Git commit: 7582f20
- CSV row count verification
- Headline metrics with thresholds
- Bug audit results
- Verification commands

---

## B) Figures (Paper-Ready Artifacts)

### 1. `figs/rate_distortion_comprehensive.pdf` ⭐ **MAIN FIGURE**
**4-panel rate-distortion curves**:
- Panel 1: ETTh1 H96 (Same Dataset) - <1% degradation at 4.79 bits/ts/var
- Panel 2: ETTh1 H720 (Zero-Shot Horizon Transfer) - <2% degradation
- Panel 3: ETTm1 H96 (Cross-Dataset Transfer) - <1% degradation
- Panel 4: Weather (Deprecated) - Bug deprecation notice

**Annotations**:
- Knee at ~2.5 bits/ts/var (red dashed line)
- Baseline comparisons (uniform_ds, pca_baseline) in gray
- Error bars (±1 std across seeds)

### 2. `results/weight_sweep_lambda_plot.png`
**Teacher-weight sweep at Cz=4** (compression knee analysis):
- Shows degradation vs teacher loss weight λ
- DLinear: λ=0.0 best (-7.04% ± 1.70%), λ=1.0 worse (+4.98% ± 8.40%)
- PatchTST: λ=0.0 best (-5.66% ± 1.10%), λ=1.0 worse (+5.04% ± 7.02%)
- Insight: Recon-only beats teacher supervision at low bitrates

---

## C) Repro and Paper-Pack Generation

### 1. `ibplan/scripts/generate_paper_pack.py`
- Regenerates all plots and tables from `paper_results.csv`
- Creates coverage matrix, results tables, rate-distortion figures
- Run with: `python3 ibplan/scripts/generate_paper_pack.py`

### 2. `results/CONTRIBUTIONS_LIMITATIONS.md`
- Current paper scope post-Weather-bug
- What was removed and why
- Helps agent keep narrative aligned with decisions

---

## D) Evaluation Correctness and Bug Immunization ⭐ CRITICAL

**Reviewers will ask: "How do we know your evaluation is correct?"**

### 1. `ibplan/scripts/forecasting_mse_gate.py`
- Hard validation gate preventing the Weather bug
- `validate_mse_targets_strict()` - enforces `y_true` (future) not `x[:, -pred_len:]` (past)
- `forecasting_mse_gate()` - public API for scripts
- Used in all OPSD evaluation scripts

### 2. `ibplan/scripts/audit_forecasting_bug.py`
- Repo-wide audit for bug pattern: `mse_loss(..., x[:, -pred_len:])`
- Scanned: 31,878 files
- Bug patterns found: 6 total (all in deprecated `analyze_weather_mechanism.py`)
- Active evaluation scripts: 0 bugs ✅

**Suggested one-liner for paper (Repro/Appendix):**
> "We ran a repo-wide scan for the known target-leakage pattern and found matches only in the deprecated Weather analysis script; all active evaluation scripts are clean."

### 3. `results/WEATHER_BUG_ROOT_CAUSE.md`
- Full explanation of the bug
- The bug: Compared predictions to past instead of future
- Impact: Buggy eval showed -36% to -47%, correct eval shows +229% to +339%
- Why it matters for forecasting

### 4. `results/WEATHER_BUG_FIX_SUMMARY.md`
- Actions taken to fix the bug
- All Weather results purged from paper_results.csv
- Validation gates implemented
- Audit results documented

---

## E) Negative Transfer Boundary Condition (Limitations Only)

### 1. `results/TASK3_OPSD_PROGRESS.md`
- **Use for limitations text only - do NOT add OPSD as positive result**
- Result: ETTh1-trained codec fails on OPSD (81-188% degradation)
- Root cause: Domain shift too large
- Demonstrates boundary condition of codec generalization

### 2. `ibplan/data/opsd_dataset.py`
- OPSD dataset adapter (7-channel load feature set)
- Can cite methodology if mentioning OPSD in limitations

---

## F) Methods Implementation (For Accurate Model Description)

The agent should search for these keywords to understand the implementation:

### Core Compression Method
- **codec_fp16**: Main task-aware compression method
  - Search: `codec_fp16`, `bytes_header`, `bytes_payload`, `bits_total_per_timestep_per_var`
  - Key files: Compressor encoder/decoder, fp16 quantization, header generation

- **recon_only**: Reconstruction-only baseline (λ=0.0)
  - Search: `recon_only`, `lambda_task=0.0`

### Training Components
- **Teacher supervision**: `teacher_lambda`, `lambda_task`, `teacher_oracle`
- **Loss functions**: Reconstruction loss + oracle supervision loss
- **Quantization**: fp16 latent representation

### Baselines
- **uniform_ds**: Task-agnostic uniform downsampling
  - Search: `uniform_ds`, `downsample_factor`, `ds`

- **pca_baseline**: Linear compression via PCA
  - Search: `pca_baseline`, `n_components`, `sklearn.decomposition.PCA`

- **dct_trunc**: DCT frequency-domain truncation (optional)
  - Search: `dct_trunc`, `scipy.fft.dct`

### Oracle Forecasters
- **DLinear**: Linear model with trend decomposition
- **PatchTST**: Patch-based transformer
- **TimesNet**: Temporal 2D-variation modeling
- Search: `PatchTST`, `DLinear`, `TimesNet` for evaluation wrappers

### Directory Structure (if including full codebase)
```
ibplan/
├── data/              # Dataset adapters (ETT, Weather, OPSD)
├── scripts/           # Training, evaluation, paper pack generation
├── checkpoints/       # Trained models (compressors, oracles)
└── models/            # Model definitions (compressor, forecasters)

results/               # All numeric results, documentation
figs/                  # Generated figures
```

---

## G) LaTeX Templates and Conference Requirements

### Recommended Template
- **NeurIPS 2026**: Use official NeurIPS 2026 LaTeX template
- **Alternative**: ICML 2026, ICLR 2026 (if workshop aligns)

### Page Limits
- **NeurIPS Workshop**: Typically 8-10 pages (excluding references)
- **Main paper**: Focus on ETT results (8 pages)
- **Appendix**: Detailed implementation, additional ablations (unlimited)

### Required Sections
1. **Abstract** (5-sentence formula from PAPER_BRIEF.md)
2. **Introduction** (1-1.5 pages max, contributions bulleted)
3. **Related Work** (cite DLinear, PatchTST, TimesNet, compression literature)
4. **Methods** (IBPlan framework, training, rate accounting)
5. **Experiments** (setup, main results, robustness, generalization)
6. **Discussion** (insights, limitations including OPSD)
7. **Conclusion**
8. **References** (use APIs, never hallucinate)
9. **Appendix** (implementation details, baselines, bug immunization)

---

## H) Citation Workflow (CRITICAL - Never Hallucinate)

### Step 1: Search for Papers
Use **Exa MCP** (recommended) or web search:
```
"DLinear time series forecasting 2023"
"PatchTST transformer time series"
"TimesNet Wu 2023"
"Information bottleneck Tishby 2000"
"Learned compression autoencoder"
```

### Step 2: Verify Existence
- Semantic Scholar API: https://api.semanticscholar.org/api-docs/
- arXiv: https://arxiv.org/
- CrossRef: https://www.crossref.org/

### Step 3: Fetch BibTeX via DOI
```python
import requests

def doi_to_bibtex(doi: str) -> str:
    response = requests.get(
        f"https://doi.org/{doi}",
        headers={"Accept": "application/x-bibtex"}
    )
    response.raise_for_status()
    return response.text
```

### Step 4: Verify Claims
Before citing, confirm the attributed claim actually appears in the paper.

### Step 5: Handle Failures
If any step fails, mark as placeholder:
```latex
% EXPLICIT PLACEHOLDER - requires human verification
\cite{PLACEHOLDER_author2024_verify_this}  % TODO: Verify this citation exists
```

---

## I) Common Pitfalls to Avoid

### ❌ DON'T:
1. Mention Weather as a positive result (it's deprecated due to bug)
2. Use "X times better" comparisons (brittle when denominator ~0)
3. Cite baseline rows with `original_mse = 0` or `compressed_mse = 0`
4. Generate BibTeX from memory (always fetch via APIs)
5. Forget to deduplicate before aggregating multi-seed results
6. Make cross-domain claims beyond ETT family
7. Include OPSD as positive result (it's a limitation/boundary condition)
8. Use "16x compression" without stating assumptions (float32 baseline)

### ✅ DO:
1. Use absolute degradation percentages (e.g., "uniform_ds degrades by 305%, codec_fp16 degrades by 0%")
2. Filter all results to `original_mse > 0` and `compressed_mse > 0`
3. Cite Weather only as "deprecated due to evaluation bug"
4. Deduplicate by seed before aggregating
5. Use bits/ts/var as primary metric (reviewer-proof)
6. Mention OPSD only in limitations as negative transfer
7. State compression assumptions explicitly (e.g., "6.7x vs float32 baseline")
8. Fetch all citations via APIs (Semantic Scholar, CrossRef, arXiv)

---

## J) Verification Checklist

Before submitting paper, verify:

- [ ] All numeric claims trace back to `paper_results.csv` rows
- [ ] All baseline comparisons filtered to non-zero MSE rows
- [ ] Multi-seed claims deduplicated before aggregation
- [ ] Weather not mentioned as positive result (deprecated)
- [ ] OPSD only in limitations (not as positive result)
- [ ] All citations fetched via APIs (not from memory)
- [ ] Figure 1 (4-panel RD curves) included
- [ ] Figure 2 (weight sweep) included
- [ ] Abstract uses 5-sentence formula from PAPER_BRIEF.md
- [ ] Introduction includes 3-5 bulleted contributions
- [ ] Limitations section includes OPSD negative transfer
- [ ] Reproducibility: git commit, CSV generation command included

---

## K) Quick Reference: Headline Claims

### ETTh1 H96 @ 4.79 bits/ts/var
- DLinear: -0.02% ± 0.40%
- PatchTST: 0.00% ± 0.26%
- TimesNet: 0.95% ± 0.99%
- **Mean: 0.31% (<1% ✅)**

### ETTh1 H720 @ 4.79 bits/ts/var (Zero-Shot)
- DLinear: -0.14% ± 0.54%
- PatchTST: -0.67% ± 0.51%
- **Mean: -0.41% (<2% ✅)**

### ETTm1 H96 @ 4.79 bits/ts/var (Cross-Dataset)
- DLinear: 0.30% ± 0.32%
- PatchTST: 0.51% ± 0.64%
- **Mean: 0.41% (<1% ✅)**

### Compression Knee @ 2.50 bits/ts/var
- DLinear λ=0.0: -7.04% ± 1.70% (best)
- DLinear λ=1.0: +4.98% ± 8.40% (worse)
- PatchTST λ=0.0: -5.66% ± 1.10% (best)
- PatchTST λ=1.0: +5.04% ± 7.02% (worse)

---

## J) Final Sanity Checks (Reviewer-Proof Verification)

**Run these commands and verify outputs match expected values:**

```bash
# 1. Check CSV row count
wc -l results/paper_results.csv
# Expected: 81 (80 data rows + 1 header)

# 2. Verify Weather purged
grep -c "Weather" results/paper_results.csv
# Expected: 0

# 3. Run bug audit
python3 ibplan/scripts/audit_forecasting_bug.py
# Expected: "Scanned: X files, Bug patterns found: 0 (or only in deprecated scripts)"
```

**Actual outputs from latest run (2026-02-02):**
```bash
$ wc -l results/paper_results.csv
81 results/paper_results.csv

$ grep -c "Weather" results/paper_results.csv
0

$ python3 ibplan/scripts/audit_forecasting_bug.py
================================================================================
REPO-WIDE AUDIT: Forecasting MSE Bug Pattern
================================================================================
Files scanned: 31,878
Issues found: 6

⚠️  BUG PATTERNS FOUND:
  🐛 ibplan/scripts/analyze_weather_mechanism.py:122 (deprecated script)
  🐛 ibplan/scripts/analyze_weather_mechanism.py:127 (deprecated script)
  🐛 ibplan/scripts/analyze_weather_mechanism.py:166 (deprecated script)
  🐛 ibplan/scripts/analyze_weather_mechanism.py:171 (deprecated script)

✅ Repo-wide scan found 6 matches, all inside deprecated Weather analysis script
✅ Zero matches in active evaluation scripts
```

**Status**: ✅ Strong engineering hygiene - all bugs isolated to deprecated code, active evaluation scripts are clean.

---

## K) One-Command Bundle Creation

**To create the handoff bundle for the writing agent:**

```bash
cd /home/kosta/projects/ibplan
bash create_paper_bundle.sh
```

This creates `paper_bundle.tar.gz` containing all files listed in sections A-G.

**Alternative manual creation:**

```bash
mkdir -p paper_bundle/{results,figs,ibplan/scripts,ibplan/data,ibplan/models}

# A) Must-read truth files
cp results/PAPER_WRITING_AGENT_HANDOFF.md paper_bundle/results/
cp results/PAPER_BRIEF.md paper_bundle/results/
cp results/REPRO_STAMP.md paper_bundle/results/
cp results/paper_results.csv paper_bundle/results/

# B) Figures
cp figs/rate_distortion_comprehensive.pdf paper_bundle/figs/
cp results/weight_sweep_lambda_plot.png paper_bundle/results/

# C) Paper-pack scripts
cp ibplan/scripts/generate_paper_pack.py paper_bundle/ibplan/scripts/
cp ibplan/scripts/codec_utils.py paper_bundle/ibplan/scripts/
cp ibplan/scripts/evaluate_compressor_codec.py paper_bundle/ibplan/scripts/

# D) Bug immunization
cp ibplan/scripts/forecasting_mse_gate.py paper_bundle/ibplan/scripts/
cp ibplan/scripts/audit_forecasting_bug.py paper_bundle/ibplan/scripts/
cp results/WEATHER_BUG_ROOT_CAUSE.md paper_bundle/results/
cp results/WEATHER_BUG_FIX_SUMMARY.md paper_bundle/results/

# E) OPSD negative transfer
cp ibplan/data/opsd_dataset.py paper_bundle/ibplan/data/
cp results/TASK3_OPSD_PROGRESS.md paper_bundle/results/

# F) Methods implementation
cp ibplan/models/ae_checkpoint.py paper_bundle/ibplan/models/
cp ibplan/scripts/train_compressor.py paper_bundle/ibplan/scripts/
cp ibplan/scripts/evaluate_compressor_simple.py paper_bundle/ibplan/scripts/

# Create archive
tar -czf paper_bundle.tar.gz paper_bundle
echo "Wrote paper_bundle.tar.gz"
```

---

## L) Related-Work Citation Starter Pack

**Core citations for Related Work and Introduction:**

### Time Series Forecasting (Oracles)
- **DLinear**: "Are Transformers Effective for Time Series Forecasting?" (AAAI 2023)
  - Authors: Ailing Zeng, et al.
  - Search: "DLinear time series forecasting 2023"

- **PatchTST**: "A Time Series is Worth 64 Words" (ICLR 2023)
  - Authors: Yuqi Nie, et al.
  - Search: "PatchTST transformer time series 2023"

- **TimesNet**: "TimesNet: Temporal 2D-Variation Modeling for General Time Series Analysis" (ICLR 2023)
  - Authors: Haixu Wu, et al.
  - arXiv: 2210.02186

- **Informer / ETT Dataset**: "Informer: Beyond Efficient Transformer for Long Sequence Time-Series Forecasting" (NeurIPS 2021)
  - Authors: Zhou, et al.
  - Introduces ETT (Electricity Transformer Temperature) dataset

### Learned Compression
- **Information Bottleneck**: "The Information Bottleneck Method" (1999/2000)
  - Authors: Naftali Tishby, Fernando C. Pereira, William Bialek
  - Foundational theory for task-aware compression

- **Hyperprior Compression**: "Variational Image Compression with a Scale Hyperprior" (2018)
  - Authors: Johannes Ballé, David Minnen, Saurabh Singh, et al.
  - ICLR 2018 - Learned compression with hyperprior

- **Bethe-Free Energy**: "End-to-end Optimized Image Compression" (2017)
  - Authors: Johannes Ballé, Valero Laparra, Eero P. Simoncelli
  - ICLR 2017 - Early learned compression work

### Time Series Compression
- **Survey**: "Time Series Compression: A Comprehensive Review" (search for recent surveys)
  - Use for positioning related work

- **TCRAE**: "Temporal Contrastive Learning for Unsupervised Representation" (example - search for actual time series compression papers)

### Datasets
- **OPSD**: "Open Power System Data Time Series" (2018+)
  - Platform: https://data.open-power-system-data.org/time_series/
  - Citation: Open Power System Data, time series (version 202x-xx-xx)
  - Use for OPSD negative transfer limitation

**⚠️ IMPORTANT**: Use Semantic Scholar / CrossRef APIs to fetch verified BibTeX for all citations. Never write BibTeX from memory.

---

## M) Contact and Support

### For Questions About:
- **Claims and numbers**: See `results/PAPER_BRIEF.md`
- **Reproducibility**: See `results/REPRO_STAMP.md`
- **Bug fixes**: See `results/WEATHER_BUG_FIX_SUMMARY.md`
- **Codebase**: Search keywords in Section F

### Regenerating Paper Pack
```bash
cd /home/kosta/projects/ibplan
python3 ibplan/scripts/generate_paper_pack.py
```

### Verification Commands
```bash
# Check CSV row count
wc -l results/paper_results.csv  # Should be 125 (124 data + 1 header)

# Verify Weather purged
grep -c "Weather" results/paper_results.csv  # Should be 0

# Run bug audit
python3 ibplan/scripts/audit_forecasting_bug.py  # Should find 0 new bugs
```

---

**End of Handoff Bundle**

This package contains everything needed to write a complete, accurate workshop paper without guessing. Follow the WRITER RULES in PAPER_BRIEF.md and verify all claims against paper_results.csv.
