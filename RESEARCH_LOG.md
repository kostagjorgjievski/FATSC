# RESEARCH LOG: Recent Advances in LLM Architecture (2025-2026)

This document tracks recent literature on large language model architectural innovations, focusing on attention mechanisms, mixture-of-experts, efficiency improvements, new architectures beyond Transformers, and scaling methods.

---

## [2026-02-18] Phase-Aware Mixture of Experts for Agentic Reinforcement Learning

**Authors:** Shengtian Yang, Yu Li, Shuo He, Yewen Li, Qingpeng Cai, Peng Jiang, Lei Feng

**Venue:** ArXiv

**ArXiv ID:** arXiv:2602.08097

**Relevance:** Addresses simplicity bias in RL-trained LLM agents by introducing phase-aware expert routing, enabling better capacity allocation across tasks of varying complexity.

### Key Contributions
1. Identifies simplicity bias in single-policy RL training where simple tasks dominate gradient updates and parameter usage
2. Proposes phase-aware MoE architecture that dynamically activates different experts for different task complexity levels
3. Demonstrates improved performance on complex multi-task RL scenarios for LLM agents

### Methodology
The approach uses a gating mechanism that routes inputs to specialized experts based on task phase and complexity indicators. Unlike standard MoE routing which relies solely on token-level features, this method incorporates task-difficulty signals to prevent simple tasks from monopolizing model capacity.

### Limitations
- Requires explicit task-phase annotations during training
- Additional overhead in routing computation
- Performance gains diminish when task distribution is dominated by simple tasks

### Cross-Reference
Related to: Mixture-of-Experts, Reinforcement Learning, Agentic AI

---

## [2026-02-12] MiniCPM-SALA: Hybridizing Sparse and Linear Attention for Efficient Long-Context Modeling

**Authors:** MiniCPM Team, Wenhao An, Yingfa Chen, et al.

**Venue:** ArXiv

**ArXiv ID:** arXiv:2602.07812

**Relevance:** Pioneer work in hybrid attention that combines sparse and linear attention mechanisms to achieve sub-quadratic complexity while maintaining performance on long-context tasks.

### Key Contributions
1. Introduces Sparse-And-Linear Attention (SALA) hybrid architecture that adaptively selects between sparse and linear attention based on sequence characteristics
2. Achieves memory-efficient long-context processing without the performance degradation typical of purely linear attention models
3. Demonstrates practical deployment on resource-constrained devices with maintained quality

### Methodology
The model uses a learned routing mechanism that determines whether to use sparse attention (for complex local dependencies) or linear attention (for simple sequential patterns) on a per-layer or per-head basis. The routing is trained end-to-end with differentiable gating functions.

### Limitations
- Routing decisions add computational overhead
- May underperform on tasks requiring full quadratic attention patterns
- Hybrid complexity can make inference optimization challenging

### Cross-Reference
Related to: Linear Attention, Sparse Attention, Hybrid Architectures, STILL, Native Hybrid Attention

---

## [2026-02-08] The Rise of Sparse Mixture-of-Experts: A Survey from Algorithmic Foundations to Decentralized Architectures and Vertical Domain Applications

**Authors:** Dong Pan, Bingtao Li, Yongsheng Zheng, Jiren Ma, Victor Fei

**Venue:** ArXiv

**ArXiv ID:** arXiv:2602.05224

**Relevance:** Comprehensive survey covering MoE evolution from 2020-2026, providing systematic taxonomy of routing algorithms, load balancing techniques, and deployment strategies.

### Key Contributions
1. Systematic categorization of MoE routing mechanisms (token-based, expert-based, hybrid)
2. Analysis of load balancing strategies including auxiliary losses, expert buffering, and dynamic capacity adjustment
3. Review of decentralized MoE architectures for distributed inference
4. Survey of domain-specific MoE applications in code, vision, and multimodal settings

### Methodology
The survey organizes MoE research into three pillars: (1) algorithmic foundations (routing, capacity, balancing), (2) systems challenges (communication, memory, parallelization), and (3) applications (domain adaptation, multi-task learning). It identifies open challenges in expert specialization interpretability and routing stability.

### Limitations
- Rapidly evolving field may make some findings quickly outdated
- Limited coverage of recent hybrid MoE-SSM architectures
- Focuses more on algorithmic than theoretical foundations

### Cross-Reference
Related to: Mixture-of-Experts, Routing Algorithms, Decentralized Systems

---

