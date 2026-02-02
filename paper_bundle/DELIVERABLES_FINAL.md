# IBPlan NeurIPS 2026 Workshop Paper - Final Deliverables

**Generated**: 2026-02-02 (Post-Boss-Review Corrections)
**Git Commit**: 7582f20
**Target Venue**: NeurIPS 2026 Workshop

---

## Deliverables (All Corrections Applied)

### 1. Complete Workshop Paper Draft

**Location**: `paper/main.tex` (277 lines)

**Status**: ✅ Complete - All boss feedback incorporated

**Corrections Applied**:
- Fixed rate accounting formula (added $d_s=4$ downsampling factor)
- Clarified statistical reporting (sample-level vs seed-level std)
- Removed unverifiable dataset sizes
- Toned down "dataset-agnostic" → "within ETT family"
- Removed Acknowledgments (anonymous submission)
- Added guardrail sentence about CSV computation
- Added TimesNet H720 memory limitation

**Structure**:
- Abstract (5-sentence formula)
- Introduction with 4 bulleted contributions
- Related Work (forecasting, compression, time series)
- Methods (IBPlan framework, rate accounting with $d_s=4$, baselines)
- Experiments (setup, main results, horizon transfer, cross-dataset, compression knee)
- Discussion (why it works, knee explanation, limitations including OPSD + TimesNet H720)
- Conclusion

---

### 2. 1-Page Claims Table

**Location**: `paper/CLAIMS_TABLE.md`

**Status**: ✅ Complete - All values verified

**Verified Claims**:
| Claim | Paper Value | CSV Value | Status |
|-------|-------------|-----------|--------|
| ETTh1 H96 @ 4.79 bits/ts/var | 0.31% avg | 0.31% avg | ✅ |
| ETTh1 H720 @ 4.79 bits/ts/var | -0.41% avg | -0.41% avg | ✅ |
| ETTm1 H96 @ 4.79 bits/ts/var | 0.02% avg | 0.02% avg | ✅ |
| Compression knee (λ=0.0 vs λ=1.0) | -7.04% vs 4.98% | -7.04% vs 4.98% | ✅ |
| uniform_ds baseline | 320-330% | 320-330% | ✅ |
| OPSD negative transfer | 81-188% | 81-188% | ✅ |

---

### 3. Figure Captions

**Location**: `paper/FIGURE_CAPTIONS.md`

**Status**: ✅ Complete

**Figure 1**: Rate-distortion curves (4-panel)
- Panel (a): ETTh1 H96 - <1% degradation at 4.79 bits/ts/var
- Panel (b): ETTh1 H720 - <2% degradation (zero-shot)
- Panel (c): ETTm1 H96 - <1% degradation (cross-dataset)
- Panel (d): Weather - deprecated (bug notice)

**Figure 2**: Teacher-weight sweep (compression knee)
- DLinear: λ=0.0 achieves -7.04±1.71%, λ=1.0 achieves 4.98±8.50%
- PatchTST: λ=0.0 achieves -5.66±1.10%, λ=1.0 achieves 5.03±7.02%

---

### 4. Revision Summary (New)

**Location**: `paper/REVISION_SUMMARY.md`

**Status**: ✅ Complete

Documents all boss feedback corrections:
- Correctness issues (rate accounting, statistical ambiguity, dataset sizes)
- Content tightening (scope claims, regularization language)
- Style fixes (anonymous submission, figure paths, guardrail sentence)

---

## Verification

### Correctness ✅

- [x] Rate accounting: $(96/4) \times 8 \times 2 = 384$ bytes (matches CSV)
- [x] All table values match `results/paper_results.csv`
- [x] Standard deviations clearly defined (sample vs seed level)
- [x] No unverifiable claims (dataset sizes removed)

### Content ✅

- [x] Scope: "within ETT family" (not "dataset-agnostic")
- [x] OPSD negative transfer in limitations
- [x] TimesNet H720 memory constraint in limitations
- [x] "Denoising effect" instead of "regularization" (hypothesis)

### Style ✅

- [x] Anonymous submission (no author info, no acknowledgments)
- [x] NeurIPS template compliance
- [x] Guardrail sentence added before first table
- [x] Figure paths work from `paper/` directory

---

## Compilation

```bash
cd paper
latexmk -pdf main.tex
```

Or manual:
```bash
cd paper
pdflatex main.tex
bibtex main
pdflatex main.tex
pdflatex main.tex
```

---

## File Structure

```
paper_bundle/
├── paper/
│   ├── main.tex                  ✅ Complete paper (all corrections)
│   ├── references.bib            ✅ Verified citations
│   ├── CLAIMS_TABLE.md           ✅ 1-page claims table
│   ├── FIGURE_CAPTIONS.md        ✅ Figure captions
│   ├── REVISION_SUMMARY.md       ✅ Boss feedback corrections
│   ├── neurips.sty               Style file
│   ├── extra_pkgs.tex            Extra packages
│   └── Makefile                  Build script
├── results/
│   └── paper_results.csv         ✅ Source of truth (80 rows)
├── figs/
│   └── rate_distortion_comprehensive.pdf  ✅ Main figure
└── results/
    └── weight_sweep_lambda_plot.png      ✅ Weight sweep figure
```

---

## Next Steps for User

1. **Review changes**: Read `paper/REVISION_SUMMARY.md` for full change log
2. **Compile paper**: `cd paper && latexmk -pdf main.tex`
3. **Verify figures**: Ensure figure paths work from build directory
4. **Update for camera-ready**: Replace "Anonymous Authors" when ready
5. **Submit**: Workshop paper ready for submission

---

**Status**: ✅ All deliverables complete and ready for review
