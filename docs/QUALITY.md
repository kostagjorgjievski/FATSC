# QUALITY.md - Domain Grading & Gap Tracking

**Last Updated**: 2026-02-25 10:35

## Overall Project Status

| Phase | Status | Grade | Notes |
|-------|--------|-------|-------|
| H96 Oracle Training | ✅ Complete | B+ | 22/24 runs, TimesNet OOM |
| H720 Oracle Training | 🔄 In Progress | - | ETA ~13:00 |
| Codec Training | ⏳ Not Started | - | Blocked on oracle completion |
| Cross-Horizon Eval | ⏳ Not Started | - | Blocked on codec |
| Paper Writing | ⏳ Not Started | - | Blocked on results |

## Domain Grading

### Oracle Training (H96)

| Dataset | DLinear | PatchTST | iTransformer | TimesNet | Overall |
|---------|:-------:|:--------:|:------------:|:--------:|:-------:|
| ETTh1 | ✅ | ✅ | ✅ | ❌ OOM | B |
| ETTh2 | ✅ | ✅ | ✅ | ❌ OOM | B |
| ETTm1 | ✅ | ✅ | ✅ | ❌ OOM | B |
| ETTm2 | ✅ | ✅ | ✅ | ❌ OOM | B |
| Electricity | ✅ | ❌ | ✅ | ❌ OOM | C |
| Traffic | ✅ | ❌ | ✅ | ❌ OOM | C |
| Weather | ✅ | ✅ | ✅ | ❌ OOM | B |
| Exchange | ✅ | ✅ | ✅ | ❌ OOM | B |
| ILI | ❌ | ❌ | ❌ | ❌ | F |

**Grade Scale**: A (all complete) → F (all failed)

### Known Issues

| Issue | Severity | Status | Fix |
|-------|----------|--------|-----|
| TimesNet OOM | High | Open | Sequential training with batch_size=2-4 |
| ILI DataLoader bug | Medium | Open | Data preprocessing fix needed |
| Electricity PatchTST | Medium | Open | Investigate log |
| Traffic PatchTST | Medium | Open | Investigate log |

## Gap Analysis

### Critical Gaps (Block Paper)

1. **TimesNet Oracles**: 0/9 complete
   - Impact: Cannot claim cross-oracle for TimesNet
   - Fix: Sequential training script needed
   
2. **Codec Training**: Not started
   - Impact: No compression results
   - Fix: Implement after H720 oracles complete

3. **Cross-Horizon Evaluation**: Not started
   - Impact: No transfer results
   - Fix: Implement after codec training

### Non-Critical Gaps (Degrade Quality)

1. **ILI Dataset**: All models failing
   - Impact: One fewer dataset
   - Fix: Debug data loading

2. **H192, H336 Oracles**: Not planned yet
   - Impact: Incomplete horizon sweep
   - Fix: Decide after H720 results

## Technical Debt

| Debt | Location | Created | Priority |
|------|----------|---------|----------|
| Hardcoded paths | `scripts/03_train_oracles_h96_all.py` | Feb 2 | Low |
| Missing validation | `scripts/04_train_codec.py` | Feb 24 | High |
| No CI/CD | Repo root | Feb 2 | Medium |
| No doc validation | Repo root | Feb 2 | High |

## Freshness Tracking

| Document | Last Updated | Max Age | Status |
|----------|--------------|---------|--------|
| `docs/PROTOCOL.md` | 2026-02-25 | 30 days | ✅ Fresh |
| `docs/ARCHITECTURE.md` | 2026-02-25 | 30 days | ✅ Fresh |
| `docs/QUALITY.md` | 2026-02-25 | 7 days | ✅ Fresh |
| `fatsc_multidata/ORACLE_TRAINING_STATUS.md` | 2026-02-24 | 1 day | ⚠️ Stale |
| `plan.md` | 2026-02-02 | 30 days | ❌ Very Stale |

## Quality Gates

### Pre-Merge Checks
- [ ] All tests pass
- [ ] No regressions in existing results
- [ ] Docs updated if behavior changed

### Pre-Paper Checks
- [ ] All 10 datasets complete
- [ ] All 3 oracle models complete
- [ ] Codec trained on all datasets
- [ ] Cross-horizon evaluation complete
- [ ] Figures generated
- [ ] Tables generated

## Action Items

| Priority | Item | Owner | Due |
|----------|------|-------|-----|
| P0 | Complete H720 training | Agent | Today |
| P0 | Investigate PatchTST failures | Agent | Today |
| P1 | Implement sequential TimesNet | Agent | Tomorrow |
| P1 | Fix ILI data loading | Agent | Tomorrow |
| P2 | Set up doc validation | Agent | This week |
| P2 | Migrate plan.md to docs/ | Agent | This week |

---

**Next Review**: 2026-02-26
