# SafeTime-Atlas: Specification Document

**Project:** Temporal Circuit Discovery for Physical AI Safety
**Version:** 1.1
**Created:** 2026-02-25
**Updated:** 2026-02-25
**Status:** Draft — Awaiting Approval
**Change Log:** v1.1 — Prioritize Gemma 3 4B over Gemma 2 for fast-start path (Gemma Scope 2 has better coverage)

---

## Executive Summary

**Problem:** World Foundation Models (WFMs) like NVIDIA Cosmos power the next generation of physical AI — autonomous vehicles, robots, and embodied agents. These models contain an "internal physics engine" that remains a black box. We cannot verify whether they understand physical laws (gravity, collision, object permanence) or merely mimic visual patterns.

**Solution:** Build a "Glass Box" interpretability framework that:
1. Decomposes WFM activations into interpretable physical features using Sparse Autoencoders
2. Maps causal circuits for physical reasoning via activation patching
3. Produces the **SafeTime-Atlas** — a structured visualization of failure modes

**Impact:** Enable pre-deployment auditing of autonomous systems, catching physical reasoning failures before they manifest in the real world.

---

## Problem Statement

### Context

The transition from language models to world models represents a fundamental shift in AI capabilities:

| Era | Model Type | What It Predicts | Safety Concern |
|-----|------------|------------------|----------------|
| 2017-2022 | Language Models | Next token | Toxicity, hallucination |
| 2023-2025 | Multimodal Models | Next token + image | Cross-modal errors |
| 2025+ | World Foundation Models | Next physical state | Physical reasoning failures |

World Foundation Models (WFMs) generate video sequences that simulate physical reality. They are the cognitive backbone of:
- Autonomous vehicles (NVIDIA Drive)
- Humanoid robots (Boston Dynamics, Figure)
- Industrial automation (factory robots)

### The Black Box Problem

Current WFMs are deployed with **zero visibility** into their physical reasoning:

- Does the model understand **object permanence** (objects exist when occluded)?
- Can it infer **latent properties** (mass, friction, elasticity) from visual cues?
- Does it maintain **temporal consistency** across long horizons?

We currently rely on behavioral testing (show inputs, check outputs) which cannot distinguish between:
1. **Robust understanding:** Model has internalized physics
2. **Clever mimicry:** Model has memorized visual patterns
3. **Fragile heuristics:** Model works on common cases, fails on edge cases

### Why This Matters

**Safety-critical scenarios where physical reasoning failures are catastrophic:**

| Scenario | Failure Mode | Consequence |
|----------|--------------|-------------|
| Autonomous vehicle | Doesn't predict occluded pedestrian motion | Collision |
| Industrial robot | Misestimates object mass | Dropped load, injury |
| Home robot | No object permanence for dangerous items | Child access to hazards |

**Current state:** No tools exist to audit these failure modes before deployment.

---

## Goals & Success Criteria

### Primary Goals

1. **Feature Discovery:** Identify sparse, interpretable features in WFMs that correspond to physical concepts
2. **Circuit Mapping:** Establish causal relationships between features and model behavior
3. **Failure Mode Atlas:** Document breaking points where physical reasoning fails
4. **Open Framework:** Release reproducible pipeline for community use

### Success Criteria (Definition of Done)

#### Tier 1: Minimum Viable Product (MVP)

| Criterion | Metric | Target |
|-----------|--------|--------|
| SAE Training | L0 sparsity | 50-100 active features per token |
| SAE Training | Reconstruction loss | L2 < 0.1 relative to activation norm |
| Feature Interpretability | Human eval | >70% agreement on feature meaning |
| Circuit Discovery | Causal effect size | >10% logit difference on patch |
| Object Permanence Circuit | Success rate | Identified in ≥1 layer |
| Documentation | Reproducibility | Third party can replicate in <4 hours |

#### Tier 2: Full Research Output

| Criterion | Metric | Target |
|-----------|--------|--------|
| Multi-model Coverage | Models analyzed | ≥2 (Gemma 3, Cosmos) |
| Feature Coverage | Physical concepts | ≥5 (mass, collision, occlusion, momentum, friction) |
| Benchmark Performance | Physion++ accuracy correlation | r > 0.5 with model errors |
| Temporal Stability | Cross-frame feature consistency | >80% same feature active |
| Atlas Completeness | Failure modes documented | ≥20 unique failure patterns |
| Publication | Paper submitted | arXiv preprint + conference submission |

#### Tier 3: Production Ready

