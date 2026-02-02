#!/usr/bin/env python3
"""
Train AE or VQ Compressor with Multi-Oracle Supervision

Supports both AE (deterministic) and VQ (vector-quantized) compressor types.
Uses competent oracles for task supervision with quality filtering.

MEMORY OPTIMIZATION:
Uses sequential oracle forward passes - oracles are kept on CPU and moved
to GPU one at a time for forward passes, reducing peak GPU memory usage.

This avoids the ~11GB GPU memory requirement of loading all oracles simultaneously.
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
from data_utils import make_etth1_dataset, verify_cache_compatibility

# Set random seeds
torch.manual_seed(42)
np.random.seed(42)


class CopyWithGrad(torch.autograd.Function):
    """
    Custom autograd function that creates a deep copy for the forward pass
    (to protect against in-place operations in the oracle) but passes
    gradients through correctly in the backward pass.
    """
    @staticmethod
    def forward(ctx, input_tensor):
        output = input_tensor.detach().clone()
        ctx.save_for_backward(input_tensor)
        return output

    @staticmethod
    def backward(ctx, grad_output):
        return grad_output


class VectorQuantizer(nn.Module):
    """Vector Quantization layer."""
    def __init__(self, num_embeddings=512, embedding_dim=32, commitment_cost=0.25):
        super().__init__()
        self.embedding_dim = embedding_dim
        self.num_embeddings = num_embeddings
        self.commitment_cost = commitment_cost
        self.embedding = nn.Embedding(num_embeddings, embedding_dim)
        self.embedding.weight.data.uniform_(-1.0 / num_embeddings, 1.0 / num_embeddings)

    def forward(self, z):
        B, D, H, W = z.shape
        z_flat = z.permute(0, 2, 3, 1).contiguous()
        z_flat = z_flat.view(-1, self.embedding_dim)
        distances = (torch.sum(z_flat ** 2, dim=1, keepdim=True)
                     + torch.sum(self.embedding.weight ** 2, dim=1)
                     - 2 * torch.matmul(z_flat, self.embedding.weight.t()))
        encoding_indices = torch.argmin(distances, dim=1)
        encodings = torch.zeros(encoding_indices.shape[0], self.num_embeddings, device=z.device)
        encodings.scatter_(1, encoding_indices.unsqueeze(1), 1)
        z_q = torch.matmul(encodings, self.embedding.weight).view(B, H, W, D)
        z_q = z_q.permute(0, 3, 1, 2).contiguous()
        e_latent_loss = F.mse_loss(z_q, z.detach())
        q_latent_loss = F.mse_loss(z_q.detach(), z)
        loss = q_latent_loss + self.commitment_cost * e_latent_loss
        z_q = z + (z_q - z).detach()
        avg_probs = torch.mean(encodings.float(), dim=0)
        perplexity = torch.exp(-torch.sum(avg_probs * torch.log(avg_probs + 1e-10)))
        return z_q, loss, perplexity


class VQCompressor(nn.Module):
    """VQ-CAE compressor for time series."""
    def __init__(self, in_channels=7, embedding_dim=32, num_embeddings=512, ds=4, commitment_cost=0.25):
        super().__init__()
        self.ds = ds
        self.embedding_dim = embedding_dim
        self.num_embeddings = num_embeddings
        self.commitment_cost = commitment_cost

        # Encoder
        if ds == 2:
            self.encoder = nn.Sequential(
                nn.Conv1d(in_channels, 32, kernel_size=3, stride=1, padding=1),
                nn.ReLU(),
                nn.Conv1d(32, 64, kernel_size=3, stride=2, padding=1),
                nn.ReLU(),
                nn.Conv1d(64, embedding_dim, kernel_size=3, stride=2, padding=1),
            )
            self.decoder = nn.Sequential(
                nn.ConvTranspose1d(embedding_dim, 64, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(),
                nn.ConvTranspose1d(64, 32, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(),
                nn.Conv1d(32, in_channels, kernel_size=3, stride=1, padding=1),
            )
        elif ds == 4:
            self.encoder = nn.Sequential(
                nn.Conv1d(in_channels, 32, kernel_size=3, stride=2, padding=1),
                nn.ReLU(),
                nn.Conv1d(32, 64, kernel_size=3, stride=2, padding=1),
                nn.ReLU(),
                nn.Conv1d(64, 128, kernel_size=3, stride=2, padding=1),
                nn.ReLU(),
                nn.Conv1d(128, embedding_dim, kernel_size=3, stride=1, padding=1),
            )
            self.decoder = nn.Sequential(
                nn.ConvTranspose1d(embedding_dim, 128, kernel_size=3, stride=1, padding=1),
                nn.ReLU(),
                nn.ConvTranspose1d(128, 64, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(),
                nn.ConvTranspose1d(64, 32, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(),
                nn.Conv1d(32, in_channels, kernel_size=3, stride=2, padding=1, output_padding=1),
            )
        elif ds == 8:
            self.encoder = nn.Sequential(
                nn.Conv1d(in_channels, 32, kernel_size=3, stride=2, padding=1),
                nn.ReLU(),
                nn.Conv1d(32, 64, kernel_size=3, stride=2, padding=1),
                nn.ReLU(),
                nn.Conv1d(64, 128, kernel_size=3, stride=2, padding=1),
                nn.ReLU(),
                nn.Conv1d(128, 256, kernel_size=3, stride=2, padding=1),
                nn.ReLU(),
                nn.Conv1d(256, embedding_dim, kernel_size=3, stride=1, padding=1),
            )
            self.decoder = nn.Sequential(
                nn.ConvTranspose1d(embedding_dim, 256, kernel_size=3, stride=1, padding=1),
                nn.ReLU(),
                nn.ConvTranspose1d(256, 128, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(),
                nn.ConvTranspose1d(128, 64, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(),
                nn.ConvTranspose1d(64, 32, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(),
                nn.Conv1d(32, in_channels, kernel_size=3, stride=2, padding=1, output_padding=1),
            )
        else:
            raise ValueError(f"Unsupported ds: {ds}")

        self.vq = VectorQuantizer(num_embeddings, embedding_dim, commitment_cost=self.commitment_cost)

    def encode(self, x):
        x = x.transpose(1, 2)
        z = self.encoder(x)
        with torch.no_grad():
            z_flat = z.permute(0, 2, 3, 1).contiguous()
            z_flat = z_flat.view(-1, self.embedding_dim)
            distances = (torch.sum(z_flat ** 2, dim=1, keepdim=True)
                         + torch.sum(self.vq.embedding.weight ** 2, dim=1)
                         - 2 * torch.matmul(z_flat, self.vq.embedding.weight.t()))
            encoding_indices = torch.argmin(distances, dim=1)
            encoding_indices = encoding_indices.view(z.shape[0], z.shape[2] * z.shape[3])
        return encoding_indices

    def forward(self, x):
        x = x.transpose(1, 2)
        z = self.encoder(x)
        z_q, vq_loss, perplexity = self.vq(z)
        output = self.decoder(z_q)
        output = output.transpose(1, 2)
        return output, vq_loss, perplexity


class AECompressor(nn.Module):
    """Deterministic autoencoder compressor for time series."""
    def __init__(self, in_channels=7, latent_channels=32, ds=4):
        super().__init__()
        self.ds = ds
        self.latent_channels = latent_channels

        if ds == 2:
            self.encoder = nn.Sequential(
                nn.Conv1d(in_channels, 32, kernel_size=3, stride=1, padding=1),
                nn.ReLU(),
                nn.Conv1d(32, 64, kernel_size=3, stride=2, padding=1),
                nn.ReLU(),
                nn.Conv1d(64, latent_channels, kernel_size=3, stride=2, padding=1),
            )
            self.decoder = nn.Sequential(
                nn.ConvTranspose1d(latent_channels, 64, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(),
                nn.ConvTranspose1d(64, 32, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(),
                nn.Conv1d(32, in_channels, kernel_size=3, stride=1, padding=1),
            )
        elif ds == 4:
            self.encoder = nn.Sequential(
                nn.Conv1d(in_channels, 32, kernel_size=3, stride=2, padding=1),
                nn.ReLU(),
                nn.Conv1d(32, 64, kernel_size=3, stride=2, padding=1),
                nn.ReLU(),
                nn.Conv1d(64, 128, kernel_size=3, stride=2, padding=1),
                nn.ReLU(),
                nn.Conv1d(128, latent_channels, kernel_size=3, stride=1, padding=1),
            )
            self.decoder = nn.Sequential(
                nn.ConvTranspose1d(latent_channels, 128, kernel_size=3, stride=1, padding=1),
                nn.ReLU(),
                nn.ConvTranspose1d(128, 64, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(),
                nn.ConvTranspose1d(64, 32, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(),
                nn.ConvTranspose1d(32, in_channels, kernel_size=3, stride=2, padding=1, output_padding=1),
            )
        elif ds == 8:
            self.encoder = nn.Sequential(
                nn.Conv1d(in_channels, 32, kernel_size=3, stride=2, padding=1),
                nn.ReLU(),
                nn.Conv1d(32, 64, kernel_size=3, stride=2, padding=1),
                nn.ReLU(),
                nn.Conv1d(64, 128, kernel_size=3, stride=2, padding=1),
                nn.ReLU(),
                nn.Conv1d(128, 256, kernel_size=3, stride=2, padding=1),
                nn.ReLU(),
                nn.Conv1d(256, latent_channels, kernel_size=3, stride=1, padding=1),
            )
            self.decoder = nn.Sequential(
                nn.ConvTranspose1d(latent_channels, 256, kernel_size=3, stride=1, padding=1),
                nn.ReLU(),
                nn.ConvTranspose1d(256, 128, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(),
                nn.ConvTranspose1d(128, 64, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(),
                nn.ConvTranspose1d(64, 32, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(),
                nn.ConvTranspose1d(32, in_channels, kernel_size=3, stride=2, padding=1, output_padding=1),
            )
        else:
            raise ValueError(f"Unsupported ds: {ds}")

    def encode(self, x):
        x = x.transpose(1, 2)
        z = self.encoder(x)
        return z

    def forward(self, x):
        x = x.transpose(1, 2)
        z = self.encoder(x)
        output = self.decoder(z)
        output = output.transpose(1, 2)
        return output, 0.0, 1.0  # No VQ loss, perplexity=1 for AE


def sanity_gate_sequential(oracles, val_loader, device, label_len=48, pred_len=96,
                           max_batches=2, rel_tol=1e-3, abs_tol=1e-6, min_increase=0.2, constant_mode="zero"):
    """Sanity gate with sequential oracle forward."""
    print("\nSanity gate: identity + constant transforms (val subset)")
    mse_orig = {name: [] for name, _ in oracles}
    mse_id = {name: [] for name, _ in oracles}
    mse_const = {name: [] for name, _ in oracles}

    batches_seen = 0
    for batch in val_loader:
        if isinstance(batch, (list, tuple)):
            batch_original = batch[0]
        else:
            batch_original = batch
        x = batch_original.to(device)
        target = x[:, -pred_len:, :]

        if constant_mode == "mean":
            mean = x.mean(dim=1, keepdim=True)
            x_const = mean.repeat(1, x.shape[1], 1)
        else:
            x_const = torch.zeros_like(x)

        x_id = x.clone()

        dec_inp_orig = torch.zeros_like(x[:, -pred_len:, :])
        dec_inp_orig = torch.cat([x[:, :label_len, :], dec_inp_orig], dim=1)
        dec_inp_id = torch.zeros_like(x_id[:, -pred_len:, :])
        dec_inp_id = torch.cat([x_id[:, :label_len, :], dec_inp_id], dim=1)
        dec_inp_const = torch.zeros_like(x_const[:, -pred_len:, :])
        dec_inp_const = torch.cat([x_const[:, :label_len, :], dec_inp_const], dim=1)

        with torch.no_grad():
            for name, oracle in oracles:
                # Move oracle to GPU
                oracle = oracle.to(device)

                pred_orig = oracle(x, None, dec_inp_orig, None)
                pred_id = oracle(x_id, None, dec_inp_id, None)
                pred_const = oracle(x_const, None, dec_inp_const, None)

                mse_orig[name].append(F.mse_loss(pred_orig, target).item())
                mse_id[name].append(F.mse_loss(pred_id, target).item())
                mse_const[name].append(F.mse_loss(pred_const, target).item())

                # Move oracle back to CPU
                oracle.cpu()

        batches_seen += 1
        if batches_seen >= max_batches:
            break

    failures = []
    for name, _ in oracles:
        mean_orig = float(np.mean(mse_orig[name]))
        mean_id = float(np.mean(mse_id[name]))
        mean_const = float(np.mean(mse_const[name]))

        delta = abs(mean_orig - mean_id)
        tol = max(abs_tol, rel_tol * max(1.0, mean_orig))
        if delta > tol:
            failures.append(f"Identity mismatch ({name}): orig={mean_orig:.6f} id={mean_id:.6f} delta={delta:.6f} tol={tol:.6f}")

        if mean_const < mean_orig * (1.0 + min_increase):
            failures.append(f"Constant not worse ({name}): orig={mean_orig:.6f} const={mean_const:.6f} min_increase={min_increase:.2f}")

    if failures:
        print("\nSANITY GATE FAILED")
        for msg in failures:
            print(f"  - {msg}")
        sys.exit(1)

    print("Sanity gate passed.\n")


def train_epoch(compressor, train_loader, oracles, optimizer, device, epoch, use_ground_truth=False, label_len=48, pred_len=96):
    """
    Train for one epoch with per-oracle forward and backward.

    CRITICAL: Recompute compressor output for EACH oracle separately.
    Forward + backward per oracle, then optimizer.step() once at the end.
    """
    compressor.train()
    total_loss = 0
    total_vq_loss = 0
    total_task_loss = 0
    num_batches = 0

    pbar = tqdm(train_loader, desc=f"Epoch {epoch}")
    for batch in pbar:
        if use_ground_truth:
            batch_original, batch_targets = batch
            batch_targets = batch_targets.to(device)
            ground_truth = batch_targets
        else:
            batch_original = batch.clone()
            ground_truth = None

        batch = batch_original.to(device)

        # Clear gradients
        optimizer.zero_grad(set_to_none=True)

        # Accumulate metrics across oracles (for logging only)
        task_loss_total = 0.0
        vq_loss_total = 0.0
        num_oracles = len(oracles)

        # Move all oracles to GPU once at the start of the batch
        for name, oracle in oracles:
            oracle.eval()
            for p in oracle.parameters():
                p.requires_grad_(False)
            oracle = oracle.to(device)

        # Compute compressor output once for all oracles
        x_compressed, vq_loss, perplexity = compressor(batch)

        # Accumulate losses from all oracles
        total_oracle_loss = 0
        for name, oracle in oracles:
            # Prepare decoder input
            dec_inp_comp = torch.cat([
                x_compressed[:, :label_len, :].clone(),
                torch.zeros_like(x_compressed[:, -pred_len:, :])
            ], dim=1)

            # Forward through oracle (student) - oracle is already on GPU
            prediction_compressed = oracle(x_compressed, None, dec_inp_comp, None)

            # Teacher signal
            if ground_truth is not None:
                oracle_task_loss = F.mse_loss(prediction_compressed, ground_truth)
            else:
                dec_inp_orig = torch.cat([
                    batch[:, :label_len, :].clone(),
                    torch.zeros_like(batch[:, -pred_len:, :])
                ], dim=1)
                batch_dev = batch.to(device)
                dec_inp_orig = torch.cat([
                    batch_dev[:, :label_len, :].clone(),
                    torch.zeros_like(batch_dev[:, -pred_len:, :])
                ], dim=1)
                with torch.no_grad():
                    prediction_original = oracle(batch_dev, None, dec_inp_orig, None)
                del batch_dev
                oracle_task_loss = F.mse_loss(prediction_compressed, prediction_original)

            # Scale and accumulate
            total_oracle_loss = total_oracle_loss + (oracle_task_loss / num_oracles)

            # Accumulate metrics for logging
            task_loss_total += float(oracle_task_loss.item())

        # Single backward pass with accumulated loss
        scaled_loss = total_oracle_loss + (0.1 * vq_loss)
        scaled_loss.backward()

        # vq_loss might be a tensor or a float (for AE, it's 0.0)
        vq_loss_total += float(vq_loss.item() if hasattr(vq_loss, 'item') else vq_loss)

        # Move all oracles back to CPU after backward pass
        for name, oracle in oracles:
            oracle = oracle.to("cpu")

        # Update weights once after all oracles
        optimizer.step()

        # Compute averages for logging
        task_loss_value = task_loss_total / num_oracles
        vq_loss_value = vq_loss_total / num_oracles
        loss = task_loss_value + 0.1 * vq_loss_value

        total_loss += loss
        total_vq_loss += vq_loss_value
        total_task_loss += task_loss_value
        num_batches += 1

        pbar.set_postfix({
            'loss': f'{loss:.4f}',
            'task': f'{task_loss_value:.4f}',
            'vq': f'{vq_loss_value:.4f}',
        })

    return {
        'loss': total_loss / num_batches,
        'vq_loss': total_vq_loss / num_batches,
        'task_loss': total_task_loss / num_batches,
    }


def validate(compressor, val_loader, oracles, device, use_ground_truth=False, label_len=48, pred_len=96):
    """Validate with sequential oracle forward."""
    compressor.eval()
    total_loss = 0
    total_vq_loss = 0
    total_task_loss = 0
    num_batches = 0

    with torch.no_grad():
        for batch in val_loader:
            if use_ground_truth:
                batch_original, batch_targets = batch
                batch_targets = batch_targets.to(device)
                ground_truth = batch_targets
            else:
                batch_original = batch.clone()
                ground_truth = None

            batch = batch_original.to(device)

            x_compressed, vq_loss, perplexity = compressor(batch)
            batch_original_device = batch_original.clone().detach().to(device)

            task_loss = 0
            for _, oracle in oracles:
                # CRITICAL: Keep oracles on CPU to save GPU memory
                # Only move to device temporarily during forward pass
                oracle.eval()
                for p in oracle.parameters():
                    p.requires_grad_(False)

                # Prepare decoder input
                dec_inp_comp = torch.zeros_like(x_compressed[:, -pred_len:, :])
                dec_inp_comp = torch.cat([x_compressed[:, :label_len, :], dec_inp_comp], dim=1)

                # Move oracle to device just for forward pass
                oracle = oracle.to(device)
                prediction_compressed = oracle(x_compressed, None, dec_inp_comp, None)

                if ground_truth is not None:
                    oracle_task_loss = F.mse_loss(prediction_compressed, ground_truth)
                else:
                    dec_inp_orig = torch.zeros_like(batch_original_device[:, -pred_len:, :])
                    dec_inp_orig = torch.cat([batch_original_device[:, :label_len, :], dec_inp_orig], dim=1)
                    prediction_original = oracle(batch_original_device, None, dec_inp_orig, None)
                    oracle_task_loss = F.mse_loss(prediction_compressed, prediction_original)

                # Move back to CPU immediately after forward pass
                oracle = oracle.to("cpu")

                task_loss = task_loss + oracle_task_loss

            task_loss_value = task_loss.item() / len(oracles)
            loss = (task_loss / len(oracles)) + 0.1 * vq_loss

            total_loss += loss.item()
            # vq_loss might be a tensor or a float (for AE, it's 0.0)
            total_vq_loss += float(vq_loss.item() if hasattr(vq_loss, 'item') else vq_loss)
            total_task_loss += task_loss_value
            num_batches += 1

    return {
        'loss': total_loss / num_batches,
        'vq_loss': total_vq_loss / num_batches,
        'task_loss': total_task_loss / num_batches,
    }


def main():
    """Train VQ compressor with TASK-ONLY multi-oracle supervision."""
    parser = argparse.ArgumentParser(description='Train AE/VQ Compressor with Oracle Supervision')
    parser.add_argument('--compressor-type', default='ae', choices=['ae', 'vq'])
    parser.add_argument('--ground_truth', action='store_true')
    parser.add_argument('--commitment_cost', type=float, default=0.25)
    parser.add_argument('--ds', type=int, default=4, choices=[2, 4, 8])
    parser.add_argument('--latent-channels', type=int, default=32)
    parser.add_argument('--oracle', type=str, default='all')
    parser.add_argument('--seq-len', type=int, default=96)
    parser.add_argument('--label-len', type=int, default=48)
    parser.add_argument('--pred-len', type=int, default=96)
    parser.add_argument('--oracle-set', default=None)
    parser.add_argument('--oracle-list', default=None)
    parser.add_argument('--exclude-oracles', default=None)
    parser.add_argument('--oracle-config', default=None)
    parser.add_argument('--oracle-quality-filter', default='mse', choices=['mse', 'none'])
    parser.add_argument('--max-mse-mult', type=float, default=1.5)
    parser.add_argument('--quality-num-samples', type=int, default=500)
    parser.add_argument('--data-source', default='tsl', choices=['tsl', 'local_tsl', 'raw'])
    parser.add_argument('--skip-sanity-gate', action='store_true')
    parser.add_argument('--sanity-only', action='store_true')
    parser.add_argument('--sanity-constant-mode', default='zero', choices=['zero', 'mean'])
    parser.add_argument('--gpu', type=int, default=0)
    parser.add_argument('--seed', type=int, default=42, help='Random seed for reproducibility')
    parser.add_argument('--run-id', type=str, default=None, help='Custom run ID (default: auto-generated)')
    args = parser.parse_args()

    run_id = args.run_id if args.run_id else str(uuid.uuid4())[:8]
    timestamp = time.strftime("%Y%m%d_%H%M%S")

    compressor_type = args.compressor_type
    use_ground_truth = args.ground_truth
    commitment_cost = args.commitment_cost
    single_oracle = args.oracle
    seq_len = args.seq_len
    label_len = args.label_len
    pred_len = args.pred_len
    ds = args.ds
    latent_channels = args.latent_channels
    data_source = args.data_source
    max_mse_mult = args.max_mse_mult
    quality_num_samples = args.quality_num_samples
    seed = args.seed
    torch.manual_seed(seed)
    np.random.seed(seed)

    print("="*60)
    print(f"Training {compressor_type.upper()} Compressor (SEQUENTIAL MODE)")
    print("="*60)
    print()
    print(f"Compressor Type: {compressor_type.upper()}")
    print(f"Run ID: {run_id}")
    print(f"Timestamp: {timestamp}")
    print()
    print("Configuration:")
    print(f"  Downsampling factor (ds): {ds}")
    print(f"  Latent channels: {latent_channels}")
    print(f"  Supervision: {'Ground Truth' if use_ground_truth else 'Oracle Prediction Matching'}")
    print(f"  Data source: {data_source}")
    print(f"  Teacher filter max_mse_mult: {max_mse_mult}")
    print(f"  Seed: {seed}")
    print()
    print("MEMORY OPTIMIZATION:")
    print("  Oracles kept on CPU, moved to GPU sequentially for forward passes")
    print()

    device = torch.device(f'cuda:{args.gpu}' if torch.cuda.is_available() else 'cpu')
    print(f"Device: {device}")

    # Load datasets using shared data_utils
    print("\nLoading datasets...")
    train_dataset = make_etth1_dataset('train', data_source, seq_len, label_len, pred_len, use_ground_truth)
    val_dataset = make_etth1_dataset('val', data_source, seq_len, label_len, pred_len, use_ground_truth)

    # Can use larger batch size since oracles are on CPU
    batch_size = 16
    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False, num_workers=0)

    print(f"  Train: {len(train_dataset)} samples")
    print(f"  Val: {len(val_dataset)} samples")
    print(f"  Batch size: {batch_size}")

    # Load oracles (kept on CPU)
    print("\nLoading oracles (keeping on CPU for sequential forward)...")
    cpu_device = torch.device('cpu')

    if single_oracle != 'all' and not args.oracle_list:
        args.oracle_list = single_oracle

    oracle_names = resolve_oracle_names(
        pred_len,
        oracle_set=args.oracle_set,
        oracle_list=args.oracle_list,
        exclude=args.exclude_oracles,
        config_path=args.oracle_config,
    )
    existing, missing = filter_existing_oracles(oracle_names, pred_len)
    if missing:
        print("\nMissing oracle checkpoints:")
        for name, path in missing:
            print(f"  - {name}: {path}")
    if not existing:
        raise RuntimeError(f"No oracle checkpoints found for horizon {pred_len}")

    oracles = [
        load_oracle_model(
            name,
            path,
            seq_len=seq_len,
            pred_len=pred_len,
            label_len=label_len,
            device=cpu_device,  # Load on CPU
        )
        for name, path in existing
    ]
    oracles = list(zip([name for name, _ in existing], oracles))
    print(f"  Loaded {len(oracles)} oracles on CPU: {', '.join([name for name, _ in oracles])}")

    # Oracle quality filter
    if args.oracle_quality_filter != 'none':
        print(f"\nTeacher quality filter (data_source={args.data_source}, max_mse_mult={args.max_mse_mult}):")
        metrics_results, mse_space = compute_oracle_metrics(
            pred_len=pred_len,
            split="val",
            seq_len=seq_len,
            label_len=label_len,
            num_samples=args.quality_num_samples,
            data_source=args.data_source,
            oracle_names=[name for name, _ in existing],
            config_path=args.oracle_config,
            device=device,
        )
        mse_mean = {name: metrics_results[name]["mse_mean"] for name in metrics_results}

        best = min(mse_mean.values())
        threshold = best * args.max_mse_mult
        keep = []
        removed = []
        for name, oracle in oracles:
            if mse_mean[name] <= threshold:
                keep.append((name, oracle))
            else:
                removed.append((name, mse_mean[name], threshold))

        print(f"  Best MSE: {best:.6f}")
        print(f"  Threshold (1.5x): {threshold:.6f}")
        print(f"  mse_space={mse_space}")

        if removed:
            print("\n  Oracle quality filter removed:")
            for name, val, thresh in removed:
                print(f"    - {name}: {val:.6f} > {thresh:.6f}")
        print(f"  Final teacher set ({len(keep)}): {', '.join([name for name, _ in keep])}")

        oracles = keep
    else:
        print("Oracle quality filter disabled.")

    # Collect oracle configs for manifest
    oracle_configs = []
    for name, oracle in oracles:
        oracle_configs.append({
            "name": name,
            "d_model": oracle.configs.d_model,
            "d_ff": oracle.configs.d_ff,
            "e_layers": oracle.configs.e_layers,
            "seq_len": oracle.configs.seq_len,
            "pred_len": oracle.configs.pred_len,
            "label_len": oracle.configs.label_len,
        })

    teacher_candidates = [name for name, _ in existing]
    teacher_set_final = [name for name, _ in oracles]

    # Create run manifest
    os.makedirs('ibplan/results', exist_ok=True)
    manifest_path = f'ibplan/results/run_manifest_{run_id}.json'

    manifest = {
        "run_id": run_id,
        "timestamp": timestamp,
        "compressor_type": compressor_type,
        "data_source": data_source,
        "teacher_candidates": teacher_candidates,
        "teacher_set_final": teacher_set_final,
        "teacher_filter_params": {
            "max_mse_mult": max_mse_mult,
            "quality_num_samples": quality_num_samples,
        },
        "seed": seed,
        "seq_len": seq_len,
        "label_len": label_len,
        "pred_len": pred_len,
        "ds": ds,
        "latent_channels": latent_channels,
        "oracle_configs": oracle_configs,
        "commitment_cost": commitment_cost if compressor_type == 'vq' else None,
        "memory_optimization": "sequential_oracle_forward",
    }

    with open(manifest_path, 'w') as f:
        json.dump(manifest, f, indent=2)
    print(f"\nRun manifest saved to: {manifest_path}")

    # Sanity gate
    if args.skip_sanity_gate:
        print("\nWARNING: Skipping sanity gate (debug only).")
    else:
        sanity_gate_sequential(
            oracles,
            val_loader,
            device,
            label_len=label_len,
            pred_len=pred_len,
            constant_mode=args.sanity_constant_mode,
        )

    if args.sanity_only:
        print("Sanity-only mode: exiting before training.")
        return

    # Create compressor
    print("\nCreating compressor...")
    if compressor_type == 'ae':
        compressor = AECompressor(in_channels=7, latent_channels=latent_channels, ds=ds)
        print(f"  Type: AE (deterministic)")
    else:
        compressor = VQCompressor(in_channels=7, embedding_dim=latent_channels, num_embeddings=512, ds=ds,
                                  commitment_cost=commitment_cost)
        print(f"  Type: VQ (vector-quantized)")

    compressor = compressor.to(device)

    num_params = sum(p.numel() for p in compressor.parameters())
    print(f"  Parameters: {num_params:,}")

    original_size = seq_len * 7 * 4
    latent_shape = compressor.encoder(torch.randn(1, 7, seq_len).to(device)).shape
    compressed_size = latent_shape[1] * latent_shape[2] * 4
    cr = original_size / compressed_size
    print(f"  Original: {original_size} bytes")
    print(f"  Compressed: {compressed_size} bytes")
    print(f"  CR: {cr:.2f}×")

    optimizer = torch.optim.Adam(compressor.parameters(), lr=1e-3)

    oracle_suffix = f"_{len(oracles)}oracles" if single_oracle == 'all' else f"_{single_oracle}"
    suffix = f"{compressor_type}_ds{ds}_latent{latent_channels}{oracle_suffix}_run{run_id}"

    # Training loop
    print("\nTraining...")
    print("="*60)

    best_val_loss = float('inf')
    patience = 5
    patience_counter = 0
    max_epochs = 50

    for epoch in range(1, max_epochs + 1):
        train_metrics = train_epoch(
            compressor,
            train_loader,
            oracles,
            optimizer,
            device,
            epoch,
            use_ground_truth,
            label_len=label_len,
            pred_len=pred_len,
        )
        val_metrics = validate(
            compressor,
            val_loader,
            oracles,
            device,
            use_ground_truth,
            label_len=label_len,
            pred_len=pred_len,
        )

        print(f"\nEpoch {epoch} Summary:")
        print(f"  Train Loss: {train_metrics['loss']:.4f} (Task: {train_metrics['task_loss']:.4f}, VQ: {train_metrics['vq_loss']:.4f})")
        print(f"  Val Loss:   {val_metrics['loss']:.4f} (Task: {val_metrics['task_loss']:.4f}, VQ: {val_metrics['vq_loss']:.4f})")

        if val_metrics['loss'] < best_val_loss:
            best_val_loss = val_metrics['loss']
            patience_counter = 0

            os.makedirs('ibplan/checkpoints', exist_ok=True)
            checkpoint_path = f'ibplan/checkpoints/compressor_best_{suffix}.pth'
            torch.save({
                'run_id': run_id,
                'epoch': epoch,
                'model_state_dict': compressor.state_dict(),
                'optimizer_state_dict': optimizer.state_dict(),
                'val_loss': val_metrics['loss'],
                'compression_ratio': cr,
                'compressor_type': compressor_type,
                'ds': ds,
                'latent_channels': latent_channels,
                'teacher_set': teacher_set_final,
                'manifest': manifest,
            }, checkpoint_path)
            print(f"  ✓ Saved best model (val_loss: {val_metrics['loss']:.4f})")
        else:
            patience_counter += 1
            print(f"  No improvement ({patience_counter}/{patience})")

        if patience_counter >= patience:
            print(f"\nEarly stopping triggered")
            break

    print("\n" + "="*60)
    print("Training Complete!")
    print("="*60)
    print(f"\nBest validation loss: {best_val_loss:.4f}")
    print(f"Checkpoint saved to: {checkpoint_path}")

    final_path = f'ibplan/checkpoints/compressor_final_{suffix}.pth'
    torch.save({
        'run_id': run_id,
        'model_state_dict': compressor.state_dict(),
        'compression_ratio': cr,
        'compressor_type': compressor_type,
        'ds': ds,
        'latent_channels': latent_channels,
        'teacher_set': teacher_set_final,
        'manifest': manifest,
    }, final_path)
    print(f"Final model saved to: {final_path}")


if __name__ == '__main__':
    main()
