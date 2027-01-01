"""A small residual CNN (DnCNN-style) speckle denoiser for comparison.

The fuzzy CV filter is a hand-designed course-project method; a reviewer
will ask how it compares with a learned denoiser.  This module trains a
compact residual CNN in the spirit of DnCNN (Zhang et al., IEEE TIP 2017)
on synthetic ultrasound-like phantoms only -- randomised geometry,
texture and speckle level -- and evaluates it, untouched, on the standard
phantom and on the real scans in ``data/``.  No real image is ever used
for training, so the real-image numbers measure the synthetic-to-real
domain gap honestly.

TensorFlow/Keras is an optional dependency (the ``deep`` extra) and is
imported lazily, so the rest of the package works without it.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter

from .metrics import psnr, ssim
from .speckle import add_speckle, fuzzy_speckle_denoise

WEIGHTS_PATH = Path(__file__).resolve().parents[2] / "results" / "dncnn_lite.weights.h5"


def random_phantom(size: int = 256, seed: int = 0) -> np.ndarray:
    """Randomised ultrasound-like phantom: layers, texture, inclusions.

    Geometry, intensities and texture all depend on ``seed``, unlike the
    fixed evaluation phantom in ``experiments.make_phantom`` -- training
    and parameter tuning use these so neither can memorise one image.
    """
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:size, 0:size]
    base = rng.uniform(60, 110)
    image = base + rng.uniform(10, 60) * (y / size) + rng.uniform(-20, 20) * (x / size)
    texture = gaussian_filter(rng.normal(0, 1, (size, size)), rng.uniform(3, 9))
    image += rng.uniform(10, 35) * texture / np.abs(texture).max()
    for _ in range(rng.integers(2, 6)):
        cx, cy = rng.uniform(0.15, 0.85, 2) * size
        rx, ry = rng.uniform(0.05, 0.22, 2) * size
        ellipse = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 < 1.0
        # Anechoic (dark) or hyperechoic (bright) inclusion.
        image[ellipse] = rng.choice([rng.uniform(10, 45), rng.uniform(140, 210)])
    if rng.random() < 0.7:  # specular boundary line
        row = int(rng.uniform(0.1, 0.9) * size)
        image[row : row + int(rng.integers(2, 5)), :] = rng.uniform(190, 240)
    return np.clip(image, 0, 255)


def make_training_patches(
    n_patches: int = 2400,
    patch: int = 64,
    seed: int = 42,
) -> tuple[np.ndarray, np.ndarray]:
    """Noisy/clean patch pairs in [0, 1], speckle variance U(0.01, 0.09)."""
    rng = np.random.default_rng(seed)
    clean = np.empty((n_patches, patch, patch, 1), dtype=np.float32)
    noisy = np.empty_like(clean)
    phantoms = [random_phantom(256, seed=int(s)) for s in rng.integers(0, 10_000, 60)]
    for i in range(n_patches):
        image = phantoms[rng.integers(len(phantoms))]
        top = int(rng.integers(0, 256 - patch))
        left = int(rng.integers(0, 256 - patch))
        crop = image[top : top + patch, left : left + patch]
        variance = float(rng.uniform(0.01, 0.09))
        clean[i, :, :, 0] = crop / 255.0
        noisy[i, :, :, 0] = add_speckle(crop, variance, seed=int(rng.integers(1 << 30))) / 255.0
    return noisy, clean


def build_dncnn(channels: int = 24, depth: int = 7):
    """Residual CNN: predicts the noise, subtracts it from the input."""
    import keras
    from keras import layers

    inputs = keras.Input(shape=(None, None, 1))
    x = layers.Conv2D(channels, 3, padding="same")(inputs)
    x = layers.ReLU()(x)
    for _ in range(depth - 2):
        x = layers.Conv2D(channels, 3, padding="same", use_bias=False)(x)
        x = layers.BatchNormalization()(x)
        x = layers.ReLU()(x)
    noise = layers.Conv2D(1, 3, padding="same")(x)
    outputs = layers.Subtract()([inputs, noise])
    model = keras.Model(inputs, outputs, name="dncnn_lite")
    model.compile(optimizer=keras.optimizers.Adam(1e-3), loss="mse")
    return model


def train_dncnn(
    weights_path: Path = WEIGHTS_PATH,
    epochs: int = 12,
    n_patches: int = 2400,
    seed: int = 42,
) -> dict:
    """Train on synthetic patches only; save weights; return the history."""
    import keras

    keras.utils.set_random_seed(seed)
    noisy, clean = make_training_patches(n_patches=n_patches, seed=seed)
    split = int(0.9 * n_patches)
    model = build_dncnn()
    history = model.fit(
        noisy[:split],
        clean[:split],
        validation_data=(noisy[split:], clean[split:]),
        epochs=epochs,
        batch_size=32,
        verbose=2,
    )
    weights_path.parent.mkdir(parents=True, exist_ok=True)
    model.save_weights(weights_path)
    return {
        "epochs": epochs,
        "n_patches": n_patches,
        "parameters": int(model.count_params()),
        "train_loss": [round(float(v), 6) for v in history.history["loss"]],
        "val_loss": [round(float(v), 6) for v in history.history["val_loss"]],
    }


def deep_denoise(image: np.ndarray, weights_path: Path = WEIGHTS_PATH) -> np.ndarray:
    """Denoise a [0, 255] grayscale image with the trained CNN."""
    model = build_dncnn()
    model.load_weights(weights_path)
    batch = (np.asarray(image, dtype=np.float32) / 255.0)[None, :, :, None]
    out = model.predict(batch, verbose=0)[0, :, :, 0]
    return np.clip(out * 255.0, 0.0, 255.0)


def evaluate_deep(weights_path: Path = WEIGHTS_PATH) -> dict:
    """CNN vs fuzzy filter on the standard phantom and the real scans."""
    from .experiments import baselines, make_phantom
    from .real_image import REAL_IMAGES, load_real_ultrasound

    def score(reference: np.ndarray, variance: float, seeds=(42, 1, 7)) -> dict:
        per_method: dict[str, list] = {}
        for seed in seeds:
            noisy = add_speckle(reference, variance, seed)
            outputs = {
                "noisy": noisy,
                "fuzzy_fixed": fuzzy_speckle_denoise(noisy),
                "nlm_log": baselines(noisy)["nlm_log"],
                "dncnn_lite": deep_denoise(noisy, weights_path),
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

    result = {
        "phantom": {f"var={v}": score(make_phantom(), v) for v in (0.01, 0.04, 0.09)},
        "real_images_var=0.04": {
            name: score(load_real_ultrasound(name), 0.04) for name in REAL_IMAGES
        },
    }
    return result


def main() -> None:
    """Train the CNN and write results/deep_comparison.json."""
    out = Path("results")
    out.mkdir(parents=True, exist_ok=True)
    history = train_dncnn()
    result = {"training": history, **evaluate_deep()}
    (out / "deep_comparison.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result["phantom"], indent=2))


if __name__ == "__main__":
    main()
