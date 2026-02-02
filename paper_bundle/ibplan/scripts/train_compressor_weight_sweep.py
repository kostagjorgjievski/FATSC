#!/usr/bin/env python3
"""
Train AE Compressor with Variable Teacher Weight for Knee Explanation

Trains codecs at Cz=4 with different teacher loss weights to explain the knee:
- lambda_task = 0.0: Reconstruction only (no teacher supervision)
- lambda_task = 0.1: Weak teacher supervision
- lambda_task = 1.0: Full teacher supervision (current default)

This ablation shows how teacher supervision affects performance at the knee (Cz=4).
"""
import sys
import os
import argparse
import json
import uuid
import time
import torch
import torch.nn as nn
import torch.nn.functional as F
from torch.utils.data import Dataset, DataLoader
import numpy as np
from tqdm import tqdm

SCRIPT_DIR = os.path.dirname(__file__)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from oracle_utils import (
    add_tsl_to_path,
    filter_existing_oracles,
    resolve_oracle_names,
    compute_oracle_metrics,
    load_oracle_model,
)
from data_utils import make_etth1_dataset


class AECompressor(nn.Module):
    """Simple Autoencoder compressor for time series."""
    def __init__(self, in_channels=7, latent_channels=4, ds=2):
        super().__init__()
        self.ds = ds
        self.latent_channels = latent_channels
        self.in_channels = in_channels

        # Calculate latent length
        if ds == 2:
            self.latent_len = 24  # 96 / 2 / 2
        elif ds == 4:
            self.latent_len = 12  # 96 / 2 / 2 / 2
        else:
            raise ValueError(f"Unsupported ds: {ds}")

        # Encoder (matching V0 architecture)
        if ds == 2:
            # 3 encoder layers: stride 1, 2, 2 to get 96 -> 96 -> 48 -> 24
            self.encoder = nn.Sequential(
                nn.Conv1d(in_channels, 32, kernel_size=3, stride=1, padding=1),
                nn.ReLU(),
                nn.Conv1d(32, 64, kernel_size=3, stride=2, padding=1),
                nn.ReLU(),
                nn.Conv1d(64, latent_channels, kernel_size=3, stride=2, padding=1),
            )
            # 3 decoder layers: stride 2, 2, 1 to get 24 -> 48 -> 96 -> 96
            self.decoder = nn.Sequential(
                nn.ConvTranspose1d(latent_channels, 64, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(),
                nn.ConvTranspose1d(64, 32, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(),
                nn.Conv1d(32, in_channels, kernel_size=3, stride=1, padding=1),
            )
        else:
            raise ValueError(f"Unsupported ds: {ds}")

    def encode(self, x):
        x = x.transpose(1, 2)
        z = self.encoder(x)
        return z

    def decode(self, z):
        output = self.decoder(z)
        output = output.transpose(1, 2)
        return output

    def forward(self, x):
        x = x.transpose(1, 2)
        z = self.encoder(x)
        output = self.decoder(z)
        output = output.transpose(1, 2)
        return output, 0.0, 1.0  # No VQ loss, perplexity=1 for AE


def train_epoch(compressor, train_loader, oracles, optimizer, device, epoch,
                lambda_task=1.0, label_len=48, pred_len=96):
    """
    Train for one epoch with variable teacher weight.

    Loss = lambda_task * task_loss + (1 - lambda_task) * recon_loss

    Args:
        lambda_task: Weight for teacher task loss (0.0 = recon only, 1.0 = task only)
    """
    compressor.train()
    total_loss = 0
    total_task_loss = 0
    total_recon_loss = 0
    num_batches = 0

    pbar = tqdm(train_loader, desc=f"Epoch {epoch}")
    for batch in pbar:
        batch_original = batch.clone()
        x = batch_original.to(device)

        # Clear gradients
        optimizer.zero_grad(set_to_none=True)

        # Move oracles to GPU
        for name, oracle in oracles:
            oracle.eval()
            for p in oracle.parameters():
                p.requires_grad_(False)
            oracle = oracle.to(device)

        # Encode-decode
        x_compressed, _, _ = compressor(x)

        # Reconstruction loss
        recon_loss = F.mse_loss(x_compressed, x)

        # Task loss (teacher supervision)
        task_loss_sum = 0.0
        for name, oracle in oracles:
            # Prepare decoder inputs
            dec_inp_comp = torch.cat([
                x_compressed[:, :label_len, :].clone(),
                torch.zeros_like(x_compressed[:, -pred_len:, :])
            ], dim=1)

            dec_inp_orig = torch.cat([
                x[:, :label_len, :].clone(),
                torch.zeros_like(x[:, -pred_len:, :])
            ], dim=1)

            # Oracle predictions
            with torch.no_grad():
                prediction_original = oracle(x, None, dec_inp_orig, None)

            prediction_compressed = oracle(x_compressed, None, dec_inp_comp, None)

            # Task loss: match teacher predictions
            task_loss = F.mse_loss(prediction_compressed, prediction_original)
            task_loss_sum += task_loss

        task_loss = task_loss_sum / len(oracles)

        # Combined loss with variable weight
        loss = lambda_task * task_loss + (1 - lambda_task) * recon_loss

        # Backward pass
        loss.backward()
        optimizer.step()

        # Move oracles back to CPU
        for name, oracle in oracles:
            oracle = oracle.to("cpu")

        # Logging
        total_loss += loss.item()
        total_task_loss += task_loss.item()
        total_recon_loss += recon_loss.item()
        num_batches += 1

        pbar.set_postfix({
            'loss': f'{loss.item():.4f}',
            'task': f'{task_loss.item():.4f}',
            'recon': f'{recon_loss.item():.4f}',
            'lambda': f'{lambda_task:.1f}'
        })

    return {
        'loss': total_loss / num_batches,
        'task_loss': total_task_loss / num_batches,
        'recon_loss': total_recon_loss / num_batches,
    }


def validate(compressor, val_loader, oracles, device, lambda_task=1.0,
             label_len=48, pred_len=96):
    """Validate with variable teacher weight."""
    compressor.eval()
    total_loss = 0
    total_task_loss = 0
    total_recon_loss = 0
    num_batches = 0

    with torch.no_grad():
        for batch in val_loader:
            batch_original = batch.clone()
            x = batch_original.to(device)

            # Encode-decode
            x_compressed, _, _ = compressor(x)

            # Reconstruction loss
            recon_loss = F.mse_loss(x_compressed, x)

            # Task loss
            task_loss_sum = 0.0
            for name, oracle in oracles:
                oracle.eval()
                for p in oracle.parameters():
                    p.requires_grad_(False)

                oracle = oracle.to(device)

                dec_inp_comp = torch.cat([
                    x_compressed[:, :label_len, :].clone(),
                    torch.zeros_like(x_compressed[:, -pred_len:, :])
                ], dim=1)

                dec_inp_orig = torch.cat([
                    x[:, :label_len, :].clone(),
                    torch.zeros_like(x[:, -pred_len:, :])
                ], dim=1)

                prediction_original = oracle(x, None, dec_inp_orig, None)
                prediction_compressed = oracle(x_compressed, None, dec_inp_comp, None)

                task_loss = F.mse_loss(prediction_compressed, prediction_original)
                task_loss_sum += task_loss

                oracle = oracle.to("cpu")

            task_loss = task_loss_sum / len(oracles)
            loss = lambda_task * task_loss + (1 - lambda_task) * recon_loss

            total_loss += loss.item()
            total_task_loss += task_loss.item()
            total_recon_loss += recon_loss.item()
            num_batches += 1

    return {
        'loss': total_loss / num_batches,
        'task_loss': total_task_loss / num_batches,
        'recon_loss': total_recon_loss / num_batches,
    }


def main():
    parser = argparse.ArgumentParser(description='Train AE Compressor with Variable Teacher Weight')
    parser.add_argument('--lambda-task', type=float, default=1.0,
                       help='Weight for teacher task loss (0.0=recon only, 1.0=task only)')
    parser.add_argument('--cz', type=int, default=4,
                       help='Latent channels (compression level)')
    parser.add_argument('--ds', type=int, default=2,
                       help='Downsampling factor')
    parser.add_argument('--epochs', type=int, default=50)
    parser.add_argument('--patience', type=int, default=10)
    parser.add_argument('--batch-size', type=int, default=64)
    parser.add_argument('--lr', type=float, default=0.001)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--gpu', type=int, default=0)
    parser.add_argument('--run-id', type=str, default=None)
    args = parser.parse_args()

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)

    device = torch.device(f'cuda:{args.gpu}' if torch.cuda.is_available() else 'cpu')

    run_id = args.run_id if args.run_id else str(uuid.uuid4())[:8]

    print("="*80)
    print(f"TRAINING: lambda_task={args.lambda_task}, Cz={args.cz}, ds={args.ds}")
    print("="*80)

    # Load DLinear oracle only (to keep compute down)
    add_tsl_to_path()
    oracle_path = 'ibplan/checkpoints/dlinear/oracle_h96_best.pth'
    oracle = load_oracle_model('DLinear', oracle_path, seq_len=96, pred_len=96, label_len=48, device=device)
    oracle.eval()

    oracles = [('DLinear', oracle)]

    # Create compressor
    compressor = AECompressor(in_channels=7, latent_channels=args.cz, ds=args.ds).to(device)
    optimizer = torch.optim.Adam(compressor.parameters(), lr=args.lr)

    # Load datasets
    train_dataset = make_etth1_dataset('train', data_source='local_tsl', seq_len=96, label_len=48, pred_len=96)
    val_dataset = make_etth1_dataset('val', data_source='local_tsl', seq_len=96, label_len=48, pred_len=96)

    train_loader = DataLoader(train_dataset, batch_size=args.batch_size, shuffle=True, num_workers=4)
    val_loader = DataLoader(val_dataset, batch_size=args.batch_size, shuffle=False, num_workers=4)

    print(f"Train samples: {len(train_dataset)}, Val samples: {len(val_dataset)}")
    print(f"Latent channels: {args.cz}, Latent len: {compressor.latent_len}")
    print(f"Lambda task: {args.lambda_task} ({'recon only' if args.lambda_task == 0 else 'task only' if args.lambda_task == 1 else 'mixed'})")

    # Training loop
    best_val_loss = float('inf')
    patience_counter = 0

    for epoch in range(args.epochs):
        train_metrics = train_epoch(compressor, train_loader, oracles, optimizer, device, epoch,
                                     lambda_task=args.lambda_task)
        val_metrics = validate(compressor, val_loader, oracles, device, lambda_task=args.lambda_task)

        print(f"Epoch {epoch+1}/{args.epochs}:")
        print(f"  Train Loss: {train_metrics['loss']:.4f} (Task: {train_metrics['task_loss']:.4f}, Recon: {train_metrics['recon_loss']:.4f})")
        print(f"  Val Loss:   {val_metrics['loss']:.4f} (Task: {val_metrics['task_loss']:.4f}, Recon: {val_metrics['recon_loss']:.4f})")

        if val_metrics['loss'] < best_val_loss:
            best_val_loss = val_metrics['loss']
            patience_counter = 0

            # Save checkpoint
            os.makedirs('ibplan/checkpoints', exist_ok=True)
            checkpoint_path = f'ibplan/checkpoints/compressor_lambda{args.lambda_task}_cz{args.cz}_seed{args.seed}.pth'
            torch.save({
                'run_id': run_id,
                'epoch': epoch,
                'model_state_dict': compressor.state_dict(),
                'optimizer_state_dict': optimizer.state_dict(),
                'val_loss': val_metrics['loss'],
                'lambda_task': args.lambda_task,
                'cz': args.cz,
                'ds': args.ds,
            }, checkpoint_path)
            print(f"  ✓ Saved best model")
        else:
            patience_counter += 1
            print(f"  No improvement ({patience_counter}/{args.patience})")

        if patience_counter >= args.patience:
            print(f"\nEarly stopping triggered")
            break

    print(f"\nTraining complete! Best val loss: {best_val_loss:.4f}")
    print(f"Checkpoint: {checkpoint_path}")


if __name__ == '__main__':
    main()