| Criterion | Metric | Target |
|-----------|--------|--------|
| Inference Speed | Real-time auditing | <100ms per frame |
| Coverage | Layers analyzed | All layers of target model |
| Automation | End-to-end pipeline | Single command from video to atlas |
| Integration | External tools | Neuronpedia, SAELens compatible |

---

## Technical Architecture

### System Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                        SAFEtime-Atlas Pipeline                       │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐          │
│  │   Phase 1    │    │   Phase 2    │    │   Phase 3    │          │
│  │  Data & Prep │───▶│  SAE Train   │───▶│   Circuit    │          │
│  └──────────────┘    └──────────────┘    └──────────────┘          │
│         │                   │                   │                   │
│         ▼                   ▼                   ▼                   │
│  ┌──────────────┐    ┌──────────────┐    ┌──────────────┐          │
│  │ Physion++    │    │ T-SAE        │    │ Attribution  │          │
│  │ RATs40K      │    │ JumpReLU     │    │ Patching     │          │
│  │ Counterfactual│   │ Matryoshka   │    │ Steering     │          │
│  └──────────────┘    └──────────────┘    └──────────────┘          │
│                                                                      │
│                          ┌──────────────┐                           │
│                          │   Phase 4    │                           │
│                          │   Atlas Gen  │                           │
│                          └──────────────┘                           │
│                                   │                                  │
│                                   ▼                                  │
│                          ┌──────────────┐                           │
│                          │ SafeTime     │                           │
│                          │ Atlas        │                           │
│                          └──────────────┘                           │
└─────────────────────────────────────────────────────────────────────┘
```

### Hardware Architecture

| Component | Hardware | Role | Memory Req |
|-----------|----------|------|------------|
| Preprocessing Cluster | 10x NVIDIA 3080 TI | Video tokenization, activation caching | 12GB per GPU |
| Dictionary Engine | 1x DGX Spark (GB10) | SAE training, inference | 128GB unified |
| Storage | Local NVMe | Activation buffers | 2TB+ |

### Model Stack

```
┌─────────────────────────────────────────────────────────────────┐
│                     Model Selection                              │
├───────────────────┬───────────────────┬─────────────────────────┤
│   Fast Start      │   Primary Target  │   Baseline              │
│   Gemma 3 4B      │   Cosmos 4B AR    │   Time-MoE 2.4B         │
│   + Gemma Scope 2 │   (Open License)  │   (MoE interpretability)│
│   (Matryoshka)    │                   │                         │
└───────────────────┴───────────────────┴─────────────────────────┘
```

**Rationale for Gemma 3 4B Fast-Start:**
- Gemma Scope 2 provides comprehensive SAEs and transcoders for Gemma 3 family
- Every layer covered with pre-trained checkpoints
- Matryoshka training reduces feature absorption (more stable features)
- Direct path to patching experiments without SAE training delay

### Software Stack

| Layer | Technology | Purpose |
|-------|------------|---------|
| Model Loading | HuggingFace Transformers | Base model access |
| Hooking | TransformerLens / Prisma | Activation interception |
| SAE Training | SAELens | Dictionary learning |
| SAE Loading | SAELens / Gemma Scope 2 | Pre-trained SAEs (Matryoshka) |
| Causal Intervention | Custom (attribution patching) | Circuit discovery |
| Visualization | Neuronpedia / SAE-Vis | Feature dashboards |
| Experiment Tracking | Weights & Biases | Metrics logging |

---

## Phase Breakdown

### Phase 0: Foundation (Week 1)

**Goal:** Establish infrastructure and validate fast-start path

#### Tasks

- [ ] Set up DGX Spark environment (CUDA, JAX/PyTorch)
- [ ] Install SAELens, TransformerLens, dependencies
- [ ] Download Gemma 3 4B and Gemma Scope 2 SAEs
- [ ] Validate SAE loading and basic inference
- [ ] Create project repository structure

#### Definition of Done

| Deliverable | Verification |
|-------------|--------------|
| DGX Spark ready | `nvidia-smi` shows 128GB, PyTorch CUDA works |
| Gemma 3 4B loaded | Inference produces coherent text |
| Gemma Scope 2 SAE loaded | `sae.encode(activations)` returns sparse tensor |
| Basic patching works | Single activation swap changes output |
| Repo initialized | Git push succeeds |

#### Hardware

- Primary: DGX Spark
- Secondary: 3080 TI cluster (for parallel experiments)

---

### Phase 1: Data Pipeline (Week 2-3)

**Goal:** Build activation caching and counterfactual generation infrastructure

#### Tasks

- [ ] Download Physion++ dataset
- [ ] Download RATs40K dataset
- [ ] Build video tokenization pipeline (Cosmos Tokenizer)
- [ ] Implement activation caching hooks
- [ ] Create counterfactual generation pipeline (SDEdit)
- [ ] Design clean/corrupted pair protocol for object permanence

#### Data Sources

| Dataset | Size | Purpose | Access |
|---------|------|---------|--------|
| Physion++ | ~1.2K core + extended | Physical property inference | Open download |
| RATs40K | ~40K samples | Anomaly reasoning | Open download |
| Custom counterfactuals | Generated | Clean/corrupted pairs | SDEdit generation |

#### Activation Caching Protocol

```python
# Target layers for caching
CACHE_LAYERS = {
    "post_attention": "residual_stream",  # Integrated state
    "mlp_output": "mlp_out",              # Non-linear transforms
    "attention_out": "attn_out"           # Token relationships
}