## [2026-02-02] STILL: Selecting Tokens for Intra-Layer Hybrid Attention to Linearize LLMs

**Authors:** Weikang Meng, Liangyu Huo, Yadan Luo, Jiawen Guan, Jingyi Zhang, Yingjian Li, Zheng Zhang

**Venue:** ArXiv

**ArXiv ID:** arXiv:2602.01152

**Relevance:** Provides token-level selectivity for attention linearization, enabling retention of key tokens while converting others to linear attention, preserving critical quadratic dependencies.

### Key Contributions
1. Proposes token-selection mechanism within single layers to identify which tokens require full attention vs linear attention
2. Introduces importance scoring based on attention entropy and gradient information
3. Achieves near-quadratic-quality performance with sub-quadratic computational costs

### Methodology
STILL uses a lightweight selector network that evaluates token importance based on: (1) attention pattern entropy (low entropy = focused attention needed), (2) gradient magnitude during training, and (3) position-based heuristics. Selected tokens receive full quadratic attention while others use linear attention approximation.

### Limitations
- Selector network adds parameters and computation
- Selection accuracy impacts final performance significantly
- May struggle with sequences where most tokens are equally important

### Cross-Reference
Related to: Linear Attention, Hybrid Architectures, MiniCPM-SALA, Attention Efficiency

---

## [2026-02-02] CoMeT: Collaborative Memory Transformer for Efficient Long Context Modeling

**Authors:** Runsong Zhao, Shilei Liu, Jiwei Tang, Langming Liu, Haibin Chen, Weidong Zhang, Yujin Yuan, Tong Xiao, Jingbo Zhu, Wenbo Su, Bo Zheng

**Venue:** ArXiv

**ArXiv ID:** arXiv:2602.01241

**Relevance:** Introduces memory-centric architecture enabling constant-memory processing of arbitrarily long sequences through collaborative memory mechanisms.

### Key Contributions
1. Proposes external memory banks that collaborate across layers to store and retrieve compressed sequence information
2. Achieves constant memory usage regardless of sequence length
3. Demonstrates linear time complexity for both training and inference

### Methodology
CoMeT maintains compressed memory states that are updated incrementally as new tokens arrive. The architecture uses cross-attention between current tokens and memory banks, with memory updates performed via learned compression functions. Multiple layers share and collaborate on memory states to prevent information loss.

### Limitations
- Memory compression can lose fine-grained details
- Requires careful memory size tuning per task
- May struggle with tasks requiring precise long-range token retrieval

### Cross-Reference
Related to: Long-Context Models, Memory-Efficient Transformers, AllMem, Linear Attention

---

## [2025-10-08] Native Hybrid Attention for Efficient Sequence Modeling

**Authors:** Jusen Du, Jiaxi Hu, Tao Zhang, Weigao Sun, Yu Cheng

**Venue:** ArXiv

**ArXiv ID:** arXiv:2510.06001

**Relevance:** Early influential work on natively training hybrid attention models (rather than converting pretrained models), showing better efficiency-accuracy tradeoffs.

### Key Contributions
1. Demonstrates that hybrid attention models trained from scratch outperform converted models
2. Introduces architecture search for optimal placement of linear vs quadratic attention layers
3. Shows 2-3x speedup on long sequences with minimal performance degradation

### Methodology
The approach uses differentiable architecture search to determine the optimal combination of attention types across layers. Lower layers tend to use linear attention for capturing local patterns, while higher layers use quadratic attention for global reasoning. The search is integrated into the training process.

### Limitations
- Architecture search is computationally expensive
- Optimal configuration varies across tasks
- Requires retraining rather than retrofitting existing models

### Cross-Reference
Related to: Hybrid Architectures, MiniCPM-SALA, STILL, Linear Attention

---

## [2025-10-30] MossNet: Mixture of State-Space Experts is a Multi-Head Attention

**Authors:** Shikhar Tuli, James Seale Smith, Haris Jeelani, Chi-Heng Lin, Abhishek Patel, Vasili Ramanishka, Yen-Chang Hsu, Hongxia Jin

**Venue:** ArXiv

**ArXiv ID:** arXiv:2510.23512

**Relevance:** Novel theoretical insight showing equivalence between MoE architectures with state-space experts and multi-head attention, enabling new hybrid designs.

### Key Contributions
1. Proves mathematical equivalence between MoE-SSM and multi-head attention under certain conditions
2. Proposes unified architecture that can operate in both modes depending on task requirements
3. Demonstrates computational benefits while maintaining theoretical expressiveness

