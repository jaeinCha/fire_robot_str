"""Run the full pipeline: calibration check, main run, tau sweep, sigma x tau grid.

Writes results/ (npz, csv, tex) and figures/ (PDF, PRL single-column 3.4 in).
Usage: python scripts/run_all.py [--quick]
"""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys
import time
from dataclasses import asdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.analysis import observed_order, survival, sweep_grid, sweep_tau, tf_stats  # noqa: E402
from src.model import deterministic, t_f_det, tau_th, thermal_timescales  # noqa: E402
from src.moments import moments  # noqa: E402
from src.params import BASE, CONFIG, Config, base_params, k2c  # noqa: E402
from src.simulate import simulate  # noqa: E402


RES, FIG = ROOT / "results", ROOT / "figures"

# --- figure style (light print palette; blue sequential ramp) --------------
INK, INK2, GRID = "#191919", "#666666", "#e7e7e7"
BLUE = ["#84b9f3", "#6aabf1", "#519ced", "#338ced", "#257de0", "#2370cd",
        "#1b64be", "#1757ac", "#0f4a96", "#0e3d7e"]
BLUE_SEQ = ["#ffffff", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd",
            "#1757ac", "#0e3d7e"]
CRIT = "#dc3c3d"
W = 3.4  # in, PRL single column

plt.rcParams.update({
    "font.size": 8, "axes.labelsize": 8, "xtick.labelsize": 7, "ytick.labelsize": 7,
    "legend.fontsize": 6.5, "axes.edgecolor": "#c2c2c2", "axes.labelcolor": INK,
    "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.5, "axes.spines.top": False,
    "axes.spines.right": False, "lines.linewidth": 1.2, "pdf.fonttype": 42,
    "legend.frameon": False, "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
})


def save(fig, name):
    fig.savefig(FIG / f"{name}.pdf")
    if os.environ.get("PREVIEW_DIR"):          # optional PNG previews for checking
        prev = Path(os.environ["PREVIEW_DIR"])
        prev.mkdir(parents=True, exist_ok=True)
        fig.savefig(prev / f"{name}.png", dpi=200)
    plt.close(fig)


def plot_fig4(g, sig, tgrid, th, early_frac):
    """Fig. 4: two stacked heatmaps on the shared sigma x tau_eta/tau_th grid.

    (a) 5th-percentile margin (t_f_det - t_f,5%)/t_f_det;
    (b) P(t_f <= early_frac * t_f_det).
    """
    with plt.rc_context({"axes.grid": False}):
        cmap = LinearSegmentedColormap.from_list("blue_seq", BLUE_SEQ)
        lr = np.log10(tgrid / th)
        dl, ds = np.diff(lr).mean(), np.diff(sig).mean()
        xe = np.r_[lr - dl / 2, lr[-1] + dl / 2]
        ye = np.r_[sig - ds / 2, sig[-1] + ds / 2] / 1000
        panels = [
            ("(a)", 100 * np.clip(g["margin05"], 0, None),
             r"margin $1-t_{f,5\%}/t_f^{\rm det}$ (%)"),
            ("(b)", g["P_frac"], rf"$P(t_f\leq {early_frac:g}\,t_f^{{\rm det}})$"),
        ]
        fig, axes = plt.subplots(2, 1, figsize=(W, 3.7), sharex=True)
        for ax, (tag, Z, label) in zip(axes, panels):
            im = ax.pcolormesh(xe, ye, Z, cmap=cmap, vmin=0, vmax=Z.max(),
                               shading="flat", edgecolors="white", linewidth=0.4)
            ax.set_ylabel(r"$\sigma$ (kW/m$^2$)")
            ax.text(0.02, 0.96, tag, transform=ax.transAxes, va="top", ha="left",
                    fontsize=8, color=INK, fontweight="bold")
            cb = fig.colorbar(im, ax=ax, pad=0.02)
            cb.set_label(label)
            cb.outline.set_visible(False)
        axes[-1].set_xlabel(r"$\log_{10}(\tau_\eta/\tau_{\rm th})$")
        save(fig, "fig4_risk")


