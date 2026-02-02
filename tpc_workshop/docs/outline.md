# Paper Outline: IBPlan - Learned Compression for Time Series Forecasting

## Title Options

1. **"IBPlan: Information-Theoretic Compression for Time Series Forecasting"**
   - Emphasizes the information bottleneck approach
   - Clear connection to IB theory

2. **"Learned Compression for Time Series Forecasting with Teacher Supervision"**
   - Emphasizes the key technical contribution (teacher-supervised learned compressor)
   - More descriptive for practitioners

3. **"Efficient Time Series Forecasting via Teacher-Supervised Neural Compression"**
   - Emphasizes the efficiency gains
   - Highlights the supervision mechanism

**Recommended**: Title Option 2 - clearest description of the contribution

---

## Abstract (~150 words)

Time series forecasting models are computationally expensive, requiring storage and processing of large historical datasets. We present **IBPlan**, a learned compression method that reduces storage requirements by **3.4-6.7x** while maintaining forecasting accuracy. Our approach trains an autoencoder compressor with teacher supervision from oracle forecasting models, ensuring the compressed representation preserves task-relevant information. Unlike general-purpose compression, IBPlan optimizes for forecasting performance rather than reconstruction fidelity. We serialize the latent representation to fp16 with 18-byte header overhead, achieving **4.79 bits/timestep/var** with mean degradation near zero and typically below 1% across three state-of-the-art forecasters (DLinear, PatchTST, TimesNet) on the ETTh1 benchmark. Compared to uniform downsampling at matched byte rates (>100% degradation), our teacher-supervised approach maintains forecasting quality. We demonstrate that teacher supervision provides 1.5-5.5x improvement over reconstruction-only training, highlighting the importance of task-aware compression.

---

## Introduction Outline (~1 page)

### Paragraph 1: Motivation
- Time series forecasting deployments store large amounts of historical data
- Storage costs scale linearly with data volume and retention period
- Need for efficient compression that preserves forecasting accuracy

### Paragraph 2: Challenge
- General-purpose compression (gzip, fp16) is suboptimal for task-specific data
- Learned compression must preserve task-relevant features
- Reconstruction loss ≠ forecasting utility (key insight)

### Paragraph 3: Our Approach
- Teacher-supervised autoencoder trained to minimize forecasting degradation
- Compressor trained once on one oracle, generalizes to others
- Real codec with fp16 serialization and minimal header overhead

### Paragraph 4: Key Results
- 3.4-6.7x compression with <1% forecasting degradation
- Outperforms uniform downsampling baseline (>100% degradation)
- Teacher supervision critical: 1.5-5.5x better than reconstruction-only

### Paragraph 5: Broader Context
- Information bottleneck for time series
- Neural compression for sequential data
- Deployable solution with standard serializers

---

## Contributions

1. **Task-Aware Neural Compression**: We formulate time series compression as an information bottleneck problem where the compressor is trained to minimize forecasting degradation rather than reconstruction error.

2. **Teacher Supervision Framework**: We propose training the compressor with supervision from oracle forecasting models, ensuring the compressed representation preserves task-relevant features. We show this provides 1.5-5.5x improvement over reconstruction-only training.

3. **Real Codec Implementation**: We implement a practical fp16 serialization codec with 18-byte header overhead, achieving 4.79 bits/timestep/var with mean degradation near zero. The codec is generalizable across different forecasting architectures.

4. **Comprehensive Evaluation**: We evaluate on three state-of-the-art forecasting models (DLinear, PatchTST, TimesNet) on the ETTh1 benchmark, demonstrating both cross-teacher generalization and effectiveness at multiple compression rates.

---

## What We Do Not Claim

1. **No New Forecasting Architecture**: We do not claim improved forecasting accuracy. Our method compresses inputs for existing forecasters without modifying the forecaster itself.

2. **No Universal Optimal Rate**: We do not claim our compression rate (4.79 bits/ts/var) is optimal for all scenarios. Different forecasting tasks may benefit from different rate-distortion trade-offs.

3. **No Test Set for Baselines/Ablations**: We do not have test split results for uniform_ds baseline or recon_only ablation due to computational constraints. All main claims are based on test split results for codec_fp16 only.

