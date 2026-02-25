# AGENTS.md - FATSC Project

Agent-first repository for multi-dataset cross-oracle codec research.

## Quick Start

```bash
cd /home/kosta/projects/FATSC
source .venv/bin/activate
```

## Repository Structure

```
FATSC/
├── AGENTS.md              # This file - entry point
├── docs/                  # System of record
│   ├── ARCHITECTURE.md    # System design, package layering
│   ├── PROTOCOL.md        # Locked experimental protocol
│   ├── QUALITY.md         # Domain grading, gap tracking
│   ├── BELIEFS.md         # Core operating principles
│   └── PLANS/             # Execution plans with progress
├── fatsc_multidata/       # Main experiment code
│   ├── scripts/           # Training and eval scripts
│   ├── runs/              # Training outputs
│   ├── logs/              # Training logs
│   └── data/              # Datasets (tsl format)
├── paper_bundle/          # Paper writing artifacts
└── tpc_workshop/          # Workshop submission materials
```

## Key Documents

| Document | Purpose | Read When |
|----------|---------|-----------|
| `docs/PROTOCOL.md` | Locked experimental protocol | Before any training |
| `docs/ARCHITECTURE.md` | System design, data flow | Before modifying code |
| `docs/QUALITY.md` | Current status, gaps | Before planning work |
| `docs/BELIEFS.md` | Operating principles | Onboarding |

## Active Plans

| Plan | Status | Location |
|------|--------|----------|
| Oracle Training H96 | ✅ Complete | `docs/PLANS/001-oracle-training.md` |
| Oracle Training H720 | 🔄 In Progress | `docs/PLANS/002-h720-training.md` |
| Codec Training | ⏳ Pending | `docs/PLANS/003-codec-training.md` |
| Cross-Horizon Eval | ⏳ Pending | `docs/PLANS/004-cross-horizon-eval.md` |

## Experimental Protocol (Summary)

1. **Oracles**: Train DLinear, PatchTST, iTransformer at H96, H720
2. **Teacher Selection**: Pick T* = argmin val MSE per dataset
3. **Codec Training**: Train FATSC with L = λL_task + (1-λ)L_recon
4. **Evaluation**: Cross-oracle, cross-horizon, rate-distortion curves

**Full protocol**: `docs/PROTOCOL.md`

## Data Locations

| Dataset | Path | Dimensions |
|---------|------|------------|
| ETTh1/2 | `fatsc_multidata/data/tsl/ETT-small/` | 7 |
| ETTm1/2 | `fatsc_multidata/data/tsl/ETT-small/` | 7 |
| Electricity | `fatsc_multidata/data/tsl/ECL/` | 321 |
| Traffic | `fatsc_multidata/data/tsl/Traffic/` | 862 |
| Weather | `fatsc_multidata/data/tsl/weather/` | 21 |
| Exchange | `fatsc_multidata/data/tsl/Exchange/` | 8 |

## Current Status

- **H96 Oracles**: 22/24 complete (TimesNet OOM, ILI data bug)
- **H720 Oracles**: Training in progress (ETA: ~13:00)
- **Codec**: Not started
- **Paper**: Workshop deadline TBD

## Quality Gates

- All changes go through Ralph Loop review
- GPU jobs require human sign-off
- Results must be reproducible (seed=42)
- Logs and checkpoints must be saved

## Mechanical Enforcement

- `scripts/validate_docs.py` - Check doc freshness
- `scripts/validate_protocol.py` - Check protocol compliance
- CI runs on every push (if configured)

## Constraints

- **No manual code**: All code written by agents
- **Repo-local knowledge**: No external docs, no Slack-only decisions
- **Versioned plans**: All execution plans checked into repo
- **Progressive disclosure**: Start here, drill down as needed
