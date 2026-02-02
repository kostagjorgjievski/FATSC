"""
Frozen AE Compressor Architectures for Checkpoint Loading.

These classes are VERSIONED and MUST NOT be edited.
If architecture changes are needed, create NEW classes with new version numbers.

- AECompressorV0: Architecture used for initial training (has Conv1d final layer bug)
- AECompressorV1: Fixed architecture (ConvTranspose1d throughout)

All models use:
- Input: [batch, seq_len, 7] (ETTh1 has 7 features)
- Output: [batch, seq_len, 7] (same shape as input)
- Latent: float32 tensor of shape [batch, latent_channels, seq_len/ds]

Author: Claude Sonnet 4.5
Date: 2025-01-31
Commit: ce86b3c
"""
import torch
import torch.nn as nn


class AECompressorV0(nn.Module):
    """
    AE Compressor V0 - Architecture used for initial checkpoint training.

    NOTE: ds=2 has a bug where the final decoder layer is Conv1d with stride=1
    instead of ConvTranspose1d with stride=2. ds=4 and ds=8 use ConvTranspose1d
    throughout (correct). This matches the trained checkpoints exactly.

    Use this for loading existing checkpoints only.
    """
    def __init__(self, in_channels=7, latent_channels=32, ds=4):
        super().__init__()
        self.ds = ds
        self.latent_channels = latent_channels

        if ds == 2:
            # 3 encoder layers: 7->32 (s=1), 32->64 (s=2), 64->latent (s=2)
            self.encoder = nn.Sequential(
                nn.Conv1d(in_channels, 32, kernel_size=3, stride=1, padding=1),
                nn.ReLU(inplace=False),
                nn.Conv1d(32, 64, kernel_size=3, stride=2, padding=1),
                nn.ReLU(inplace=False),
                nn.Conv1d(64, latent_channels, kernel_size=3, stride=2, padding=1),
            )
            # 3 decoder layers with final Conv1d (BUG - should be ConvTranspose1d)
            self.decoder = nn.Sequential(
                nn.ConvTranspose1d(latent_channels, 64, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(inplace=False),
                nn.ConvTranspose1d(64, 32, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(inplace=False),
                nn.Conv1d(32, in_channels, kernel_size=3, stride=1, padding=1),  # BUG: should be ConvTranspose1d
            )

        elif ds == 4:
            # 4 encoder layers: 7->32 (s=2), 32->64 (s=2), 64->128 (s=2), 128->latent (s=1)
            self.encoder = nn.Sequential(
                nn.Conv1d(in_channels, 32, kernel_size=3, stride=2, padding=1),
                nn.ReLU(inplace=False),
                nn.Conv1d(32, 64, kernel_size=3, stride=2, padding=1),
                nn.ReLU(inplace=False),
                nn.Conv1d(64, 128, kernel_size=3, stride=2, padding=1),
                nn.ReLU(inplace=False),
                nn.Conv1d(128, latent_channels, kernel_size=3, stride=1, padding=1),
            )
            # 4 decoder layers with final ConvTranspose1d
            self.decoder = nn.Sequential(
                nn.ConvTranspose1d(latent_channels, 128, kernel_size=3, stride=1, padding=1),
                nn.ReLU(inplace=False),
                nn.ConvTranspose1d(128, 64, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(inplace=False),
                nn.ConvTranspose1d(64, 32, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(inplace=False),
                nn.ConvTranspose1d(32, in_channels, kernel_size=3, stride=2, padding=1, output_padding=1),
            )

        elif ds == 8:
            # 5 encoder layers: 7->32 (s=2), 32->64 (s=2), 64->128 (s=2), 128->256 (s=2), 256->latent (s=1)
            self.encoder = nn.Sequential(
                nn.Conv1d(in_channels, 32, kernel_size=3, stride=2, padding=1),
                nn.ReLU(inplace=False),
                nn.Conv1d(32, 64, kernel_size=3, stride=2, padding=1),
                nn.ReLU(inplace=False),
                nn.Conv1d(64, 128, kernel_size=3, stride=2, padding=1),
                nn.ReLU(inplace=False),
                nn.Conv1d(128, 256, kernel_size=3, stride=2, padding=1),
                nn.ReLU(inplace=False),
                nn.Conv1d(256, latent_channels, kernel_size=3, stride=1, padding=1),
            )
            # 5 decoder layers with final ConvTranspose1d
            self.decoder = nn.Sequential(
                nn.ConvTranspose1d(latent_channels, 256, kernel_size=3, stride=1, padding=1),
                nn.ReLU(inplace=False),
                nn.ConvTranspose1d(256, 128, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(inplace=False),
                nn.ConvTranspose1d(128, 64, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(inplace=False),
                nn.ConvTranspose1d(64, 32, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(inplace=False),
                nn.ConvTranspose1d(32, in_channels, kernel_size=3, stride=2, padding=1, output_padding=1),
            )
        else:
            raise ValueError(f"Unsupported ds: {ds}")

    def forward(self, x):
        x = x.transpose(1, 2)
        z = self.encoder(x)
        output = self.decoder(z)
        output = output.transpose(1, 2)
        return output, 0.0, 1.0


class AECompressorV1(nn.Module):
    """
    AE Compressor V1 - Fixed architecture with ConvTranspose1d throughout.

    This is the CORRECT architecture. All future training should use this.
    """
    def __init__(self, in_channels=7, latent_channels=32, ds=4):
        super().__init__()
        self.ds = ds
        self.latent_channels = latent_channels

        if ds == 2:
            self.encoder = nn.Sequential(
                nn.Conv1d(in_channels, 32, kernel_size=3, stride=1, padding=1),
                nn.ReLU(inplace=False),
                nn.Conv1d(32, 64, kernel_size=3, stride=2, padding=1),
                nn.ReLU(inplace=False),
                nn.Conv1d(64, latent_channels, kernel_size=3, stride=2, padding=1),
            )
            self.decoder = nn.Sequential(
                nn.ConvTranspose1d(latent_channels, 64, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(inplace=False),
                nn.ConvTranspose1d(64, 32, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(inplace=False),
                nn.ConvTranspose1d(32, in_channels, kernel_size=3, stride=2, padding=1, output_padding=1),
            )

        elif ds == 4:
            self.encoder = nn.Sequential(
                nn.Conv1d(in_channels, 32, kernel_size=3, stride=2, padding=1),
                nn.ReLU(inplace=False),
                nn.Conv1d(32, 64, kernel_size=3, stride=2, padding=1),
                nn.ReLU(inplace=False),
                nn.Conv1d(64, 128, kernel_size=3, stride=2, padding=1),
                nn.ReLU(inplace=False),
                nn.Conv1d(128, latent_channels, kernel_size=3, stride=1, padding=1),
            )
            self.decoder = nn.Sequential(
                nn.ConvTranspose1d(latent_channels, 128, kernel_size=3, stride=1, padding=1),
                nn.ReLU(inplace=False),
                nn.ConvTranspose1d(128, 64, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(inplace=False),
                nn.ConvTranspose1d(64, 32, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(inplace=False),
                nn.ConvTranspose1d(32, in_channels, kernel_size=3, stride=2, padding=1, output_padding=1),
            )

        elif ds == 8:
            self.encoder = nn.Sequential(
                nn.Conv1d(in_channels, 32, kernel_size=3, stride=2, padding=1),
                nn.ReLU(inplace=False),
                nn.Conv1d(32, 64, kernel_size=3, stride=2, padding=1),
                nn.ReLU(inplace=False),
                nn.Conv1d(64, 128, kernel_size=3, stride=2, padding=1),
                nn.ReLU(inplace=False),
                nn.Conv1d(128, 256, kernel_size=3, stride=2, padding=1),
                nn.ReLU(inplace=False),
                nn.Conv1d(256, latent_channels, kernel_size=3, stride=1, padding=1),
            )
            self.decoder = nn.Sequential(
                nn.ConvTranspose1d(latent_channels, 256, kernel_size=3, stride=1, padding=1),
                nn.ReLU(inplace=False),
                nn.ConvTranspose1d(256, 128, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(inplace=False),
                nn.ConvTranspose1d(128, 64, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(inplace=False),
                nn.ConvTranspose1d(64, 32, kernel_size=3, stride=2, padding=1, output_padding=1),
                nn.ReLU(inplace=False),
                nn.ConvTranspose1d(32, in_channels, kernel_size=3, stride=2, padding=1, output_padding=1),
            )
        else:
            raise ValueError(f"Unsupported ds: {ds}")

    def forward(self, x):
        x = x.transpose(1, 2)
        z = self.encoder(x)
        output = self.decoder(z)
        output = output.transpose(1, 2)
        return output, 0.0, 1.0
