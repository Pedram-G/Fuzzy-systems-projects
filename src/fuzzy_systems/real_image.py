"""Evaluation on a real ultrasound image (CC0 sample in ``data/``).

The sample is "Ultrasonography of sludge and gallstones" by Mikael
Häggström, dedicated to the public domain under CC0 1.0 (Wikimedia
Commons; see ``data/ATTRIBUTION.md``).  A real scan has no noise-free
ground truth, so two honest protocols are used:

1. Pseudo-reference: the real image is treated as reference, seeded
   synthetic speckle is added, and PSNR/SSIM of each denoiser against
   the original are reported.  This measures speckle robustness on real
   anatomy/texture, not clinical denoising quality.
2. No-reference on the untouched scan: equivalent number of looks
   (ENL = mean^2/var) in a homogeneous liver ROI, speckle index
   (std/mean) in the same ROI, and edge preservation (correlation of
   gradient magnitudes with the original).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from .baselines import nlm_log, srad
from .experiments import baselines
from .metrics import psnr, ssim
from .speckle import add_speckle, fuzzy_speckle_denoise

DATA_PATH = Path(__file__).resolve().parents[2] / "data" / "ultrasound_gallbladder_cc0.jpg"
# Centre crop around the gallbladder, avoiding the probe-position inset
# and the black sector corners of the 500x695 original.
CROP = (slice(180, 436), slice(120, 376))
# Homogeneous liver ROI inside the crop (rows, cols).
ROI = (slice(8, 48), slice(90, 170))


def load_real_ultrasound(path: Path = DATA_PATH) -> np.ndarray:
    """Load the CC0 sample as a 256x256 float image in [0, 255]."""
    import matplotlib.image as mpimg

    image = mpimg.imread(path)
    if image.ndim == 3:
        image = image[..., :3].mean(axis=2)
    if image.max() <= 1.0:
        image = image * 255.0
    return np.asarray(image[CROP], dtype=np.float64)


def _methods(noisy: np.ndarray) -> dict[str, np.ndarray]:
    outputs = {"noisy": noisy, **baselines(noisy)}
    outputs["fuzzy_fixed"] = fuzzy_speckle_denoise(noisy)
    outputs["srad"] = srad(noisy)
    outputs["nlm_log"] = nlm_log(noisy)
    return outputs


def _no_reference(original: np.ndarray, denoised: np.ndarray) -> dict[str, float]:
    roi = denoised[ROI]
    grad_o = np.hypot(*np.gradient(original))
    grad_d = np.hypot(*np.gradient(denoised))
    return {
        "enl_roi": round(float(roi.mean() ** 2 / max(roi.var(), 1e-9)), 2),
        "speckle_index_roi": round(float(roi.std() / max(roi.mean(), 1e-9)), 4),
        "edge_preservation": round(float(np.corrcoef(grad_o.ravel(), grad_d.ravel())[0, 1]), 4),
    }


def evaluate_real_image(
    variances: tuple[float, ...] = (0.01, 0.04, 0.09),
    seeds: tuple[int, ...] = (42, 1, 7),
) -> dict:
    original = load_real_ultrasound()
    pseudo: dict[str, dict] = {}
    for variance in variances:
        per_method: dict[str, list] = {}
        for seed in seeds:
            noisy = add_speckle(original, variance, seed)
            for name, out in _methods(noisy).items():
                per_method.setdefault(name, []).append((psnr(out, original), ssim(out, original)))
        pseudo[f"var={variance}"] = {
            name: {
                "psnr_db_mean": round(float(np.mean([v[0] for v in vals])), 3),
                "psnr_db_std": round(float(np.std([v[0] for v in vals], ddof=1)), 3),
                "ssim_mean": round(float(np.mean([v[1] for v in vals])), 4),
                "ssim_std": round(float(np.std([v[1] for v in vals], ddof=1)), 4),
            }
            for name, vals in sorted(per_method.items())
        }
    no_reference = {
        name: _no_reference(original, out)
        for name, out in _methods(original).items()
        if name != "noisy"
    }
    no_reference["original"] = _no_reference(original, original)
    return {"pseudo_reference": pseudo, "no_reference": no_reference}
