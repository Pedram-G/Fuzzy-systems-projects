"""Adaptive fuzzy speckle reduction for ultrasound images (project 3).

Faithful Python port of the original MATLAB classes (``Stat.m``,
``Fuzzy.m``, ``Filter.m``, ``Main.m``; kept under ``legacy/``), following
"Adaptive speckle reduction in ultrasound images using fuzzy logic on
Coefficient of Variation" (Biomedical Signal Processing and Control, 2016).

Method, as implemented originally:
  1. Work in the log domain, where multiplicative speckle becomes additive.
  2. Split the image into ``w x w`` blocks; per block compute the coefficient
     of variation (CV) of the log image and of its gradient.
  3. Three Gaussian membership functions centred at a=max(CV),
     c=max(gradient CV), b=(a+c)/2 (rescaled into the log range when < 1),
     with per-block variance, give every pixel three memberships.
  4. A fuzzy classification (FCA) assigns each pixel to class 1/2/3.
  5. Class 1 pixels take a bilateral-like edge filter (EF), class 2 a median
     filter (DF), class 3 a mean filter (HF); exponentiate back.

Two modes are provided:
  * ``mode="fixed"`` (default): filter outputs stay in the log domain and
    the result is exponentiated and clipped to [0, 255], so PSNR/SSIM
    against the [0, 255] reference are meaningful.
  * ``mode="legacy"``: reproduces the original script exactly, including
    normalising each filter output by its maximum before selection and
    normalising the final image to [0, 1].  Kept only to demonstrate why
    the original SSIM (normalised output vs [0, 255] reference) was invalid.
"""

from __future__ import annotations

import numpy as np
from scipy.ndimage import median_filter, uniform_filter

# The MATLAB code uses 2.73 as an approximation of e.
_E = 2.73


def _block_cv(image: np.ndarray, w: int) -> tuple[np.ndarray, np.ndarray]:
    """Per-block coefficient of variation and variance (Stat.CV)."""
    h, width = image.shape
    cvs, variances = [], []
    for ci in range(0, h, w):
        for cj in range(0, width, w):
            block = image[ci : ci + w, cj : cj + w]
            finite = block[np.isfinite(block)]
            if finite.size > 1:
                var = float(np.var(finite, ddof=1))
                variances.append(var)
                cvs.append(float(np.sqrt(var) / (np.mean(finite) + 1.0)))
            else:
                variances.append(1.0)
                cvs.append(0.0)
    return np.asarray(cvs), np.asarray(variances)


def _memberships(
    log_image: np.ndarray, w: int, variances: np.ndarray, centres: tuple[float, float, float]
) -> np.ndarray:
    """Gaussian memberships per pixel and class (Fuzzy.MF)."""
    h, width = log_image.shape
    mu = np.zeros((h, width, 3))
    cc = 0
    for ci in range(0, h, w):
        for cj in range(0, width, w):
            block = log_image[ci : ci + w, cj : cj + w]
            var = max(variances[cc], 1e-9)
            cc += 1
            for k, centre in enumerate(centres):
                mu[ci : ci + w, cj : cj + w, k] = _E ** (-((block - centre) ** 2) / (2.0 * var))
            bad = ~np.isfinite(block)
            if bad.any():
                patch = mu[ci : ci + w, cj : cj + w]
                patch[bad] = (1.0, 0.0, 0.0)
    return mu


def _classify(mu: np.ndarray) -> np.ndarray:
    """Fuzzy classification into classes 1/2/3 (Fuzzy.FCA)."""
    size = mu.shape[0]
    thresholds = np.array([(mu[:, :, k].max() + mu[:, :, k].min()) / 2.0 for k in range(3)])
    if np.all(thresholds > 0.1):
        thresholds[:] = 0.5
    above = mu >= thresholds
    cl = np.zeros(mu.shape[:2], dtype=int)
    patterns = {
        (True, False, False): 1,
        (False, True, False): 2,
        (False, False, True): 3,
        (True, True, False): 2,
        (False, True, True): 3,
    }
    for pattern, label in patterns.items():
        mask = (
            (above[:, :, 0] == pattern[0])
            & (above[:, :, 1] == pattern[1])
            & (above[:, :, 2] == pattern[2])
        )
        cl[mask] = label
    rest = cl == 0
    if rest.any():
        mmv = np.array([mu[:, :, k].mean() / size for k in range(3)])
        best = np.argmax(mu, axis=2)
        best_val = np.max(mu, axis=2)
        fallback = np.where(best_val >= mmv[best], best + 1, 3)
        cl[rest] = fallback[rest]
    return cl


