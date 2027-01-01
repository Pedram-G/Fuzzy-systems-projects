"""Modern speckle-reduction baselines: SRAD and non-local means.

Implemented from the primary sources so the fuzzy CV filter can be placed
against the methods a reviewer would ask about, on the same [0, 255] scale:

* SRAD — Yu & Acton, "Speckle reducing anisotropic diffusion", IEEE TIP
  11(11), 2002.  PDE diffusion with the instantaneous coefficient of
  variation (ICOV) edge detector.
* NLM — Buades, Coll & Morel, "A non-local algorithm for image denoising",
  CVPR 2005, applied in the log domain (multiplicative speckle becomes
  additive) with the usual h = 1.15 * sigma rule.
"""

from __future__ import annotations

import numpy as np
from scipy.ndimage import uniform_filter


def _shift(image: np.ndarray, dy: int, dx: int) -> np.ndarray:
    """Shift with edge replication (no wrap-around)."""
    padded = np.pad(image, 1, mode="edge")
    h, w = image.shape
    return padded[1 + dy : 1 + dy + h, 1 + dx : 1 + dx + w]


def srad(
    image: np.ndarray,
    iterations: int = 100,
    dt: float = 0.2,
    q0: float | None = None,
) -> np.ndarray:
    """Speckle-reducing anisotropic diffusion (Yu & Acton, 2002).

    ``q0`` is the speckle scale function; by default it is estimated from a
    homogeneous corner region and decayed as in the paper,
    q0(t) = q0(0) * exp(-rho * t) with rho = 0.05.
    """
    img = np.maximum(np.asarray(image, dtype=np.float64), 1.0)
    if q0 is None:
        corner = img[: max(8, img.shape[0] // 8), : max(8, img.shape[1] // 8)]
        q0 = float(corner.std() / max(corner.mean(), 1e-9))
        if not np.isfinite(q0) or q0 < 0.02:
            # Degenerate corner (e.g. the black sector outside the scan):
            # fall back to the median local coefficient of variation over
            # non-black 16x16 blocks, capped to a plausible speckle scale.
            cvs = []
            for i in range(0, img.shape[0] - 15, 16):
                for j in range(0, img.shape[1] - 15, 16):
                    block = img[i : i + 16, j : j + 16]
                    if block.mean() > 20:
                        cvs.append(block.std() / block.mean())
            q0 = float(np.clip(np.median(cvs), 0.05, 0.35)) if cvs else 0.2
    for step in range(iterations):
        north, south = _shift(img, -1, 0), _shift(img, 1, 0)
        west, east = _shift(img, 0, -1), _shift(img, 0, 1)
        grad_sq = ((east - west) / 2.0) ** 2 + ((south - north) / 2.0) ** 2
        laplacian = north + south + east + west - 4.0 * img
        # ICOV, Yu & Acton eq. (33)-(35); 1/4 factor for 4-neighbourhood.
        denom = (1.0 + 0.25 * laplacian / img) ** 2
        icov_sq = np.maximum(
            0.5 * grad_sq / img**2 - (laplacian / (4.0 * img)) ** 2, 0.0
        ) / np.maximum(denom, 1e-12)
        q0_t = q0 * np.exp(-0.05 * step * dt * 10.0)
        diffusion = 1.0 / (1.0 + (icov_sq - q0_t**2) / (q0_t**2 * (1.0 + q0_t**2)))
        diffusion = np.clip(np.nan_to_num(diffusion, nan=0.0), 0.0, 1.0)
        # Divergence of c * grad, discretised on the 4-neighbourhood.
        flux = (
            _shift(diffusion, -1, 0) * (north - img)
            + _shift(diffusion, 1, 0) * (south - img)
            + _shift(diffusion, 0, -1) * (west - img)
            + _shift(diffusion, 0, 1) * (east - img)
        )
        img = np.maximum(img + dt * 0.25 * flux, 1.0)
    return np.clip(img, 0.0, 255.0)


def nlm_log(
    image: np.ndarray,
    h: float | None = None,
    patch_radius: int = 2,
    search_radius: int = 5,
) -> np.ndarray:
    """Non-local means in the log domain (Buades et al., 2005).

    Patch distances are computed for every search-window shift with a box
    filter, so a 256x256 image runs in about a second.
    """
    img = np.asarray(image, dtype=np.float64)
    log_img = np.log(np.maximum(img, 1.0))
    if h is None:
        # Robust noise estimate from the Laplacian (Immerkaer, 1996).
        lap = np.array([[1, -2, 1], [-2, 4, -2], [1, -2, 1]], dtype=float)
        from scipy.ndimage import convolve

        response = np.abs(convolve(log_img, lap, mode="nearest"))
        sigma = float(np.median(response) / (0.6745 * np.sqrt(20.0)))
        h = max(1.15 * sigma, 0.05)
    patch = 2 * patch_radius + 1
    numerator = np.zeros_like(log_img)
    denominator = np.zeros_like(log_img)
    for dy in range(-search_radius, search_radius + 1):
        for dx in range(-search_radius, search_radius + 1):
            shifted = _shift(log_img, dy, dx) if max(abs(dy), abs(dx)) <= 1 else None
            if shifted is None:
                padded = np.pad(log_img, search_radius, mode="edge")
                hh, ww = log_img.shape
                shifted = padded[
                    search_radius + dy : search_radius + dy + hh,
                    search_radius + dx : search_radius + dx + ww,
                ]
            dist = uniform_filter((log_img - shifted) ** 2, size=patch, mode="nearest")
            weight = np.exp(-np.maximum(dist - 2.0 * (h / 1.15) ** 2, 0.0) / h**2)
            numerator += weight * shifted
            denominator += weight
    return np.clip(np.exp(numerator / np.maximum(denominator, 1e-12)), 0.0, 255.0)
