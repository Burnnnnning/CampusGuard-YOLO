import torch
import torch.nn as nn
import torch.nn.functional as F


def _constant_init(module, val=0.0):
    if hasattr(module, "weight") and module.weight is not None:
        nn.init.constant_(module.weight, val)
    if hasattr(module, "bias") and module.bias is not None:
        nn.init.constant_(module.bias, val)


def _normal_init(module, mean=0.0, std=0.001):
    if hasattr(module, "weight") and module.weight is not None:
        nn.init.normal_(module.weight, mean, std)
    if hasattr(module, "bias") and module.bias is not None:
        nn.init.constant_(module.bias, 0.0)


class DySample(nn.Module):
    def __init__(
        self,
        in_channels,
        scale=2,
        style="lp",
        groups=1,
        dyscope=False,
        offset_scale=0.5,
        use_residual=True,
        residual_ratio=0.6,
    ):
        super().__init__()
        self.scale = scale
        self.style = style
        self.groups = groups
        self.offset_scale = offset_scale
        self.use_residual = use_residual
        assert style in ["lp", "pl"]
        if style == "pl":
            assert in_channels >= scale**2 and in_channels % scale**2 == 0
        assert in_channels >= groups and in_channels % groups == 0

        if style == "pl":
            in_channels_ = in_channels // scale**2
            out_channels = 2 * groups
        else:
            in_channels_ = in_channels
            out_channels = 2 * groups * scale**2

        self.offset = nn.Conv2d(in_channels_, out_channels, 1)
        _normal_init(self.offset, std=0.001)
        if dyscope:
            self.scope = nn.Conv2d(in_channels_, out_channels, 1)
            _constant_init(self.scope, val=0.0)

        if use_residual:
            self.residual_alpha = nn.Parameter(
                torch.tensor(1.0 - residual_ratio, dtype=torch.float32)
            )

        self.register_buffer("init_pos", self._init_pos())

    def _init_pos(self):
        h = torch.arange((-self.scale + 1) / 2, (self.scale - 1) / 2 + 1) / self.scale
        return (
            torch.stack(torch.meshgrid(h, h, indexing="ij"))
            .transpose(1, 2)
            .repeat(1, self.groups, 1)
            .reshape(1, -1, 1, 1)
        )

    def sample(self, x, offset):
        B, _, H, W = offset.shape
        offset = offset.view(B, 2, -1, H, W)
        coords_h = torch.arange(H, dtype=x.dtype, device=x.device) + 0.5
        coords_w = torch.arange(W, dtype=x.dtype, device=x.device) + 0.5
        coords = (
            torch.stack(torch.meshgrid(coords_w, coords_h, indexing="ij"))
            .transpose(1, 2)
            .unsqueeze(1)
            .unsqueeze(0)
        )
        normalizer = torch.tensor([W, H], dtype=x.dtype, device=x.device).view(1, 2, 1, 1, 1)
        coords = 2 * (coords + offset) / normalizer - 1
        coords = F.pixel_shuffle(coords.view(B, -1, H, W), self.scale).view(
            B, 2, -1, self.scale * H, self.scale * W
        ).permute(0, 2, 3, 4, 1).contiguous().flatten(0, 1)
        return F.grid_sample(
            x.reshape(B * self.groups, -1, H, W),
            coords,
            mode="bilinear",
            align_corners=False,
            padding_mode="border",
        ).view(B, -1, self.scale * H, self.scale * W)

    def _compute_offset(self, x, scale_fn=None):
        raw = self.offset(x)
        if scale_fn is not None:
            raw = scale_fn(raw)
        if hasattr(self, "scope"):
            return raw * self.scope(x).sigmoid() * self.offset_scale + self.init_pos
        return raw * self.offset_scale + self.init_pos

    @staticmethod
    def _fixed_upsample(x, scale):
        return F.interpolate(x, scale_factor=scale, mode="nearest")

    def _forward_impl(self, x, x_for_offset):
        offset = self._compute_offset(x_for_offset)
        out = self.sample(x, offset)
        if self.use_residual:
            alpha = torch.sigmoid(self.residual_alpha)
            out = alpha * out + (1.0 - alpha) * self._fixed_upsample(x, self.scale)
        return out

    def forward_lp(self, x):
        return self._forward_impl(x, x)

    def forward_pl(self, x):
        x_ = F.pixel_shuffle(x, self.scale)
        return self._forward_impl(x, x_)

    def forward(self, x):
        if self.style == "pl":
            return self.forward_pl(x)
        return self.forward_lp(x)
