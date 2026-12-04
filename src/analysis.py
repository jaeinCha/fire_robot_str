"""Survival curves, first-passage statistics, and parameter sweeps."""
from __future__ import annotations

import numpy as np

from .model import t_f_det, tau_th
from .params import Config, ModelParams
from .simulate import simulate


def survival(t_f: np.ndarray, t_grid: np.ndarray):
    """Empirical S(t) = P(t_f > t) with binomial standard error.

    All censoring happens at the mission end, so the Kaplan-Meier estimator
    (kaplan1958) reduces to this empirical fraction for t <= mission.
    """
    n = t_f.size
    S = (t_f[None, :] > t_grid[:, None]).mean(axis=1)
    se = np.sqrt(S * (1.0 - S) / n)
    return S, se


def tf_stats(t_f: np.ndarray, censored: np.ndarray, t_det: float, dt: float) -> dict:
    """Mean/std/5th percentile over failed paths, plus failure fractions.

    P(t_f <= t_det) uses a +dt/2 tolerance so the sigma = 0 case is not
    decided by the step grid rounding.
    """
    failed = t_f[~censored]
    n = t_f.size
    p_early = np.mean(t_f <= t_det + 0.5 * dt)
    return {
        "n": n,
        "frac_failed": failed.size / n,
        "mean_min": failed.mean() / 60 if failed.size else np.nan,
        "std_min": failed.std(ddof=1) / 60 if failed.size > 1 else np.nan,
        "p05_min": np.percentile(t_f, 5) / 60 if np.isfinite(np.percentile(t_f, 5)) else np.nan,
        "p_fail_before_det": p_early,
        "p_fail_before_det_se": np.sqrt(p_early * (1 - p_early) / n),
    }


def sweep_tau(p: ModelParams, cfg: Config, taus, rng: np.random.Generator,
              n_paths: int | None = None) -> list[dict]:
    n_paths = cfg.n_paths if n_paths is None else n_paths
    t_det = t_f_det(p)
    th = tau_th(p)
    rows = []
    for tau in taus:
        q = p.with_(tau_eta=float(tau))
        r = simulate(q, cfg.dt, n_paths, rng)
        row = {"tau_eta_s": float(tau), "tau_ratio": float(tau) / th}
        row.update(tf_stats(r.t_f, r.censored, t_det, cfg.dt))
        row["neg_flux_frac"] = r.neg_flux_frac
        row["_t_f"] = r.t_f
        rows.append(row)
    return rows


def sweep_grid(p: ModelParams, cfg: Config, sigmas, taus, rng: np.random.Generator,
               n_paths: int | None = None):
    """Risk metrics on a sigma x tau grid. Returns a dict of (n_sigma, n_tau) arrays:

    P_early  : P(t_f <= t_f_det); NaN at sigma = 0, where it is degenerate (EM's
               crossing lands 1-2 steps after the exact t_f_det). For sigma > 0 it is
               >= 1/2 by symmetry, since E[T_e] equals the deterministic curve.
    margin05 : (t_f_det - t_f,5%) / t_f_det, fractional pull-back time for 95 %
               confidence of no failure.
    P_frac   : P(t_f <= frac * t_f_det), with frac = cfg.early_frac (assumed margin).
    neg_flux : fraction of steps with q_bar + eta < 0.
    """
    n_paths = cfg.n_paths_sweep if n_paths is None else n_paths
    t_det = t_f_det(p)
    shape = (len(sigmas), len(taus))
    out = {k: np.empty(shape) for k in ("P_early", "margin05", "P_frac", "neg_flux")}
    for i, s in enumerate(sigmas):
        for j, tau in enumerate(taus):
            q = p.with_(sigma=float(s), tau_eta=float(tau))
            r = simulate(q, cfg.dt, n_paths, rng)
            out["P_early"][i, j] = (np.mean(r.t_f <= t_det + 0.5 * cfg.dt)
                                    if s > 0 else np.nan)
            out["margin05"][i, j] = (t_det - np.percentile(r.t_f, 5)) / t_det
            out["P_frac"][i, j] = np.mean(r.t_f <= cfg.early_frac * t_det)
            out["neg_flux"][i, j] = r.neg_flux_frac
    return out


def em_mean(p: ModelParams, dt: float, t: float) -> np.ndarray:
    """E[X_n] under Euler-Maruyama. For a linear SDE with additive noise the mean
    obeys the EM recursion of the mean ODE exactly, so this is MC-noise free."""
    from .model import build_system, initial_mean
    M, b, _ = build_system(p)
    m = initial_mean(p)
    for _ in range(int(round(t / dt))):
        m = m + (M @ m + b) * dt
    return m


def observed_order(p: ModelParams, dts=(1.0, 0.5, 0.1, 0.05), t_check: float = 900.0):
    """Weak error |E_EM[T_e] - m_Te| at t_check for each dt, and fitted log-log slope."""
    from .moments import moments
    exact = moments(p, np.array([t_check]))[0][0, 1]
    err = np.array([abs(em_mean(p, dt, t_check)[1] - exact) for dt in dts])
    slope = np.polyfit(np.log(dts), np.log(err), 1)[0]
    return err, slope
