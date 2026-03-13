# Ultralytics 🚀 AGPL-3.0 License - https://ultralytics.com/license
"""
BiFPN (Bidirectional Feature Pyramid Network) module for multi-scale feature fusion.
"""

import torch
import torch.nn as nn

class BiFPN(nn.Module):
    """
    Bidirectional Feature Pyramid Network (BiFPN) with Auto-Channel Alignment.
    """

    def __init__(self, c1, c2):
        """
        初始化 BiFPN。
        Args:
            c1 (int | list): 输入通道数。YOLOv8 的解析器会自动传入多路输入的通道列表 (如 [256, 128])。
            c2 (int): 目标输出通道数。
        """
        super().__init__()
        # 定义可学习权重，初始化为 1
        self.w = nn.Parameter(torch.ones(2))
        
        # 解析输入通道。针对 YOLO 传进来的列表进行处理
        if isinstance(c1, list):
            ch1, ch2 = c1[0], c1[1]
        else:
            ch1 = ch2 = c1

        # 使用 1x1 卷积将不同维度的输入对齐到目标输出维度 c2
        self.align1 = nn.Conv2d(ch1, c2, 1, 1, 0) if ch1 != c2 else nn.Identity()
        self.align2 = nn.Conv2d(ch2, c2, 1, 1, 0) if ch2 != c2 else nn.Identity()

        # 融合后的特征提取卷积
        self.conv = nn.Conv2d(c2, c2, 3, 1, 1)

    def forward(self, x):
        """
        Args:
            x (list[torch.Tensor]): 包含两个特征图张量的列表。
        """
        # 使用 ReLU 保证权重为正
        w = torch.relu(self.w)
        # 归一化权重以防止训练不稳定 (添加 epsilon 1e-6)
        weight = w / (torch.sum(w) + 1e-6)

        # 1. 强制通道维度对齐
        x0 = self.align1(x[0])
        x1 = self.align2(x[1])

        # 2. 此时 x0 和 x1 通道数完全一致 (皆为 c2)，进行加权融合
        x_fused = weight[0] * x0 + weight[1] * x1

        return self.conv(x_fused)