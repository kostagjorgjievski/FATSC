# GPU Job Proposal: Codec Training

**Job ID:** job-006-codec-training
**Created:** 2026-02-25 14:51
**Status:** PENDING APPROVAL

## Summary

Train FATSC codec on H96 horizon for all 8 datasets with selected teachers.

## Scope

| Parameter | Value |
|-----------|-------|
| Datasets | 8 (ETTh1, ETTh2, ETTm1, ETTm2, electricity, traffic, weather, exchange) |
| Rates (Cz) | [2, 4, 8] |
| Lambdas (λ) | [0.0, 0.1, 1.0] |
| **Total configs** | 72 |

## Resource Requirements

- **GPUs:** 1-2 (sequential training per dataset)
- **Duration:** ~4-6 hours
- **Storage:** ~2GB checkpoints

## Command

```bash
cd /home/kosta/projects/FATSC
source .venv/bin/activate

# For each dataset, train 9 configs (3 Cz × 3 λ)
for dataset in ETTh1 ETTh2 ETTm1 ETTm2 electricity traffic weather exchange; do
  for cz in 2 4 8; do
    for lam in 0.0 0.1 1.0; do
      python paper_bundle/ibplan/scripts/train_compressor.py \
        --compressor-type ae \
        --ds 4 \
        --latent-channels $cz \
        --oracle DLinear \
        --seq-len 96 \
        --label-len 48 \
        --pred-len 96 \
        --data-source local_tsl \
        --gpu 0
    done
  done
done
```

## Expected Output

- 72 checkpoint directories in `checkpoints/`
- Training logs in `logs/`
- Results summary in `results/codec_summary.csv`

## Dependencies

- ✅ H96 teachers selected
- ✅ Codec training integration fixed
- ✅ GPU available

## Approval

- [ ] HUMAN SIGN-OFF: `SIGN job-006-codec-training`
