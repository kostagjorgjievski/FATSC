#!/usr/bin/env python3
"""
Train FATSC codec using teacher T* at H96.

This script trains the FATSC codec with task-aware reconstruction:
    L = λ L_task + (1-λ) L_recon

Supports multiple rates (Cz ∈ {2, 4, 8}) and lambda values (λ ∈ {0.0, 0.1, 1.0}).

This is a scaffold - actual codec implementation should be imported from:
- src/codec/ (if implementing locally)
- paper_bundle/ibplan/scripts/ (if reusing existing code)

Use --dry-run to validate config and create a run folder.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import torch

SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent

# TODO: Import codec implementation from appropriate location
# Option 1: Local implementation in src/codec/
# Option 2: Reuse from paper_bundle/ibplan/scripts/


@dataclass
class CodecConfig:
    """Codec configuration parameters."""
    dataset: str
    horizon: int
    teacher_name: str
    teacher_ckpt_path: str
    teacher_val_mse: float

    # Rate parameters
    cz: int  # Latent channels ∈ {2, 4, 8}
    ds: int = 4  # Downsampling factor
    quant: str = "fp16"  # Quantization: fp16, uint8, etc.

    # Loss weighting
    lambda_task: float = 0.1  # λ ∈ {0.0, 0.1, 1.0}

    # Training parameters
    seed: int = 42
    epochs: int = 50
    batch_size: int = 16
    learning_rate: float = 1e-3
    gpu: int = 0

    # Paths
    data_root: str = "data/processed"
    runs_root: str = "runs"


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Train FATSC codec with task-aware reconstruction"
    )
    parser.add_argument("--dataset", required=True, help="Dataset name (e.g., ETTh1, electricity)")
    parser.add_argument("--horizon", type=int, default=96, help="Forecasting horizon (default: 96)")
    parser.add_argument("--teacher", required=True, help="Teacher model name (e.g., PatchTST)")
    parser.add_argument("--teacher-ckpt", required=True, help="Path to teacher checkpoint")

    # Rate parameters
    parser.add_argument("--cz", type=int, required=True, choices=[2, 4, 8],
                        help="Latent channels Cz ∈ {2, 4, 8}")
    parser.add_argument("--ds", type=int, default=4, help="Downsampling factor (default: 4)")
    parser.add_argument("--quant", default="fp16", help="Quantization method (default: fp16)")

    # Loss weighting
    parser.add_argument("--lambda-task", type=float, default=0.1, dest="lambda_task",
                        help="Task loss weight λ ∈ {0.0, 0.1, 1.0} (default: 0.1)")

    # Teacher validation MSE (for metadata)
    parser.add_argument("--teacher-val-mse", type=float, required=True,
                        help="Teacher validation MSE (from selection step)")

    # Training parameters
    parser.add_argument("--seed", type=int, default=42, help="Random seed (default: 42)")
    parser.add_argument("--epochs", type=int, default=50, help="Training epochs (default: 50)")
    parser.add_argument("--batch-size", type=int, default=16, help="Batch size (default: 16)")
    parser.add_argument("--lr", type=float, default=1e-3, help="Learning rate (default: 1e-3)")
    parser.add_argument("--gpu", type=int, default=0, help="GPU device ID (default: 0)")

    # Paths
    parser.add_argument("--data-root", default="data/processed",
                        help="Root directory for processed data (default: data/processed)")
    parser.add_argument("--runs-root", default="runs",
                        help="Root directory for run outputs (default: runs)")

    # Control
    parser.add_argument("--dry-run", action="store_true",
                        help="Validate config and create run folder without training")

    return parser.parse_args()


def create_run_dir(config: CodecConfig) -> tuple[Path, str]:
    """
    Create run directory with proper naming convention.

    Returns:
        (run_dir, run_id)
    """
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d_%H%M%S")
    run_id = (
        f"{timestamp}_{config.dataset}_h{config.horizon}_"
        f"teacher{config.teacher_name}_"
        f"cz{config.cz}_lam{config.lambda_task}_"
        f"seed{config.seed}"
    )

    runs_root = Path(config.runs_root)
    run_dir = runs_root / run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    (run_dir / "artifacts").mkdir(exist_ok=True)

    return run_dir, run_id


def save_config(config: CodecConfig, run_dir: Path, run_id: str) -> None:
    """Save configuration as YAML/JSON in run directory."""
    config_dict = {
        "run_id": run_id,
        "dataset": config.dataset,
        "horizon": config.horizon,
        "teacher_name": config.teacher_name,
        "teacher_ckpt_path": config.teacher_ckpt_path,
        "teacher_val_mse": config.teacher_val_mse,
        "cz": config.cz,
        "ds": config.ds,
        "quant": config.quant,
        "lambda_task": config.lambda_task,
        "seed": config.seed,
        "epochs": config.epochs,
        "batch_size": config.batch_size,
        "learning_rate": config.learning_rate,
        "gpu": config.gpu,
        "data_root": config.data_root,
        "runs_root": config.runs_root,
        "created_at": datetime.now(timezone.utc).isoformat() + "Z",
    }

    # Save as JSON (can be converted to YAML if needed)
    config_path = run_dir / "config.yaml"
    config_path.write_text(json.dumps(config_dict, indent=2))

    print(f"[config] saved to {config_path}")


def load_teacher_model(config: CodecConfig) -> torch.nn.Module:
    """
    Load teacher model for task supervision.

    This is a stub - actual implementation depends on the teacher model type.
    For Time-Series-Library models, use the appropriate loader.
    """
    # TODO: Implement teacher loading
    # Option 1: Load from paper_bundle/ibplan/scripts/oracle_utils.py
    # Option 2: Load from third_party/Time-Series-Library/models/

    print(f"[teacher] loading {config.teacher_name} from {config.teacher_ckpt_path}")
    raise NotImplementedError("Teacher loading not yet implemented")


def create_codec_model(config: CodecConfig) -> torch.nn.Module:
    """
    Create FATSC codec model.

    This is a stub - actual implementation should be imported.
    See:
    - paper_bundle/ibplan/scripts/train_compressor.py for AE/VQ implementations
    - Copy/reuse VQCompressor or AECompressor as needed
    """
    # TODO: Implement codec creation
    # - Encoder: downsampling conv layers
    # - Quantization: VQ or deterministic
    # - Decoder: upsampling conv layers

    print(f"[codec] creating codec with Cz={config.cz}, ds={config.ds}")
    raise NotImplementedError("Codec model creation not yet implemented")


def create_datasets(config: CodecConfig) -> tuple[torch.utils.data.DataLoader, torch.utils.data.DataLoader]:
    """
    Create training and validation datasets.

    This is a stub - actual implementation should load processed data.
    """
    # TODO: Implement dataset loading
    # - Load from {config.data_root}/{config.dataset}/
    # - Create DataLoader objects
    # - Support seq_len=96, label_len=48, pred_len=96

    print(f"[data] loading {config.dataset} from {config.data_root}")
    raise NotImplementedError("Dataset loading not yet implemented")


def compute_task_loss(
    codec_output: torch.Tensor,
    teacher_output: torch.Tensor
) -> torch.Tensor:
    """
    Compute task loss (teacher supervision).

    Args:
        codec_output: Decoded time series from codec
        teacher_output: Teacher's predictions on original input

    Returns:
        Task loss (MSE between codec-decoded predictions and teacher predictions)
    """
    return torch.nn.functional.mse_loss(codec_output, teacher_output)


def compute_recon_loss(
    codec_output: torch.Tensor,
    original_input: torch.Tensor
) -> torch.Tensor:
    """
    Compute reconstruction loss.

    Args:
        codec_output: Decoded time series from codec
        original_input: Original input time series

    Returns:
        Reconstruction loss (MSE between codec output and original input)
    """
    return torch.nn.functional.mse_loss(codec_output, original_input)


def train_epoch(
    codec: torch.nn.Module,
    teacher: torch.nn.Module,
    train_loader: torch.utils.data.DataLoader,
    optimizer: torch.optim.Optimizer,
    device: torch.device,
    config: CodecConfig,
    epoch: int,
) -> dict[str, float]:
    """
    Train for one epoch.

    Args:
        codec: FATSC codec model
        teacher: Teacher model for task supervision
        train_loader: Training data loader
        optimizer: Optimizer
        device: Device (CPU or CUDA)
        config: Codec configuration
        epoch: Current epoch number

    Returns:
        Dictionary with metrics: loss, task_loss, recon_loss
    """
    codec.train()
    teacher.eval()

    total_loss = 0.0
    total_task_loss = 0.0
    total_recon_loss = 0.0
    num_batches = 0

    for batch in train_loader:
        # TODO: Implement training loop
        # 1. Get batch data (x)
        # 2. Encode through codec: z = codec.encoder(x)
        # 3. Decode through codec: x_hat = codec.decoder(z)
        # 4. Get teacher predictions on original input: y_teacher = teacher(x)
        # 5. Get predictions on decoded output: y_codec = teacher(x_hat)
        # 6. Compute losses:
        #    - L_task = MSE(y_codec, y_teacher)
        #    - L_recon = MSE(x_hat, x)
        # 7. Combined loss: L = λ * L_task + (1-λ) * L_recon
        # 8. Backward and optimize

        # TODO: Remove this stub
        raise NotImplementedError("Training loop not yet implemented")

    return {
        "loss": total_loss / num_batches,
        "task_loss": total_task_loss / num_batches,
        "recon_loss": total_recon_loss / num_batches,
    }


def validate(
    codec: torch.nn.Module,
    teacher: torch.nn.Module,
    val_loader: torch.utils.data.DataLoader,
    device: torch.device,
    config: CodecConfig,
) -> dict[str, float]:
    """
    Validate codec model.

    Args:
        codec: FATSC codec model
        teacher: Teacher model for task supervision
        val_loader: Validation data loader
        device: Device (CPU or CUDA)
        config: Codec configuration

    Returns:
        Dictionary with metrics: loss, task_loss, recon_loss
    """
    codec.eval()
    teacher.eval()

    total_loss = 0.0
    total_task_loss = 0.0
    total_recon_loss = 0.0
    num_batches = 0

    with torch.no_grad():
        for batch in val_loader:
            # TODO: Implement validation loop (similar to training but no backward)

            # TODO: Remove this stub
            raise NotImplementedError("Validation loop not yet implemented")

    return {
        "loss": total_loss / num_batches,
        "task_loss": total_task_loss / num_batches,
        "recon_loss": total_recon_loss / num_batches,
    }


def save_checkpoint(
    codec: torch.nn.Module,
    optimizer: torch.optim.Optimizer,
    metrics: dict[str, float],
    epoch: int,
    config: CodecConfig,
    run_dir: Path,
    is_best: bool = False,
) -> None:
    """
    Save codec checkpoint with rate/lambda in filename.

    Args:
        codec: Codec model
        optimizer: Optimizer
        metrics: Validation metrics
        epoch: Current epoch
        config: Codec configuration
        run_dir: Run directory
        is_best: Whether this is the best model so far
    """
    checkpoint = {
        "epoch": epoch,
        "model_state_dict": codec.state_dict(),
        "optimizer_state_dict": optimizer.state_dict(),
        "metrics": metrics,
        "config": {
            "cz": config.cz,
            "ds": config.ds,
            "quant": config.quant,
            "lambda_task": config.lambda_task,
        },
    }

    # Filename includes rate and lambda
    if is_best:
        filename = f"codec_best_cz{config.cz}_lam{config.lambda_task}_seed{config.seed}.pth"
    else:
        filename = f"codec_final_cz{config.cz}_lam{config.lambda_task}_seed{config.seed}.pth"

    checkpoint_path = run_dir / "artifacts" / filename
    torch.save(checkpoint, checkpoint_path)

    print(f"[checkpoint] saved to {checkpoint_path}")


def main() -> None:
    """Main training function."""
    args = parse_args()

    # Create configuration
    config = CodecConfig(
        dataset=args.dataset,
        horizon=args.horizon,
        teacher_name=args.teacher,
        teacher_ckpt_path=args.teacher_ckpt,
        teacher_val_mse=args.teacher_val_mse,
        cz=args.cz,
        ds=args.ds,
        quant=args.quant,
        lambda_task=args.lambda_task,
        seed=args.seed,
        epochs=args.epochs,
        batch_size=args.batch_size,
        learning_rate=args.lr,
        gpu=args.gpu,
        data_root=args.data_root,
        runs_root=args.runs_root,
    )

    print("="*60)
    print("FATSC Codec Training")
    print("="*60)
    print(f"Dataset: {config.dataset}")
    print(f"Horizon: {config.horizon}")
    print(f"Teacher: {config.teacher_name} (val_mse={config.teacher_val_mse:.6f})")
    print(f"Rate: Cz={config.cz}, ds={config.ds}, quant={config.quant}")
    print(f"Lambda: {config.lambda_task}")
    print(f"Seed: {config.seed}")
    print("="*60)
    print()

    # Create run directory
    run_dir, run_id = create_run_dir(config)

    # Save configuration
    save_config(config, run_dir, run_id)

    if args.dry_run:
        (run_dir / "DONE.txt").write_text("DRY RUN ONLY\n")
        print(f"[dry-run] created run directory: {run_dir}")
        print(f"[dry-run] config saved to: {run_dir / 'config.yaml'}")
        print(f"[dry-run] skipping training")
        return

    # Set random seeds
    torch.manual_seed(config.seed)
    # TODO: Add numpy seed if using numpy

    # Setup device
    device = torch.device(f"cuda:{config.gpu}" if torch.cuda.is_available() else "cpu")
    print(f"[device] using {device}")

    # Load teacher model
    print()
    teacher = load_teacher_model(config)
    teacher = teacher.to(device)

    # Create codec model
    print()
    codec = create_codec_model(config)
    codec = codec.to(device)

    # Print model parameters
    num_params = sum(p.numel() for p in codec.parameters())
    print(f"[codec] parameters: {num_params:,}")

    # Create datasets
    print()
    train_loader, val_loader = create_datasets(config)
    print(f"[data] train batches: {len(train_loader)}")
    print(f"[data] val batches: {len(val_loader)}")

    # Setup optimizer
    optimizer = torch.optim.Adam(codec.parameters(), lr=config.learning_rate)

    # Training loop
    print()
    print("="*60)
    print("Training")
    print("="*60)

    best_val_loss = float("inf")
    patience = 5
    patience_counter = 0

    for epoch in range(1, config.epochs + 1):
        print(f"\nEpoch {epoch}/{config.epochs}")

        # Train
        train_metrics = train_epoch(
            codec, teacher, train_loader, optimizer, device, config, epoch
        )

        # Validate
        val_metrics = validate(codec, teacher, val_loader, device, config)

        # Print metrics
        print(f"  Train loss: {train_metrics['loss']:.4f} "
              f"(task: {train_metrics['task_loss']:.4f}, "
              f"recon: {train_metrics['recon_loss']:.4f})")
        print(f"  Val loss:   {val_metrics['loss']:.4f} "
              f"(task: {val_metrics['task_loss']:.4f}, "
              f"recon: {val_metrics['recon_loss']:.4f})")

        # Check for improvement
        if val_metrics["loss"] < best_val_loss:
            best_val_loss = val_metrics["loss"]
            patience_counter = 0
            save_checkpoint(codec, optimizer, val_metrics, epoch, config, run_dir, is_best=True)
            print(f"  ✓ Best model saved (val_loss: {best_val_loss:.4f})")
        else:
            patience_counter += 1
            print(f"  No improvement ({patience_counter}/{patience})")

        # Early stopping
        if patience_counter >= patience:
            print(f"\nEarly stopping triggered")
            break

    # Save final checkpoint
    save_checkpoint(codec, optimizer, val_metrics, epoch, config, run_dir, is_best=False)

    # Save metrics to JSON
    metrics_path = run_dir / "metrics.json"
    final_metrics = {
        "best_val_loss": float(best_val_loss),
        "final_val_loss": float(val_metrics["loss"]),
        "final_val_task_loss": float(val_metrics["task_loss"]),
        "final_val_recon_loss": float(val_metrics["recon_loss"]),
    }
    metrics_path.write_text(json.dumps(final_metrics, indent=2))

    # Write DONE marker
    (run_dir / "DONE.txt").write_text(
        f"Training completed successfully\n"
        f"Best val loss: {best_val_loss:.6f}\n"
        f"Epochs: {epoch}\n"
    )

    print()
    print("="*60)
    print("Training Complete!")
    print("="*60)
    print(f"Run directory: {run_dir}")
    print(f"Best val loss: {best_val_loss:.6f}")
    print(f"Checkpoints saved with rate/lambda in filename:")
    print(f"  - codec_best_cz{config.cz}_lam{config.lambda_task}_seed{config.seed}.pth")
    print(f"  - codec_final_cz{config.cz}_lam{config.lambda_task}_seed{config.seed}.pth")


if __name__ == "__main__":
    main()
