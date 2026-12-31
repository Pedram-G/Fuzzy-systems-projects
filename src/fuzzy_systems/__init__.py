"""Fuzzy-systems projects: Python ports with honest evaluation."""

from .lfc import area_models, simulate_step
from .metrics import psnr, ssim
from .pv import control_surface, pv_fuzzy_output
from .speckle import add_speckle, fuzzy_speckle_denoise

__version__ = "1.0.0"

__all__ = [
    "add_speckle",
    "area_models",
    "control_surface",
    "fuzzy_speckle_denoise",
    "psnr",
    "pv_fuzzy_output",
    "simulate_step",
    "ssim",
]
