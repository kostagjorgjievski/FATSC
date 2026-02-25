# Phase 0: Foundation

**Status:** In Progress
**Duration:** Week 1
**Goal:** Validate SAE loading and basic patching pipeline

---

## Context

We're building a "Glass Box" interpretability framework for World Foundation Models. Before tackling Cosmos, we validate the pipeline on Gemma 3 4B with pre-trained Gemma Scope 2 SAEs.

---

## Tasks

- [ ] Set up DGX Spark environment (CUDA, PyTorch)
- [ ] Install SAELens, TransformerLens, dependencies
- [ ] Download Gemma 3 4B + Gemma Scope 2 SAEs
- [ ] Load SAE and run basic inference
- [ ] Implement activation caching hooks
- [ ] Run single activation patch experiment

---

## Definition of Done

| Criterion | Verification |
|-----------|--------------|
| Environment ready | `python -c "import torch; print(torch.cuda.is_available())"` returns True |
| Gemma 3 4B loaded | Inference produces coherent text |
| Gemma Scope 2 SAE loaded | `sae.encode(activations)` returns sparse tensor (L0 ≈ 71) |
| Hooks working | Cached activations match expected shape |
| Patching works | Single activation swap changes output logits |

---

## Hardware

- Primary: DGX Spark (if available)
- Fallback: 3080 TI cluster (sp-1)

---

## Known Risks

| Risk | Mitigation |
|------|------------|
| DGX Spark unavailable | Use 3080 cluster, smaller batch sizes |
| Gemma Scope 2 not on Gemma 3 | Fall back to Gemma 2 9B + Gemma Scope |
| Memory issues | Use 4-bit quantization for base model |

---

## Next Phase

Phase 1 (Data Pipeline) begins when Phase 0 Definition of Done is met.

Do NOT read ahead. Focus on Phase 0 only.
