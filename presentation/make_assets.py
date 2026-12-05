"""Render slide assets: figure PNGs from figures/*.pdf and equation images.

Run from the repo root or this folder: python presentation/make_assets.py
Requires pdftoppm (poppler-utils) and matplotlib.
"""
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "presentation" / "assets"
OUT.mkdir(parents=True, exist_ok=True)

for name in ("fig1_paths", "fig3_survival", "fig4_risk"):
    subprocess.run(["pdftoppm", "-r", "450", "-png", "-singlefile",
                    str(ROOT / "figures" / f"{name}.pdf"), str(OUT / name)], check=True)

EQS = {
    "eq_model": [
        r"$C_s\,dT_s=\left[A_s(\bar q+\eta)-\dfrac{T_s-T_e}{R}-hA_s(T_s-T_g)\right]dt$",
        r"$C_e\,dT_e=\left[\dfrac{T_s-T_e}{R}+P_{\rm int}\right]dt$",
        r"$d\eta=-\dfrac{\eta}{\tau_\eta}\,dt+\sigma\sqrt{2/\tau_\eta}\;dW_t$",
    ],
}
plt.rcParams.update({"mathtext.fontset": "cm"})
for name, lines in EQS.items():
    fig = plt.figure(figsize=(6.4, 0.62 * len(lines)))
    for i, line in enumerate(lines):
        fig.text(0.0, 1 - (i + 0.5) / len(lines), line, fontsize=17, va="center",
                 color="#1F2328")
    fig.savefig(OUT / f"{name}.png", dpi=300, transparent=True, bbox_inches="tight",
                pad_inches=0.03)
    plt.close(fig)

print("assets written to", OUT)
