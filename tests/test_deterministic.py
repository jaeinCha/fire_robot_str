"""Validation 1: sigma = 0 limit reproduces the deterministic ODE."""
import numpy as np

from src.model import deterministic, t_f_det
from src.params import CONFIG, base_params
from src.simulate import simulate


def test_em_matches_solve_ivp_and_tf_det():
    p = base_params().with_(sigma=0.0)
    r = simulate(p, CONFIG.dt, 4, np.random.default_rng(0), n_sample=1,
                 sample_every=100)
    ref = deterministic(p, r.sample_t)
    em_te = r.sample_paths[:, 1, 0]
    # EM global error is O(dt); dt/tau_fast ~ 1.4e-4, so sub-0.05 K agreement
    assert np.max(np.abs(em_te - ref[1])) < 0.05
    t_det = t_f_det(p)
    assert 5 * 60 <= t_det <= 30 * 60, "calibration window violated"
    assert np.all(np.abs(r.t_f - t_det) <= 2 * CONFIG.dt)
