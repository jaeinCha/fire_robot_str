"""Validation 4: weak error of E[T_e] shrinks with dt (expected order 1, kloeden1992).

The mean of a linear SDE with additive noise follows the EM recursion of the
mean ODE exactly, so the weak error is computed from that recursion, free of
Monte Carlo noise; a small MC run confirms the recursion equals the sample mean.
"""
import numpy as np

from src.analysis import em_mean, observed_order
from src.params import base_params
from src.simulate import simulate

T_CHECK = 900.0


def test_error_shrinks_with_order_about_one():
    err, slope = observed_order(base_params(), t_check=T_CHECK)
    assert np.all(np.diff(err) < 0)
    assert 0.9 < slope < 1.1


def test_mc_mean_follows_em_recursion():
    p = base_params()
    n = 20_000
    r = simulate(p, 1.0, n, np.random.default_rng(3), snap_times=[T_CHECK])
    te = r.snapshots[0, :, 1]
    assert abs(te.mean() - em_mean(p, 1.0, T_CHECK)[1]) < 3 * te.std() / np.sqrt(n)
