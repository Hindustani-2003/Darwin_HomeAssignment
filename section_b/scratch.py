"""Minimal rotary position embedding using Llama rotate-half layout."""
import torch

def apply_rope(x, positions, base=10000):
    """Apply RoPE to (batch, heads, seq, even_head_dim), preserving dtype and shape."""
    if x.ndim != 4 or x.shape[-1] % 2:
        raise ValueError("x must have shape (batch, heads, seq, even head_dim)")
    b, _, s, d = x.shape
    if positions.shape not in ((s,), (b, s)):
        raise ValueError("positions must have shape (seq,) or (batch, seq)")
    half = d // 2
    freq = base ** (-2 * torch.arange(half, device=x.device, dtype=torch.float32) / d)
    angles = positions.to(device=x.device, dtype=torch.float32)[..., None] * freq
    if positions.ndim == 1:
        angles = angles[None, None, :, :]
    else:
        angles = angles[:, None, :, :]
    cos, sin = angles.cos().to(x.dtype), angles.sin().to(x.dtype)
    first, second = x[..., :half], x[..., half:]
    return torch.cat((first * cos - second * sin, second * cos + first * sin), dim=-1)
