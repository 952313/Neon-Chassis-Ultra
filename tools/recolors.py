"""Deterministic palette variants for generic CC-BY hardware source models."""

from __future__ import annotations

from collections.abc import Callable, Iterable

import numpy as np


def rgb_to_hsv(rgb: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    maxc = rgb.max(axis=-1)
    minc = rgb.min(axis=-1)
    delta = maxc - minc
    value = maxc
    saturation = np.divide(delta, maxc, out=np.zeros_like(delta), where=maxc > 1e-9)
    hue = np.zeros_like(maxc)
    nz = delta > 1e-9
    is_r = nz & (maxc == r)
    is_g = nz & (maxc == g) & ~is_r
    is_b = nz & (maxc == b) & ~is_r & ~is_g
    hue[is_r] = ((g[is_r] - b[is_r]) / delta[is_r]) % 6.0
    hue[is_g] = ((b[is_g] - r[is_g]) / delta[is_g]) + 2.0
    hue[is_b] = ((r[is_b] - g[is_b]) / delta[is_b]) + 4.0
    return hue / 6.0, saturation, value


def hsv_to_rgb(hue: np.ndarray, saturation: np.ndarray, value: np.ndarray) -> np.ndarray:
    h = (hue % 1.0) * 6.0
    i = np.floor(h).astype(np.int32)
    f = h - i
    p = value * (1.0 - saturation)
    q = value * (1.0 - f * saturation)
    t = value * (1.0 - (1.0 - f) * saturation)
    i = i % 6
    out = np.empty(hue.shape + (3,), dtype=np.float64)
    for k, (rr, gg, bb) in enumerate(((value, t, p), (q, value, p), (p, value, t), (p, q, value), (t, p, value), (value, p, q))):
        mask = i == k
        out[..., 0][mask] = rr[mask]
        out[..., 1][mask] = gg[mask]
        out[..., 2][mask] = bb[mask]
    return np.clip(out, 0.0, 1.0)


def hue_variant(
    target_deg: float,
    *,
    source_ranges: Iterable[tuple[float, float]] = ((150.0, 310.0),),
    min_saturation: float = 0.16,
    min_value: float = 0.06,
    saturation_scale: float = 1.08,
    value_scale: float = 1.08,
) -> Callable[[np.ndarray], np.ndarray]:
    """Move accent pixels to another hue, leaving metals/neutrals untouched."""
    ranges = tuple(source_ranges)
    target = (target_deg % 360.0) / 360.0

    def apply(rgb: np.ndarray) -> np.ndarray:
        rgb = np.asarray(rgb, dtype=np.float64)
        h, s, v = rgb_to_hsv(rgb)
        deg = h * 360.0
        selected = (s >= min_saturation) & (v >= min_value)
        if ranges:
            in_range = np.zeros(deg.shape, dtype=bool)
            for lo, hi in ranges:
                if lo <= hi:
                    in_range |= (deg >= lo) & (deg <= hi)
                else:
                    in_range |= (deg >= lo) | (deg <= hi)
            selected &= in_range
        out_h = np.where(selected, target, h)
        out_s = np.clip(np.where(selected, s * saturation_scale, s), 0.0, 1.0)
        out_v = np.clip(np.where(selected, v * value_scale, v), 0.0, 1.0)
        return hsv_to_rgb(out_h, out_s, out_v).astype(np.float32)

    return apply


def neutral_tint(color: tuple[float, float, float], strength: float = 0.35) -> Callable[[np.ndarray], np.ndarray]:
    """Warm/cool/cast a mostly neutral metal or plastic without hue selection."""
    tint = np.asarray(color, dtype=np.float32)
    factor = 1.0 + (tint - 1.0) * strength

    def apply(rgb: np.ndarray) -> np.ndarray:
        return np.clip(np.asarray(rgb, dtype=np.float32) * factor, 0.0, 1.0)

    return apply
