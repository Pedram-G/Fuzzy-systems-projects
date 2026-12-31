"""Multi-area load-frequency control models (project 2).

State-space area models transcribed from the original MATLAB functions
``AREA1.m``/``AREA2.m``/``AREA3.m`` (kept under ``legacy/``), following
"Load Frequency Control of a Multi-Area Power System: An Adaptive Fuzzy
Logic Approach" (IEEE, 2013).  The original closed loop ran in Simulink
(``LFC_PID.mdl`` / ``LFC_NN.mdl``) with trained neural controllers stored
as binary ``.mat`` files; those binaries are not redistributed here.
What is ported — and testable — is the plant: each area's linear dynamics
with tie-line coupling, so step responses can be simulated in Python.
"""

from __future__ import annotations

import numpy as np
from scipy.integrate import solve_ivp


def _area(d: float, m: float, tt1: float, tg1: float, tie: float) -> dict:
    """Two-unit area (areas 1 and 2 share this structure)."""
    kr, r, tt2, tg2, tr = 0.3, 0.04, 1.0, 0.1, 1.0
    a = np.array(
        [
            [-d / m, 1 / m, 0, 1 / m, 0, 0, -1 / m],
            [0, -1 / tt1, 1 / tt1, 0, 0, 0, 0],
            [-1 / r / tg1, 0, -1 / tg1, 0, 0, 0, 0],
            [0, 0, 0, -1 / tt2, 1 / tt2, 0, 0],
            [-kr / r / tg2, 0, 0, 0, -1 / tr, -kr / tg2 + 1 / tr, 0],
            [-1 / r / tg2, 0, 0, 0, 0, -1 / tg2, 0],
            [2 * np.pi * tie, 0, 0, 0, 0, 0, 0],
        ]
    )
    b = np.array([0, 0, 1 / tg1, 0, 0, 0, 0], dtype=float)
    f = np.array([1 / m, 0, 0, 0, 0, 0, 0], dtype=float)
    # Constant disturbance terms g1 + g2 from the MATLAB code (v=0.1, B=0.03).
    g = np.zeros(7)
    g[0] = 0.1 / m
    g[1] = 0.03 / tt1
    return {"A": a, "B": b, "F": f, "g": g, "tie": tie}


def area_models() -> list[dict]:
    """The three area plants with their tie-line coefficients."""
    area1 = _area(d=0.24, m=167, tt1=0.4, tg1=0.1, tie=8.4 + 2.3)
    area2 = _area(d=0.11, m=89.5, tt1=0.4, tg1=0.1, tie=8.4)
    # Area 3 is a single-unit, 4-state model (AREA3.m).
    d, m, r, tt1, tg1, t31 = 0.046, 23.25, 0.04, 0.1, 0.4, 2.3
    a3 = np.array(
        [
            [-d / m, 1 / m, 0, -1 / m],
            [0, -1 / tt1, 1 / tt1, 0],
            [-1 / r / tg1, 0, -1 / tg1, 0],
            [2 * np.pi * t31, 0, 0, 0],
        ]
    )
    g3 = np.array([0.1 / m, 0.03 / tt1, 0, 0])
    area3 = {
        "A": a3,
        "B": np.array([0, 0, 1 / tg1, 0], dtype=float),
        "F": np.array([1 / m, 0, 0, 0], dtype=float),
        "g": g3,
        "tie": t31,
    }
    return [area1, area2, area3]


def simulate_step(
    load_steps: tuple[float, float, float] = (0.3, 0.0, 0.0),
    t_end: float = 60.0,
    n_points: int = 1201,
) -> tuple[np.ndarray, np.ndarray]:
    """Open-loop frequency deviation per area after load steps (no control).

    Returns ``(t, df)`` with ``df`` of shape ``(3, n_points)``.  Tie-line
    coupling follows the MATLAB sign convention: area i's tie state is
    driven by ``2*pi*sum_j T_ij*(df_i - df_j)``.
    """
    models = area_models()
    sizes = [m["A"].shape[0] for m in models]
    offsets = np.cumsum([0, *sizes])
    ties = {(0, 1): 8.4, (0, 2): 2.3, (1, 0): 8.4, (2, 0): 2.3}

    def rhs(_t: float, x: np.ndarray) -> np.ndarray:
        df = [x[offsets[i]] for i in range(3)]
        dx = np.zeros_like(x)
        for i, model in enumerate(models):
            xi = x[offsets[i] : offsets[i + 1]]
            dxi = model["A"] @ xi + model["g"] - model["F"] * load_steps[i]
            # Replace the self tie term with the coupled one.
            coupled = sum(
                2 * np.pi * tij * (df[i] - df[b]) for (a, b), tij in ties.items() if a == i
            )
            dxi[-1] = coupled
            dx[offsets[i] : offsets[i + 1]] = dxi
        return dx

    t_eval = np.linspace(0, t_end, n_points)
    sol = solve_ivp(rhs, (0, t_end), np.zeros(offsets[-1]), t_eval=t_eval, method="LSODA")
    if not sol.success:
        raise RuntimeError(sol.message)
    df = np.vstack([sol.y[offsets[i]] for i in range(3)])
    return sol.t, df
