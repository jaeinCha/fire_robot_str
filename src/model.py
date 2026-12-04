"""Linear Ito SDE dX = (M X + b) dt + G dW for X = (T_s, T_e, eta).

Implements Eqs. (1)-(3) of the proposal without modification:
  C_s dT_s = [A_s (q_bar + eta) - (T_s - T_e)/R - h A_s (T_s - T_g)] dt
  C_e dT_e = [(T_s - T_e)/R + P_int] dt
  d eta    = -(eta / tau_eta) dt + sigma sqrt(2 / tau_eta) dW
"""
from __future__ import annotations

import numpy as np
from scipy.integrate import solve_ivp

from .params import ModelParams


def build_system(p: ModelParams):
    """Return (M, b, G) with M 3x3, b length 3, G length 3 (single Wiener)."""
    Cs, Ce, R, hA = p.C_s, p.C_e, p.R, p.h * p.A_s
    M = np.array([
        [-(1.0 / R + hA) / Cs, 1.0 / (R * Cs), p.A_s / Cs],
        [1.0 / (R * Ce), -1.0 / (R * Ce), 0.0],
        [0.0, 0.0, -1.0 / p.tau_eta],
    ])
    b = np.array([
        (p.A_s * p.q_bar + hA * p.T_g) / Cs,
        p.P_int / Ce,
        0.0,
    ])
    G = np.array([0.0, 0.0, p.sigma * np.sqrt(2.0 / p.tau_eta)])
    return M, b, G


def thermal_timescales(p: ModelParams) -> np.ndarray:
    """Time constants -1/lambda of the 2x2 thermal block, sorted ascending [s].

    The slowest one is tau_th, used to non-dimensionalize tau_eta.
    """
    M, _, _ = build_system(p)
    lam = np.linalg.eigvals(M[:2, :2])
    return np.sort(-1.0 / lam.real)


def tau_th(p: ModelParams) -> float:
    return float(thermal_timescales(p)[-1])


def initial_mean(p: ModelParams) -> np.ndarray:
    return np.array([p.T0, p.T0, 0.0])


def _thermal_rhs(p: ModelParams):
    M, b, _ = build_system(p)
    M2, b2 = M[:2, :2], b[:2]
    return lambda t, x: M2 @ x + b2


def deterministic(p: ModelParams, t_eval: np.ndarray) -> np.ndarray:
    """sigma = 0 solution (eta = 0): returns array (2, len(t_eval)) of T_s, T_e."""
    sol = solve_ivp(_thermal_rhs(p), (0.0, float(t_eval[-1])), [p.T0, p.T0],
                    t_eval=t_eval, rtol=1e-10, atol=1e-10, method="LSODA")
    return sol.y


def t_f_det(p: ModelParams, t_max: float | None = None) -> float:
    """Deterministic first-passage time of T_e to T_crit [s]; inf if never."""
    t_max = 10 * p.mission if t_max is None else t_max

    def hit(t, x):
        return x[1] - p.T_crit
    hit.terminal, hit.direction = True, 1
    sol = solve_ivp(_thermal_rhs(p), (0.0, t_max), [p.T0, p.T0], events=hit,
                    rtol=1e-10, atol=1e-10, method="LSODA")
    return float(sol.t_events[0][0]) if sol.t_events[0].size else np.inf
