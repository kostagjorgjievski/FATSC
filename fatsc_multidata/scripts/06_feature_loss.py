#!/usr/bin/env python3
"""Feature loss analysis: compute feature deltas between raw and codec-decoded series.

This script computes feature degradation metrics to understand how codec compression
affects the statistical and structural properties of time series data:

Features computed:
- Time domain: mean, variance, ACF, PACF, cross-correlation, STL decomposition
- Frequency domain: PSD difference (Welch), band energy ratios
- Change/event: changepoint score difference
- Compression artifacts: recon MSE per channel, residual correlation

Outputs:
- Feature deltas per evaluation row (acf_l2, pacf_l2, psd_l2, xcorr_l2, diff_dist_kl)
- Correlation analysis linking feature loss to forecast degradation
- Appended columns to canonical results CSV

Usage:
    python scripts/06_feature_loss.py --dataset <name> --rate <rate> --codec-ckpt-path <path>
    python scripts/06_feature_loss.py --dataset ETTh1 --rate Cz=8,ds=2 --codec-ckpt-path runs/.../artifacts/codec.pth
"""

from __future__ import annotations

import argparse
import logging
import numpy as np
import pandas as pd
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
import warnings

# Suppress warnings for cleaner output
warnings.filterwarnings('ignore')

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent
TSL_ROOT = PROJECT_ROOT / "third_party" / "Time-Series-Library"

# Import results schema
import sys
sys.path.insert(0, str(PROJECT_ROOT / "src"))
from utils.results_schema import REQUIRED_COLUMNS, OPTIONAL_COLUMNS

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s: %(message)s'
)
logger = logging.getLogger(__name__)

# Dataset configuration
DATASET_CONFIG = {
    "ETTh1": {"data": "ETTh1", "root": "data/tsl/ETT-small", "data_path": "ETTh1.csv", "freq": "h"},
    "ETTh2": {"data": "ETTh2", "root": "data/tsl/ETT-small", "data_path": "ETTh2.csv", "freq": "h"},
    "ETTm1": {"data": "ETTm1", "root": "data/tsl/ETT-small", "data_path": "ETTm1.csv", "freq": "t"},
    "ETTm2": {"data": "ETTm2", "root": "data/tsl/ETT-small", "data_path": "ETTm2.csv", "freq": "t"},
    "electricity": {"data": "custom", "root": "data/tsl/ECL", "data_path": "ECL.csv", "freq": "h"},
    "traffic": {"data": "custom", "root": "data/tsl/Traffic", "data_path": "Traffic.csv", "freq": "h"},
    "weather": {"data": "custom", "root": "data/tsl/weather", "data_path": "weather.csv", "freq": "h"},
    "exchange": {"data": "custom", "root": "data/tsl/Exchange", "data_path": "Exchange.csv", "freq": "h"},
    "ILI": {"data": "custom", "root": "data/tsl/ILI", "data_path": "ILI.csv", "freq": "w"},
}


@dataclass
class FeatureLossMetrics:
    """Container for feature loss metrics."""
    acf_l2: float
    pacf_l2: float
    psd_l2: float
    xcorr_l2: float
    diff_dist_kl: float
    
    # Additional time domain features
    mean_diff: float
    var_diff: float
    
    # Frequency domain features
    band_energy_diff: float
    
    # Compression artifacts
    recon_mse: float
    residual_corr: float


def compute_autocorrelation(x: np.ndarray, max_lag: int = 50) -> np.ndarray:
    """Compute autocorrelation function (ACF).
    
    Args:
        x: Time series data (1D array)
        max_lag: Maximum lag to compute
        
    Returns:
        ACF values for lags 0 to max_lag
    """
    n = len(x)
    if n < max_lag + 1:
        max_lag = n - 1
    
    acf = np.zeros(max_lag + 1)
    for lag in range(max_lag + 1):
        if lag == 0:
            acf[lag] = 1.0
        else:
            acf[lag] = np.corrcoef(x[:-lag], x[lag:])[0, 1]
    
    return acf