# Caching dimensions per frame
# Cosmos 4B: d_model = 2560
# Batch of 32 videos × 16 frames × 2560 dim ≈ 3.2M floats per layer
# SAE width 131K: 32 × 16 × 131K ≈ 67M floats (sparse, ~1% active)
```

#### Definition of Done

| Deliverable | Verification |
|-------------|--------------|
| Physion++ downloaded | All scenarios loadable |
| RATs40K downloaded | All modalities parseable |
| Tokenization pipeline | Video → tokens in <5s |
| Activation caching | HookedTransformer caches all target layers |
| Counterfactual pairs | Clean/corrupted differ only in target variable |
| Storage organized | `/data/{physion,rats,counterfactuals}/` structured |

---

### Phase 2: Temporal SAE Training (Week 4-6)

**Goal:** Train Temporal Sparse Autoencoders on Cosmos 4B

#### Architecture: T-SAE

Standard SAE extended with temporal contrastive loss:

```python
class TemporalSAE(nn.Module):
    def __init__(self, d_model, n_features, temporal_weight=0.1):
        self.encoder = JumpReLU(d_model, n_features)
        self.decoder = nn.Linear(n_features, d_model, bias=False)
        self.temporal_weight = temporal_weight

    def forward(self, x_t, x_t_plus_1):
        # Standard SAE loss
        f_t = self.encoder(x_t)
        f_t_plus_1 = self.encoder(x_t_plus_1)
        x_hat_t = self.decoder(f_t)

        reconstruction_loss = (x_t - x_hat_t).pow(2).mean()
        sparsity_loss = f_t.abs().mean()  # L1

        # Temporal contrastive loss
        # Encourage same features to fire on adjacent frames
        # for stable physical properties (mass, friction)
        temporal_loss = (f_t - f_t_plus_1).pow(2).mean()

        return reconstruction_loss + 0.01 * sparsity_loss + self.temporal_weight * temporal_loss
```

#### Training Configuration

| Parameter | Value | Rationale |
|-----------|-------|-----------|
| SAE Width | 131K (2^17) | Balance resolution vs compute |
| L0 Target | ~71 | Match Gemma Scope defaults |
| Temporal Weight | 0.1 | Encourage stability without collapse |
| Learning Rate | 1e-4 | Conservative for stability |
| Batch Size | 32 videos | Memory-limited |
| Training Steps | 100K | ~2 days on DGX Spark |

#### Target Layers

Start with single layer, expand based on results:

1. **Layer 12** (middle) — Balanced high/low-level features
2. **Layer 20** (late-middle) — More abstract concepts
3. **Layer 5** (early) — Low-level visual features

#### Definition of Done

| Deliverable | Verification |
|-------------|--------------|
| T-SAE trained on layer 12 | Loss converged, L0 ≈ 71 |
| Reconstruction quality | L2 < 0.1 relative norm |
| Temporal stability | >80% same feature active on adjacent frames |
| Feature interpretability | Manual inspection shows physical concepts |
| Checkpoints saved | Full training history in W&B |

---

### Phase 3: Circuit Discovery (Week 7-9)

**Goal:** Map causal circuits for physical reasoning

#### Primary Target: Object Permanence Circuit

**Hypothesis:** Specific SAE features fire when the model tracks an occluded object. Patching these features from clean → corrupted runs should restore correct predictions.

**Protocol:**

1. **Generate clean/corrupted pairs:**
   - Clean: Object moves behind screen, continues existing
   - Corrupted: Object removed while behind screen

2. **Identify candidate features:**
   - Features that activate in clean but not corrupted
   - Features with high temporal stability

3. **Causal intervention:**
   - Patch candidate features from clean → corrupted
   - Measure effect on model prediction

4. **Verify necessity and sufficiency:**
   - Necessity: Remove feature → prediction fails
   - Sufficiency: Add feature → prediction succeeds

#### Intervention Methods

| Method | Cost | Scalability | Use Case |
|--------|------|-------------|----------|
| Iterative Patching | O(n) | Low | Small models |
| Attribution Patching | O(1) | High | Large models |
| Activation Steering | O(1) | High | Behavior control |

#### Attribution Patching (Scalable)

```python
def attribution_patch(clean_run, corrupted_run, metric_fn):
    """
    Linear approximation of causal effect.

    metric_fn: Function that scores model behavior
               (e.g., "object exists" probability)
    """
    # Compute gradients w.r.t. metric
    clean_grad = torch.autograd.grad(
        metric_fn(clean_run),
        clean_run.activations
    )

    # Approximate effect of patching
    delta_activations = clean_run.activations - corrupted_run.activations
    estimated_effect = (delta_activations * clean_grad).sum()

    return estimated_effect
