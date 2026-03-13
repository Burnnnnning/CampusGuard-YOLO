# Ultralytics 🚀 AGPL-3.0 License - https://ultralytics.com/license
"""
CBAM (Convolutional Block Attention Module)

CBAM is a classic attention module that consists of two sub-modules:
1. Channel Attention: Determines which feature channels are more important
2. Spatial Attention: Determines which spatial locations in the image are more important

Reference: Woo et al., "CBAM: Convolutional Block Attention Module", ECCV 2018
"""

import torch
import torch.nn as nn


class ChannelAttention(nn.Module):
    """Channel Attention Module.

    Uses both average pooling and max pooling to extract channel-wise information,
    then applies shared MLP to compute attention weights.
    """

    def __init__(self, in_channels, reduction=16):
        """Initialize ChannelAttention module.

        Args:
            in_channels (int): Number of input channels.
            reduction (int): Reduction ratio for the bottleneck.
        """
        super().__init__()
        self.avg_pool = nn.AdaptiveAvgPool2d(1)
        self.max_pool = nn.AdaptiveMaxPool2d(1)
        self.fc = nn.Sequential(
            nn.Conv2d(in_channels, in_channels // reduction, 1, bias=False),
            nn.ReLU(),
            nn.Conv2d(in_channels // reduction, in_channels, 1, bias=False)
        )
        self.sigmoid = nn.Sigmoid()

    def forward(self, x):
        """Forward pass.

        Args:
            x (torch.Tensor): Input tensor of shape (N, C, H, W).

        Returns:
            torch.Tensor: Channel attention weights of shape (N, C, 1, 1).
        """
        avg_out = self.fc(self.avg_pool(x))
        max_out = self.fc(self.max_pool(x))
        return self.sigmoid(avg_out + max_out)


class SpatialAttention(nn.Module):
    """Spatial Attention Module.

    Uses average pooling and max pooling along the channel axis,
    then applies a convolution to compute spatial attention weights.
    """

    def __init__(self):
        """Initialize SpatialAttention module."""
        super().__init__()
        self.conv = nn.Conv2d(2, 1, kernel_size=7, padding=3)
        self.sigmoid = nn.Sigmoid()

    def forward(self, x):
        """Forward pass.

        Args:
            x (torch.Tensor): Input tensor of shape (N, C, H, W).

        Returns:
            torch.Tensor: Spatial attention weights of shape (N, 1, H, W).
        """
        avg_out = torch.mean(x, dim=1, keepdim=True)
        max_out, _ = torch.max(x, dim=1, keepdim=True)
        x = torch.cat([avg_out, max_out], dim=1)
        return self.sigmoid(self.conv(x))


class CBAM(nn.Module):
    """Convolutional Block Attention Module.

    Combines channel and spatial attention mechanisms sequentially.
    First applies channel attention, then spatial attention.
    """

    def __init__(self, channels):
        """Initialize CBAM module.

        Args:
            channels (int): Number of input/output channels.
        """
        super().__init__()
        self.channel_attention = ChannelAttention(channels)
        self.spatial_attention = SpatialAttention()

    def forward(self, x):
        """Forward pass.

        Args:
            x (torch.Tensor): Input tensor of shape (N, C, H, W).

        Returns:
            torch.Tensor: Attended output tensor of shape (N, C, H, W).
        """
        x = x * self.channel_attention(x)
        x = x * self.spatial_attention(x)
        return x
