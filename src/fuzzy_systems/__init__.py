"""Fuzzy-systems projects: Python ports with honest evaluation."""

from .baselines import nlm_log, srad
from .closed_loop import simulate_lfc_closed_loop, simulate_pv_mppt
from .lfc import area_models, simulate_step
from .metrics import psnr, ssim
from .pv import control_surface, pv_fuzzy_output
from .speckle import add_speckle, fuzzy_speckle_denoise

__version__ = "1.2.0"

__all__ = [
    "add_speckle",
    "area_models",
    "control_surface",
    "fuzzy_speckle_denoise",
    "nlm_log",
    "psnr",
    "pv_fuzzy_output",
    "simulate_lfc_closed_loop",
    "simulate_pv_mppt",
    "simulate_step",
    "srad",
    "ssim",
]