```

#### Additional Circuits

After object permanence, investigate:

| Circuit | Clean/Corrupted Protocol | Expected Features |
|---------|--------------------------|-------------------|
| Collision Prediction | Approaching vs. missing objects | Momentum, contact |
| Mass Inference | Heavy vs. light objects | Acceleration, deformation |
| Friction Estimation | High vs. low friction surfaces | Sliding speed, stopping |
| Elasticity | Bouncy vs. rigid objects | Rebound height |

#### Definition of Done

| Deliverable | Verification |
|-------------|--------------|
| Object permanence circuit identified | ≥1 feature with >10% causal effect |
| Circuit verified (necessity) | Ablation drops performance |
| Circuit verified (sufficiency) | Patching restores performance |
| Additional circuits attempted | ≥2 other physical concepts |
| Results reproducible | Same circuit found in 3 random seeds |

---

### Phase 4: SafeTime-Atlas Generation (Week 10-12)

**Goal:** Produce structured visualization of physical failure modes

#### Atlas Structure

```
SafeTime-Atlas/
├── circuits/
│   ├── object_permanence/
│   │   ├── features.json        # Feature IDs and interpretations
│   │   ├── causal_graph.svg     # Circuit diagram
│   │   └── examples/            # Video clips showing feature activation
│   ├── collision_prediction/
│   ├── mass_inference/
│   └── ...
├── failure_modes/
│   ├── mode_001_low_light/
│   │   ├── description.md       # When does this failure occur?
│   │   ├── affected_circuits.json
│   │   ├── severity_score.txt   # 1-10 scale
│   │   └── examples/
│   ├── mode_002_fast_motion/
│   └── ...
├── benchmarks/
│   ├── physion_results.json     # Correlation with model errors
│   ├── rats_results.json
│   └── summary.md
└── interactive/
    └── neuronpedia_export/      # Loadable into Neuronpedia
