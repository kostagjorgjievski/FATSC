#!/usr/bin/env python3
"""
Train DLinear oracle on OPSD data (7-channel load feature set).

Usage:
    python3 ibplan/scripts/train_opsd_oracle.py --gpu 0

Requirements:
    - Uses forecasting_mse_gate for validation (prevents Weather-style bug)
    - Logs to results/train_opsd_dlinear_h96_seed42.log
    - Saves checkpoint to ibplan/checkpoints/opsd/dlinear/oracle_h96_seed42.pth
"""
import os
import sys
import argparse
import torch
import torch.nn as nn
from torch.utils.data import DataLoader
import numpy as np
from tqdm import tqdm
import logging

# Add paths
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(os.path.dirname(SCRIPT_DIR))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ibplan.data.opsd_dataset import make_opsd_dataloader
from ibplan.scripts.oracle_utils import add_tsl_to_path
from ibplan.scripts.forecasting_mse_gate import forecasting_mse_gate

# Add TSL to path
add_tsl_to_path()
from models.DLinear import Model as DLinear_Model


def setup_logging(log_path='results/train_opsd_dlinear_h96_seed42.log'):
    """Setup logging to file and console."""
    os.makedirs(os.path.dirname(log_path), exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_path),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)


# Configs class (local definition)
class Configs:
    def __init__(self, enc_in=7, seq_len=96, pred_len=96, label_len=48,
                 individual=False):
        self.enc_in = enc_in
        self.dec_in = enc_in
        self.seq_len = seq_len
        self.pred_len = pred_len
        self.label_len = label_len
        self.individual = individual
        self.activation = 'gelu'
        self.embed = 'timeF'
        self.freq = 'h'
        self.dropout = 0.1
        self.task_name = 'long_term_forecast'
        self.c_out = enc_in
        self.moving_avg = 25
        self.kernels = [3,5,7,9]