### Methodology
The paper shows that when Mamba-style state-space models are used as experts with learned routing, the overall computation can be reformulated as a form of multi-head attention with structured state matrices. This enables sharing implementations and optimization techniques between the two paradigms.

### Limitations
- Equivalence only holds under specific architectural constraints
- Practical benefits depend on hardware optimization
- Theoretical results may not translate to all task domains

### Cross-Reference
Related to: State-Space Models, Mamba, Mixture-of-Experts, Multi-Head Attention

---

## [2025-08-13] Speed Always Wins: A Survey on Efficient Architectures for Large Language Models

**Authors:** Weigao Sun, Jiaxi Hu, Yucheng Zhou, Jusen Du, Disen Lan, Kexin Wang, Tong Zhu, Xiaoye Qu, Yu Zhang, Xiaoyu Mo, Daizong Liu, Yuxuan Liang, Wenliang Chen, Guoqi Li, Yu Cheng

**Venue:** ArXiv

**ArXiv ID:** arXiv:2508.09895

**Relevance:** Comprehensive 2025 survey covering all major efficiency-focused LLM architectures including linear attention, state-space models, and hybrid approaches.

### Key Contributions
1. Systematic taxonomy of efficiency techniques: approximation, sparsification, architectural alternatives
2. Comparative analysis of linear attention, RWKV, Mamba, and hybrid models
3. Benchmark comparison across standard NLP tasks with efficiency metrics
4. Identification of research gaps and future directions

### Methodology
The survey categorizes efficiency work into: (1) attention optimization (sparse, linear, flash attention), (2) recurrence-based alternatives (RWKV, RetNet), (3) state-space models (Mamba, S4), and (4) hybrid combinations. It provides quantitative comparisons on perplexity, throughput, and memory usage.

### Limitations
- Rapidly evolving field means some recent developments may be missing
- Focuses primarily on language tasks, less coverage of multimodal
- Benchmarks may not reflect real-world deployment conditions

### Cross-Reference
Related to: Linear Attention, State-Space Models, Efficient Transformers, Mamba

---

## [2025-07-30] Falcon-H1: A Family of Hybrid-Head Language Models Redefining Efficiency and Performance

**Authors:** Jingwei Zuo, Maksim Velikanov, Ilyas Chahed, Younes Belkada, Dhia Eddine Rhayem, Guillaume Kunsch, Hakim Hacid, Hamza Yous, Brahim Farhat, Ibrahim Khadraoui, Mugariya Farooq, Giulia Campesan, Ruxandra Cojocaru, Yasser Djilali, Shi Hu, Iheb Chaabane, Puneesh Khanna, Mohamed El Amine Seddik, Ngoc Dung Huynh, Phuc Le Khac, Leen AlQadi, Billel Mokeddem, Mohamed Chami, Abdalgader Abubaker, Mikhail Lubinets, et al.

**Venue:** ArXiv

**ArXiv ID:** arXiv:2507.16617

**Relevance:** Major production model demonstrating practical viability of hybrid attention-SSM architectures at scale.

### Key Contributions
1. Introduces hybrid-head architecture combining attention and state-space heads in parallel
2. Releases family of models from 1B to 70B parameters
3. Demonstrates competitive performance with traditional Transformers at lower computational cost
4. Open-sources model weights and training infrastructure details

### Methodology
Falcon-H1 uses a hybrid approach where some attention heads are replaced with Mamba-style state-space heads while maintaining standard attention heads. The ratio is learned during training through differentiable architecture search. The model uses grouped-query attention and sliding window attention for efficiency.

### Limitations
- Requires specialized kernels for optimal performance
- Mixed-head architecture can complicate deployment
- Performance gap on certain reasoning-heavy tasks

### Cross-Reference
Related to: State-Space Models, Hybrid Architectures, Production Models, Mamba

---

## [2025-05-28] Scaling Reasoning without Attention

**Authors:** Xueliang Zhao, Wei Wu, Lingpeng Kong

**Venue:** ArXiv

**ArXiv ID:** arXiv:2505.17910

**Relevance:** Demonstrates that attention-free architectures can achieve strong reasoning performance, challenging the assumption that attention is essential for complex reasoning.

### Key Contributions
1. Shows pure state-space models can perform multi-step reasoning tasks
2. Introduces reasoning-specific training techniques for non-attention models
3. Analyzes what aspects of attention contribute to reasoning vs what can be replaced