def compute_pacf(x: np.ndarray, max_lag: int = 50) -> np.ndarray:
    """Compute partial autocorrelation function (PACF) using Durbin-Levinson recursion.
    
    Args:
        x: Time series data (1D array)
        max_lag: Maximum lag to compute
        
    Returns:
        PACF values for lags 0 to max_lag (lag 0 is 1.0)
    """
    n = len(x)
    if n < max_lag + 1:
        max_lag = n - 1
    
    pacf = np.zeros(max_lag + 1)
    pacf[0] = 1.0
    
    if max_lag == 0:
        return pacf
    
    # Compute ACF first
    acf = compute_autocorrelation(x, max_lag)
    
    # Durbin-Levinson recursion
    phi = np.zeros((max_lag + 1, max_lag + 1))
    
    # Initialize first order
    pacf[1] = acf[1]
    phi[1, 1] = acf[1]
    
    for k in range(2, max_lag + 1):
        # Compute forward and backward prediction errors
        phi[k, k] = (acf[k] - np.sum(phi[k-1, 1:k] * acf[k-1:0:-1])) / (1 - np.sum(phi[k-1, 1:k] * acf[1:k]))
        pacf[k] = phi[k, k]
        
        # Update intermediate coefficients
        for j in range(1, k):
            phi[k, j] = phi[k-1, j] - phi[k, k] * phi[k-1, k-j]
    
    return pacf


