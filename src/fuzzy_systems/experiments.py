"""Reproducible evaluation of the fuzzy speckle filter.

The original project reported a single SSIM computed between a [0, 1]
output and a [0, 255] reference, which is meaningless.  Here the filter is
evaluated honestly: a synthetic ultrasound-like phantom with known ground
truth, seeded speckle noise at three levels, PSNR/SSIM on a shared
[0, 255] scale, against mean/median/Gaussian/bilateral baselines.  The
legacy mode is also scored both ways to quantify the original flaw.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter, median_filter, uniform_filter

from .baselines import nlm_log, srad
from .metrics import psnr, ssim
from .speckle import _edge_filter, add_speckle, fuzzy_speckle_denoise


def make_phantom(size: int = 256, seed: int = 0) -> np.ndarray:
    """Ultrasound-like phantom: layered tissue, cyst, bright reflector."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size]
    image = 90.0 + 40.0 * (y / size)  # depth gradient
    texture = gaussian_filter(rng.normal(0, 1, (size, size)), 6)
    image += 25.0 * texture / np.abs(texture).max()
    cyst = (x - size * 0.35) ** 2 + (y - size * 0.45) ** 2 < (size * 0.16) ** 2
    image[cyst] = 25.0  # anechoic cyst
    lesion = (x - size * 0.68) ** 2 + (y - size * 0.62) ** 2 < (size * 0.11) ** 2
    image[lesion] = 170.0  # hyperechoic lesion
    image[size // 5 : size // 5 + 3, :] = 220.0  # specular boundary
    return np.clip(image, 0, 255)


def baselines(noisy: np.ndarray) -> dict[str, np.ndarray]:
    """Classical denoisers on the same [0, 255] scale."""
    log_noisy = np.log(np.maximum(noisy, 1.0))
    bilateral = np.clip(np.exp(_edge_filter(log_noisy, 4, 1.0)), 0, 255)
    return {
        "mean_5x5": uniform_filter(noisy, 5, mode="nearest"),
        "median_5x5": median_filter(noisy, 5, mode="nearest"),
        "gaussian": gaussian_filter(noisy, 1.0, mode="nearest"),
        "bilateral_log": bilateral,
        "srad": srad(noisy),
        "nlm_log": nlm_log(noisy),
    }


def run_evaluation(
    variances: tuple[float, ...] = (0.01, 0.04, 0.09),
    seeds: tuple[int, ...] = (42, 1, 7),
) -> list[dict]:
    clean = make_phantom()
    rows = []
    for variance in variances:
        for seed in seeds:
            noisy = add_speckle(clean, variance, seed)
            outputs = {"noisy": noisy, **baselines(noisy)}
            outputs["fuzzy_fixed"] = fuzzy_speckle_denoise(noisy, mode="fixed")
            legacy = fuzzy_speckle_denoise(noisy, mode="legacy")
            for name, out in outputs.items():
                rows.append(
                    {
                        "speckle_variance": variance,
                        "seed": seed,
                        "method": name,
                        "psnr_db": round(psnr(out, clean), 3),
                        "ssim": round(ssim(out, clean), 4),
                    }
                )
            # The original flaw, quantified: legacy [0,1] output scored
            # against the [0,255] reference (as Main.m did) vs correctly
            # rescaled to [0,255] first.
            rows.append(
                {
                    "speckle_variance": variance,
                    "seed": seed,
                    "method": "fuzzy_legacy_ssim_mismatched_scale",
                    "psnr_db": round(psnr(legacy, clean), 3),
                    "ssim": round(ssim(legacy, clean), 4),
                }
            )
            rows.append(
                {
                    "speckle_variance": variance,
                    "seed": seed,
                    "method": "fuzzy_legacy_rescaled",
                    "psnr_db": round(psnr(legacy * 255.0, clean), 3),
                    "ssim": round(ssim(legacy * 255.0, clean), 4),
                }
            )
    return rows


def summarise(rows: list[dict]) -> dict:
    summary: dict[str, dict] = {}
    for row in rows:
        key = f"{row['method']}@var={row['speckle_variance']}"
        summary.setdefault(key, {"psnr_db": [], "ssim": []})
        summary[key]["psnr_db"].append(row["psnr_db"])
        summary[key]["ssim"].append(row["ssim"])
    return {
        key: {
            "psnr_db_mean": round(float(np.mean(v["psnr_db"])), 3),
            "psnr_db_std": round(float(np.std(v["psnr_db"], ddof=1)), 3),
            "ssim_mean": round(float(np.mean(v["ssim"])), 4),
            "ssim_std": round(float(np.std(v["ssim"], ddof=1)), 4),
        }
        for key, v in sorted(summary.items())
    }


def main(out_dir: str = "results") -> None:
    rows = run_evaluation()
    summary = summarise(rows)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "results.csv", "w", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    from .closed_loop import simulate_lfc_closed_loop, simulate_pv_mppt
    from .real_image import evaluate_multiple_real_images, evaluate_real_image

    (out / "real_image.json").write_text(json.dumps(evaluate_real_image(), indent=2) + "\n")
    (out / "multi_real.json").write_text(
        json.dumps(evaluate_multiple_real_images(), indent=2) + "\n"
    )
    pv = simulate_pv_mppt()
    closed = {
        "pv_mppt": {
            name: {
                "tracking_efficiency": round(v["tracking_efficiency"], 4),
                "final_power_w": round(v["final_power_w"], 2),
            }
            for name, v in pv.items()
        },
        "lfc": simulate_lfc_closed_loop()["metrics"],
    }
    (out / "closed_loop.json").write_text(json.dumps(closed, indent=2) + "\n")
    for key, value in summary.items():
        print(key, value)


if __name__ == "__main__":
    main()
