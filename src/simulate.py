"""Vectorized Euler-Maruyama simulation with first-passage detection.

Full path arrays are never stored (10^4 paths x 1.8x10^4 steps ~ 1.4 GB);
only first-passage times, a few sample paths, and T_e snapshots are kept.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .model import build_system
from .params import ModelParams


@dataclass
class SimResult:
    t_f: np.ndarray            # first-passage times [s]; np.inf if censored
    censored: np.ndarray       # bool, True if never crossed before mission end
    snap_times: np.ndarray     # [s]
    snapshots: np.ndarray      # (n_snap, n_paths, 3) full state at snap_times
    sample_t: np.ndarray       # [s]
    sample_paths: np.ndarray   # (n_sample_t, 3, n_sample) state of a few paths
    neg_flux_frac: float       # fraction of (step, path) pairs with q_bar + eta < 0
    dt: float
    n_paths: int


def simulate(p: ModelParams, dt: float, n_paths: int, rng: np.random.Generator,
             t_end: float | None = None, snap_times=(), n_sample: int = 0,
             sample_every: int = 1, eta0: str = "stationary") -> SimResult:
    """Euler-Maruyama for dX = (MX + b) dt + G dW, all paths at once.

    eta0="stationary" draws eta(0) ~ N(0, sigma^2); "zero" sets eta(0) = 0.
    """
    t_end = p.mission if t_end is None else t_end
    n_steps = int(round(t_end / dt))
    M, b, G = build_system(p)
    g = G[2]

    X = np.empty((3, n_paths))
    X[0] = p.T0
    X[1] = p.T0
    X[2] = rng.standard_normal(n_paths) * p.sigma if eta0 == "stationary" else 0.0

    snap_steps = {int(round(ts / dt)): i for i, ts in enumerate(snap_times)}
    snapshots = np.empty((len(snap_times), n_paths, 3))
    sample_idx = list(range(0, n_steps + 1, sample_every))
    sample_paths = np.empty((len(sample_idx), 3, n_sample))
    si = 0

    t_f = np.full(n_paths, np.inf)
    alive = np.ones(n_paths, dtype=bool)
    neg = 0
    sqdt = np.sqrt(dt)
    A = np.eye(3) + M * dt          # X_{n+1} = A X_n + b dt + G dW
    bdt = (b * dt)[:, None]

    last_record = max(list(snap_steps) + ([n_steps] if n_sample else [0]))
    for n in range(n_steps + 1):
        if not alive.any() and n > last_record:
            n_steps = n                 # every path has failed; nothing left to record
            break
        if n in snap_steps:
            snapshots[snap_steps[n]] = X.T
        if n_sample and n % sample_every == 0:
            sample_paths[si] = X[:, :n_sample]
            si += 1
        if n == n_steps:
            break
        neg += np.count_nonzero(X[2] < -p.q_bar)
        dW = rng.standard_normal(n_paths) * sqdt
        X = A @ X + bdt
        X[2] += g * dW
        crossed = alive & (X[1] >= p.T_crit)
        if crossed.any():
            t_f[crossed] = (n + 1) * dt
            alive &= ~crossed

    return SimResult(
        t_f=t_f, censored=alive.copy(), snap_times=np.asarray(snap_times, float),
        snapshots=snapshots, sample_t=np.asarray(sample_idx) * dt,
        sample_paths=sample_paths, neg_flux_frac=neg / (n_steps * n_paths),
        dt=dt, n_paths=n_paths)


def simulate_ou(sigma: float, tau: float, dt: float, n_steps: int, n_paths: int,
                rng: np.random.Generator) -> np.ndarray:
    """EM for the eta equation alone, stationary start; returns (n_steps+1, n_paths)."""
    out = np.empty((n_steps + 1, n_paths))
    eta = rng.standard_normal(n_paths) * sigma
    a, g = 1.0 - dt / tau, sigma * np.sqrt(2.0 / tau) * np.sqrt(dt)
    out[0] = eta
    for n in range(n_steps):
        eta = a * eta + g * rng.standard_normal(n_paths)
        out[n + 1] = eta
    return out
