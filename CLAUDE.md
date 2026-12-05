# CLAUDE.md: Stochastic Thermal Response of a Robot in Fire

Implementation spec for the NERS 590 term project. The background and math are in `proposal/proposal.tex`. This file adds the concrete decisions needed to build it.

**Deadline: term paper due December 11, 2026 (4 pages, PRL style, figures count toward the limit).** Build the core pipeline and figures first. Anything under "Out of scope" waits until the core is done.

## Rules for Claude

- Do not change the model equations (Eqs. 1 to 4 in the proposal) without asking me.
- Never invent a source. Every parameter lives in `src/params.py` with a `source` note. If a value is assumed, the note says `ASSUMED` and why.
- Keep everything reproducible: fixed random seed, all settings in one config, results saved to disk.
- Use SI units internally. Report temperatures in °C and times in minutes in figures and tables.
- Ask before adding dependencies beyond the list below.

## Environment

- Python 3.10+, `numpy`, `scipy`, `matplotlib`, `pytest`
- Target runtime for the full pipeline: a few minutes on a laptop

## Repo layout

```
fire_robot_str/
  CLAUDE.md
  proposal/proposal.tex
  references.bib       # bibliography for every cited value
  src/
    params.py          # all parameters with units and sources
    model.py           # builds M, b, G for dX = (MX + b) dt + G dW
    simulate.py        # vectorized Euler-Maruyama, first-passage detection
    moments.py         # Lyapunov ODEs for mean and covariance
    analysis.py        # survival curves, t_f statistics, sweeps
  scripts/
    run_all.py         # runs everything, writes results/ and figures/
  tests/
  results/             # .npz or .csv outputs
  figures/             # .pdf figures for the paper
  requirements.txt
```

## Model (from the proposal)

State X = (T_s, T_e, eta).

```
C_s dT_s = [ A_s (q_bar + eta) - (T_s - T_e)/R - h A_s (T_s - T_g) ] dt
C_e dT_e = [ (T_s - T_e)/R + P_int ] dt
d eta    = -(eta / tau_eta) dt + sigma * sqrt(2 / tau_eta) dW
```

Linear Itô SDE with additive noise. Noise enters only the eta row of G.

Known limitation to report, not fix: the OU flux q_bar + eta can go negative, which is not physical for incident heat flux. Log the fraction of time steps where this happens for each setting.

## Parameters

Base case is a live-fire training environment. Values marked ASSUMED are placeholders that I (Jaein) still need to confirm or replace before the paper.

| Symbol | Value | Unit | Source |
|---|---|---|---|
| q_bar | 2400 | W/m² | Willi, Horn, Madrzykowski, Fire Technology 52, 1667 (2016), Table 4 (p. 1681): Exercise 1 average heat flux 2.4 kW/m² |
| sigma | 1400 | W/m² | Same table and exercise: standard deviation 1.4 kW/m² (pooled over 4 repeats; not defined in the paper) |
| tau_eta | sweep 1 to 3600, base 30 | s | ASSUMED. No measured correlation time, which is why it is swept. Order of magnitude: Willi et al. (2016) p. 1683 report Class III episodes of 3 to 65 s and a longest continuous ≥ Class III exposure of 2 min 55 s |
| T_g | 150 | °C | Willi et al. (2016), Sec. 4.1 (p. 1680): severe exposures 150 to 200 °C |
| T_crit | 52 | °C | Bandhauer, Garimella, Fuller, J. Electrochem. Soc. 158, R1 (2011), Table I: FreedomCAR operating range −30 to 52 °C (a DOE design goal for HEV packs, their ref. [5]). Survival range in the same table: −46 to 66 °C |
| T_s(0), T_e(0) | 25 | °C | ASSUMED room-temperature start |
| eta(0) | drawn from N(0, sigma²) | W/m² | Stationary start for the OU process |
| Robot body | 0.5 × 0.4 × 0.25 m aluminum box, 3 mm wall | | ASSUMED generic small ground robot |
| A_s | 0.4 | m² | ASSUMED, about half the box surface faces the fire |
| C_s | shell mass × c_p (about 6220) | J/K | Pure aluminum at 300 K: density 2702 kg/m³ and c_p 903 J/(kg K), Bergman et al., Fundamentals of Heat and Mass Transfer, 7th ed., Table A.1 (p. 983). Compute in code from the geometry |
| C_e | 5000 | J/K | ASSUMED, about 5 kg of electronics and battery at about 1000 J/(kg K) |
| R | 0.5 | K/W | ASSUMED. Calibration knob (see below) |
| h | 15 | W/(m² K) | ASSUMED, typical order for natural/mixed convection |
| P_int | 50 | W | ASSUMED internal electronics power |
| Mission length | 30 | min | ASSUMED, twice the NIST Thermal Class II time limit |

