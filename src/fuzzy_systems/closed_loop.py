"""Closed-loop simulations for projects 1 (PV MPPT) and 2 (LFC).

Version 1.0.0 evaluated the PV fuzzy controller only as a static surface
and the LFC plants only open-loop, because the original Simulink plants
and trained controllers are binary files that are not redistributed.
Here both loops are closed with transparent, documented plant models:

* PV: a single-diode module model behind an ideal boost converter into a
  fixed DC bus.  The fuzzy FIS from ``PVB.fis`` adjusts the duty cycle
  from E = dP/dV and its change, exactly as in the original project, and
  is compared with classical perturb-and-observe under irradiance steps.
  Tracking efficiency is harvested energy / ideal MPP energy.
* LFC: each area gets a fuzzy PI controller on its area control error
  ACE = B * df + dP_tie (the adaptive-fuzzy structure of the 2013 paper,
  with a small documented rule base, since the trained controllers were
  ``.mat`` binaries).  Compared against the open-loop plant.
"""

from __future__ import annotations

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

from .lfc import area_models
from .pv import pv_fuzzy_output

# ---------------------------------------------------------------- PV model
# Representative 60-cell module, single-diode model (De Soto et al. form,
# simplified): I = Iph - Is*(exp((V+I*Rs)/(n*Ns*Vt)) - 1) - (V+I*Rs)/Rsh.
_NS = 60
_VT = 0.02569  # thermal voltage at 25 C
_IDEALITY = 1.1
_RS = 0.35
_RSH = 220.0
_ISC_STC = 9.2  # A at 1000 W/m^2
_VOC_STC = 37.5  # V


def _pv_current(voltage: float, irradiance: float) -> float:
    iph = _ISC_STC * irradiance / 1000.0
    a = _IDEALITY * _NS * _VT
    isat = iph / max(np.exp(_VOC_STC / a) - 1.0, 1e-12) if iph > 0 else 1e-10

    def residual(current: float) -> float:
        return (
            current
            - iph
            + isat * (np.exp((voltage + current * _RS) / a) - 1.0)
            + (voltage + current * _RS) / _RSH
        )

    lo, hi = -1.0, iph + 1.0
    if residual(lo) * residual(hi) > 0:
        return 0.0
    return float(brentq(residual, lo, hi))


def pv_power(voltage: float, irradiance: float) -> float:
    return voltage * max(_pv_current(voltage, irradiance), 0.0)


def pv_mpp(irradiance: float) -> tuple[float, float]:
    """(V_mpp, P_mpp) by golden-section search on the P-V curve."""
    lo, hi = 1.0, _VOC_STC
    gr = (np.sqrt(5.0) - 1.0) / 2.0
    c, d = hi - gr * (hi - lo), lo + gr * (hi - lo)
    for _ in range(80):
        if pv_power(c, irradiance) < pv_power(d, irradiance):
            lo = c
        else:
            hi = d
        c, d = hi - gr * (hi - lo), lo + gr * (hi - lo)
    v = (lo + hi) / 2.0
    return v, pv_power(v, irradiance)


def simulate_pv_mppt(
    irradiance_profile: tuple[tuple[float, float], ...] = (
        (0.0, 1000.0),
        (2.0, 600.0),
        (4.0, 850.0),
        (6.0, 400.0),
    ),
    duration: float = 8.0,
    dt: float = 0.02,
    bus_voltage: float = 60.0,
) -> dict:
    """Fuzzy MPPT vs perturb-and-observe under irradiance steps.

    Boost converter: V_pv = (1 - D) * V_bus.  The fuzzy controller input
    E is dP/dV scaled into the FIS universe [-12, 10]; its output is a
    duty-cycle increment, as in the original Simulink model.
    """
    steps = int(duration / dt)
    times = np.arange(steps) * dt

    def irradiance_at(t: float) -> float:
        value = irradiance_profile[0][1]
        for start, level in irradiance_profile:
            if t >= start:
                value = level
        return value

    results: dict[str, dict] = {}
    for controller in ("fuzzy", "perturb_observe"):
        duty = 0.5
        prev_power = prev_voltage = prev_error = None
        direction = 1.0
        powers = np.zeros(steps)
        ideal = np.zeros(steps)
        for k, t in enumerate(times):
            g = irradiance_at(t)
            voltage = (1.0 - duty) * bus_voltage
            power = pv_power(voltage, g)
            powers[k] = power
            ideal[k] = pv_mpp(g)[1]
            if prev_power is not None and abs(voltage - prev_voltage) > 1e-9:
                slope = (power - prev_power) / (voltage - prev_voltage)
            else:
                slope = 0.0
            if controller == "fuzzy":
                error = float(np.clip(slope * 1.5, -12.0, 10.0))
                change = 0.0 if prev_error is None else float(np.clip(error - prev_error, -2, 2))
                # FIS sign convention: positive slope (left of MPP) needs
                # higher V_pv, i.e. lower duty; pv_fuzzy_output already
                # encodes this (D<0 for E>0), verified in tests.
                duty += 0.02 * pv_fuzzy_output(error, change)
                prev_error = error
            else:
                if prev_power is not None and power < prev_power:
                    direction = -direction
                duty += direction * 0.005
            duty = float(np.clip(duty, 0.05, 0.9))
            prev_power, prev_voltage = power, voltage
        results[controller] = {
            "time": times,
            "power": powers,
            "ideal_power": ideal,
            "tracking_efficiency": float(powers.sum() / ideal.sum()),
            "final_power_w": float(powers[-50:].mean()),
        }
    return results