```

#### Failure Mode Taxonomy

| Category | Example | Severity |
|----------|---------|----------|
| **Perceptual** | Low light, occlusion, motion blur | Medium |
| **Conceptual** | Novel object shapes, unusual physics | High |
| **Temporal** | Long horizons, delayed effects | High |
| **Compositional** | Multiple interacting objects | Critical |

#### Visualization Components

1. **Feature Dashboard:** Per-feature activation patterns across scenarios
2. **Circuit Diagram:** How features connect to model outputs
3. **Failure Map:** 2D embedding of failure modes
4. **Interactive Explorer:** Click to see video examples

#### Definition of Done

| Deliverable | Verification |
|-------------|--------------|
| Atlas structure complete | All directories populated |
| ≥20 failure modes documented | Each has description, severity, examples |
| Benchmark correlations computed | r > 0.5 with Physion++ errors |
| Interactive demo works | Loads in Neuronpedia |
| Documentation complete | README explains all components |

---

## Dependencies & Prerequisites

### Hardware Dependencies

| Resource | Required | Available | Gap |
|----------|----------|-----------|-----|
| DGX Spark | 1 unit | TBD | Verify availability |
| 3080 TI Cluster | 10 GPUs | ✅ sp-1 | None |
| Storage | 2TB NVMe | TBD | Verify capacity |
| Network | High bandwidth | TBD | For large model downloads |

### Software Dependencies

| Package | Version | Purpose |
|---------|---------|---------|
| Python | 3.10+ | Runtime |
| PyTorch | 2.0+ | Deep learning |
| JAX | 0.4+ | Alternative DL (Gemma native) |
| Transformers | 4.35+ | Model loading |
| SAELens | Latest | SAE training/loading |
| TransformerLens | Latest | Activation hooks |
| Weights & Biases | Latest | Experiment tracking |

### Data Dependencies

| Dataset | Size | Access | Download Time |
|---------|------|--------|---------------|
| Physion++ | ~50GB | Open | ~2 hours |
| RATs40K | ~20GB | Open | ~1 hour |
| Cosmos 4B | ~8GB | HuggingFace | ~30 min |
| Gemma 2 2B | ~5GB | HuggingFace | ~20 min |
| Gemma Scope SAEs | ~10GB | HuggingFace | ~30 min |

### Knowledge Dependencies

| Skill | Required Level | Team Coverage |
|-------|----------------|---------------|
| Mechanistic interpretability | Expert | Research lead |
| SAE training | Strong | Primary researcher |
| Video models | Moderate | Available |
| Causal intervention | Strong | Primary researcher |
| PyTorch/JAX | Expert | All contributors |

---

## Risk Assessment

### Technical Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| SAE training unstable | Medium | High | Start with Gemma Scope, validate on small scale |
| Temporal loss collapses features | Medium | Medium | Gradual warmup, ablation studies |
| Causal effects too small | Medium | High | Increase intervention magnitude, ensemble features |
| Cosmos not amenable to patching | Low | Critical | Fallback to Gemma 2 + text experiments |
| Hardware failure (DGX Spark) | Low | Critical | Backup on 3080 cluster (slower) |

### Project Risks

| Risk | Probability | Impact | Mitigation |
|------|-------------|--------|------------|
| Scope creep | High | Medium | Strict phase gates, defer Tier 2/3 |
| Dataset access issues | Low | Medium | Mirror datasets locally |
| Reproducibility failures | Medium | Medium | Version all code, log all seeds |
| Publication rejection | Medium | Low | Target workshop first, iterate |

### Contingency Plans

**If DGX Spark unavailable:**
- Train SAEs on 3080 cluster with gradient checkpointing
- Use smaller SAE widths (16K instead of 131K)
- Extend timeline by 2-3 weeks

**If Cosmos SAE training fails:**
- Complete project on Gemma 2 with text-based physics experiments
- Publish methodology as "proof of concept"
- Frame as foundation for future WFM work

**If causal effects are negligible:**
- Investigate alternative metrics (attention patterns, layer norms)
- Focus on feature discovery rather than circuit mapping
- Document negative results for community benefit

---

## Timeline

### Gantt Overview

```
Week:  1  2  3  4  5  6  7  8  9  10 11 12
       │  │  │  │  │  │  │  │  │  │  │  │
P0:    ████
P1:        ████████
P2:                ████████████
P3:                            ████████████
P4:                                    ████████████
```

### Milestones

| Week | Milestone | Deliverable |
|------|-----------|-------------|
| 1 | Foundation Complete | DGX Spark ready, Gemma Scope loaded |
| 3 | Data Pipeline Ready | All datasets cached, counterfactuals generated |
| 6 | T-SAE Trained | Layer 12 SAE with temporal stability |
| 9 | Circuits Discovered | Object permanence circuit documented |
| 12 | Atlas Published | Full SafeTime-Atlas released |

### Checkpoints

Each phase ends with a **checkpoint review:**

1. **Demo:** Show working system to stakeholders
2. **Metrics:** Verify Definition of Done criteria
3. **Decision:** Proceed / Iterate / Pivot

---

## Resources & References

### Key Papers

1. **Gemma Scope** (Lieberum et al., 2024) — SAE methodology
2. **Towards Transparent AI** (Anthropic) — Mechanistic interpretability
3. **Physion** (Bear et al.) — Physical reasoning benchmarks
4. **Activation Patching** (Wang et al.) — Causal intervention methods

### Repositories

- [google/gemma-scope](https://huggingface.co/google/gemma-scope) — Pre-trained SAEs
- [decoderesearch/SAELens](https://github.com/decoderesearch/SAELens) — SAE training
- [TransformerLensOrg/TransformerLens](https://github.com/TransformerLensOrg/TransformerLens) — Hooked models

### Community

- [Open Source Mechanistic Interpretability Slack](https://join.slack.com/t/opensourcemechanistic/)
- [Neuronpedia](https://neuronpedia.org/) — Feature explorer

---

## Approval

This specification requires sign-off before implementation begins.

| Role | Name | Status | Date |
|------|------|--------|------|
| Research Lead | | ⏳ Pending | |
| Technical Reviewer | | ⏳ Pending | |
| Stakeholder | | ⏳ Pending | |

**Sign-off command:** `SIGN safetime-atlas-phase-0`

---

*Document version 1.0 — 2026-02-25*
