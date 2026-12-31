"""Generate the README figures (speckle panel, PV surface, LFC step)."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .experiments import baselines, make_phantom
from .lfc import simulate_step
from .metrics import psnr, ssim
from .pv import control_surface
from .speckle import add_speckle, fuzzy_speckle_denoise


def speckle_panel(out: Path) -> None:
    clean = make_phantom()
    noisy = add_speckle(clean, 0.04, seed=42)
    fuzzy = fuzzy_speckle_denoise(noisy)
    median = baselines(noisy)["median_5x5"]
    panels = [
        ("Clean phantom", clean),
        ("Speckle (var=0.04)", noisy),
        (
            f"Fuzzy CV filter\nPSNR {psnr(fuzzy, clean):.2f} dB, SSIM {ssim(fuzzy, clean):.3f}",
            fuzzy,
        ),
        (f"Median 5x5\nPSNR {psnr(median, clean):.2f} dB, SSIM {ssim(median, clean):.3f}", median),
    ]
    fig, axes = plt.subplots(1, 4, figsize=(12, 3.8))
    for ax, (title, img) in zip(axes, panels, strict=True):
        ax.imshow(img, cmap="gray", vmin=0, vmax=255)
        ax.set_title(title, fontsize=10)
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(out / "speckle_panel.png", dpi=150)
    plt.close(fig)


def pv_surface(out: Path) -> None:
    errors, changes, surface = control_surface()
    fig, ax = plt.subplots(figsize=(6, 4.5))
    mesh = ax.pcolormesh(changes, errors, surface, shading="auto", cmap="RdBu_r", vmin=-1, vmax=1)
    ax.set_xlabel("Change of error CE")
    ax.set_ylabel("Error E")
    ax.set_title("PV fuzzy MPPT controller: duty-cycle increment D")
    fig.colorbar(mesh, ax=ax, label="D")
    fig.tight_layout()
    fig.savefig(out / "pv_control_surface.png", dpi=150)
    plt.close(fig)


def lfc_step(out: Path) -> None:
    t, df = simulate_step((0.3, 0.1, 0.01))
    fig, ax = plt.subplots(figsize=(6, 4.5))
    for i in range(3):
        ax.plot(t, df[i], label=f"Area {i + 1}")
    ax.set_xlabel("Time [s]")
    ax.set_ylabel("Frequency deviation [pu]")
    ax.set_title("Open-loop LFC plant: load steps 0.3 / 0.1 / 0.01 pu")
    ax.grid(True, alpha=0.3)
    ax.legend()
    fig.tight_layout()
    fig.savefig(out / "lfc_step_response.png", dpi=150)
    plt.close(fig)


def main(out_dir: str = "figures") -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    speckle_panel(out)
    pv_surface(out)
    lfc_step(out)
    print(f"figures written to {out}")


if __name__ == "__main__":
    main()