Reference for the time scale: NIST Technical Note 1474 (Donnelly et al., 2006) defines Thermal Class II as up to 15 min at up to 160 °C and 2 kW/m².

**Calibration check.** With sigma = 0, report the deterministic failure time t_f_det. With T_crit = 52 °C the code gives 12.4 min (14.8 min with the earlier 60 °C), and the thermal time constants are about 12 min and 61 min. If the code gives something far outside 5 to 30 min, stop and tell me before tuning anything. R is the intended knob, and any change to it must be noted in `params.py`.

**Dimensionless group.** Compute the thermal time constants from the eigenvalues of the 2×2 thermal block of M. Call the slowest one tau_th. Plot sweep results against tau_eta / tau_th.

## Numerics

- Euler-Maruyama, vectorized over paths with NumPy
- dt = 0.1 s base (must stay well below the smallest tau_eta in the sweep; raise the smallest tau_eta or lower dt if needed)
- N = 10,000 paths for main results, fewer for the sweep if runtime is an issue
- Fixed seed, for example `np.random.default_rng(590)`
- **Memory:** do not store full path arrays (10,000 paths × 18,000 steps is about 1.4 GB). Store only first-passage times, a few sample paths for plotting, and T_e snapshots at chosen times.
- First passage: t_f is the first step where T_e >= T_crit. Paths that never cross by the end of the mission are censored at the mission length and counted as survivors.
- Moments: integrate dm/dt = Mm + b and dΣ/dt = MΣ + ΣMᵀ + GGᵀ with `scipy.integrate.solve_ivp`.

## Validation tests (must pass before running sweeps)

1. **Deterministic limit:** with sigma = 0, the EM trajectory matches `solve_ivp` on the same ODE, and t_f matches t_f_det.
2. **Moments:** Monte Carlo mean and variance of T_e match the Lyapunov solution within 3 standard errors at several times.
3. **OU check:** simulated eta has mean about 0, variance about sigma², and autocorrelation about exp(-lag / tau_eta).
4. **Convergence:** for dt in {1, 0.5, 0.1, 0.05} s, the error in mean T_e at a fixed time shrinks as dt shrinks. Report the observed order.

## Outputs for the paper

Figures as PDF at PRL single-column width (3.4 in), readable fonts, no titles inside the figure.

1. **Fig. 1:** a few sample paths of T_e, the deterministic curve, the Lyapunov mean ± 2 std band, and a T_crit line.
2. **Fig. 2:** histograms of T_e at 3 times overlaid with the Gaussian density from the moment ODEs.
3. **Fig. 3:** survival curves S(t) = P(t_f > t) for several tau_eta at base sigma, with t_f_det marked.
4. **Fig. 4** (`fig4_risk.pdf`): two stacked heatmaps over sigma (0 to 2000 W/m²) and tau_eta / tau_th (log scale). (a) the 5th-percentile margin 1 - t_f,5% / t_f_det; (b) P(t_f <= 0.8 t_f_det), where the 0.8 is ASSUMED (`Config.early_frac`). The original P(t_f <= t_f_det) map was dropped: since E[T_e] equals the deterministic curve exactly (linear model, zero-mean noise), it is >= 1/2 for every sigma > 0 (simulated 0.48 to 0.52). Report that in the text; the values stay in `results/grid.csv`.

Table: for each tau_eta in the base sweep, report the mean, std, and 5th percentile of t_f, plus the fraction of paths that fail before t_f_det.

## Out of scope unless the core is finished early

- Radiation term (T_s^4), which makes the model nonlinear
- Solving the backward Kolmogorov or Fokker-Planck PDE numerically for the first-passage time
- Any change to the noise model (for example a log-normal flux to avoid negative values)
