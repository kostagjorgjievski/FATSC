import json
import os
import sys
import numpy as np
import torch
import torch.nn.functional as F
from tqdm import tqdm

ORACLE_DIRS = {
    "TimesNet": "timesnet",
    "DLinear": "dlinear",
    "Autoformer": "autoformer",
    "Informer": "informer",
    "Transformer": "transformer",
    "Nonstationary_Transformer": "nonstationary_transformer",
    "FEDformer": "fedformer",
    "PatchTST": "patchtst",
}


def repo_root():
    return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def add_tsl_to_path():
    tsl_path = os.path.join(repo_root(), "Time-Series-Library")
    if os.path.isdir(tsl_path) and tsl_path not in sys.path:
        sys.path.insert(0, tsl_path)


def default_oracle_config_path():
    return os.path.join(repo_root(), "ibplan", "configs", "oracle_sets.json")


def load_oracle_sets(config_path=None):
    path = config_path or default_oracle_config_path()
    if not os.path.exists(path):
        return None
    with open(path, "r") as f:
        return json.load(f)


def resolve_oracle_names(pred_len, oracle_set=None, oracle_list=None, exclude=None, config_path=None):
    if oracle_list:
        names = [name.strip() for name in oracle_list.split(",") if name.strip()]
    else:
        config = load_oracle_sets(config_path)
        if not config:
            raise FileNotFoundError(
                f"Oracle set config not found at {config_path or default_oracle_config_path()}"
            )
        horizons = config.get("horizons", {})
        horizon_sets = horizons.get(str(pred_len))
        if not horizon_sets:
            raise ValueError(f"No oracle sets configured for horizon {pred_len}")
        set_name = oracle_set or config.get("default_set", "sota")
        names = horizon_sets.get(set_name)
        if not names:
            raise ValueError(f"Oracle set '{set_name}' not found for horizon {pred_len}")

    exclude_set = set()
    if exclude:
        exclude_set = {name.strip() for name in exclude.split(",") if name.strip()}

    return [name for name in names if name not in exclude_set]


def oracle_checkpoint_path(model_name, pred_len):
    dir_name = ORACLE_DIRS.get(model_name)
    if not dir_name:
        raise ValueError(f"Unknown oracle model: {model_name}")
    return os.path.join(repo_root(), "ibplan", "checkpoints", dir_name, f"oracle_h{pred_len}.pth")


def filter_existing_oracles(oracle_names, pred_len):
    existing = []
    missing = []
    for name in oracle_names:
        path = oracle_checkpoint_path(name, pred_len)
        if os.path.exists(path):
            existing.append((name, path))
        else:
            missing.append((name, path))
    return existing, missing


def load_etth1_tsl(split="test", seq_len=96, pred_len=96, label_len=48):
    """Load ETTh1 data using TSL's data loader with standard scaling."""
    add_tsl_to_path()
    from data_provider.data_factory import data_provider

    class Args:
        def __init__(self):
            self.root_path = "./datasets/"
            self.data_path = "ETTh1.csv"
            self.data = "ETTh1"
            self.features = "M"
            self.target = "OT"
            self.freq = "h"
            self.embed = "timeF"
            self.task_name = "long_term_forecast"
            self.seasonal_patterns = "Yearly"
            self.seq_len = seq_len
            self.label_len = label_len
            self.pred_len = pred_len
            self.augmentation_ratio = 0
            self.enc_in = 7
            self.dec_in = 7
            self.c_out = 7
            self.batch_size = 32
            self.num_workers = 0
            self.is_training = 0

    args = Args()
    _, dataloader = data_provider(args, flag=split)
    all_data = []
    for batch_x, batch_y, batch_x_mark, batch_y_mark in dataloader:
        all_data.append(batch_x.numpy())
    data = np.concatenate(all_data, axis=0).astype(np.float32)
    return data