def set_seed(seed=42):
    """Set random seed for reproducibility."""
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)
    np.random.seed(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


def train_dlinear_opsd(
    pred_len=96,
    seq_len=96,
    label_len=48,
    n_vars=7,  # OPSD 7-channel load
    epochs=10,
    batch_size=32,
    lr=0.001,
    device='cuda',
    save_path='ibplan/checkpoints/opsd/dlinear/oracle_h96_seed42.pth',
    gpu_id=0,
    seed=42,
    logger=None
):
    """Train DLinear on OPSD data."""

    if logger is None:
        logger = setup_logging()

    # Set seed for reproducibility
    set_seed(seed)
    logger.info(f"Random seed set to {seed}")

    # Set device
    if torch.cuda.is_available():
        torch.cuda.set_device(gpu_id)
        device = torch.device(f'cuda:{gpu_id}')
        logger.info(f"Using GPU {gpu_id}: {torch.cuda.get_device_name(gpu_id)}")
    else:
        device = torch.device('cpu')
        logger.info("Using CPU")

    # Load data
    logger.info("Loading OPSD data (feature_set='load_7c')...")
    train_loader = make_opsd_dataloader(
        split='train', batch_size=batch_size, shuffle=True,
        seq_len=seq_len, pred_len=pred_len, label_len=label_len,
        feature_set='load_7c'
    )
    val_loader = make_opsd_dataloader(
        split='val', batch_size=batch_size, shuffle=False,
        seq_len=seq_len, pred_len=pred_len, label_len=label_len,
        feature_set='load_7c'
    )

    logger.info(f"Train samples: {len(train_loader.dataset)}")
    logger.info(f"Val samples: {len(val_loader.dataset)}")

    # Create model
    logger.info(f"Creating DLinear model (enc_in={n_vars})...")
    configs = Configs(enc_in=n_vars, seq_len=seq_len, pred_len=pred_len,
                      label_len=label_len, individual=False)
    model = DLinear_Model(configs).to(device)

    # Optimizer
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    criterion = nn.MSELoss()

    # Training loop
    best_val_loss = float('inf')
    logger.info(f"Starting training for {epochs} epochs...")

    for epoch in range(epochs):
        # Training
        model.train()
        train_loss = []
        pbar = tqdm(train_loader, desc=f'Epoch {epoch+1}/{epochs}', disable=False)
        for x, y in pbar:
            x = x.to(device)
            y = y.to(device)

            # Extract y_true (future values)
            y_true = y[:, label_len:label_len + pred_len, :]

            # Zero decoder input
            zeros = torch.zeros(x.shape[0], pred_len, x.shape[2], device=device)
            dec_inp = torch.cat([x[:, :label_len, :], zeros], dim=1)

            # Forward
            outputs = model(x, None, dec_inp, None)

            # Loss
            loss = criterion(outputs, y_true)

            # Backward
            optimizer.zero_grad()
            loss.backward()
            optimizer.step()

            train_loss.append(loss.item())
            pbar.set_postfix({'loss': f'{loss.item():.6f}'})

        avg_train_loss = np.mean(train_loss)

        # Validation (with forecasting MSE gate)
        model.eval()
        val_loss = []
        with torch.no_grad():
            for x, y in val_loader:
                x = x.to(device)
                y = y.to(device)

                y_true = y[:, label_len:label_len + pred_len, :]
                zeros = torch.zeros(x.shape[0], pred_len, x.shape[2], device=device)
                dec_inp = torch.cat([x[:, :label_len, :], zeros], dim=1)

                outputs = model(x, None, dec_inp, None)

                # Forecasting MSE gate for validation (first batch only)
                if len(val_loss) == 0:
                    try:
                        forecasting_mse_gate(
                            pred_original=outputs,
                            pred_compressed=outputs,  # Same for validation
                            y_true=y_true,
                            x=x,
                            label_len=label_len,
                            pred_len=pred_len,
                            context="OPSD oracle validation"
                        )
                    except Exception as e:
                        logger.error(f"Forecasting MSE gate failed: {e}")
                        raise

                loss = criterion(outputs, y_true)
                val_loss.append(loss.item())

        avg_val_loss = np.mean(val_loss)

        logger.info(f'Epoch {epoch+1}: Train MSE={avg_train_loss:.6f}, Val MSE={avg_val_loss:.6f}')

        # Save best model
        if avg_val_loss < best_val_loss:
            best_val_loss = avg_val_loss
            os.makedirs(os.path.dirname(save_path), exist_ok=True)
            torch.save(model.state_dict(), save_path)
            logger.info(f'  ✓ Saved best model (val_loss={avg_val_loss:.6f}) to {save_path}')

    logger.info(f'Training complete!')
    logger.info(f'Best val loss: {best_val_loss:.6f}')
    logger.info(f'Model saved to: {save_path}')

    # Evaluate test baseline
    logger.info(f'Evaluating test baseline...')
    test_loader = make_opsd_dataloader(
        split='test', batch_size=batch_size, shuffle=False,
        seq_len=seq_len, pred_len=pred_len, label_len=label_len,
        feature_set='load_7c'
    )

    model.eval()
    test_loss = []
    gate_passed = False
    with torch.no_grad():
        for i, (x, y) in enumerate(test_loader):
            x = x.to(device)
            y = y.to(device)

            y_true = y[:, label_len:label_len + pred_len, :]
            zeros = torch.zeros(x.shape[0], pred_len, x.shape[2], device=device)
            dec_inp = torch.cat([x[:, :label_len, :], zeros], dim=1)

            outputs = model(x, None, dec_inp, None)

            # Forecasting MSE gate for test (first batch only)
            if i == 0:
                try:
                    forecasting_mse_gate(
                        pred_original=outputs,
                        pred_compressed=outputs,
                        y_true=y_true,
                        x=x,
                        label_len=label_len,
                        pred_len=pred_len,
                        context="OPSD oracle test evaluation"
                    )
                    gate_passed = True
                    logger.info("✓ Forecasting MSE gate passed for test evaluation")
                except Exception as e:
                    logger.error(f"Forecasting MSE gate failed: {e}")
                    raise

            loss = criterion(outputs, y_true)
            test_loss.append(loss.item())

    avg_test_loss = np.mean(test_loss)
    logger.info(f'Test MSE (uncompressed baseline): {avg_test_loss:.6f}')

    if not gate_passed:
        logger.warning("⚠️  Forecasting MSE gate was not checked for test evaluation")

    return best_val_loss, avg_test_loss


def main():
    parser = argparse.ArgumentParser(description='Train DLinear oracle on OPSD data')
    parser.add_argument('--epochs', type=int, default=10, help='Number of epochs')
    parser.add_argument('--batch_size', type=int, default=32, help='Batch size')
    parser.add_argument('--lr', type=float, default=0.001, help='Learning rate')
    parser.add_argument('--device', type=str, default='cuda', help='Device')
    parser.add_argument('--gpu_id', type=int, default=0, help='GPU ID')
    parser.add_argument('--seed', type=int, default=42, help='Random seed')
    parser.add_argument('--save_path', type=str,
                       default='ibplan/checkpoints/opsd/dlinear/oracle_h96_seed42.pth',
                       help='Save path')
    parser.add_argument('--log_path', type=str,
                       default='results/train_opsd_dlinear_h96_seed42.log',
                       help='Log path')

    args = parser.parse_args()

    # Setup logging
    logger = setup_logging(args.log_path)
    logger.info(f"Starting OPSD DLinear oracle training with seed {args.seed}")

    train_dlinear_opsd(
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        device=args.device,
        gpu_id=args.gpu_id,
        seed=args.seed,
        save_path=args.save_path,
        logger=logger
    )


if __name__ == '__main__':
    main()
