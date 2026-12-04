# fire_robot_str
Stochastic Thermal Response of a Robot in Fire (NERS 590 term project).

A two-node thermal model of a ground robot (shell and electronics), driven by
Ornstein-Uhlenbeck fluctuations in the incident fire heat flux. The code
estimates the distribution of the electronics temperature and the first time it
reaches its limit, by Monte Carlo (Euler-Maruyama) checked against the exact
Gaussian moment equations.

Background and equations: `proposal/proposal.tex`. Implementation spec: `CLAUDE.md`.

## Requirements

Python 3.10+, with `numpy`, `scipy`, `matplotlib`, `pytest`:

```
pip install -r requirements.txt
```

## How to run

```
python -m pytest tests          # validation tests (run these first)
python scripts/run_all.py       # full pipeline, ~1.5-3 min on a laptop
python scripts/run_all.py --quick   # smoke test with fewer paths
```

Set `PREVIEW_DIR=/some/dir` to also write PNG copies of the figures there.

## Outputs

- `figures/`: PDFs at PRL single-column width (3.4 in)
  - `fig1_paths.pdf`: sample paths, deterministic curve, mean ± 2 std, T_crit
  - `fig2_hist.pdf`: T_e histograms vs Gaussian density at 5, 15, 25 min
  - `fig3_survival.pdf`: survival curves S(t) for several tau_eta
  - `fig4_risk.pdf`: (a) 5th-percentile margin, (b) P(t_f <= 0.8 t_f_det) over sigma x tau_eta/tau_th
- `results/`
  - `tau_sweep.csv`, `tau_sweep_table.tex`: t_f statistics per tau_eta
  - `grid.csv`, `grid.npz`: sigma x tau_eta risk metrics and negative-flux fractions
  - `main_run.npz`: base-case first-passage times, snapshots, sample paths, moments
  - `run_meta.json`: the config and every parameter with its source note
  - `run_log.txt`: console output of the last run

## Layout

```
src/params.py     parameters with units and sources, numerical config
src/model.py      M, b, G of dX = (MX + b) dt + G dW; thermal time scales; sigma = 0 solution
src/simulate.py   vectorized Euler-Maruyama with first-passage detection
src/moments.py    Lyapunov ODEs for the mean and covariance
src/analysis.py   survival curves, t_f statistics, sweeps, convergence order
scripts/run_all.py
tests/            the four validation tests from CLAUDE.md, plus a parameter-source check
references.bib    every source cited in src/params.py
```

## Parameters and sources

Every parameter in `src/params.py` has a `source` note that names a key in
`references.bib`. A note that starts with `ASSUMED` means there is no source,
and it says why. A note containing `VERIFY` means the reference is right but
its page or table number still has to be checked against the full text.
