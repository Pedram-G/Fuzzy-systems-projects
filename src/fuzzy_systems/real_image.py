"""Evaluation on real ultrasound images (openly licensed, in ``data/``).

Three scans are used: gallbladder and liver (Mikael Häggström, CC0 1.0)
and kidney (Hansen, Nielsen & Ewertsen, CC BY 4.0), all via Wikimedia
Commons; see ``data/ATTRIBUTION.md``.  A real scan has no noise-free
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

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
DATA_PATH = DATA_DIR / "ultrasound_gallbladder_cc0.jpg"
# 256x256 crops avoiding insets, scales, calipers and black sector
# corners of each original (see data/ATTRIBUTION.md for dimensions).
REAL_IMAGES = {
    "gallbladder": ("ultrasound_gallbladder_cc0.jpg", (slice(180, 436), slice(120, 376))),
    "liver": ("ultrasound_liver_cc0.jpg", (slice(90, 346), slice(180, 436))),
    "kidney": ("ultrasound_kidney_ccby.jpg", (slice(80, 336), slice(180, 436))),
}
CROP = REAL_IMAGES["gallbladder"][1]
# Homogeneous liver ROI inside the crop (rows, cols).
ROI = (slice(8, 48), slice(90, 170))


def load_real_ultrasound(name: str = "gallbladder") -> np.ndarray:
    """Load one real scan by name as a 256x256 float image in [0, 255]."""
    import matplotlib.image as mpimg

    filename, crop = REAL_IMAGES[name]
    image = mpimg.imread(DATA_DIR / filename)
    if image.ndim == 3:
        image = image[..., :3].mean(axis=2)
    if image.max() <= 1.0:
        image = image * 255.0
    return np.asarray(image[crop], dtype=np.float64)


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


def evaluate_multiple_real_images(
    variance: float = 0.04,
    seeds: tuple[int, ...] = (42, 1, 7),
) -> dict:
    """Pseudo-reference protocol on all three real scans, plus the mean
    across scans (each scan/seed weighted equally)."""
    per_image = {}
    for name in REAL_IMAGES:
        original = load_real_ultrasound(name)
        per_method: dict[str, list] = {}
        for seed in seeds:
            noisy = add_speckle(original, variance, seed)
            for method, out in _methods(noisy).items():
                per_method.setdefault(method, []).append((psnr(out, original), ssim(out, original)))
        per_image[name] = {
            method: {
                "psnr_db_mean": round(float(np.mean([v[0] for v in vals])), 3),
                "psnr_db_std": round(float(np.std([v[0] for v in vals], ddof=1)), 3),
                "ssim_mean": round(float(np.mean([v[1] for v in vals])), 4),
                "ssim_std": round(float(np.std([v[1] for v in vals], ddof=1)), 4),
            }
            for method, vals in sorted(per_method.items())
        }
    methods = per_image["gallbladder"].keys()
    aggregate = {
        method: {
            "psnr_db_mean": round(
                float(np.mean([per_image[n][method]["psnr_db_mean"] for n in REAL_IMAGES])), 3
            ),
            "ssim_mean": round(
                float(np.mean([per_image[n][method]["ssim_mean"] for n in REAL_IMAGES])), 4
            ),
        }
        for method in methods
    }
    return {"variance": variance, "per_image": per_image, "aggregate": aggregate}
