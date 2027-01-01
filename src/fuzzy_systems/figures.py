"""Generate the README figures (speckle panel, PV surface, LFC step)."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from .baselines import nlm_log, srad
from .closed_loop import simulate_lfc_closed_loop, simulate_pv_mppt
from .experiments import baselines, make_phantom
from .lfc import simulate_step
from .metrics import psnr, ssim
from .pv import control_surface
from .real_image import REAL_IMAGES, load_real_ultrasound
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


def real_ultrasound_panel(out: Path) -> None:
    original = load_real_ultrasound()
    noisy = add_speckle(original, 0.04, seed=42)
    panels = [
        ("Real gallbladder US (CC0)", original),
        ("+ speckle var=0.04", noisy),
        ("Fuzzy CV filter", fuzzy_speckle_denoise(noisy)),
        ("SRAD", srad(noisy)),
        ("NLM (log)", nlm_log(noisy)),
    ]
    fig, axes = plt.subplots(1, 5, figsize=(15, 3.6))
    for ax, (title, img) in zip(axes, panels, strict=True):
        ax.imshow(img, cmap="gray", vmin=0, vmax=255)
        ax.set_title(title, fontsize=10)
        ax.axis("off")
    fig.tight_layout()
    fig.savefig(out / "real_ultrasound_panel.png", dpi=150)
    plt.close(fig)


def closed_loop_panel(out: Path) -> None:
    pv = simulate_pv_mppt()
    lfc = simulate_lfc_closed_loop()
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    axes[0].plot(pv["fuzzy"]["time"], pv["fuzzy"]["ideal_power"], "--", label="Ideal MPP")
    axes[0].plot(pv["fuzzy"]["time"], pv["fuzzy"]["power"], label="Fuzzy MPPT")
    axes[0].plot(
        pv["perturb_observe"]["time"], pv["perturb_observe"]["power"], label="Perturb & observe"
    )
    axes[0].set_xlabel("Time [s]")
    axes[0].set_ylabel("PV power [W]")
    axes[0].set_title("Closed-loop MPPT under irradiance steps")
    axes[0].grid(True, alpha=0.3)
    axes[0].legend()
    for i in range(3):
        axes[1].plot(lfc["time"], lfc["open_loop"][i], "--", alpha=0.6, label=f"Area {i + 1} open")
        axes[1].plot(lfc["time"], lfc["fuzzy_pi"][i], label=f"Area {i + 1} fuzzy PI")
    axes[1].set_xlabel("Time [s]")
    axes[1].set_ylabel("Frequency deviation [pu]")
    axes[1].set_title("Closed-loop LFC: fuzzy PI vs open loop")
    axes[1].grid(True, alpha=0.3)
    axes[1].legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(out / "closed_loop.png", dpi=150)
    plt.close(fig)


def multi_real_panel(out: Path) -> None:
    fig, axes = plt.subplots(len(REAL_IMAGES), 4, figsize=(12, 9))
    for row, name in enumerate(REAL_IMAGES):
        original = load_real_ultrasound(name)
        noisy = add_speckle(original, 0.04, seed=42)
        panels = [
            (f"{name} (original)", original),
            ("+ speckle var=0.04", noisy),
            ("Fuzzy CV filter", fuzzy_speckle_denoise(noisy)),
            ("NLM (log)", nlm_log(noisy)),
        ]
        for ax, (title, img) in zip(axes[row], panels, strict=True):
            ax.imshow(img, cmap="gray", vmin=0, vmax=255)
            ax.set_title(title, fontsize=10)
            ax.axis("off")
    fig.tight_layout()
    fig.savefig(out / "multi_real_panel.png", dpi=150)
    plt.close(fig)


def deep_panel(out: Path) -> None:
    """Phantom and gallbladder: fuzzy filter vs trained residual CNN."""
    from .deep import WEIGHTS_PATH, deep_denoise

    if not WEIGHTS_PATH.exists():
        print("skipping deep panel: no trained weights")
        return
    rows = []
    for label, reference in [
        ("Phantom", make_phantom()),
        ("Gallbladder US", load_real_ultrasound()),
    ]:
        noisy = add_speckle(reference, 0.04, seed=42)
        rows.append(
            [
                (f"{label} (reference)", reference),
                ("+ speckle var=0.04", noisy),
                ("Fuzzy CV filter", fuzzy_speckle_denoise(noisy)),
                ("DnCNN-lite (synthetic-trained)", deep_denoise(noisy)),
            ]
        )
    fig, axes = plt.subplots(2, 4, figsize=(12, 6.4))
    for row_axes, panels in zip(axes, rows, strict=True):
        for ax, (title, img) in zip(row_axes, panels, strict=True):
            ax.imshow(img, cmap="gray", vmin=0, vmax=255)
            ax.set_title(title, fontsize=10)
            ax.axis("off")
    fig.tight_layout()
    fig.savefig(out / "deep_comparison.png", dpi=150)
    plt.close(fig)


def tuning_panel(out: Path) -> None:
    """Held-out SSIM: original parameters vs grid-search winner."""
    import json

    tuning_path = Path("results/tuning.json")
    if not tuning_path.exists():
        print("skipping tuning panel: no results/tuning.json")
        return
    held = json.loads(tuning_path.read_text())["held_out"]["phantom"]
    labels = list(held)
    x = range(len(labels))
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.bar(
        [i - 0.2 for i in x],
        [held[k]["fuzzy_default"]["ssim_mean"] for k in labels],
        width=0.4,
        label="Original parameters",
    )
    ax.bar(
        [i + 0.2 for i in x],
        [held[k]["fuzzy_tuned"]["ssim_mean"] for k in labels],
        width=0.4,
        label="Tuned parameters",
    )
    ax.set_xticks(list(x), [f"speckle {k}" for k in labels])
    ax.set_ylabel("SSIM (held-out phantom, mean of 3 seeds)")
    ax.set_title("Fuzzy filter parameters: original vs tuned")
    ax.legend()
    fig.tight_layout()
    fig.savefig(out / "tuning.png", dpi=150)
    plt.close(fig)


def main(out_dir: str = "figures") -> None:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    speckle_panel(out)
    pv_surface(out)
    lfc_step(out)
    real_ultrasound_panel(out)
    closed_loop_panel(out)
    multi_real_panel(out)
    tuning_panel(out)
    try:
        deep_panel(out)
    except ImportError:
        print("skipping deep panel: tensorflow not installed")
    print(f"figures written to {out}")


if __name__ == "__main__":
    main()
