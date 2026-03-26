"""Minimal scaled dot-product self-attention for learning."""

from __future__ import annotations

import math

import torch
from torch import nn


class VanillaAttention(nn.Module):
    """Explicit self-attention over `(B, N, D)` sequences."""

    def __init__(self, embed_dim: int) -> None:
        super().__init__()
        self.embed_dim = embed_dim
        self.q_proj = nn.Linear(embed_dim, embed_dim)
        self.k_proj = nn.Linear(embed_dim, embed_dim)
        self.v_proj = nn.Linear(embed_dim, embed_dim)
        self.out_proj = nn.Linear(embed_dim, embed_dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if x.dim() != 3:
            raise ValueError(f"Expected input shape (B, N, D), got {tuple(x.shape)}")

        query = self.q_proj(x)
        key = self.k_proj(x)
        value = self.v_proj(x)

        scores = query @ key.transpose(-2, -1)
        scores = scores / math.sqrt(self.embed_dim)

        weights = torch.softmax(scores, dim=-1)
        output = weights @ value
        output = self.out_proj(output)
        return output

