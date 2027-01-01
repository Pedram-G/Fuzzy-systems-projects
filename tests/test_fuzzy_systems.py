import numpy as np
import pytest

from fuzzy_systems import (
    add_speckle,
    area_models,
    fuzzy_speckle_denoise,
    psnr,
    pv_fuzzy_output,
    simulate_step,
    ssim,
)
from fuzzy_systems.experiments import make_phantom


def test_metrics_identical_images():
    img = make_phantom(64)
    assert psnr(img, img) == float("inf")
    assert ssim(img, img) == pytest.approx(1.0, abs=1e-9)


def test_ssim_scale_mismatch_is_meaningless():
    # The original flaw: [0,1] output vs [0,255] reference.
    img = make_phantom(64)
    matched = ssim(img / 255.0, img / 255.0, data_range=1.0)
    mismatched = ssim(img / 255.0, img, data_range=255.0)
    assert matched == pytest.approx(1.0, abs=1e-9)
    assert mismatched < 0.1


def test_speckle_denoise_improves_ssim_and_keeps_scale():
    clean = make_phantom(128)
    noisy = add_speckle(clean, 0.04, seed=42)
    out = fuzzy_speckle_denoise(noisy)
    assert out.shape == clean.shape
    assert out.min() >= 0 and out.max() <= 255
    assert ssim(out, clean) > ssim(noisy, clean)


def test_legacy_mode_normalised():
    clean = make_phantom(64)
    noisy = add_speckle(clean, 0.04, seed=1)
    out = fuzzy_speckle_denoise(noisy, mode="legacy")
    assert out.max() == pytest.approx(1.0)
    with pytest.raises(ValueError):
        fuzzy_speckle_denoise(noisy, mode="bogus")


def test_speckle_seed_reproducible():
    clean = make_phantom(32)
    assert np.array_equal(add_speckle(clean, 0.04, 7), add_speckle(clean, 0.04, 7))


def test_pv_controller_zero_and_extremes():
    assert pv_fuzzy_output(0, 0) == pytest.approx(0.0, abs=1e-6)
    # Large positive error with falling error drives duty down strongly.
    assert pv_fuzzy_output(10, -2) < -0.7
    assert pv_fuzzy_output(-12, 2) > 0.7
    assert -1 <= pv_fuzzy_output(3, 0.5) <= 1


def test_lfc_models_and_step():
    models = area_models()
    assert [m["A"].shape for m in models] == [(7, 7), (7, 7), (4, 4)]
    _t, df = simulate_step((0.3, 0.0, 0.0), t_end=30.0, n_points=301)
    assert df.shape == (3, 301)
    # Load increase in area 1 dips its frequency first.
    assert df[0].min() < -1e-4
    assert abs(df[0, -1]) < abs(df[0].min())


def test_srad_and_nlm_improve_phantom():
    from fuzzy_systems import nlm_log, srad

    clean = make_phantom(128)
    noisy = add_speckle(clean, 0.04, seed=42)
    for out in (srad(noisy, iterations=50), nlm_log(noisy)):
        assert out.shape == clean.shape
        assert psnr(out, clean) > psnr(noisy, clean)
        assert ssim(out, clean) > ssim(noisy, clean)


def test_real_ultrasound_loads_and_denoises():
    from fuzzy_systems.real_image import load_real_ultrasound

    image = load_real_ultrasound()
    assert image.shape == (256, 256)
    noisy = add_speckle(image, 0.04, seed=42)
    out = fuzzy_speckle_denoise(noisy)
    assert np.isfinite(out).all()
    assert ssim(out, image) > ssim(noisy, image)


def test_closed_loop_pv_and_lfc():
    from fuzzy_systems import simulate_lfc_closed_loop, simulate_pv_mppt

    pv = simulate_pv_mppt(duration=4.0)
    assert pv["fuzzy"]["tracking_efficiency"] > 0.95
    assert pv["perturb_observe"]["tracking_efficiency"] > 0.95
    lfc = simulate_lfc_closed_loop(t_end=30.0)
    closed, opened = lfc["metrics"]["fuzzy_pi"], lfc["metrics"]["open_loop"]
    assert max(abs(v) for v in closed["final_df_pu"]) < max(abs(v) for v in opened["final_df_pu"])
    assert sum(closed["iae"]) < sum(opened["iae"])


def test_demo_core_without_gradio():
    import importlib.util
    from pathlib import Path

    spec = importlib.util.spec_from_file_location(
        "demo_app", Path(__file__).resolve().parents[1] / "app.py"
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    clean, noisy, out, label = module.denoise("Synthetic phantom", 0.04, "SRAD")
    assert clean.shape == noisy.shape == out.shape == (256, 256)
    assert "PSNR" in label


def test_multiple_real_ultrasounds_load_and_denoise():
    from fuzzy_systems.real_image import REAL_IMAGES, load_real_ultrasound

    assert set(REAL_IMAGES) == {"gallbladder", "liver", "kidney"}
    for name in REAL_IMAGES:
        image = load_real_ultrasound(name)
        assert image.shape == (256, 256)
        noisy = add_speckle(image, 0.04, seed=42)
        out = fuzzy_speckle_denoise(noisy)
        assert np.isfinite(out).all()
        assert ssim(out, image) > ssim(noisy, image)


def test_random_phantom_and_training_patches():
    from fuzzy_systems.deep import make_training_patches, random_phantom

    a, b = random_phantom(128, seed=1), random_phantom(128, seed=2)
    assert a.shape == (128, 128) and not np.array_equal(a, b)
    assert np.array_equal(a, random_phantom(128, seed=1))
    noisy, clean = make_training_patches(n_patches=8, patch=32, seed=3)
    assert noisy.shape == clean.shape == (8, 32, 32, 1)
    assert noisy.min() >= 0 and clean.max() <= 1


def test_tuning_grid_contains_defaults():
    from fuzzy_systems.tuning import DEFAULT_PARAMS, GRID

    for key, value in DEFAULT_PARAMS.items():
        assert value in GRID[key]


def test_srad_finite_on_all_real_scans():
    # Regression: the liver crop has a black corner, which made the
    # corner-based speckle-scale estimate zero and SRAD return NaNs.
    from fuzzy_systems import srad
    from fuzzy_systems.real_image import REAL_IMAGES, load_real_ultrasound

    for name in REAL_IMAGES:
        image = load_real_ultrasound(name)
        out = srad(add_speckle(image, 0.04, seed=42), iterations=20)
        assert np.isfinite(out).all()