def load_etth1_raw(split="test", seq_len=96, pred_len=96):
    """Load ETTh1 data directly from CSV without scaling."""
    import pandas as pd

    # Use absolute paths
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(os.path.dirname(script_dir))

    csv_path = os.path.join(project_root, 'Time-Series-Library', 'dataset', 'ETT-small', 'ETTh1.csv')
    if not os.path.exists(csv_path):
        csv_path = os.path.join(project_root, 'datasets', 'ETTh1.csv')
    if not os.path.exists(csv_path):
        csv_path = os.path.join(project_root, 'ibplan', 'data', 'ETTh1.csv')
    if not os.path.exists(csv_path):
        csv_path = os.path.join(project_root, 'data', 'ETTh1.csv')

    df = pd.read_csv(csv_path)
    df["date"] = pd.to_datetime(df["date"])

    n = len(df)
    train_end = int(n * 0.7)
    val_end = int(n * 0.775)

    if split == "train":
        data_df = df[:train_end]
    elif split == "val":
        data_df = df[train_end:val_end]
    else:
        data_df = df[val_end:]

    data = []
    for i in range(len(data_df) - seq_len - pred_len + 1):
        sample = data_df.iloc[i : i + seq_len].values[:, 1:]
        data.append(sample)

    return np.array(data).astype(np.float32)


def load_oracle_model(model_type, checkpoint_path, seq_len=96, pred_len=96, label_len=48, device=None):
    """Load a trained oracle model with correct configuration."""
    if device is None:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    add_tsl_to_path()

    class Configs:
        def __init__(self, enc_in=7, seq_len=96, pred_len=96, label_len=48,
                     d_model=16, d_ff=32, e_layers=2, d_layers=1,
                     top_k=3, factor=3, individual=False):
            self.enc_in = enc_in
            self.dec_in = enc_in
            self.seq_len = seq_len
            self.pred_len = pred_len
            self.d_model = d_model
            self.d_ff = d_ff
            self.e_layers = e_layers
            self.d_layers = d_layers
            self.top_k = top_k
            self.factor = factor
            self.individual = individual
            self.activation = 'gelu'
            self.embed = 'timeF'
            self.freq = 'h'
            self.dropout = 0.1
            self.num_kernels = 6
            self.task_name = 'long_term_forecast'
            self.label_len = label_len
            self.c_out = enc_in
            self.n_heads = 8
            self.moving_avg = 25
            self.distil = True
            self.p_hidden_dims = [128, 128]
            self.p_hidden_layers = 2

    # Set model-specific configs
    if model_type == 'TimesNet':
        from models.TimesNet import Model
        configs = Configs(seq_len=seq_len, pred_len=pred_len, label_len=label_len, d_model=512, d_ff=2048, e_layers=2)
    elif model_type == 'DLinear':
        from models.DLinear import Model
        configs = Configs(seq_len=seq_len, pred_len=pred_len, label_len=label_len, individual=False)
    elif model_type == 'Autoformer':
        from models.Autoformer import Model
        configs = Configs(seq_len=seq_len, pred_len=pred_len, label_len=label_len, d_model=64, d_ff=64, e_layers=2)
    elif model_type == 'Informer':
        from models.Informer import Model
        configs = Configs(seq_len=seq_len, pred_len=pred_len, label_len=label_len, d_model=64, d_ff=64, e_layers=2)
    elif model_type == 'Transformer':
        from models.Transformer import Model
        configs = Configs(seq_len=seq_len, pred_len=pred_len, label_len=label_len, d_model=64, d_ff=64, e_layers=2)
    elif model_type == 'Nonstationary_Transformer':
        from models.Nonstationary_Transformer import Model
        configs = Configs(seq_len=seq_len, pred_len=pred_len, label_len=label_len, d_model=512, d_ff=2048, e_layers=2)
    elif model_type == 'FEDformer':
        from models.FEDformer import Model
        configs = Configs(seq_len=seq_len, pred_len=pred_len, label_len=label_len, d_model=512, d_ff=2048, e_layers=2)
    elif model_type == 'PatchTST':
        from models.PatchTST import Model
        configs = Configs(seq_len=seq_len, pred_len=pred_len, label_len=label_len, d_model=16, d_ff=32, e_layers=3)
    else:
        raise ValueError(f"Unknown model_type: {model_type}")

    model = Model(configs)

    # Load checkpoint
    payload = torch.load(checkpoint_path, map_location="cpu")
    if isinstance(payload, dict) and "model_state_dict" in payload:
        state_dict = payload["model_state_dict"]
    else:
        raise RuntimeError(f"Checkpoint {checkpoint_path} missing metadata payload; retrain with metadata enabled.")
    model.load_state_dict(state_dict)
    model.eval()
    model.configs = configs
    model = model.to(device)
    return model


