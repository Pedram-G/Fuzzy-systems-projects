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
