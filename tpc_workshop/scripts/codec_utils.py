#!/usr/bin/env python3
"""
Real codec utility for AE compressor.
Supports serialization/deserialization of latents to fp16 with byte measurements.
"""
import torch
import numpy as np
import tempfile
import os
from typing import Tuple, Dict, Any
import struct


class AECodec:
    """Real codec for AE compressor with fp16 serialization."""

    def __init__(self, latent_channels: int, latent_len: int = 24):
        """
        Initialize codec.

        Args:
            latent_channels: Number of latent channels (Cz)
            latent_len: Length of latent sequence (Lz)
        """
        self.latent_channels = latent_channels
        self.latent_len = latent_len
        self.dtype = np.float16

    def encode(self, z: torch.Tensor) -> bytes:
        """
        Encode latent tensor to serialized bytes.

        Args:
            z: Latent tensor of shape (B, Cz, Lz)

        Returns:
            Serialized bytes containing:
            - Header: [magic, version, B, Cz, Lz, dtype_code]
            - Payload: fp16 latent data
        """
        # Convert to numpy and cast to fp16
        z_np = z.detach().cpu().numpy().astype(self.dtype)
        B, Cz, Lz = z_np.shape

        # Create header
        # Magic number (4 bytes) + version (1 byte) + B (4 bytes) + Cz (4 bytes) + Lz (4 bytes) + dtype (1 byte)
        magic = 0x41454344  # "AECD" in hex
        version = 1
        dtype_code = 2  # 2 = float16

        header = struct.pack(
            '<I B I I I B',
            magic, version, B, Cz, Lz, dtype_code
        )

        # Serialize payload
        payload = z_np.tobytes()

        # Combine
        serialized = header + payload

        return serialized

    def decode(self, serialized: bytes) -> torch.Tensor:
        """
        Decode serialized bytes back to latent tensor.

        Args:
            serialized: Serialized bytes from encode()

        Returns:
            Latent tensor of shape (B, Cz, Lz)
        """
        # Parse header
        header_format = '<I B I I I B'
        header_size = struct.calcsize(header_format)
        header = serialized[:header_size]

        magic, version, B, Cz, Lz, dtype_code = struct.unpack(header_format, header)

        # Validate
        if magic != 0x41454344:
            raise ValueError(f"Invalid magic number: {hex(magic)}")
        if version != 1:
            raise ValueError(f"Unsupported version: {version}")
        if dtype_code != 2:
            raise ValueError(f"Unsupported dtype code: {dtype_code}")
        if Cz != self.latent_channels or Lz != self.latent_len:
            raise ValueError(f"Shape mismatch: expected ({self.latent_channels}, {self.latent_len}), got ({Cz}, {Lz})")

        # Parse payload
        payload = serialized[header_size:]
        z_np = np.frombuffer(payload, dtype=np.float16).copy()  # Make writable copy
        z_np = z_np.reshape(B, Cz, Lz)

        # Convert back to torch tensor (fp32 for model compatibility)
        z = torch.from_numpy(z_np).float()  # Convert to fp32

        return z

    def get_bytes_info(self, serialized: bytes) -> Dict[str, Any]:
        """
        Get detailed byte accounting for serialized latent.

        Args:
            serialized: Serialized bytes from encode()

        Returns:
            Dictionary with bytes_payload, bytes_overhead, bytes_total
        """
        # Parse header
        header_format = '<IBB I I I B'
        header_size = struct.calcsize(header_format)

        bytes_overhead = header_size
        bytes_payload = len(serialized) - header_size
        bytes_total = len(serialized)

        # Calculate bits per timestep per variable
        # Original has 96 timesteps * 7 variables = 672 values
        # bits_per_timestep_per_var = 8 * bytes_total / (96 * 7)
        bits_per_timestep_per_var = 8 * bytes_total / (96 * 7)

        compression_factor = (96 * 7 * 4) / bytes_total  # fp32 original

        return {
            'bytes_payload': bytes_payload,
            'bytes_overhead': bytes_overhead,
            'bytes_total': bytes_total,
            'bits_per_timestep_per_var': bits_per_timestep_per_var,
            'compression_factor': compression_factor,
        }


def encode_with_codec(compressor, x: torch.Tensor) -> Tuple[torch.Tensor, bytes]:
    """
    Encode input through compressor and serialize latent.

    Args:
        compressor: Trained AE compressor
        x: Input tensor (B, T, C)

    Returns:
        (reconstructed, serialized_bytes)
    """
    # Encode through compressor
    with torch.no_grad():
        x_transposed = x.transpose(1, 2)  # (B, C, T)
        z = compressor.encoder(x_transposed)  # (B, Cz, Lz)
        output, _, _ = compressor(x)

    # Serialize latent
    codec = AECodec(latent_channels=z.shape[1], latent_len=z.shape[2])
    serialized = codec.encode(z)

    return output, serialized


def decode_with_codec(compressor, serialized: bytes) -> torch.Tensor:
    """
    Deserialize latent and decode through compressor.

    Args:
        compressor: Trained AE compressor
        serialized: Serialized latent bytes

    Returns:
        Reconstructed tensor (B, T, C)
    """
    # Deserialize latent
    codec = AECodec(latent_channels=compressor.encoder[-1].out_channels)
    z = codec.decode(serialized)

    # Move to same device as compressor
    device = next(compressor.parameters()).device
    z = z.to(device)

    # Decode through compressor
    with torch.no_grad():
        output = compressor.decoder(z)  # (B, C, T)
        x_hat = output.transpose(1, 2)  # (B, T, C)

    return x_hat


def get_codec_from_compressor(compressor) -> AECodec:
    """
    Extract codec parameters from trained compressor.

    Args:
        compressor: Trained AE compressor

    Returns:
        AECodec instance
    """
    # Get latent_channels from final encoder layer
    final_enc_idx = max([i for i, layer in enumerate(compressor.encoder)
                        if hasattr(layer, 'out_channels')])
    latent_channels = compressor.encoder[final_enc_idx].out_channels

    # Get latent_len from encoder stride pattern
    # ds=2 gives latent_len=24
    latent_len = 24

    return AECodec(latent_channels=latent_channels, latent_len=latent_len)