def _mean_filter(log_image: np.ndarray, k: int) -> np.ndarray:
    """Box mean (Filter.HF). MATLAB divides by the full kernel even at the
    borders; ``mode="constant"`` with cval=0 reproduces that exactly."""
    return uniform_filter(log_image, size=2 * k + 1, mode="constant", cval=0.0)


def _median_filter(log_image: np.ndarray, k: int) -> np.ndarray:
    """Median filter (Filter.DF), shrinking the window at the borders."""
    return median_filter(log_image, size=2 * k + 1, mode="nearest")


def _edge_filter(log_image: np.ndarray, k: int, c: float = 1.0) -> np.ndarray:
    """Bilateral-like edge-preserving filter (Filter.EF)."""
    padded = np.pad(log_image, k, mode="edge")
    h, width = log_image.shape
    numerator = np.zeros_like(log_image)
    denominator = np.ones_like(log_image)  # MATLAB starts the counter at 1
    kernel = 2 * k + 1
    for ip in range(-k, k + 1):
        for jp in range(-k, k + 1):
            shifted = padded[k + ip : k + ip + h, k + jp : k + jp + width]
            range_weight = _E ** (-(((log_image - shifted) / c) ** 2))
            spatial_weight = _E ** (-((ip**2 + jp**2) / kernel**2))
            weight = spatial_weight * range_weight
            numerator += shifted * weight
            denominator += weight
    return numerator / denominator


def fuzzy_speckle_denoise(
    image: np.ndarray,
    w: int = 6,
    h_k: int = 2,
    d_k: int = 2,
    e_k: int = 4,
    c: float = 1.0,
    mode: str = "fixed",
) -> np.ndarray:
    """Denoise a grayscale image in [0, 255] with the fuzzy CV filter.

    Returns a float image in [0, 255] for ``mode="fixed"`` and in [0, 1]
    for ``mode="legacy"`` (the original script's normalisation).
    """
    if mode not in {"fixed", "legacy"}:
        raise ValueError("mode must be 'fixed' or 'legacy'")
    image = np.asarray(image, dtype=np.float64)
    if image.ndim != 2:
        raise ValueError("expected a 2-D grayscale image")
    # Floor at 1 so real scans with black (0) pixels stay finite in log.
    log_image = np.log(np.maximum(image, 1.0))

    cv, variances = _block_cv(log_image, w)
    gradient = np.gradient(log_image)[0]
    gv, _ = _block_cv(gradient, w)
    a, cc = float(cv.max()), float(gv.max())
    b = (a + cc) / 2.0
    if a < 1 and b < 1 and cc < 1:
        lo, hi = np.nanmin(log_image[np.isfinite(log_image)]), np.nanmax(log_image)
        a, b, cc = (x * (hi - lo) + lo for x in (a, b, cc))

    mu = _memberships(log_image, w, variances, (a, b, cc))
    classes = _classify(mu)

    finite_log = np.where(np.isfinite(log_image), log_image, 0.0)
    hf = _mean_filter(finite_log, h_k)
    df = _median_filter(finite_log, d_k)
    ef = _edge_filter(finite_log, e_k, c)

    if mode == "legacy":
        # Original Main.m: each filter output normalised by its maximum
        # before selection, then exp + normalise to [0, 1].
        hf, df, ef = (f / f.max() for f in (hf, df, ef))
        selected = np.where(classes == 1, ef, np.where(classes == 2, df, hf))
        out = np.exp(selected)
        return out / out.max()

    selected = np.where(classes == 1, ef, np.where(classes == 2, df, hf))
    return np.clip(np.exp(selected), 0.0, 255.0)


def add_speckle(image: np.ndarray, variance: float = 0.01, seed: int = 42) -> np.ndarray:
    """MATLAB ``imnoise(I, 'speckle', v)`` equivalent: J = I + n*I."""
    rng = np.random.default_rng(seed)
    noise = rng.normal(0.0, np.sqrt(variance), size=image.shape)
    return np.clip(image + noise * image, 0.0, 255.0)
