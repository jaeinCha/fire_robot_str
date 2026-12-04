"""Validation 3: the simulated OU noise has the right mean, variance, autocorrelation.

EM on the OU equation has discrete stationary variance sigma^2 / (1 - dt/(2 tau))
(an AR(1) identity), which is +5.3 % at tau = 1 s, dt = 0.1 s. The check uses
that value; at tau = 30 s it is within 0.2 % of sigma^2.
"""
import numpy as np
import pytest

from src.simulate import simulate_ou

SIGMA, DT = 1400.0, 0.1


@pytest.mark.parametrize("tau", [1.0, 30.0])
def test_ou_statistics(tau):
    rng = np.random.default_rng(2)
    n_steps = int(10 * tau / DT)
    eta = simulate_ou(SIGMA, tau, DT, n_steps, 4000, rng)
    var_em = SIGMA ** 2 / (1.0 - DT / (2 * tau))
    x = eta[-1]
    assert abs(x.mean()) < 3 * np.sqrt(var_em / x.size)
    assert abs(x.var() / var_em - 1.0) < 3 * np.sqrt(2.0 / x.size)
    if tau == 30.0:
        assert abs(x.var() / SIGMA ** 2 - 1.0) < 0.05
    for lag_tau in (0.5, 1.0, 2.0):
        lag = int(round(lag_tau * tau / DT))
        rho = np.mean(eta[0] * eta[lag]) / np.mean(eta[0] ** 2)
        assert abs(rho - np.exp(-lag_tau)) < 0.05, (lag_tau, rho)
