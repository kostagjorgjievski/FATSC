# Gemma Scope 2 Survey

**Purpose:** Document available SAE infrastructure for SafeTime-Atlas entry point
**Date:** 2026-02-25
**Status:** Research Complete

---

## Executive Summary

Gemma Scope provides a comprehensive, open suite of **JumpReLU Sparse Autoencoders** trained on all layers of Gemma 2 models (2B, 9B, 27B). This is our recommended **fast-start path** for SafeTime-Atlas because:

1. Pre-trained SAEs eliminate weeks of SAE training
2. Full coverage of all layers and sub-layers (attention, MLP, residual)
3. Multiple expansion factors (16K to 1M features)
4. Interactive Neuronpedia demo for feature exploration
5. SAELens integration for programmatic access

**Important Limitation:** Gemma Scope is designed for **text-only Gemma 2 models**, not video/world foundation models. For temporal/physical AI interpretability, we will need to adapt techniques or train custom SAEs on Cosmos.

---

## Available Checkpoints

### Model Coverage Matrix

| Base Model | Parameters | Layers | SAE Widths Available | Sites |
|------------|------------|--------|---------------------|-------|
| Gemma 2 PT | 2.6B | 26 | 16K, 32K, 65K, 131K, 262K, 524K, 1M | res, mlp, att, transcoder |
| Gemma 2 PT | 9B | 42 | 16K, 32K, 65K, 131K, 262K, 524K, 1M | res, mlp, att |
| Gemma 2 PT | 27B | 46 | 131K (select layers) | res |
| Gemma 2 IT | 9B | 42 | 16K, 131K | res |

### Site Definitions

| Site | Description | Use Case |
|------|-------------|----------|
| **res** | Residual stream (post-attention) | Integrated physical state |
| **mlp** | MLP output | Non-linear causal transformations |
| **att** | Attention output | Token-to-token relationships |
| **transcoder** | Transcoder weights | Cross-layer feature tracking |

### Hugging Face Repositories

```
# 2B Model
https://huggingface.co/google/gemma-scope-2b-pt-res
https://huggingface.co/google/gemma-scope-2b-pt-mlp
https://huggingface.co/google/gemma-scope-2b-pt-att
https://huggingface.co/google/gemma-scope-2b-pt-transcoders

# 9B Model
https://huggingface.co/google/gemma-scope-9b-pt-res
https://huggingface.co/google/gemma-scope-9b-pt-mlp
https://huggingface.co/google/gemma-scope-9b-pt-att

# 27B Model (limited)
https://huggingface.co/google/gemma-scope-27b-pt-res

# Instruction-Tuned
https://huggingface.co/google/gemma-scope-9b-it-res
```

---

## SAE Architecture: JumpReLU

Gemma Scope uses **JumpReLU SAEs** (not standard ReLU), which provide:

- **Thresholded activation**: Features only fire when above threshold, reducing noise
- **L0 sparsity penalty**: Direct control over active features per token
- **Reduced feature absorption**: Better disentanglement than standard SAEs

### Loss Function

```
L = ||x - x̂||²₂ + λ ||f(x)||₀
```

Where JumpReLU activation:
```
f(x) = x if x > θ, else 0
```

### Recommended Configurations

| Use Case | Width | L0 Target | Layers |
|----------|-------|-----------|--------|
| Fast exploration | 16K | ~71 | Middle (layer 12/20) |
| Detailed analysis | 131K | ~71 | All |
| Maximum resolution | 1M | ~71 | Select (5, 12, 19) |

The Neuronpedia demo uses: `gemma-scope-2b-pt-res/layer_20/width_16k/average_l0_71`

---

## Loading & API

### Method 1: SAELens (Recommended)

```python
from sae_lens import SAE

# Load pre-trained SAE
sae, cfg_dict, sparsity = SAE.from_pretrained(
    release="gemma-scope-2b-pt-res",
    sae_id="layer_20/width_16k/average_l0_71",
    device="cuda"
)

# Encode activations to sparse features
features = sae.encode(activations)  # shape: [batch, seq, num_features]

# Decode back to activation space
reconstructed = sae.decode(features)
```

### Method 2: Direct HuggingFace

```python
from huggingface_hub import hf_hub_download
import torch

# Download weights
path = hf_hub_download(
    repo_id="google/gemma-scope-2b-pt-res",
    filename="layer_20/width_16k/average_l0_71/params.npz"
)

# Load manually
weights = torch.load(path)
```

