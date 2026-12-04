"""All model parameters and numerical settings, with units and sources.

Every value is a `Param` with a `source` note pointing to a key in
`references.bib` (plus page/table where verified). Values without an academic
source are flagged `assumed=True`, and the note says why. Values whose source
exists but whose exact page/table has not yet been checked against the full
text carry the tag "VERIFY" in the note.

Units are SI internally (K, s, W, m). Temperatures are stored in kelvin.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np

KELVIN = 273.15


@dataclass(frozen=True)
class Param:
    value: float
    unit: str
    source: str
    assumed: bool = False


def c2k(t_c: float) -> float:
    return t_c + KELVIN


def k2c(t_k):
    return np.asarray(t_k) - KELVIN


# ---------------------------------------------------------------------------
# Geometry of the robot body (generic small ground robot)
# ---------------------------------------------------------------------------
BOX_DIMS = Param((0.5, 0.4, 0.25), "m",
                 "ASSUMED: generic small ground robot, aluminum box", assumed=True)
WALL_THICKNESS = Param(3e-3, "m", "ASSUMED: typical sheet-aluminum wall", assumed=True)
RHO_AL = Param(2700.0, "kg/m^3",
               "bergman2011 Table A.1 (p. 983): pure aluminum at 300 K, 2702 kg/m^3; "
               "rounded")
CP_AL = Param(900.0, "J/(kg K)",
              "bergman2011 Table A.1 (p. 983): pure aluminum at 300 K, 903 J/(kg K); "
              "rounded")


def shell_heat_capacity(dims=BOX_DIMS.value, wall=WALL_THICKNESS.value,
                        rho=RHO_AL.value, cp=CP_AL.value) -> float:
    """C_s = (box surface area * wall thickness) * rho * c_p  [J/K]."""
    a, b, c = dims
    area = 2.0 * (a * b + a * c + b * c)
    return area * wall * rho * cp


# ---------------------------------------------------------------------------
# Base-case model parameters
# ---------------------------------------------------------------------------
BASE: dict[str, Param] = {
    "q_bar": Param(2400.0, "W/m^2",
                   "willi2016 Table 4 (p. 1681), Exercise 1: 2.4 +- 1.4 kW/m^2, max "
                   "11.1 kW/m^2; the second most severe exercise by average flux (Exercise 2: "
                   "2.5 +- 1.7). Exercise 1 = 4 repeats of ~11 min (Table 3, p. 1678)"),
    "sigma": Param(1400.0, "W/m^2",
                   "willi2016 Table 4 (p. 1681), Exercise 1: std 1.4 kW/m^2. The paper "
                   "does not define it; most likely the spread of all samples pooled over "
                   "the 4 repeats, so it mixes fluctuation in time with run-to-run variation"),
    "tau_eta": Param(30.0, "s",
                     "ASSUMED: no measured correlation time of incident heat flux. Order of "
                     "magnitude from willi2016 p. 1683: Class III episodes in Exercise 2 lasted "
                     "3-65 s, longest continuous >= Class III exposure in any exercise 2 min "
                     "55 s (exposures last 9-15 min, Table 3). Fig. 9 data are 5 s moving "
                     "averages. Swept 1-3600 s; fast end motivated by pool-fire puffing, "
                     "f = 1.5 D^-1/2 Hz with D in m (cetegen1993 Fig. 1, p. 158), ~1.5 Hz "
                     "at D = 1 m; values above ~15 min exceed the exercise length",
                     assumed=True),
    "T_g": Param(c2k(150.0), "K",
                 "willi2016: severe exposures had ambient temperatures generally between "
                 "150 and 200 C (abstract p. 1667; Sec. 4.1 p. 1680; conclusions p. 1693); "
                 "lower bound used"),
    "T_crit": Param(c2k(52.0), "K",
                    "bandhauer2011 Table I (p. R1): FreedomCAR operation temperature range "
                    "-30 to 52 C (their ref. 5 = freedomcar2003). A DOE design goal for "
                    "HEV battery packs, used here as the maximum operating temperature; "
                    "survival range in the same table is -46 to 66 C"),
    "T0": Param(c2k(25.0), "K", "ASSUMED: room-temperature start", assumed=True),
    "A_s": Param(0.4, "m^2",
                 "ASSUMED: about half of the 0.85 m^2 box surface faces the fire",
                 assumed=True),
    "C_s": Param(shell_heat_capacity(), "J/K",
                 "computed: shell area x wall x rho_Al x cp_Al (bergman2011)"),
    "C_e": Param(5000.0, "J/K",
                 "ASSUMED: ~5 kg electronics+battery at ~1000 J/(kg K); Li-ion layer "
                 "c_p spans 385-1978 J/(kg K) in bandhauer2011 Table XVI (p. R17)",
                 assumed=True),
    "R": Param(0.5, "K/W",
               "ASSUMED: shell-to-electronics resistance; calibration knob, unchanged "
               "(t_f_det = 12.4 min with T_crit = 52 C, inside the 5-30 min target window)", assumed=True),
    "h": Param(15.0, "W/(m^2 K)",
               "ASSUMED within bergman2011 Table 1.1 (p. 8) range for free convection "
               "of gases, 2-25 W/(m^2 K)", assumed=True),
    "P_int": Param(50.0, "W", "ASSUMED: internal electronics power", assumed=True),
    "mission": Param(1800.0, "s",
                     "ASSUMED: twice the 15 min Thermal Class II limit, donnelly2006 "
                     "Table 12 (p. 17): Class II = 15 min, 160 C, 2 kW/m^2",
                     assumed=True),
}


@dataclass(frozen=True)
class ModelParams:
    """Plain-float view of the parameters used by the model code."""
    q_bar: float
    sigma: float
    tau_eta: float
    T_g: float
    T_crit: float
    T0: float
    A_s: float
    C_s: float
    C_e: float
    R: float
    h: float
    P_int: float
    mission: float

    def with_(self, **kw) -> "ModelParams":
        return replace(self, **kw)


def base_params() -> ModelParams:
    return ModelParams(**{k: v.value for k, v in BASE.items()})


# ---------------------------------------------------------------------------
# Numerical configuration (single place for every setting)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class Config:
    dt: float = 0.1                    # s; EM step, << smallest tau_eta (1 s)
    n_paths: int = 10_000              # main results
    n_paths_sweep: int = 4_000         # heatmap grid
    seed: int = 590
    n_sample_paths: int = 8            # stored for Fig. 1
    sample_every: int = 50             # store sample paths every 5 s
    snapshot_min: tuple = (5.0, 15.0, 25.0)       # T_e histograms (Fig. 2)
    tau_sweep: tuple = (1.0, 10.0, 30.0, 100.0, 300.0, 1000.0, 3600.0)  # s
    sigma_grid: tuple = tuple(np.linspace(0.0, 2000.0, 9))              # W/m^2
    tau_grid: tuple = tuple(np.logspace(0.0, np.log10(3600.0), 10))     # s
    calib_window_min: tuple = (5.0, 30.0)
    # ASSUMED: "failing at least 20 % earlier than predicted" (Fig. 4b candidate);
    # no source, an operator-chosen margin
    early_frac: float = 0.8


CONFIG = Config()