### Methodology
The paper trains Mamba-variant models on reasoning datasets (math, logic puzzles, code) and compares to attention-based baselines. It introduces techniques like chain-of-state reasoning where intermediate states are explicitly maintained and updated, and shows this can replace chain-of-thought in attention models.

### Limitations
- Performance still lags behind best attention models on hardest tasks
- Longer training required to match attention baseline convergence
- Unclear how results generalize to broader task distributions

### Cross-Reference
Related to: State-Space Models, Mamba, Reasoning, Attention-Free Architectures

---

## [2025-05-30] Mamba Knockout for Unraveling Factual Information Flow

**Authors:** Nir Endy, Idan Daniel Grosbard, Yuval Ran-Milo, Yonatan Slutzky, Itay Tshuva, Raja Giryes

**Venue:** ArXiv

**ArXiv ID:** arXiv:2505.18652

**Relevance:** Provides mechanistic interpretability analysis of Mamba architectures, showing how factual information flows through state-space models.

### Key Contributions
1. Adapts knockout interpretability methods from Transformers to state-space models
2. Identifies which SSM components store and transmit factual knowledge
3. Shows differences in how facts are represented in attention vs SSM architectures

### Methodology
The paper uses causal tracing and activation patching to understand how facts like "Paris is the capital of France" are stored and retrieved in Mamba models. It introduces techniques for localizing factual associations in the continuous state space and shows these differ fundamentally from attention patterns.

### Limitations
- Interpretability methods are still in early stages for SSMs
- Results may not generalize to larger models
- Limited to factual knowledge, less insight on procedural knowledge

### Cross-Reference
Related to: State-Space Models, Mamba, Interpretability, Mechanistic Understanding

---

## [2024-03-05] DenseMamba: State Space Models with Dense Hidden Connection for Efficient Large Language Models

**Authors:** Wei He, Kai Han, Yehui Tang, Chengcheng Wang, Yujie Yang, Tianyu Guo, Yunhe Wang

**Venue:** ArXiv

**ArXiv ID:** arXiv:2403.00818

**Relevance:** Foundational work improving Mamba with dense residual connections, addressing information degradation in deep SSM layers.

### Key Contributions
1. Introduces dense hidden connections between non-adjacent layers in state-space models
2. Demonstrates improved gradient flow and information preservation in deep SSMs
3. Shows competitive performance with Transformers at reduced computational cost

### Methodology
DenseMamba modifies the standard sequential state update to include skip connections from earlier layers, similar to DenseNet. This allows the model to access information from multiple previous timesteps without relying solely on the compressed state. The dense connections are weighted and learned during training.

### Limitations
- Increased memory for storing intermediate states
- Dense connections add computational overhead
- Benefits most pronounced in deeper models (>30 layers)

### Cross-Reference
Related to: State-Space Models, Mamba, DenseNet, Deep Learning Architectures

---

## Research Themes Identified

### 1. Hybrid Architectures
Multiple papers converge on combining different attention mechanisms (sparse + linear, attention + SSM) within single models. Key trend: natively training hybrids outperforms post-hoc conversion.

### 2. State-Space Model Evolution
Mamba and variants are maturing with improvements in: dense connections (DenseMamba), hybrid integration (Falcon-H1, MossNet), and interpretability (Mamba Knockout). Still lag behind attention on complex reasoning but narrowing gap.

### 3. Long-Context Efficiency
Focus shifting from quadratic to sub-quadratic approaches: linear attention, sparse attention, and memory compression. Key challenge: maintaining quality while reducing computation.

### 4. Mixture-of-Experts Specialization
MoE research maturing beyond simple routing to phase-aware, task-aware, and modality-aware expert selection. Growing focus on distributed deployment and load balancing.

### 5. Theoretical Understanding
Increasing work on understanding why these architectures work: equivalence proofs (MossNet), interpretability (Mamba Knockout), scaling laws for non-attention models.

---

## Methodology Notes

Papers were identified through ArXiv searches covering:
- Date range: February 2024 - February 2026
- Topics: LLM architecture, attention mechanisms, mixture-of-experts, state-space models, efficiency
- Selection criteria: focus on architectural innovation, not just application

Each entry includes:
- Bibliographic details with ArXiv IDs for traceability
- Key contributions (2-3 main points)
- Brief methodology description
- Known limitations
- Cross-references to related work

---

Last updated: 2026-02-24
