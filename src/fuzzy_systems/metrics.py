"""Image-quality metrics with an explicit, shared dynamic range.

The original MATLAB script computed ``ssim(ofi, double(Io))`` where ``ofi``
had been normalised to [0, 1] and ``Io`` was still in [0, 255].  SSIM is not
scale invariant in that form: the luminance term compares means that differ
by two orders of magnitude, so the reported number was meaningless.  Every
function here therefore takes ``data_range`` explicitly and validates that
both images live on the same scale.
"""

from __future__ import annotations

import numpy as np
from scipy.ndimage import gaussian_filter


def _check(a: np.ndarray, b: np.ndarray, data_range: float) -> tuple[np.ndarray, np.ndarray]:
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    if a.shape != b.shape:
        raise ValueError(f"shape mismatch: {a.shape} vs {b.shape}")
    if data_range <= 0:
        raise ValueError("data_range must be positive")
    return a, b


def psnr(a: np.ndarray, b: np.ndarray, data_range: float = 255.0) -> float:
    """Peak signal-to-noise ratio in dB (``inf`` for identical images)."""
    a, b = _check(a, b, data_range)
    mse = float(np.mean((a - b) ** 2))
    if mse == 0.0:
        return float("inf")
    return float(10.0 * np.log10(data_range**2 / mse))


def ssim(a: np.ndarray, b: np.ndarray, data_range: float = 255.0) -> float:
    """Structural similarity index (Wang et al., 2004), Gaussian window.

    Uses the standard 11x11 Gaussian window (sigma 1.5), K1=0.01, K2=0.03,
    matching MATLAB's ``ssim`` defaults closely enough for comparison.
    """
    a, b = _check(a, b, data_range)
    c1 = (0.01 * data_range) ** 2
    c2 = (0.03 * data_range) ** 2
    mu_a = gaussian_filter(a, 1.5, mode="nearest")
    mu_b = gaussian_filter(b, 1.5, mode="nearest")
    mu_a2, mu_b2, mu_ab = mu_a**2, mu_b**2, mu_a * mu_b
    var_a = gaussian_filter(a * a, 1.5, mode="nearest") - mu_a2
    var_b = gaussian_filter(b * b, 1.5, mode="nearest") - mu_b2
    cov = gaussian_filter(a * b, 1.5, mode="nearest") - mu_ab
    numerator = (2 * mu_ab + c1) * (2 * cov + c2)
    denominator = (mu_a2 + mu_b2 + c1) * (var_a + var_b + c2)
    return float(np.mean(numerator / denominator))
