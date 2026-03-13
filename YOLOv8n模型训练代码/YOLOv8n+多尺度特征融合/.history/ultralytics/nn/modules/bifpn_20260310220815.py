# Ultralytics 🚀 AGPL-3.0 License - https://ultralytics.com/license
"""
BiFPN (Bidirectional Feature Pyramid Network) module for multi-scale feature fusion.

This module implements learnable weighted feature fusion as described in:
EfficientDet: Scalable and Efficient Object Detection (Tan et al., 2020)

The mathematical formulation is:
P = (w1 * x1 + w2 * x2) / (w1 + w2 + epsilon)

where w1 and w2 are learnable weights, and epsilon is a small constant for numerical stability.
"""

import torch
import torch.nn as nn


class BiFPN(nn.Module):
    """
    Bidirectional Feature Pyramid Network (BiFPN) for weighted multi-scale feature fusion.

    Args:
        channels (int): Number of input/output channels.

    Attributes:
        w (nn.Parameter): Learnable weights for feature fusion.
        conv (nn.Conv2d): Convolution layer after fusion.
    """

    def __init__(self, channels):
        """Initialize BiFPN with learnable weights and convolution."""
        super().__init__()
        # Define learnable weights, initialized to 1
        self.w = nn.Parameter(torch.ones(2))
        # Convolution processing after feature fusion
        self.conv = nn.Conv2d(channels, channels, 3, 1, 1)

    def forward(self, x):
        """
        Forward pass for weighted feature fusion.

        Args:
            x (list[torch.Tensor]): List of input feature maps (typically 2 maps).

        Returns:
            torch.Tensor: Fused and processed feature map.
        """
        # x is a list of feature maps from multiple layers
        # Use ReLU to ensure weights are positive
        w = torch.relu(self.w)
        # Normalize weights to prevent training instability (add epsilon 1e-6)
        weight = w / (torch.sum(w) + 1e-6)

        # Multi-scale feature weighted fusion with normalized weights
        # x contains feature maps from multiple input layers
        x_fused = weight[0] * x[0] + weight[1] * x[1]

        return self.conv(x_fused)