def main(quick: bool = False):
    cfg = CONFIG if not quick else Config(n_paths=2000, n_paths_sweep=500)
    RES.mkdir(exist_ok=True)
    FIG.mkdir(exist_ok=True)
    rng = np.random.default_rng(cfg.seed)
    p = base_params()
    t0 = time.time()

    # ---- calibration check ------------------------------------------------
    t_det = t_f_det(p)
    taus = thermal_timescales(p)
    th = tau_th(p)
    print(f"C_s = {p.C_s:.1f} J/K; thermal time constants = "
          f"{taus[0]/60:.2f}, {taus[1]/60:.2f} min; t_f_det = {t_det/60:.2f} min")
    lo, hi = cfg.calib_window_min
    if not (lo * 60 <= t_det <= hi * 60):
        sys.exit(f"STOP: t_f_det = {t_det/60:.1f} min outside {lo}-{hi} min window")

    meta = {"config": {k: (list(v) if isinstance(v, tuple) else v)
                       for k, v in asdict(cfg).items()},
            "params": {k: {"value": v.value, "unit": v.unit, "source": v.source,
                           "assumed": v.assumed} for k, v in BASE.items()},
            "t_f_det_s": t_det, "thermal_timescales_s": taus.tolist()}
    (RES / "run_meta.json").write_text(json.dumps(meta, indent=2, default=float))

    # ---- convergence order (validation 4) -----------------------------------
    err, order = observed_order(p)
    print(f"weak order of E[T_e] at 15 min: {order:.3f}; errors (K) = {err}")

    # ---- main run at base parameters ----------------------------------------
    snap = np.array(cfg.snapshot_min) * 60
    main_r = simulate(p, cfg.dt, cfg.n_paths, rng, snap_times=snap,
                      n_sample=cfg.n_sample_paths, sample_every=cfg.sample_every)
    t_grid = main_r.sample_t
    m, S = moments(p, t_grid)
    det = deterministic(p, t_grid)
    base_stats = tf_stats(main_r.t_f, main_r.censored, t_det, cfg.dt)
    np.savez(RES / "main_run.npz", t_f=main_r.t_f, censored=main_r.censored,
             snap_times=snap, snapshots_Te=main_r.snapshots[:, :, 1],
             sample_t=t_grid, sample_paths=main_r.sample_paths,
             mean=m, cov=S, det=det, t_f_det=t_det,
             neg_flux_frac=main_r.neg_flux_frac)
    print(f"main run: {base_stats}; neg-flux fraction {main_r.neg_flux_frac:.4f}")

    # Fig. 1: sample paths, deterministic curve, mean +- 2 std, T_crit
    tm = t_grid / 60
    fig, ax = plt.subplots(figsize=(W, 2.3))
    sd = np.sqrt(S[:, 1, 1])
    ax.fill_between(tm, k2c(m[:, 1] - 2 * sd), k2c(m[:, 1] + 2 * sd),
                    color=BLUE[0], alpha=0.35, lw=0, label=r"mean $\pm 2$ std")
    for j in range(main_r.sample_paths.shape[2]):
        ax.plot(tm, k2c(main_r.sample_paths[:, 1, j]), color=INK2, lw=0.5,
                alpha=0.7, label="sample paths" if j == 0 else None)
    ax.plot(tm, k2c(m[:, 1]), color=BLUE[6], lw=1.4, label="mean (Lyapunov)")
    ax.plot(tm, k2c(det[1]), color=INK, lw=1.0, ls="--", label=r"deterministic ($\sigma=0$)")
    ax.axhline(k2c(p.T_crit), color=CRIT, lw=1.0, ls=":")
    ax.text(0.5, k2c(p.T_crit) + 1, r"$T_{\rm crit}$", color=INK, fontsize=7)
    ax.set_xlabel("time (min)")
    ax.set_ylabel(r"$T_e$ ($^\circ$C)")
    ax.set_xlim(0, p.mission / 60)
    ax.legend(loc="upper left")
    save(fig, "fig1_paths")

    # Fig. 2: T_e histograms at snapshot times + Gaussian density from moments
    ms, Ss = moments(p, snap)
    fig, axes = plt.subplots(1, len(snap), figsize=(W, 1.6), sharey=False)
    for k, ax in enumerate(axes):
        te = k2c(main_r.snapshots[k, :, 1])
        mu, s = k2c(ms[k, 1]), np.sqrt(Ss[k, 1, 1])
        x = np.linspace(mu - 4.5 * s, mu + 4.5 * s, 200)
        ax.hist(te, bins=40, range=(x[0], x[-1]), density=True, color=BLUE[1],
                edgecolor="white", linewidth=0.3)
        ax.plot(x, np.exp(-0.5 * ((x - mu) / s) ** 2) / (s * np.sqrt(2 * np.pi)),
                color=INK, lw=1.0)
        ax.set_xlabel(r"$T_e$ ($^\circ$C)")
        ax.text(0.03, 0.95, f"{snap[k]/60:.0f} min", transform=ax.transAxes,
                va="top", fontsize=7, color=INK)
        ax.set_yticks([])
        ax.grid(False)
    axes[0].set_ylabel("density")
    fig.tight_layout(w_pad=0.4)
    save(fig, "fig2_hist")

    # ---- tau sweep at base sigma --------------------------------------------
    rows = sweep_tau(p, cfg, cfg.tau_sweep, rng)
    tg = np.linspace(0, p.mission, 721)
    fig, ax = plt.subplots(figsize=(W, 2.2))
    cols = np.linspace(0, len(BLUE) - 1, len(rows)).round().astype(int)
    for row, c in zip(rows, cols):
        Sv, _ = survival(row["_t_f"], tg)
        ax.plot(tg / 60, Sv, color=BLUE[c], lw=1.1,
                label=rf"$\tau_\eta$ = {row['tau_eta_s']:g} s")
    ax.axvline(t_det / 60, color=INK, ls="--", lw=0.9)
    ax.text(t_det / 60 - 0.3, 1.04, r"$t_f^{\rm det}$", fontsize=7, color=INK, ha="right")
    ax.set_xlabel("time (min)")
    ax.set_ylabel(r"$S(t)=P(t_f>t)$")
    ax.set_xlim(0, p.mission / 60)
    ax.set_ylim(-0.02, 1.02)
    ax.legend(loc="upper right", ncol=1)
    save(fig, "fig3_survival")

    fields = ["tau_eta_s", "tau_ratio", "n", "frac_failed", "mean_min", "std_min",
              "p05_min", "p_fail_before_det", "p_fail_before_det_se", "neg_flux_frac"]
    with open(RES / "tau_sweep.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow(r)
    np.savez(RES / "tau_sweep_tf.npz", taus=np.array(cfg.tau_sweep),
             t_f=np.array([r["_t_f"] for r in rows]))
    with open(RES / "tau_sweep_table.tex", "w") as f:
        f.write("% generated by scripts/run_all.py\n")
        f.write("\\begin{tabular}{rrcccc}\n\\hline\n")
        f.write("$\\tau_\\eta$ (s) & $\\tau_\\eta/\\tau_{\\rm th}$ & mean $t_f$ (min) & "
                "std (min) & 5th pct (min) & $P(t_f\\leq t_f^{\\rm det})$\\\\\n\\hline\n")
        for r in rows:
            f.write(f"{r['tau_eta_s']:g} & {r['tau_ratio']:.2g} & {r['mean_min']:.2f} & "
                    f"{r['std_min']:.2f} & {r['p05_min']:.2f} & "
                    f"{r['p_fail_before_det']:.3f}\\\\\n")
        f.write("\\hline\n\\end{tabular}\n")
    for r in rows:
        print(f"tau={r['tau_eta_s']:>6g}s  mean={r['mean_min']:.2f}  std={r['std_min']:.2f}"
              f"  p05={r['p05_min']:.2f}  P(early)={r['p_fail_before_det']:.3f}"
              f"  neg={r['neg_flux_frac']:.4f}")

    # ---- sigma x tau grid ---------------------------------------------------
    sig = np.array(cfg.sigma_grid)
    tgrid = np.array(cfg.tau_grid)
    g = sweep_grid(p, cfg, sig, tgrid, rng)
    np.savez(RES / "grid.npz", sigma=sig, tau=tgrid, tau_ratio=tgrid / th,
             n_paths=cfg.n_paths_sweep, early_frac=cfg.early_frac, **g)
    with open(RES / "grid.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sigma_W_m2", "tau_eta_s", "tau_ratio", "P_early", "margin05",
                    f"P_le_{cfg.early_frac:g}tdet", "neg_flux_frac"])
        for i, s in enumerate(sig):
            for j, tau in enumerate(tgrid):
                w.writerow([s, tau, tau / th, g["P_early"][i, j], g["margin05"][i, j],
                            g["P_frac"][i, j], g["neg_flux"][i, j]])
    pe = g["P_early"][1:]
    print(f"P(t_f <= t_f_det) over sigma>0 grid: min {pe.min():.3f}, max {pe.max():.3f}, "
          f"mean {pe.mean():.3f}  (continuous-time bound >= 1/2; discrete detection and MC noise give +-0.02)")
    print(f"neg-flux fraction over grid: max {g['neg_flux'].max():.4f}")

    plot_fig4(g, sig, tgrid, th, cfg.early_frac)

    print(f"done in {time.time() - t0:.0f} s")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="few paths, for smoke tests")
    main(ap.parse_args().quick)
