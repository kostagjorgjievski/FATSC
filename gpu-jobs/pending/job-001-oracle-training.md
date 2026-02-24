# GPU Job Proposal: Complete Oracle Training

**Job ID:** job-001-oracle-training
**Created:** 2026-02-24
**Status:** PENDING APPROVAL

## Summary

Train missing oracle models to complete the H96 oracle leaderboard for all 10 datasets with 4 oracle types (DLinear, PatchTST, TimesNet, iTransformer).

## Current State

**Completed (12 runs):**
- ETT family (ETTh1/2, ETTm1/2): DLinear, PatchTST ✅
- Non-ETT (electricity, traffic, weather, exchange): DLinear ✅

**Missing:**
| Dataset | DLinear | PatchTST | TimesNet | iTransformer |
|---------|---------|----------|----------|--------------|
| ETTh1 | ✅ | ✅ | ❌ | ❌ |
| ETTh2 | ✅ | ✅ | ❌ | ❌ |
| ETTm1 | ✅ | ✅ | ❌ | ❌ |
| ETTm2 | ✅ | ✅ | ❌ | ❌ |
| electricity | ✅ | ❌ | ❌ | ❌ |
| traffic | ✅ | ❌ | ❌ | ❌ |
| weather | ✅ | ❌ | ❌ | ❌ |
| exchange | ✅ | ❌ | ❌ | ❌ |
| ILI | ❌ | ❌ | ❌ | ❌ |

**Total runs needed:** 26 (8 ETT × 2 + 5 non-ETT × 2 + 4 oracles for ILI)

## Resource Requirements

- **GPUs:** 5-10 × RTX 3080 Ti (12GB each)
- **Duration:** ~2-3 hours (parallel execution)
- **Storage:** ~500MB checkpoints per model = ~13GB total
- **Dataset:** All datasets already staged in `data/tsl/`

## Command Template

```bash
# Run on sp-1
cd /home/kosta/projects/FATSC/fatsc_multidata
source /home/kosta/projects/FATSC/.venv/bin/activate

# Parallel execution across GPUs (example for GPU 0)
CUDA_VISIBLE_DEVICES=0 python third_party/Time-Series-Library/run.py \
  --model PatchTST \
  --data custom \
  --root_path data/tsl/ILI/ \
  --data_path ILI.csv \
  --features M \
  --seq_len 96 \
  --label_len 48 \
  --pred_len 96 \
  --train_epochs 10 \
  --patience 3 \
  --batch_size 32 \
  --learning_rate 0.0001 \
  --use_gpu 1 \
  --gpu 0 \
  --seed 42
```

## Dependencies

- ✅ DataLoader bug fixed (pandas syntax)
- ✅ Datasets staged in TSL format
- ✅ Time-Series-Library available

## Output

- Checkpoints in `runs/<timestamp>_<dataset>_h96_<oracle>_seed42/`
- Training logs with validation MSE for teacher selection
- Updated `runs/results/oracle_leaderboard.csv`

## Risk Assessment

- **Low risk:** DLinear and PatchTST are well-tested
- **Medium risk:** TimesNet/iTransformer may need hyperparameter tuning
- **Mitigation:** Use standard configs from TSL, cap epochs at 10

## Approval

- [ ] **HUMAN SIGN-OFF REQUIRED**
- Respond with: `SIGN job-001-oracle-training` or `REJECT job-001-oracle-training [reason]`
