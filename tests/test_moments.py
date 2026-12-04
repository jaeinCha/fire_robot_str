"""Validation 2: Monte Carlo mean/variance of T_e match the Lyapunov ODEs."""
import numpy as np

from src.moments import moments
from src.params import CONFIG, base_params
from src.simulate import simulate


def test_mc_moments_within_3se():
    p = base_params().with_(tau_eta=300.0)     # long tau -> large, testable variance
    times = np.array([5.0, 15.0, 25.0]) * 60
    n = 10_000
    r = simulate(p, CONFIG.dt, n, np.random.default_rng(1), snap_times=times)
    m, S = moments(p, times)
    for k in range(len(times)):
        te = r.snapshots[k, :, 1]
        mean, var = te.mean(), te.var(ddof=1)
        se_mean = np.sqrt(var / n)
        se_var = var * np.sqrt(2.0 / (n - 1))   # Gaussian sample-variance SE
        assert abs(mean - m[k, 1]) < 3 * se_mean, (k, mean, m[k, 1])
        assert abs(var - S[k, 1, 1]) < 3 * se_var, (k, var, S[k, 1, 1])
