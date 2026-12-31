"""Interactive Gradio demo: add speckle, denoise live, compare methods.

Run locally (not deployed):
    pip install -e ".[demo]"
    python app.py
"""

from __future__ import annotations

import numpy as np

from fuzzy_systems.baselines import nlm_log, srad
from fuzzy_systems.experiments import make_phantom
from fuzzy_systems.metrics import psnr, ssim
from fuzzy_systems.real_image import load_real_ultrasound
from fuzzy_systems.speckle import add_speckle, fuzzy_speckle_denoise

METHODS = {
    "Fuzzy CV filter": fuzzy_speckle_denoise,
    "SRAD": srad,
    "Non-local means (log)": nlm_log,
}


def denoise(source: str, variance: float, method: str, seed: int = 42):
    """Core demo logic (importable/testable without Gradio)."""
    clean = load_real_ultrasound() if source.startswith("Real") else make_phantom()
    noisy = add_speckle(clean, float(variance), int(seed))
    out = METHODS[method](noisy)
    label = (
        f"{method}: PSNR {psnr(out, clean):.2f} dB, SSIM {ssim(out, clean):.3f} "
        f"(noisy: PSNR {psnr(noisy, clean):.2f} dB, SSIM {ssim(noisy, clean):.3f})"
    )
    return (
        clean.astype(np.uint8),
        noisy.astype(np.uint8),
        np.clip(out, 0, 255).astype(np.uint8),
        label,
    )


def build_app():
    import gradio as gr

    with gr.Blocks(title="Fuzzy speckle reduction") as demo:
        gr.Markdown(
            "# Fuzzy speckle reduction\n"
            "Add seeded speckle to a synthetic phantom or a real CC0 "
            "gallbladder ultrasound, then denoise it live."
        )
        with gr.Row():
            source = gr.Radio(
                ["Synthetic phantom", "Real ultrasound (CC0)"],
                value="Real ultrasound (CC0)",
                label="Image",
            )
            method = gr.Dropdown(list(METHODS), value="Fuzzy CV filter", label="Method")
            variance = gr.Slider(0.0, 0.15, value=0.04, step=0.01, label="Speckle variance")
        run = gr.Button("Denoise")
        with gr.Row():
            clean_img = gr.Image(label="Original")
            noisy_img = gr.Image(label="With speckle")
            out_img = gr.Image(label="Denoised")
        score = gr.Textbox(label="Scores vs original")
        run.click(denoise, [source, variance, method], [clean_img, noisy_img, out_img, score])
    return demo


if __name__ == "__main__":
    build_app().launch()
