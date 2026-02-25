# PROTOCOL.md - Locked Experimental Protocol

**Status**: LOCKED - Do not modify without explicit approval

This protocol defines the exact experimental methodology for the FATSC paper. All experiments must follow this protocol precisely.

## 1. Scientific Claim

**Core Claim (Safe, Strong)**:
A codec trained once on a single teacher at H96 preserves forecasting performance across:
- Cross-oracle: Multiple forecasting models not used as teachers
- Cross-horizon: Longer horizons (192, 336, 720) without retraining
- Cross-dataset: Within family (ETT variants) or per-dataset
- Rate-aware: Rate-distortion curves with knee regime analysis

**What We Do NOT Claim**:
- "No forecasting information is lost" (absolute sense)
- Use "near zero degradation" or "no measurable degradation at X bits" with confidence intervals

## 2. Datasets

### Required Datasets (10)

| Dataset | Domain | Dimensions | Frequency | Path |
|---------|--------|------------|-----------|------|
| ETTh1 | Electricity | 7 | Hourly | `data/tsl/ETT-small/ETTh1.csv` |
| ETTh2 | Electricity | 7 | Hourly | `data/tsl/ETT-small/ETTh2.csv` |
| ETTm1 | Electricity | 7 | 15min | `data/tsl/ETT-small/ETTm1.csv` |
| ETTm2 | Electricity | 7 | 15min | `data/tsl/ETT-small/ETTm2.csv` |
| Electricity | Power | 321 | Hourly | `data/tsl/ECL/ECL.csv` |
| Traffic | Transport | 862 | Hourly | `data/tsl/Traffic/Traffic.csv` |
| Weather | Meteorology | 21 | Hourly | `data/tsl/weather/weather.csv` |
| Exchange | Finance | 8 | Daily | `data/tsl/Exchange/Exchange.csv` |
| ILI | Health | 7 | Weekly | `data/tsl/ILI/ILI.csv` |
| Solar | Energy | 137 | 10min | TBD |

### Dataset Rules
- Standard splits, no leakage
- Always report: input dimension D, frequency, normalization method
- Use TSL data loader format

## 3. Horizons

| Horizon | Purpose |
|---------|---------|
| H96 | Codec training, teacher selection |
| H192 | Zero-shot evaluation |
| H336 | Zero-shot evaluation |
| H720 | Zero-shot evaluation (extreme) |

**Rule**: Codec training is ALWAYS at H96. Everything else is zero-shot evaluation.

## 4. Oracles

### Minimum Oracle Set

| Model | Type | Status |
|-------|------|--------|
| DLinear | Linear | ✅ Implemented |
| PatchTST | Transformer | ✅ Implemented |
| iTransformer | Transformer | ✅ Implemented |
| TimesNet | CNN | ⚠️ OOM issues |

### Oracle Training Config

```python
{
    "seq_len": 96,  # or 720 for H720
    "label_len": 48,  # or 360 for H720
    "pred_len": 96,  # or 720 for H720
    "train_epochs": 10,
    "patience": 3,
    "batch_size": 16,  # reduced for large dims
    "learning_rate": 0.0001,
    "seed": 42
}
```

### Cross-Oracle Requirement
Non-teacher oracles must be trained normally and evaluated on decoded reconstructions.

## 5. Teacher Selection

For each dataset d:

1. Train all candidate oracles on H96
2. Select teacher T* = argmin validation MSE on H96
3. Record:
   - `teacher_name`
   - `teacher_val_mse`
   - `teacher_test_mse`

This selection step is part of the paper story.

## 6. Codec Training

### Loss Function

```
L = λ L_task + (1 - λ) L_recon
```

### Hyperparameters

| Parameter | Values |
|-----------|--------|
| λ (lambda) | {0.0, 0.1, 1.0} |
| Cz (latent channels) | {2, 4, 8} |
| ds (downsampling) | 4 |
| quantization | fp16 |

### Training Config

```python
{
    "epochs": 50,
    "batch_size": 16,
    "learning_rate": 1e-3,
    "seed": 42
}
```

## 7. Evaluation Protocol

### Cross-Oracle Evaluation
1. Load oracle O (not used as teacher)
2. Load test data (raw and codec-decoded)
3. Compute MSE on both
4. Calculate degradation percentage

### Cross-Horizon Evaluation
1. Load codec trained on H96
2. Load oracle trained on H{192,336,720}
3. Evaluate on H{192,336,720} inputs
4. Compare to raw performance

### Rate-Distortion Curves
- Vary Cz ∈ {2, 4, 8}
- Measure MSE degradation
- Plot rate vs distortion
- Identify knee regime

## 8. Output Requirements

### Required Files Per Experiment

```
runs/<timestamp>_<dataset>_h<horizon>_<model>_seed42/
├── checkpoint.pth
├── config.json
├── metrics.json
└── results.csv
```

### Required Metrics

| Metric | Description |
|--------|-------------|
| mse | Mean Squared Error |
| mae | Mean Absolute Error |
| rate_bits | Compression rate |
| degradation_pct | % degradation vs raw |

## 9. Reproducibility

- Always use `seed=42`
- Save all configs as JSON
- Log all training commands
- Version all code with git

## 10. Validation Checklist

Before running any experiment:

- [ ] Dataset exists at correct path
- [ ] Horizon matches protocol (H96 for training)
- [ ] Seed is set to 42
- [ ] Config will be saved
- [ ] GPU is available

---

**Last Updated**: 2026-02-25
**Approved By**: Human
**Status**: LOCKED