def compute_oracle_metrics(pred_len, split="val", seq_len=96, label_len=48, num_samples=500,
                           data_source="tsl", oracle_names=None, oracle_set=None,
                           exclude=None, config_path=None, device=None):
    """
    Compute baseline MSE metrics for oracles on a given split.

    This is the canonical function for teacher selection - used by both
    oracle_audit.py and training scripts to ensure consistent metrics.

    Args:
        pred_len: Prediction horizon
        split: Data split ("train", "val", "test")
        seq_len: Input sequence length
        label_len: Label length for decoder
        num_samples: Number of samples to evaluate
        data_source: "tsl" (scaled) or "raw" (unscaled)
        oracle_names: Explicit list of oracle names (overrides oracle_set)
        oracle_set: Oracle set name from config
        exclude: Oracle names to exclude
        config_path: Path to oracle_sets.json

    Returns:
        dict: {model_name: {"mse_mean": float, "mae_mean": float, "smape_mean": float, "corr_mean": float}}
    """
    # Resolve oracle names
    if oracle_names is None:
        oracle_names = resolve_oracle_names(
            pred_len,
            oracle_set=oracle_set,
            exclude=exclude,
            config_path=config_path,
        )

    # Filter existing oracles
    existing, missing = filter_existing_oracles(oracle_names, pred_len)
    if missing:
        print("\nMissing oracle checkpoints:")
        for name, path in missing:
            print(f"  - {name}: {path}")
    if not existing:
        raise RuntimeError(f"No oracle checkpoints found for horizon {pred_len}")

    # Load data using canonical loader
    if data_source == "tsl":
        data = load_etth1_tsl(split, seq_len, pred_len, label_len)
        mse_space = "scaled"
    else:
        data = load_etth1_raw(split, seq_len, pred_len)
        mse_space = "raw"

    # Compute metrics
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")

    # Load oracles
    oracles = {}
    for name, path in existing:
        oracles[name] = load_oracle_model(name, path, seq_len, pred_len, label_len, device=device)

    metrics = {name: {"mse_list": [], "mae_list": [], "smape_list": [], "corr_list": []}
                for name in oracles}

    print(f"\nComputing baseline oracle MSE on {split} split (data_source={data_source}, mse_space={mse_space})...")

    for name, oracle in oracles.items():
        for i in tqdm(range(min(num_samples, len(data))), desc=f"Eval {name}"):
            x = torch.from_numpy(data[i : i + 1]).float().to(device)
            target = x[:, -pred_len:, :]
            dec_inp = torch.zeros_like(x[:, -pred_len:, :])
            dec_inp = torch.cat([x[:, :label_len, :], dec_inp], dim=1)

            with torch.no_grad():
                pred = oracle(x, None, dec_inp, None)
                metrics[name]["mse_list"].append(F.mse_loss(pred, target).item())
                metrics[name]["mae_list"].append(F.l1_loss(pred, target).item())

                pred_np = pred.detach().cpu().numpy()
                target_np = target.detach().cpu().numpy()

                # SMAPE
                eps = 1e-6
                denom = (np.abs(pred_np) + np.abs(target_np) + eps)
                smape = np.mean(2.0 * np.abs(pred_np - target_np) / denom)
                metrics[name]["smape_list"].append(smape)

                # Correlation
                pred_flat = pred_np.reshape(-1)
                target_flat = target_np.reshape(-1)
                if np.std(pred_flat) >= 1e-8 and np.std(target_flat) >= 1e-8:
                    corr = np.corrcoef(pred_flat, target_flat)[0, 1]
                else:
                    corr = np.nan
                metrics[name]["corr_list"].append(corr)

    # Aggregate results
    results = {}
    for name, vals in metrics.items():
        results[name] = {
            "mse_mean": float(np.mean(vals["mse_list"])),
            "mae_mean": float(np.mean(vals["mae_list"])),
            "smape_mean": float(np.nanmean(vals["smape_list"])),
            "corr_mean": float(np.nanmean(vals["corr_list"])),
        }
        print(f"  {name}: MSE={results[name]['mse_mean']:.6f}, MAE={results[name]['mae_mean']:.6f}")

    return results, mse_space
