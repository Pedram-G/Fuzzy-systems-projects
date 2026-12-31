"""PV fuzzy MPPT charge controller (project 1).

The original project is a Simulink model (``PV_battery.slx``) driven by a
Mamdani fuzzy inference system stored as ``PVB.fis`` (kept under
``legacy/pv-mppt/``).  This module re-implements that exact FIS in Python —
two inputs (error E, change of error CE), seven triangular/trapezoidal
membership functions each, 49 rules, min/max inference and centroid
defuzzification — so the controller can be evaluated and tested without
MATLAB or Simulink.  Membership parameters and rules are transcribed
verbatim from ``PVB.fis``.
"""

from __future__ import annotations

import numpy as np

# (name, kind, parameters) transcribed from PVB.fis.
_INPUT_E = [
    ("NB", "trap", (-12, -12, -10, -6)),
    ("NM", "tri", (-9, -6, -3)),
    ("NS", "tri", (-6, -3, 0)),
    ("ZE", "tri", (-3, 0, 3)),
    ("PS", "tri", (0, 3, 6)),
    ("PM", "tri", (3, 6, 9)),
    ("PB", "trap", (6, 9, 10, 10)),
]
_INPUT_CE = [
    ("NB", "trap", (-2, -2, -1.5, -1)),
    ("NM", "tri", (-1.5, -1, -0.5)),
    ("NS", "tri", (-1, -0.5, 0)),
    ("ZE", "tri", (-0.5, 0, 0.5)),
    ("PS", "tri", (0, 0.5, 1)),
    ("PM", "tri", (0.5, 1, 1.5)),
    ("PB", "trap", (1, 1.5, 2, 2)),
]
_OUTPUT_D = [
    ("NB", "trap", (-1, -1, -0.8, -0.6)),
    ("NM", "tri", (-0.8, -0.6, -0.3)),
    ("NS", "tri", (-0.6, -0.3, 0)),
    ("ZE", "tri", (-0.3, 0, 0.3)),
    ("PS", "tri", (0, 0.3, 0.6)),
    ("PM", "tri", (0.3, 0.6, 0.8)),
    ("PB", "trap", (0.6, 0.8, 1, 1)),
]
# Rule table from PVB.fis: rows = E (PB..NB as listed in the file, i.e.
# index 6..0), columns = CE (PB..NB), entries = output MF index (0-based).
_RULES = np.array(
    [
        [3, 3, 3, 0, 0, 0, 0],
        [3, 3, 3, 1, 1, 1, 1],
        [3, 3, 3, 2, 2, 1, 1],
        [2, 2, 3, 3, 3, 4, 4],
        [5, 5, 4, 2, 3, 3, 3],
        [6, 5, 5, 3, 3, 3, 3],
        [6, 5, 5, 6, 3, 3, 3],
    ]
)


def _mf(x: np.ndarray, kind: str, params: tuple[float, ...]) -> np.ndarray:
    if kind == "tri":
        a, b, c = params
        return np.clip(np.minimum((x - a) / (b - a), (c - x) / (c - b)), 0.0, 1.0)
    a, b, c, d = params
    rising = (x - a) / (b - a) if b > a else np.ones_like(x)
    falling = (d - x) / (d - c) if d > c else np.ones_like(x)
    return np.clip(np.minimum(rising, falling), 0.0, 1.0)


def pv_fuzzy_output(error: float, change_of_error: float, resolution: int = 2001) -> float:
    """Evaluate the Mamdani controller: duty-cycle increment D in [-1, 1]."""
    e = float(np.clip(error, -12.0, 10.0))
    ce = float(np.clip(change_of_error, -2.0, 2.0))
    mu_e = np.array([_mf(np.array([e]), kind, p)[0] for _, kind, p in _INPUT_E])
    mu_ce = np.array([_mf(np.array([ce]), kind, p)[0] for _, kind, p in _INPUT_CE])
    # _RULES rows/columns run PB..NB, i.e. reversed MF order.
    firing = np.minimum(mu_e[::-1][:, None], mu_ce[::-1][None, :])
    grid = np.linspace(-1.0, 1.0, resolution)
    aggregated = np.zeros_like(grid)
    for out_idx, (_, kind, params) in enumerate(_OUTPUT_D):
        strength = firing[_RULES == out_idx].max(initial=0.0)
        if strength > 0:
            aggregated = np.maximum(aggregated, np.minimum(strength, _mf(grid, kind, params)))
    total = aggregated.sum()
    if total == 0:
        return 0.0
    return float((grid * aggregated).sum() / total)


def control_surface(n: int = 41) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Duty-cycle increment over an (E, CE) grid, for plotting."""
    errors = np.linspace(-12, 10, n)
    changes = np.linspace(-2, 2, n)
    surface = np.array([[pv_fuzzy_output(e, ce) for ce in changes] for e in errors])
    return errors, changes, surface
