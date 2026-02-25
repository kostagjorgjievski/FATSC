# Architecture: SafeTime-Atlas

**Status:** Living document — updated as system evolves
**Last Updated:** 2026-02-25

---

## System Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                    SafeTime-Atlas Pipeline                       │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│   Data ──▶ Model ──▶ SAE ──▶ Circuit ──▶ Atlas                  │
│   (input)  (WFM)    (decode) (causal)   (output)                │
│                                                                  │
└─────────────────────────────────────────────────────────────────┘
```

---

## Model Stack

| Role | Model | Purpose |
|------|-------|---------|
| Fast-Start | Gemma 3 4B + Gemma Scope 2 | Validate pipeline without SAE training |
| Primary | Cosmos 4B AR | Target for physical circuit discovery |
| Baseline | Time-MoE 2.4B | Numeric temporal baseline |

---

## Layer Architecture

```
src/
├── data/                 # Data loading and preprocessing
│   ├── datasets.py       # Physion++, RATs40K loaders
│   ├── counterfactuals.py # Clean/corrupted pair generation
│   └── tokenization.py   # Video → tokens
│
├── models/               # Model loading and hooking
│   ├── gemma.py          # Gemma 3 + Gemma Scope 2
│   ├── cosmos.py         # Cosmos 4B
│   └── hooks.py          # Activation caching
│
├── sae/                  # Sparse Autoencoders
│   ├── loader.py         # Load pre-trained SAEs
│   ├── trainer.py        # T-SAE training (future)
│   └── temporal.py       # Temporal contrastive loss
│
├── circuits/             # Circuit discovery
│   ├── patching.py       # Activation patching
│   ├── attribution.py    # Attribution patching (scalable)
│   └── steering.py       # Activation steering
│
├── atlas/                # Atlas generation
│   ├── features.py       # Feature extraction
│   ├── failures.py       # Failure mode detection
│   └── visualize.py      # Dashboard generation
│
└── scripts/              # Entry points
    ├── train_sae.py
    ├── discover_circuits.py
    └── generate_atlas.py
```

---

## Dependency Direction (ENFORCED)

```
data ──▶ models ──▶ sae ──▶ circuits ──▶ atlas
  │         │         │         │         │
  └─────────┴─────────┴─────────┴─────────┘
                    │
                    ▼
              tests/ (mirrors src/)
```

**Rules:**
- Layers depend only on layers to their left
- No circular dependencies
- Cross-cutting concerns (config, utils) enter through explicit interface

---

## Data Flow

```
1. Video Input (Physion++ / RATs40K)
   └─▶ Tokenization (Cosmos Tokenizer)
       └─▶ Model Forward Pass
           └─▶ Activation Caching (hooks)
               └─▶ SAE Encoding (sparse features)
                   └─▶ Circuit Analysis (patching)
                       └─▶ Atlas Generation
```

---

## Hardware Mapping

| Component | Hardware | Purpose |
|-----------|----------|---------|
| Preprocessing | 10x 3080 TI | Video tokenization, activation caching |
| SAE Training | DGX Spark | Large model + SAE in memory |
| Inference | Either | Patching, steering, atlas gen |

---

## Configuration

All configuration via `config/`:

```
config/
├── models.yaml      # Model paths, hyperparameters
├── sae.yaml         # SAE widths, L0 targets
├── data.yaml        # Dataset paths, splits
└── hardware.yaml    # Device assignments
```

---

## Quality Gates

| Gate | Enforcement | Tool |
|------|-------------|------|
| Dependency direction | Structural test | pytest + custom linter |
| Test coverage | >80% | pytest-cov |
| Type hints | Strict | mypy |
| Formatting | Black + isort | pre-commit |
| Doc coverage | Public APIs | pydocstyle |

---

*This architecture will evolve. Update this document when adding new components or changing dependencies.*
