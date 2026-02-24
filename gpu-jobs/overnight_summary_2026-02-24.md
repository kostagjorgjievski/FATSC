# Overnight Work Sign-Off Summary - 2026-02-24

## Current Status (22:10)

### Training Running
- GPU 1: electricity PatchTST (6621 MiB, 99% utilization)
- GPU 2: traffic PatchTST (9834 MiB, 100% utilization)
- ETA: ~30-60 min per model

### Oracle Coverage (Expected After Tonight)

| Dataset | DLinear | PatchTST | TimesNet | iTransformer |
|---------|:-------:|:--------:|:--------:|:------------:|
| ETTh1 | ✅ | ✅ | ❌ | ✅ |
| ETTh2 | ✅ | ✅ | ❌ | ✅ |
| ETTm1 | ✅ | ✅ | ❌ | ✅ |
| ETTm2 | ✅ | ✅ | ❌ | ✅ |
| electricity | ✅ | 🔄 | ❌ | ✅ |
| traffic | ✅ | 🔄 | ❌ | ✅ |
| weather | ✅ | ✅ | ❌ | ✅ |
| exchange | ✅ | ✅ | ❌ | ✅ |
| ILI | ❌ | ❌ | ❌ | ✅ |

**After tonight:** 31/36 oracle runs complete (86%)

### Known Issues
1. **TimesNet:** All failed with CUDA OOM — needs sequential training with smaller batch
2. **ILI DLinear/PatchTST:** DataLoader bug (object dtype) — needs data preprocessing fix
3. **HuggingFace network:** PatchTST stuck on network calls — fixed with offline env vars

---

## Sign-Off Requests for Tomorrow

### 1. Job: Retry TimesNet (Sequential)
**ID:** job-002-timesnet-sequential
**Description:** Train TimesNet on all 9 datasets sequentially (one GPU at a time)
**Duration:** ~4-5 hours
**Batch sizes:**
- ETT family: batch_size=16
- electricity/weather/exchange: batch_size=8
- traffic: batch_size=2
**Action:** `SIGN job-002-timesnet-sequential`

### 2. Job: Fix ILI Data + Train
**ID:** job-003-ili-fix
**Description:** Debug and fix ILI DataLoader bug, then train DLinear/PatchTST/TimesNet
**Duration:** ~1 hour debug + 1 hour training
**Note:** Use HuggingFace mirror (not offline mode) for network issues
**Action:** `SIGN job-003-ili-fix`

### 3. Job: Codec Training (After Oracles Complete)
**ID:** job-004-codec-training
**Description:** Train FATSC codec with selected teachers at Cz∈{2,4,8}
**Duration:** ~6-8 hours
**Dependencies:** All oracles complete, teachers selected
**Action:** `SIGN job-004-codec-training`

---

## 7AM Report Will Include

1. ✅/❌ electricity PatchTST result
2. ✅/❌ traffic PatchTST result
3. Updated oracle coverage matrix
4. Teacher selection results (re-run if new oracles complete)
5. Recommendations for next steps

---

## Auto-Actions Tonight

- Training will continue until completion
- Results logged to `runs/` directories
- No auto-retry on failures
- Will report status at 7AM

---

**Good night! Report at 7AM.**
