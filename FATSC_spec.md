# FATSC Project Specification

**Version:** 1.0
**Created:** 2026-02-25
**Status:** ACTIVE

---

## 1. Objective

**Prove:** A codec trained once on a single teacher at H96 preserves forecasting performance across:
- **Cross-oracle:** Multiple forecasting models not used as teachers
- **Cross-horizon:** Longer horizons (H720) without retraining
- **Rate-aware:** Rate-distortion curves with knee regime analysis

**Paper Target:** Workshop or conference submission (deadline TBD)

---

## 2. Success Criteria

### Must Have (Blocks Paper)
- [ ] H96 oracles: 24/24 complete (currently 22/24)
- [ ] H720 oracles: 24/24 complete (currently 22/24)
- [ ] Codec trained: 8 datasets × 3 rates × 3 lambdas = 72 configs
- [ ] Cross-horizon evaluation: H96 codec → H720 inputs
- [ ] Degradation < 5% at reasonable compression rates

### Should Have (Improves Paper)
- [ ] TimesNet oracles working (currently OOM)
- [ ] ILI dataset working (currently data bug)
- [ ] H192, H336 evaluation (beyond just H720)
- [ ] Rate-distortion curves for all datasets
- [ ] Mechanistic analysis of what compression removes

### Nice to Have (Future Work)
- [ ] Cross-dataset transfer (train on ETTh1, eval on ETTh2)
- [ ] Information bottleneck analysis
- [ ] Comparison to PCA/DCT baselines

---

## 3. Definition of Done

**Project is FINISHED when ALL of the following are true:**

1. **Oracles Complete:**
   - H96: 24/24 runs (3 models × 8 datasets)
   - H720: 24/24 runs (3 models × 8 datasets)
   - All results in `runs/results/oracle_leaderboard.csv`

2. **Codec Trained:**
   - 72 configs trained (8 datasets × 3 Cz × 3 λ)
   - Checkpoints saved in `checkpoints/`
   - Best config per dataset identified

3. **Evaluation Complete:**
   - Cross-oracle: Oracle on decoded vs raw (all 3 models)
   - Cross-horizon: H96 codec on H720 inputs
   - Degradation < 5% at best rate per dataset

4. **Paper Assets Generated:**
   - Table 1: Oracle performance (H96 vs H720)
   - Table 2: Cross-oracle degradation
   - Table 3: Cross-horizon degradation
   - Figure 1: Rate-distortion curves
   - Figure 2: Compression removes noise, preserves signal

5. **Code Quality:**
   - All scripts run without errors
   - Results reproducible (seed=42)
   - Git commits for all changes

---

## 4. Phase Breakdown

### Phase 1: Oracle Training ✅ MOSTLY COMPLETE
**Status:** 44/48 runs complete (92%)

| Horizon | Complete | Missing | Blocker |
|---------|----------|---------|---------|
| H96 | 22/24 | TimesNet (OOM), ILI | GPU memory |
| H720 | 22/24 | PatchTST OOM on electricity/traffic | GPU memory |

**Remaining work:**
- Fix PatchTST OOM (reduce batch size to 2)
- Skip TimesNet (not critical for paper)
- Skip ILI (data bug, not critical)

### Phase 2: Codec Training ⏳ READY TO START
**Status:** Integration fixed, ready to run

**Requirements:**
- ✅ Teachers selected (in `teacher_leaderboard.csv`)
- ✅ Codec training script working
- ✅ oracle_utils.py compatible

**Work:**
- Train 72 configs (8 datasets × 3 Cz × 3 λ)
- Identify best config per dataset
- Generate rate-distortion curves

**GPU requirement:** ~4-6 hours on 10 GPUs

### Phase 3: Cross-Horizon Evaluation ⏳ BLOCKED
**Status:** Waiting for codec training

**Work:**
- Load H96 codec
- Evaluate on H720 inputs
- Compute degradation percentage
- Generate tables and figures

**GPU requirement:** ~1 hour

### Phase 4: Paper Writing ⏳ BLOCKED
**Status:** Waiting for results

**Work:**
- Generate tables
- Generate figures
- Write paper sections
- Submit to target venue

---

## 5. Current Blockers

| Blocker | Severity | Status | Owner |
|---------|----------|--------|-------|
| Codec training not run | Critical | Ready to start | Worker |
| PatchTST OOM on large dims | Medium | Skip for now | - |
| TimesNet OOM | Low | Skip for now | - |
| ILI data bug | Low | Skip for now | - |

---

## 6. Go/No-Go Criteria

**Proceed to Phase 2 (Codec Training) when:**
- ✅ H96 teachers selected
- ✅ Codec training script working
- ✅ GPU available

**Proceed to Phase 3 (Evaluation) when:**
- [ ] At least 24 codec configs trained (3 datasets × 8 configs)
- [ ] Checkpoints saved and loadable

**Proceed to Phase 4 (Paper) when:**
- [ ] All evaluation complete
- [ ] Degradation < 10% (threshold for paper)

---

## 7. Risks & Mitigations

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Degradation > 10% | Medium | High | Adjust λ, try different teachers |
| GPU OOM on codec | Low | Medium | Reduce batch size, sequential training |
| Paper rejected | Medium | Medium | Target workshop first, iterate |

---

## 8. Timeline

| Phase | Duration | Start | End |
|-------|----------|-------|-----|
| Phase 1: Oracles | Done | Feb 24 | Feb 25 |
| Phase 2: Codec | 6 hours | Feb 25 PM | Feb 26 AM |
| Phase 3: Eval | 2 hours | Feb 26 AM | Feb 26 PM |
| Phase 4: Paper | 2 days | Feb 26 | Feb 28 |

**Target:** Paper draft by Feb 28

---

## 9. Acceptance

**This spec is ACCEPTED when:**
- [ ] Human reviews and approves
- [ ] No major changes requested
- [ ] Ready to proceed with Phase 2

**Sign-off:** `SIGN fatsc-spec-v1.0`

---

## 10. Change Log

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-02-25 | Initial spec created |

---

*Last Updated: 2026-02-25 14:35*
