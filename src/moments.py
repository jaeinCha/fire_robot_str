"""Exact Gaussian moments of the linear SDE (Gardiner 2009; Risken 1989).

  dm/dt     = M m + b
  dSigma/dt = M Sigma + Sigma M^T + G G^T
with m(0) = (T0, T0, 0) and Sigma(0) = diag(0, 0, sigma^2) (stationary eta).
"""
from __future__ import annotations

import numpy as np
from scipy.integrate import solve_ivp

from .model import build_system, initial_mean
from .params import ModelParams


def moments(p: ModelParams, t_eval: np.ndarray, eta0: str = "stationary"):
    """Return (m, S): m shape (len(t), 3), S shape (len(t), 3, 3)."""
    M, b, G = build_system(p)
    GG = np.outer(G, G)
    S0 = np.zeros((3, 3))
    if eta0 == "stationary":
        S0[2, 2] = p.sigma ** 2

    def rhs(t, y):
        m, S = y[:3], y[3:].reshape(3, 3)
        return np.concatenate([M @ m + b, (M @ S + S @ M.T + GG).ravel()])

    y0 = np.concatenate([initial_mean(p), S0.ravel()])
    t_eval = np.asarray(t_eval, float)
    sol = solve_ivp(rhs, (0.0, float(t_eval[-1])), y0, t_eval=t_eval,
                    rtol=1e-9, atol=1e-9, method="LSODA")
    m = sol.y[:3].T
    S = sol.y[3:].T.reshape(-1, 3, 3)
    return m, S


def te_mean_std(p: ModelParams, t_eval: np.ndarray):
    m, S = moments(p, t_eval)
    return m[:, 1], np.sqrt(np.maximum(S[:, 1, 1], 0.0))