### Method 3: TransformerLens Integration

```python
from transformer_lens import HookedTransformer
from sae_lens import HookedSAETransformer

# Load model with SAE hooks
model = HookedSAETransformer.from_pretrained("gemma-2-2b")
sae = SAE.from_pretrained("gemma-scope-2b-pt-res", "layer_20/width_16k/average_l0_71")

# Run with SAE intervention
with model.hooks(fwd_hooks=[(sae.hook_point, sae)]):
    output = model(prompt)
```

---

## Gemma 3 Support

**Current Status:** Gemma Scope covers **Gemma 2** models. Gemma 3 (4B, 12B) was released in 2025 with multimodal capabilities.

**Gap Analysis:**
- No pre-trained SAEs for Gemma 3 yet (as of research date)
- Gemma 3 has vision encoder + language model
- Would need custom SAE training for:
  - Vision encoder activations
  - Cross-modal attention
  - Multimodal residual stream

**Recommendation:** Start with Gemma 2 2B/9B for text-based interpretability experiments, then train custom SAEs on Gemma 3 vision components if needed.

---

## Temporal/Video Model Support

**Critical Gap:** Gemma Scope does **not** cover temporal or video models. For SafeTime-Atlas physical AI interpretability:

### Options

1. **Transfer Learning Approach**
   - Use Gemma Scope SAEs as initialization
   - Fine-tune on video model activations
   - Unproven but potentially faster than training from scratch

2. **Train Custom SAEs on Cosmos**
   - Use SAELens training pipeline
   - Target Cosmos 4B post-attention layers
   - Add temporal contrastive loss (T-SAE)

3. **Hybrid Approach**
   - Use Gemma 2 for text/semantic features
   - Train separate SAEs for visual/spatial features
   - Cross-attention analysis between modalities

### Estimated Training Requirements

| Target Model | SAE Width | Estimated Time | Hardware |
|--------------|-----------|----------------|----------|
| Cosmos 4B layer 12 | 131K | 2-3 days | DGX Spark (128GB) |
| Cosmos 4B all layers | 131K | 2-3 weeks | DGX Spark |
| Cosmos 12B layer 20 | 131K | 5-7 days | DGX Spark |

---

## Interactive Tools

### Neuronpedia Demo

- **URL:** https://neuronpedia.org/gemma-scope
- **Features:**
  - Browse features by layer
  - Search features by activating text
  - Feature steering experiments
  - Activation visualization

### SAELens Ecosystem

| Tool | Purpose | URL |
|------|---------|-----|
| SAELens | SAE training & loading | github.com/decoderesearch/SAELens |
| SAE-Vis | Feature visualization | github.com/callummcdougall/sae_vis |
| SAEBench | SAE benchmarks | github.com/adamkarvonen/SAEBench |
| TransformerLens | Hooked models | github.com/TransformerLensOrg/TransformerLens |

---

## Citation

```bibtex
@misc{lieberum2024gemmascopeopensparse,
  title={Gemma Scope: Open Sparse Autoencoders Everywhere All At Once on Gemma 2},
  author={Tom Lieberum and Senthooran Rajamanoharan and Arthur Conmy and Lewis Smith and Nicolas Sonnerat and Vikrant Varma and János Kramár and Anca Dragan and Rohin Shah and Neel Nanda},
  year={2024},
  eprint={2408.05147},
  archivePrefix={arXiv},
  primaryClass={cs.LG},
  url={https://arxiv.org/abs/2408.05147}
}
```

---

## Recommendations for SafeTime-Atlas

### Phase 1: Fast Start (Week 1-2)
- Load Gemma Scope 2B/9B residual stream SAEs
- Run text-based object permanence experiments
- Validate activation patching pipeline
- Establish baseline metrics

### Phase 2: Video Model Adaptation (Week 3-6)
- Train T-SAE on Cosmos 4B single layer
- Implement temporal contrastive loss
- Compare with Gemma Scope features

### Phase 3: Full Physical Audit (Week 7-12)
- Expand to all Cosmos layers
- Benchmark on Physion++ and RATs40K
- Produce SafeTime-Atlas visualizations

---

## Open Questions

1. **Cosmos SAE compatibility:** Can we use Gemma Scope SAEs on Cosmos activations (both are transformer-based)?
2. **Temporal loss implementation:** Best practices for contrastive loss across frames?
3. **Feature transfer:** Do "object permanence" features in Gemma 2 correlate with physical understanding in Cosmos?

---

*Research completed 2026-02-25*
