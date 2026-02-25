# ARCHITECTURE.md - System Design

## Overview

FATSC (Forecasting-Aware Time Series Compression) is a codec for compressing time series data while preserving forecasting performance.

## Component Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                        FATSC Pipeline                        │
├─────────────────────────────────────────────────────────────┤
│                                                             │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐             │
│  │ Dataset  │───▶│  Oracle  │───▶│ Teacher  │             │
│  │  Loader  │    │ Training │    │Selection │             │
│  └──────────┘    └──────────┘    └──────────┘             │
│       │                               │                     │
│       ▼                               ▼                     │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐             │
│  │  Input   │───▶│  Codec   │───▶│  Output  │             │
│  │  Series  │    │(Encoder) │    │  Latent  │             │
│  └──────────┘    └──────────┘    └──────────┘             │
│                                       │                     │
│                                       ▼                     │
│  ┌──────────┐    ┌──────────┐    ┌──────────┐             │
│  │ Forecast │◀───│  Codec   │◀───│ Quantize │             │
│  │   Eval   │    │(Decoder) │    │  (fp16)  │             │
│  └──────────┘    └──────────┘    └──────────┘             │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

## Directory Structure

```
FATSC/
├── fatsc_multidata/           # Main experiment workspace
│   ├── scripts/               # Training and evaluation scripts
│   │   ├── 00_fetch_datasets.py
│   │   ├── 01_prepare_data.py
│   │   ├── 02_train_oracles.py
│   │   ├── 03_train_oracles_h96_all.py
│   │   ├── 04_train_codec.py
│   │   ├── 05_select_teacher.py
│   │   ├── 06_eval_cross_oracle.py
│   │   ├── 07_aggregate_results.py
│   │   └── ...
│   ├── runs/                  # Training outputs
│   │   └── results/           # Aggregated results
│   ├── logs/                  # Training logs
│   ├── data/                  # Datasets
│   │   ├── raw/               # Original format
│   │   ├── tsl/               # TSL format
│   │   └── processed/         # Preprocessed
│   ├── src/                   # Source code
│   │   └── utils/             # Utilities
│   ├── third_party/           # External dependencies
│   │   └── Time-Series-Library/  # TSL framework
│   ├── paper/                 # Paper materials
│   ├── figs/                  # Figures
│   └── tables/                # Tables
├── paper_bundle/              # Paper writing bundle
├── tpc_workshop/              # Workshop submission
└── docs/                      # Documentation
    ├── ARCHITECTURE.md
    ├── PROTOCOL.md
    ├── QUALITY.md
    └── PLANS/
```

## Data Flow

```
Raw Data (HF/Local)
       │
       ▼ fetch_datasets.py
TSL Format (data/tsl/)
       │
       ▼ train_oracles.py
Oracle Checkpoints (runs/)
       │
       ▼ select_teacher.py
Teacher Selection (results/teacher_leaderboard.csv)
       │
       ▼ train_codec.py
Codec Checkpoints (runs/)
       │
       ▼ eval_cross_oracle.py
Evaluation Results (results/aggregated_results.csv)
       │
       ▼ make_figures.py, make_tables.py
Paper Assets (figs/, tables/)
```

## Key Dependencies

| Component | Source | Purpose |
|-----------|--------|---------|
| Time-Series-Library | `third_party/` | Oracle models, data loading |
| PyTorch | pip | Deep learning framework |
| Pandas | pip | Data manipulation |
| NumPy | pip | Numerical computing |
| Matplotlib | pip | Visualization |

## Oracle Models

All oracle models come from Time-Series-Library:

| Model | File | Description |
|-------|------|-------------|
| DLinear | `models/DLinear.py` | Decomposition + Linear |
| PatchTST | `models/PatchTST.py` | Patched Transformer |
| iTransformer | `models/iTransformer.py` | Inverted Transformer |
| TimesNet | `models/TimesNet.py` | CNN-based |

## Codec Architecture

```python
class FATSCCodec:
    """
    Encoder: Conv1d → Latent (B, Cz, Lz)
    Decoder: ConvTranspose1d → Reconstruction (B, D, L)
    
    Loss: L = λ * L_task + (1-λ) * L_recon
    - L_task: MSE between oracle predictions on raw vs decoded
    - L_recon: MSE between raw and decoded inputs
    """
    
    def encode(self, x):
        # x: (B, D, L) → z: (B, Cz, Lz)
        pass
    
    def decode(self, z):
        # z: (B, Cz, Lz) → x_hat: (B, D, L)
        pass
    
    def quantize(self, z):
        # fp16 serialization
        pass
```

## Result Schema

```csv
dataset,split,horizon,lookback_len,freq,D,
oracle_name,oracle_seed,oracle_ckpt_path,
teacher_name,teacher_val_mse,
codec_name,codec_seed,codec_ckpt_path,
Cz,ds,quant,lambda,rate_bits,
bytes_payload,bytes_header,bytes_total,
mse_raw,mse_codec,degradation_pct,recon_mse
```

## Configuration Management

All experiments use:
- JSON configs saved to run directories
- seed=42 for reproducibility
- Git versioning for code

## Logging

- Training logs: `logs/<dataset>_<model>_<horizon>.log`
- Aggregated results: `runs/results/oracle_leaderboard.csv`
- Teacher selection: `runs/results/teacher_leaderboard.csv`

---

**Last Updated**: 2026-02-25