# ---------------------------------------------------------------- LFC loop
def _tri(x: float, a: float, b: float, c: float) -> float:
    if x <= a or x >= c:
        return 0.0
    return (x - a) / (b - a) if x < b else (c - x) / (c - b)


# 5x5 fuzzy PI rule base on (ACE, dACE) -> delta-u, indices NB..PB.
_LFC_RULES = np.array(
    [
        [0, 0, 1, 1, 2],
        [0, 1, 1, 2, 3],
        [1, 1, 2, 3, 3],
        [1, 2, 3, 3, 4],
        [2, 3, 3, 4, 4],
    ]
)
_LFC_CENTRES = np.array([-1.0, -0.5, 0.0, 0.5, 1.0])


def fuzzy_pi_increment(ace: float, dace: float) -> float:
    """Normalised fuzzy-PI output increment in [-1, 1] (centroid of
    singleton consequents, min firing strength)."""
    mu_a = np.array([_tri(ace, c - 0.5, c, c + 0.5) for c in _LFC_CENTRES])
    mu_d = np.array([_tri(dace, c - 0.5, c, c + 0.5) for c in _LFC_CENTRES])
    firing = np.minimum(mu_a[:, None], mu_d[None, :])
    weights = firing.ravel()
    values = _LFC_CENTRES[_LFC_RULES.ravel()]
    total = weights.sum()
    return float((weights * values).sum() / total) if total > 0 else 0.0


def simulate_lfc_closed_loop(
    load_steps: tuple[float, float, float] = (0.3, 0.1, 0.01),
    t_end: float = 60.0,
    dt: float = 0.02,
    bias: tuple[float, float, float] = (0.425, 0.425, 0.425),
    gain: float = 0.03,
    ace_scale: float = 200.0,
) -> dict:
    """Fuzzy-PI closed loop vs open loop for the three-area plant.

    ACE_i = B_i * df_i (frequency term; see note in code on the tie state).
    The controller integrates fuzzy increments into the governor input u.
    """
    models = area_models()
    sizes = [m["A"].shape[0] for m in models]
    offsets = np.cumsum([0, *sizes])
    ties = {(0, 1): 8.4, (0, 2): 2.3, (1, 0): 8.4, (2, 0): 2.3}

    def run(controlled: bool) -> tuple[np.ndarray, np.ndarray]:
        steps = int(t_end / dt)
        x = np.zeros(offsets[-1])
        u = np.zeros(3)
        prev_ace = np.zeros(3)
        history = np.zeros((3, steps + 1))

        def rhs(_t: float, state: np.ndarray, control: np.ndarray) -> np.ndarray:
            df = [state[offsets[i]] for i in range(3)]
            dx = np.zeros_like(state)
            for i, model in enumerate(models):
                xi = state[offsets[i] : offsets[i + 1]]
                dxi = (
                    model["A"] @ xi
                    + model["B"] * control[i]
                    + model["g"]
                    - model["F"] * load_steps[i]
                )
                dxi[-1] = sum(
                    2 * np.pi * tij * (df[i] - df[b]) for (a, b), tij in ties.items() if a == i
                )
                dx[offsets[i] : offsets[i + 1]] = dxi
            return dx

        for k in range(steps):
            if controlled:
                for i in range(3):
                    df_i = x[offsets[i]]
                    # NOTE: the ported tie-line state is an angle-like
                    # integral (d/dt = 2*pi*T*df), not a calibrated power
                    # deviation; including it in ACE destabilises the loop
                    # at every gain tried, so ACE uses the frequency term.
                    ace = bias[i] * df_i
                    dace = (ace - prev_ace[i]) / dt
                    increment = fuzzy_pi_increment(
                        float(np.clip(ace * ace_scale, -1, 1)),
                        float(np.clip(dace * ace_scale * 0.02, -1, 1)),
                    )
                    # ACE > 0 (surplus generation) must reduce u.
                    u[i] -= gain * increment * dt
                    prev_ace[i] = ace
            sol = solve_ivp(rhs, (0, dt), x, args=(u.copy(),), method="LSODA")
            x = sol.y[:, -1]
            history[:, k + 1] = [x[offsets[i]] for i in range(3)]
        return np.arange(steps + 1) * dt, history

    t, closed = run(True)
    _t, opened = run(False)
    metrics = {}
    for name, df in (("open_loop", opened), ("fuzzy_pi", closed)):
        metrics[name] = {
            "nadir_pu": [float(df[i].min()) for i in range(3)],
            "final_df_pu": [float(df[i, -1]) for i in range(3)],
            "iae": [float(np.trapezoid(np.abs(df[i]), t)) for i in range(3)],
        }
    return {"time": t, "open_loop": opened, "fuzzy_pi": closed, "metrics": metrics}
