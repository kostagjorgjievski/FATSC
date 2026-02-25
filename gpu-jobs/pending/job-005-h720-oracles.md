# GPU Job Proposal: H720 Oracle Training

**Job ID:** job-005-h720-oracles
**Created:** 2026-02-25
**Status:** APPROVED

## Summary

Train H720 oracles to test one-shot transfer of H96 codec to extreme horizon (7.5x).

## Scope

| Model | Datasets | Horizon | Runs |
|-------|----------|---------|------|
| DLinear | 8 | H720 | 8 |
| PatchTST | 8 | H720 | 8 |
| iTransformer | 8 | H720 | 8 |
| **Total** | | | **24** |

**Datasets:** ETTh1, ETTh2, ETTm1, ETTm2, electricity, traffic, weather, exchange

## Resource Requirements

- **GPUs:** 10 × RTX 3080 Ti (12GB each)
- **Duration:** ~2-3 hours (parallel execution)
- **Storage:** ~12GB checkpoints

## Training Command

```bash
cd /home/kosta/projects/FATSC/fatsc_multidata
source /home/kosta/projects/FATSC/.venv/bin/activate

# H720 training with adjusted parameters
python third_party/Time-Series-Library/run.py \
  --model DLinear \
  --data custom \
  --root_path data/tsl/ETT-small/ \
  --data_path ETTh1.csv \
  --features M \
  --seq_len 720 \
  --label_len 360 \
  --pred_len 720 \
  --train_epochs 10 \
  --patience 3 \
  --batch_size 16 \
  --learning_rate 0.0001 \
  --use_gpu 1 \
  --gpu 0 \
  --seed 42
```

## Approval

- [x] HUMAN SIGN-OFF: `SIGN job-005-h720-oracles`
