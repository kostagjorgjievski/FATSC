# Weather Evaluation Bug: Root Cause Analysis

## Critical Bug Found

The Weather evaluation scripts (`eval_weather_validated.py`, `eval_weather_cross_dataset.py`) use **incorrect targets** for computing forecasting MSE.

## The Bug

### Incorrect Approach (Current Weather Scripts)

```python
# Line 129 in eval_weather_validated.py
original_mse = F.mse_loss(pred_original, x[:, -pred_len:, :])

# Line 134 in eval_weather_validated.py
compressed_mse = F.mse_loss(pred_compressed, x_compressed[:, -pred_len:, :])
```

**Problems:**
1. Uses `x[:, -pred_len:, :]` as target - this is the PAST, not the future!
2. Uses DIFFERENT targets for original vs compressed (unfair comparison)
3. `x_compressed[:, -pred_len:, :]` is the RECONSTRUCTED past, not ground truth future

### Correct Approach (Used in ETTh1 Scripts)

```python
# From evaluate_compressor_simple.py lines 159-187
dataset = make_etth1_dataset(split, data_source, seq_len, label_len, pred_len, return_targets=True)

for x, y_true in loader:
    # ...
    original_mse_sum += F.mse_loss(pred_original, y_true).item()
    compressed_mse_sum += F.mse_loss(pred_compressed, y_true).item()
```

**Key points:**
1. Uses `return_targets=True` to get actual forecasting targets
2. Compares BOTH predictions to the SAME `y_true` (ground truth future)
3. Fair comparison: original vs compressed on identical targets

## Why This Matters

For forecasting tasks:
- **Input**: Past values (timesteps 0 to seq_len-1)
- **Target**: Future values (timesteps seq_len to seq_len+pred_len-1)
- **Goal**: Predict future given past

The Weather scripts compare predictions to `x[:, -pred_len:, :]`, which are the LAST `pred_len` timesteps of the INPUT, not the future!

This is like comparing tomorrow's weather prediction to today's weather - it's the wrong target.

## Impact on Results

The reported Weather "improvements" (-36% to -47%) are **unreliable** due to this bug:

1. **Wrong target**: Comparing to past instead of future
2. **Unfair comparison**: Different targets for original vs compressed
3. **Artificial advantage**: Compressed predictions compared to compressed targets (easier)

## Correct Evaluation

To properly evaluate Weather forecasting:

1. **Use correct targets**:
   ```python
   dataset = make_weather_dataset(split='test', seq_len=96, label_len=48, pred_len=96, return_targets=True)
   for x, y in loader:
       y_true = y[:, label_len:label_len+pred_len, :]  # Actual future values
   ```

2. **Compare both to same target**:
   ```python
   original_mse = F.mse_loss(pred_original, y_true)
   compressed_mse = F.mse_loss(pred_compressed, y_true)
   ```

3. **Compute degradation correctly**:
   ```python
   pct_degradation = 100 * (compressed_mse - original_mse) / original_mse
   ```

## Recommendation

**Option 1: Fix and Re-evaluate** (Recommended for accuracy)
- Fix all Weather evaluation scripts to use correct targets
- Recompute all Weather results
- Update paper_results.csv with correct values
- Re-run baseline comparisons with correct evaluation

**Option 2: Document and Exclude** (Conservative approach)
- Document the bug clearly
- Exclude Weather results from paper claims
- Focus on ETTh1 and ETTm1 results (which use correct evaluation)

**Option 3: Flag as Preliminary** (Middle ground)
- Keep existing results but flag as "preliminary"
- Add note about evaluation bug
- Plan to fix in future work

## Next Steps

1. **Choose approach**: Decide between Option 1 (fix), 2 (exclude), or 3 (flag)
2. **Fix scripts** (if Option 1): Update all Weather evaluation scripts
3. **Recompute** (if Option 1): Re-run all Weather evaluations
4. **Update paper** (any option): Update paper with correct approach or exclusions

## Files Affected

- `ibplan/scripts/eval_weather_validated.py` - Lines 129, 134
- `ibplan/scripts/eval_weather_cross_dataset.py` - Lines 133, 138
- `ibplan/scripts/eval_uniform_ds_weather.py` - Likely has same bug
- `ibplan/scripts/eval_pca_weather.py` - Likely has same bug
- `ibplan/scripts/eval_dct_weather_validated.py` - Likely has same bug
- `results/paper_results.csv` - All Weather rows (need recomputation)
- `results/WEATHER_VALIDATION_REPORT.md` - Based on buggy evaluation
- `results/WEATHER_BASELINES_SUMMARY.md` - Based on buggy evaluation

## References

**Correct evaluation examples:**
- `ibplan/scripts/evaluate_compressor_simple.py` - Lines 159-187
- `ibplan/scripts/evaluate_baselines_matched.py` - Uses `y_true`
- `ibplan/scripts/evaluate_compressor_codec.py` - Uses `y_true`

**Buggy evaluation examples:**
- `ibplan/scripts/eval_weather_validated.py` - Lines 129, 134
- `ibplan/scripts/eval_weather_cross_dataset.py` - Lines 133, 138
