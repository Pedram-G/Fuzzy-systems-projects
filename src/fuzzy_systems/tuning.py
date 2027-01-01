"""Parameter tuning for the fuzzy CV speckle filter.

The defaults (``w=6, h_k=2, d_k=2, e_k=4, c=1.0``) come from the original
MATLAB script and were never tuned.  Here they are grid-searched on
randomised validation phantoms (seeds 101/202/303, speckle variance
0.04) that are disjoint from every evaluation image, maximising mean
SSIM.  The winning parameters are then scored, untouched, on the
standard phantom and the real scans next to the defaults -- if the
tuned set does not generalise, that is reported as-is.  The package
default stays the original MATLAB parameter set either way, because
this repository is a faithful port; the tuned set is an option.
"""

from __future__ import annotations

import itertools
import json
from pathlib import Path

import numpy as np

from .deep import random_phantom
from .metrics import psnr, ssim
from .speckle import add_speckle, fuzzy_speckle_denoise

DEFAULT_PARAMS = {"w": 6, "h_k": 2, "d_k": 2, "e_k": 4, "c": 1.0}
GRID = {
    "w": (4, 6, 8, 12),
    "h_k": (1, 2, 3),
    "d_k": (1, 2, 3),
    "e_k": (2, 4, 6),
    "c": (0.5, 1.0, 2.0),
}
VALIDATION_SEEDS = (101, 202, 303)


def _validation_pairs() -> list[tuple[np.ndarray, np.ndarray]]:
    pairs = []
    for seed in VALIDATION_SEEDS:
        clean = random_phantom(256, seed=seed)
        pairs.append((add_speckle(clean, 0.04, seed=seed + 1000), clean))
    return pairs


def grid_search() -> dict:
    """Full grid search on the validation phantoms, SSIM objective."""
    pairs = _validation_pairs()
    keys = list(GRID)
    rows = []
    for values in itertools.product(*(GRID[k] for k in keys)):
        params = dict(zip(keys, values, strict=True))
        scores = []
        for noisy, clean in pairs:
            out = fuzzy_speckle_denoise(noisy, **params)
            scores.append((psnr(out, clean), ssim(out, clean)))
        rows.append(
            {
                **params,
                "psnr_db_mean": round(float(np.mean([s[0] for s in scores])), 3),
                "ssim_mean": round(float(np.mean([s[1] for s in scores])), 4),
            }
        )
    rows.sort(key=lambda r: r["ssim_mean"], reverse=True)
    default_row = next(r for r in rows if all(r[k] == DEFAULT_PARAMS[k] for k in keys))
    return {"grid": rows, "best": rows[0], "default_on_validation": default_row}


def _score(reference: np.ndarray, variance: float, tuned: dict, seeds=(42, 1, 7)) -> dict:
    per_method: dict[str, list] = {}
    for seed in seeds:
        noisy = add_speckle(reference, variance, seed)
        outputs = {
            "noisy": noisy,
            "fuzzy_default": fuzzy_speckle_denoise(noisy, **DEFAULT_PARAMS),
            "fuzzy_tuned": fuzzy_speckle_denoise(noisy, **tuned),
        }
        for name, out in outputs.items():
            per_method.setdefault(name, []).append((psnr(out, reference), ssim(out, reference)))
    return {
        name: {
            "psnr_db_mean": round(float(np.mean([v[0] for v in vals])), 3),
            "psnr_db_std": round(float(np.std([v[0] for v in vals], ddof=1)), 3),
            "ssim_mean": round(float(np.mean([v[1] for v in vals])), 4),
            "ssim_std": round(float(np.std([v[1] for v in vals], ddof=1)), 4),
        }
        for name, vals in sorted(per_method.items())
    }


# Filled in from results/tuning.json by main(); the constant below is the
# grid-search winner, kept here so imports do not depend on result files.
TUNED_PARAMS = {"w": 12, "h_k": 3, "d_k": 3, "e_k": 6, "c": 2.0}


def evaluate_tuned(tuned: dict | None = None) -> dict:
    """Default vs tuned parameters on held-out phantom and real scans."""
    from .experiments import make_phantom
    from .real_image import REAL_IMAGES, load_real_ultrasound

    return {
        "phantom": {
            f"var={v}": _score(make_phantom(), v, tuned or TUNED_PARAMS) for v in (0.01, 0.04, 0.09)
        },
        "real_images_var=0.04": {
            name: _score(load_real_ultrasound(name), 0.04, tuned or TUNED_PARAMS)
            for name in REAL_IMAGES
        },
    }


def main() -> None:
    """Run the grid search and write results/tuning.json."""
    global TUNED_PARAMS
    search = grid_search()
    TUNED_PARAMS = {k: search["best"][k] for k in GRID}
    result = {
        "validation": "random phantoms seeds 101/202/303, speckle var=0.04, SSIM objective",
        "default_params": DEFAULT_PARAMS,
        "tuned_params": TUNED_PARAMS,
        "default_on_validation": search["default_on_validation"],
        "best_on_validation": search["best"],
        "top_10": search["grid"][:10],
        "held_out": evaluate_tuned(TUNED_PARAMS),
    }
    out = Path("results")
    out.mkdir(parents=True, exist_ok=True)
    (out / "tuning.json").write_text(json.dumps(result, indent=2) + "\n")
    print("default", search["default_on_validation"])
    print("best   ", search["best"])
    print(json.dumps(result["held_out"]["phantom"], indent=2))


if __name__ == "__main__":
    main()
