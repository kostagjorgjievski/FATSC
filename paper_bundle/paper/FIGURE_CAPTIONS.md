# Figure Captions for IBPlan Workshop Paper

---

## Figure 1: Rate-Distortion Curves (Main Result)

**File**: `figs/rate_distortion_comprehensive.pdf`

**LaTeX Caption**:

```latex
\begin{figure*}[t]
  \centering
  \includegraphics[width=\textwidth]{../figs/rate_distortion_comprehensive.pdf}
  \caption{
    \textbf{Rate-distortion curves across datasets and horizons.}
    (a) ETTh1 H96 (same dataset): \method{} (codec\_fp16) achieves $<$1\% degradation at 4.79 \bits{} (Cz=8) across DLinear, PatchTST, and TimesNet oracles.
    (b) ETTh1 H720 (zero-shot horizon transfer): H96-trained codec generalizes to 7.5$\times$ longer horizon with $<$2\% degradation.
    (c) ETTm1 H96 (cross-dataset transfer): ETTh1-trained codec transfers to ETTm1 with $<$1\% degradation.
    (d) Weather (deprecated): Results omitted due to evaluation bug (see text).
    Gray curves show task-agnostic baselines (uniform\_ds, pca\_baseline).
    Red dashed line indicates compression knee at $\sim$2.5 \bits{} (Cz=4).
    Error bars show $\pm$1 std across seeds (42, 43, 44).
  }
  \label{fig:rate_distortion}
\end{figure*}
```

**Explanation of Panels**:

| Panel | Description | Key Result |
|-------|-------------|------------|
| (a) | ETTh1 H96 (Same Dataset) | <1% degradation at 4.79 bits/ts/var (main result) |
| (b) | ETTh1 H720 (Zero-Shot Horizon Transfer) | <2% degradation at 4.79 bits/ts/var |
| (c) | ETTm1 H96 (Cross-Dataset Transfer) | <1% degradation at 4.79 bits/ts/var |
| (d) | Weather (Deprecated) | Not shown - replaced with deprecation notice |

**Annotations**:
- **Knee marker**: Red dashed line at ~2.5 bits/ts/var (Cz=4) indicating the compression knee where reconstruction-focused training becomes optimal
- **Baselines**: Gray curves show uniform_ds (task-agnostic downsampling) and pca_baseline (linear compression), both performing poorly
- **Error bars**: ±1 standard deviation across 3 random seeds (42, 43, 44) for codec_fp16 results
- **Deprecation notice**: Panel (d) shows that Weather results are deprecated due to the `y_true` bug (comparing predictions to past instead of future)

**Data Source**: All curves generated from `results/paper_results.csv` via `ibplan/scripts/generate_paper_pack.py`.

---

## Figure 2: Teacher-Weight Sweep (Compression Knee Analysis)

**File**: `results/weight_sweep_lambda_plot.png`

**LaTeX Caption**:

```latex
\begin{figure}[t]
  \centering
  \includegraphics[width=0.48\textwidth]{../results/weight_sweep_lambda_plot.png}
  \caption{
    \textbf{Teacher-weight sweep at compression knee ($C_z=4$, 2.50 \bits{}).}
    Degradation vs. teacher loss weight $\lambda$ for ETTh1 H96 test set.
    (Left) DLinear oracle: $\lambda=0.0$ (reconstruction-only) achieves $-7.04 \pm 1.71\%$, while $\lambda=1.0$ (full teacher supervision) degrades to $4.98 \pm 8.50\%$.
    (Right) PatchTST oracle: $\lambda=0.0$ achieves $-5.66 \pm 1.10\%$, while $\lambda=1.0$ degrades to $5.03 \pm 7.02\%$.
    At low bitrates, reconstruction-focused training outperforms teacher supervision by 5--7\%.
    The high variance at $\lambda=1.0$ suggests overfitting to teacher errors when capacity is limited.
    Error bars show $\pm$1 std across 3 seeds (42, 43, 44).
  }
  \label{fig:weight_sweep}
\end{figure}
```

**Key Insights**:

1. **Reconstruction wins at low rates**: At $\lambda=0.0$ (reconstruction-only), the compressor achieves negative degradation (improvement over baseline), indicating compression acts as regularization.

2. **Teacher supervision hurts at low rates**: At $\lambda=1.0$ (full teacher supervision), degradation increases significantly with high variance, suggesting overfitting to teacher errors when capacity is insufficient.

3. **Optimal $\lambda$ is rate-dependent**: At high rates ($C_z \geq 8$), higher $\lambda$ values provide benefit through task-specific feature extraction. At low rates ($C_z=4$), reconstruction fidelity is more important.

4. **Threshold effect**: The compression knee (~2.5 \bits{}) represents a capacity threshold below which faithful reconstruction preserves more forecasting-relevant information than task-specific features.

**Data Source**: Weight sweep results from `results/paper_results.csv` rows 60-77, with 3 seeds per $\lambda$ value for each oracle.

**Related Claims**:
- Abstract: "reconstruction-focused training outperforms teacher supervision by 5--7%"
- Section 4.4: Compression knee analysis
- Table 4: Teacher-weight sweep numerical results

---

## Integration with Main Text

**In Section 4.2 (Main Results)**, after Table 1:
```
Figure \ref{fig:rate_distortion} shows the complete rate-distortion curves across all datasets and horizons.
```

**In Section 4.4 (Compression Knee Analysis)**, before Table 4:
```
Figure \ref{fig:weight_sweep} shows how degradation varies with teacher weight $\lambda$ at the compression knee.
```

---

## Notes for Revision

1. **Panel (d) deprecation**: If including the Weather panel in the figure, add a visible notice: "Weather results deprecated due to evaluation bug (see Appendix X)."

2. **Colorblind safety**: Verify that the color scheme is distinguishable for readers with color vision deficiency (use Okabe-Ito or Paul Tol palettes).

3. **Grayscale compatibility**: Ensure curves are distinguishable when printed in grayscale (use different line styles in addition to colors).

4. **Figure resolution**: The PDF should be vector graphics for resolution independence. The PNG for Figure 2 should be at least 300 DPI.