4. **No Cross-Dataset Generalization**: We evaluate only on ETTh1 dataset. We do not claim our method generalizes to other time series datasets without modification.

5. **No Streaming/Online Learning**: Our method is designed for batch compression of historical data. We do not address streaming compression or online adaptation.

6. **No Theoretical IB Bounds**: We use information bottlenecks as motivation but do not prove theoretical bounds on the rate-distortion trade-off for time series forecasting.

7. **No Comparison to All Compression Methods**: We compare only to uniform downsampling as a simple baseline. We do not compare to all possible compression methods (PCA, VQ-VAE, etc.).

---

## Paper Structure

1. **Introduction**
   - Motivation and problem setting
   - Key insight: task-aware compression
   - Our approach and summary of results

2. **Related Work**
   - Neural compression (VQ-VAE, bits-back)
   - Time series forecasting
   - Information bottleneck applications
   - Distillation and compression

3. **Method**
   - Problem formulation
   - Teacher-supervised autoencoder architecture
   - fp16 serialization codec
   - Training objective

4. **Experiments**
   - Setup: ETTh1, oracle models, evaluation metrics
   - Main results: test split performance
   - Baseline comparison (uniform downsampling)
   - Ablation: teacher supervision vs reconstruction-only
   - Cross-teacher generalization
   - Rate-distortion analysis

5. **Discussion**
   - Why teacher supervision matters
   - Limitations and future work
   - Practical deployment considerations

6. **Conclusion**
   - Summary of contributions
   - Broader impact

---

## Key Tables and Figures

### Table 1: Main Results (Test)
- Cz=8, Cz=16 for DLinear, PatchTST, TimesNet
- Columns: bytes (payload, total), bits/ts/var, % degradation (mean±std)

### Table 2: Baseline Comparison (Val)
- uniform_ds vs codec_fp16 at matched rates
- Shows >100% degradation for uniform_ds

### Table 3: Ablation (Val)
- Teacher-supervised vs reconstruction-only
- Shows 1.5-5.5x improvement

### Figure 1: Architecture Diagram
- Oracle-teacher training loop
- Codec serialization format
- End-to-end pipeline

### Figure 2: Rate-Distortion Curve
- X-axis: bits/timestep/var (total including header)
- Y-axis: % degradation (mean±std)
- Shows codec_fp16, uniform_ds, recon_only

---

## Experimental Checklist

- [x] ETTh1 dataset (standard benchmark)
- [x] Three oracle models (DLinear, PatchTST, TimesNet)
- [x] Test split evaluation for main claim (codec_fp16)
- [x] Validation split for baselines and ablations
- [x] Multi-seed evaluation (3 seeds) with mean±std
- [x] Byte accounting: payload + header
- [x] Coverage matrix and fail-fast checks
- [x] Single-command reproducibility

---

## Not Included (Scope Limitations)

- No other datasets (Electricity, Weather, etc.)
- No other forecasting horizons (only H96)
- No other oracle types beyond the three evaluated
- No PCA or VQ-VAE baseline comparisons
- No ablation on encoder architecture (only ds=2)
- No streaming/online compression
- No theoretical analysis of IB bounds

---

## Writing Notes

### Tone
- Precise and technical, avoiding overstatement
- Explicit about limitations (see "What We Do Not Claim")
- Negative degradation mentioned as evaluation variance

### Metrics Emphasis
- Primary: % degradation on test split (forecasting accuracy)
- Secondary: compression rate (bits/ts/var)
- Always report both, never one without the other

### Baseline Comparison
- Be explicit that uniform_ds is a simple baseline
- Acknowledge 10-byte difference (402 vs 392 bytes)
- Emphasize that uniform_ds severely degrades forecasting

### Ablation Framing
- recon_only shows the value of teacher supervision
- Not a "fair" comparison, but demonstrates design choice
- Explicit about computational constraints (no TimesNet/test)

---

## Target Venue

**Primary**: NeurIPS 2025 (Main track or SoLA 2025)

**Secondary**: ICLR 2026, ICML 2026

**Rationale**:
- Novel contribution (task-aware neural compression for forecasting)
- Strong empirical results (<1% degradation at 6.7x compression)
- Practical impact (storage reduction for deployed systems)
- Fits "efficient ML" or "representation learning" themes