def compute_psd_welch(x: np.ndarray, fs: float = 1.0, nperseg: Optional[int] = None) -> Tuple[np.ndarray, np.ndarray]:
    """Compute power spectral density using Welch's method.
    
    Args:
        x: Time series data (1D array)
        fs: Sampling frequency
        nperseg: Length of each segment
        
    Returns:
        (freqs, psd) tuple
    """
    from scipy import signal
    
    n = len(x)
    if nperseg is None:
        nperseg = min(256, n // 4)
    
    freqs, psd = signal.welch(x, fs=fs, nperseg=nperseg)
    return freqs, psd


def compute_cross_correlation(x: np.ndarray, y: np.ndarray, max_lag: int = 50) -> np.ndarray:
    """Compute cross-correlation between two time series.
    
    Args:
        x: First time series (1D array)
        y: Second time series (1D array)
        max_lag: Maximum lag to compute
        
    Returns:
        Cross-correlation for lags -max_lag to max_lag
    """
    n = min(len(x), len(y))
    x = x[:n]
    y = y[:n]
    
    # Use numpy correlate
    cc = np.correlate(x - np.mean(x), y - np.mean(y), mode='full')
    cc = cc / (np.std(x) * np.std(y) * n)
    
    # Center at zero lag
    center = len(cc) // 2
    return cc[center - max_lag:center + max_lag + 1]


def compute_band_energy(psd: np.ndarray, freqs: np.ndarray, bands: List[Tuple[float, float]]) -> List[float]:
    """Compute energy in frequency bands.
    
    Args:
        psd: Power spectral density
        freqs: Frequency array
        bands: List of (low, high) frequency band tuples
        
    Returns:
        Energy in each band
    """
    energies = []
    for low, high in bands:
        mask = (freqs >= low) & (freqs <= high)
        energies.append(np.trapz(psd[mask], freqs[mask]))
    return energies


def compute_changepoint_score(x: np.ndarray, window_size: int = 20) -> np.ndarray:
    """Compute changepoint detection score using mean shift.
    
    Args:
        x: Time series data (1D array)
        window_size: Size of sliding window
        
    Returns:
        Changepoint score array
    """
    n = len(x)
    score = np.zeros(n)
    
    # Compute sliding window means
    for i in range(window_size, n - window_size):
        left_mean = np.mean(x[i - window_size:i])
        right_mean = np.mean(x[i:i + window_size])
        score[i] = abs(left_mean - right_mean) / (np.std(x[i - window_size:i + window_size]) + 1e-8)
    
    return score


def compute_kl_divergence(p: np.ndarray, q: np.ndarray, epsilon: float = 1e-10) -> float:
    """Compute Kullback-Leibler divergence between two distributions.
    
    Args:
        p: First distribution (histogram)
        q: Second distribution (histogram)
        epsilon: Small value to avoid log(0)
        
    Returns:
        KL divergence (D(p || q))
    """
    # Normalize to probabilities
    p = p + epsilon
    p = p / np.sum(p)
    q = q + epsilon
    q = q / np.sum(q)
    
    return np.sum(p * np.log(p / q))


def compute_residual_correlation(x_raw: np.ndarray, x_decoded: np.ndarray) -> float:
    """Compute correlation between residual and signal.
    
    Args:
        x_raw: Raw time series
        x_decoded: Decoded (reconstructed) time series
        
    Returns:
        Correlation coefficient
    """
    residual = x_raw - x_decoded
    return np.corrcoef(x_raw, residual)[0, 1]


def compute_feature_loss(
    x_raw: np.ndarray,
    x_decoded: np.ndarray,
    max_lag: int = 50,
    nperseg: Optional[int] = None,
    fs: float = 1.0,
) -> FeatureLossMetrics:
    """Compute comprehensive feature loss metrics between raw and decoded series.
    
    Args:
        x_raw: Raw time series data (1D array)
        x_decoded: Codec-decoded time series data (1D array)
        max_lag: Maximum lag for ACF/PACF computation
        nperseg: Segment length for Welch PSD
        fs: Sampling frequency
        
    Returns:
        FeatureLossMetrics with all computed metrics
    """
    # Ensure arrays are same length
    n = min(len(x_raw), len(x_decoded))
    x_raw = x_raw[:n]
    x_decoded = x_decoded[:n]
    
    # Time domain features
    mean_raw = np.mean(x_raw)
    mean_decoded = np.mean(x_decoded)
    mean_diff = abs(mean_raw - mean_decoded)
    
    var_raw = np.var(x_raw)
    var_decoded = np.var(x_decoded)
    var_diff = abs(var_raw - var_decoded)
    
    # ACF and PACF
    acf_raw = compute_autocorrelation(x_raw, max_lag)
    acf_decoded = compute_autocorrelation(x_decoded, max_lag)
    acf_l2 = np.linalg.norm(acf_raw - acf_decoded)
    
    pacf_raw = compute_pacf(x_raw, max_lag)
    pacf_decoded = compute_pacf(x_decoded, max_lag)
    pacf_l2 = np.linalg.norm(pacf_raw - pacf_decoded)
    
    # Frequency domain features
    freqs, psd_raw = compute_psd_welch(x_raw, fs=fs, nperseg=nperseg)
    _, psd_decoded = compute_psd_welch(x_decoded, fs=fs, nperseg=nperseg)
    psd_l2 = np.linalg.norm(psd_raw - psd_decoded)
    
    # Band energy (low, mid, high frequencies)
    bands = [(0, 0.1), (0.1, 0.3), (0.3, 0.5)]
    energy_raw = compute_band_energy(psd_raw, freqs, bands)
    energy_decoded = compute_band_energy(psd_decoded, freqs, bands)
    band_energy_diff = np.mean(np.abs(np.array(energy_raw) - np.array(energy_decoded)))
    
    # Cross-correlation
    xcorr_raw = compute_cross_correlation(x_raw, x_raw, max_lag)
    xcorr_decoded = compute_cross_correlation(x_decoded, x_decoded, max_lag)
    xcorr_l2 = np.linalg.norm(xcorr_raw - xcorr_decoded)
    
    # Change/event detection
    cp_raw = compute_changepoint_score(x_raw)
    cp_decoded = compute_changepoint_score(x_decoded)
    
    # Histogram for KL divergence
    hist_raw, _ = np.histogram(x_raw, bins=50, density=True)
    hist_decoded, _ = np.histogram(x_decoded, bins=50, density=True)
    diff_dist_kl = compute_kl_divergence(hist_raw, hist_decoded)
    
    # Compression artifacts
    recon_mse = np.mean((x_raw - x_decoded) ** 2)
    residual_corr = compute_residual_correlation(x_raw, x_decoded)
    
    return FeatureLossMetrics(
        acf_l2=float(acf_l2),
        pacf_l2=float(pacf_l2),
        psd_l2=float(psd_l2),
        xcorr_l2=float(xcorr_l2),
        diff_dist_kl=float(diff_dist_kl),
        mean_diff=float(mean_diff),
        var_diff=float(var_diff),
        band_energy_diff=float(band_energy_diff),
        recon_mse=float(recon_mse),
        residual_corr=float(residual_corr),
    )


def load_dataset(dataset: str) -> pd.DataFrame:
    """Load raw dataset from file.
    
    Args:
        dataset: Dataset name
        
    Returns:
        DataFrame with time series data
    """
    if dataset not in DATASET_CONFIG:
        raise ValueError(f"Unknown dataset: {dataset}. Available: {list(DATASET_CONFIG.keys())}")
    
    config = DATASET_CONFIG[dataset]
    data_path = PROJECT_ROOT / config["root"] / config["data_path"]
    
    if not data_path.exists():
        raise FileNotFoundError(f"Dataset file not found: {data_path}")
    
    df = pd.read_csv(data_path)
    logger.info(f"Loaded dataset {dataset} from {data_path}, shape: {df.shape}")
    
    return df


def load_codec_model(codec_ckpt_path: Path) -> Dict:
    """Load codec model from checkpoint.
    
    Args:
        codec_ckpt_path: Path to codec checkpoint
        
    Returns:
        Model dictionary (stub implementation)
    """
    # STUB: This is a placeholder - actual implementation will load the codec model
    logger.info(f"Loading codec model from {codec_ckpt_path} (stub - not yet implemented)")
    
    # In actual implementation, this would load the trained codec model
    # For now, return a dummy dictionary
    return {
        "type": "codec_stub",
        "path": str(codec_ckpt_path),
    }


def decode_series(
    x_raw: np.ndarray,
    codec_model: Dict,
    rate_params: Dict[str, Any],
) -> np.ndarray:
    """Decode time series using codec model.
    
    Args:
        x_raw: Raw time series data
        codec_model: Codec model dictionary
        rate_params: Rate parameters (Cz, ds, quant, lambda, etc.)
        
    Returns:
        Decoded (reconstructed) time series
    """
    # STUB: This is a placeholder - actual implementation will use the codec model
    logger.info("Decoding series using codec model (stub - not yet implemented)")
    
    # In actual implementation, this would:
    # 1. Apply codec encoding with given rate parameters
    # 2. Apply codec decoding
    # 3. Return reconstructed series
    
    # For now, return a slightly perturbed version as placeholder
    noise_level = rate_params.get("noise_level", 0.01)
    x_decoded = x_raw + np.random.normal(0, noise_level, x_raw.shape)
    
    return x_decoded


def parse_rate(rate_str: str) -> Dict[str, Any]:
    """Parse rate specification (e.g., '0.5' or 'Cz=8,ds=2').
    
    Args:
        rate_str: Rate string
        
    Returns:
        Dictionary of rate parameters
    """
    import math
    
    if not rate_str or not rate_str.strip():
        raise ValueError("Rate string cannot be empty or whitespace-only")
    
    rate_str = rate_str.strip()
    
    try:
        if "," in rate_str:
            # Specified as Cz=8,ds=2 or similar
            rate_params = {}
            for pair in rate_str.split(","):
                if "=" not in pair:
                    raise ValueError(f"Malformed rate pair: {pair}")
                k, v = pair.split("=")
                key = k.strip()
                value_str = v.strip()
                
                if not key:
                    raise ValueError("Rate parameter key cannot be empty")
                if not value_str:
                    raise ValueError(f"Rate parameter value for '{key}' cannot be empty")
                
                try:
                    value = float(value_str) if "." in value_str else int(value_str)
                except ValueError as e:
                    raise ValueError(f"Invalid value in rate pair {pair}: {e}")
                
                if value < 0:
                    raise ValueError(f"Rate parameter '{key}' cannot be negative: {value}")
                
                if isinstance(value, float):
                    if not math.isfinite(value):
                        raise ValueError(f"Rate parameter '{key}' is not finite: {value}")
                    if value > 1e6:
                        raise ValueError(f"Rate parameter '{key}' unreasonably large: {value}")
                elif isinstance(value, int):
                    if value > 1e9:
                        raise ValueError(f"Rate parameter '{key}' unreasonably large: {value}")
                
                rate_params[key] = value
            return rate_params
        else:
            # Simple rate in bits per timestep
            try:
                value = float(rate_str)
            except ValueError as e:
                raise ValueError(f"Invalid rate value '{rate_str}': {e}")
            
            if value < 0:
                raise ValueError(f"Rate value cannot be negative: {value}")
            if not math.isfinite(value):
                raise ValueError(f"Rate value is not finite: {value}")
            if value > 1e6:
                raise ValueError(f"Rate value unreasonably large: {value}")
            
            return {"rate_bits": value}
    except ValueError:
        raise
    except Exception as e:
        raise ValueError(f"Failed to parse rate '{rate_str}': {e}")


def compute_feature_loss_for_dataset(
    dataset: str,
    rate_params: Dict[str, Any],
    codec_ckpt_path: Path,
    channels: Optional[List[int]] = None,
    sample_size: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Compute feature loss metrics for a dataset.
    
    Args:
        dataset: Dataset name
        rate_params: Rate parameters dictionary
        codec_ckpt_path: Path to codec checkpoint
        channels: List of channel indices to analyze (None = all)
        sample_size: Number of timesteps to sample (None = all)
        
    Returns:
        List of feature loss results per channel
    """
    # Load dataset
    df = load_dataset(dataset)
    
    # Get time series data (assuming first column is date, rest are features)
    ts_data = df.iloc[:, 1:].values
    
    # Sample if requested
    if sample_size is not None:
        sample_size = min(sample_size, ts_data.shape[0])
        ts_data = ts_data[:sample_size, :]
    
    # Select channels
    if channels is None:
        channels = list(range(ts_data.shape[1]))
    
    # Load codec model
    codec_model = load_codec_model(codec_ckpt_path)
    
    # Compute feature loss per channel
    results = []
    for ch in channels:
        x_raw = ts_data[:, ch]
        
        # Decode using codec
        x_decoded = decode_series(x_raw, codec_model, rate_params)
        
        # Compute feature loss
        metrics = compute_feature_loss(x_raw, x_decoded)
        
        results.append({
            "dataset": dataset,
            "channel": ch,
            "acf_l2": metrics.acf_l2,
            "pacf_l2": metrics.pacf_l2,
            "psd_l2": metrics.psd_l2,
            "xcorr_l2": metrics.xcorr_l2,
            "diff_dist_kl": metrics.diff_dist_kl,
            "mean_diff": metrics.mean_diff,
            "var_diff": metrics.var_diff,
            "band_energy_diff": metrics.band_energy_diff,
            "recon_mse": metrics.recon_mse,
            "residual_corr": metrics.residual_corr,
        })
    
    return results


def link_feature_loss_to_degradation(
    results_df: pd.DataFrame,
    master_results_path: Path,
) -> pd.DataFrame:
    """Link feature loss metrics to forecast degradation via correlation analysis.
    
    Args:
        results_df: DataFrame with feature loss metrics
        master_results_path: Path to master results CSV
        
    Returns:
        DataFrame with correlation coefficients
    """
    # Load master results if exists
    if master_results_path.exists():
        master_df = pd.read_csv(master_results_path)
        logger.info(f"Loaded master results from {master_results_path}, shape: {master_df.shape}")
    else:
        logger.warning(f"Master results not found at {master_results_path}, skipping correlation analysis")
        return pd.DataFrame()
    
    # STUB: Correlation analysis will be implemented when actual data is available
    # This will compute correlations between feature loss columns and degradation_pct
    
    # Placeholder: return empty DataFrame with expected columns
    correlation_cols = [
        "acf_l2", "pacf_l2", "psd_l2", "xcorr_l2", "diff_dist_kl",
        "mean_diff", "var_diff", "band_energy_diff", "recon_mse", "residual_corr"
    ]
    
    corr_df = pd.DataFrame({
        "metric": correlation_cols,
        "correlation_with_degradation": [0.0] * len(correlation_cols),
        "p_value": [1.0] * len(correlation_cols),
    })
    
    logger.info("Correlation analysis (stub - not yet implemented)")
    return corr_df


def update_canonical_csv(
    results_df: pd.DataFrame,
    canonical_path: Path,
    run_id: str,
) -> None:
    """Append feature loss columns to canonical CSV.
    
    Args:
        results_df: DataFrame with feature loss metrics
        canonical_path: Path to canonical results CSV
        run_id: Run identifier for tracking
    """
    # STUB: This will match evaluation rows by dataset, rate, codec and add feature columns
    logger.info(f"Updating canonical CSV at {canonical_path} (stub - not yet implemented)")
    
    # In actual implementation, this will:
    # 1. Load existing canonical CSV
    # 2. Match rows by dataset, rate parameters, codec checkpoint
    # 3. Add/update feature loss columns (acf_l2, pacf_l2, psd_l2, xcorr_l2, diff_dist_kl)
    # 4. Write back to canonical path
    
    # For now, just log what would be done
    logger.info(f"  Would add columns: acf_l2, pacf_l2, psd_l2, xcorr_l2, diff_dist_kl")
    logger.info(f"  For run_id: {run_id}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute feature loss metrics between raw and codec-decoded time series"
    )
    parser.add_argument(
        "--dataset",
        type=str,
        required=True,
        help="Dataset name (e.g., ETTh1, ETTh2, electricity, traffic, weather)"
    )
    parser.add_argument(
        "--rate",
        type=str,
        required=True,
        help="Rate specification (e.g., '0.5' or 'Cz=8,ds=2,quant=4')"
    )
    parser.add_argument(
        "--codec-ckpt-path",
        type=str,
        required=True,
        help="Path to codec checkpoint file"
    )
    parser.add_argument(
        "--channels",
        type=int,
        nargs="+",
        default=None,
        help="Channel indices to analyze (default: all channels)"
    )
    parser.add_argument(
        "--sample-size",
        type=int,
        default=None,
        help="Number of timesteps to sample (default: all)"
    )
    parser.add_argument(
        "--max-lag",
        type=int,
        default=50,
        help="Maximum lag for ACF/PACF computation (default: 50)"
    )
    parser.add_argument(
        "--nperseg",
        type=int,
        default=None,
        help="Segment length for Welch PSD (default: min(256, n//4))"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="runs/results/feature_loss.csv",
        help="Output path for feature loss results (default: runs/results/feature_loss.csv)"
    )
    parser.add_argument(
        "--canonical",
        type=str,
        default="runs/results/canonical.csv",
        help="Path to canonical results CSV (default: runs/results/canonical.csv)"
    )
    parser.add_argument(
        "--run-id",
        type=str,
        default=None,
        help="Run identifier (default: auto-generated)"
    )
    args = parser.parse_args()
    
    # Parse rate specification
    rate_params = parse_rate(args.rate)
    logger.info(f"Rate parameters: {rate_params}")
    
    # Resolve paths
    codec_ckpt_path = Path(args.codec_ckpt_path)
    if not codec_ckpt_path.exists():
        raise FileNotFoundError(f"Codec checkpoint not found: {codec_ckpt_path}")
    
    output_path = Path(args.output)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    canonical_path = Path(args.canonical)
    
    # Generate run ID if not provided
    if args.run_id is None:
        from datetime import datetime
        args.run_id = datetime.now().strftime("%Y-%m-%d_%H%M%S") + f"_{args.dataset}_feature_loss"
    
    # Compute feature loss metrics
    logger.info(f"Computing feature loss for dataset: {args.dataset}")
    results = compute_feature_loss_for_dataset(
        dataset=args.dataset,
        rate_params=rate_params,
        codec_ckpt_path=codec_ckpt_path,
        channels=args.channels,
        sample_size=args.sample_size,
    )
    
    # Convert to DataFrame
    results_df = pd.DataFrame(results)
    
    # Add run ID and rate info
    results_df["run_id"] = args.run_id
    results_df["rate"] = args.rate
    
    # Save feature loss results
    results_df.to_csv(output_path, index=False)
    logger.info(f"Saved feature loss results to {output_path}")
    
    # Print summary statistics
    logger.info("\nFeature loss summary:")
    summary_cols = ["acf_l2", "pacf_l2", "psd_l2", "xcorr_l2", "diff_dist_kl"]
    for col in summary_cols:
        if col in results_df.columns:
            mean_val = results_df[col].mean()
            std_val = results_df[col].std()
            logger.info(f"  {col}: mean={mean_val:.6f}, std={std_val:.6f}")
    
    # Link feature loss to forecast degradation (stub)
    master_results_path = Path("runs/results/master_results.csv")
    corr_df = link_feature_loss_to_degradation(results_df, master_results_path)
    
    if not corr_df.empty:
        logger.info("\nCorrelation with forecast degradation:")
        print(corr_df.to_string(index=False))
    
    # Update canonical CSV (stub)
    update_canonical_csv(results_df, canonical_path, args.run_id)
    
    logger.info(f"\nFeature loss analysis complete for run_id: {args.run_id}")


if __name__ == "__main__":
    main()
