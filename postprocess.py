"""
Post-process Abaqus reaction-force / displacement histories for the
equal-mass uniform vs. graded 2D honeycomb lattice compression study.

Input : data/uniform_data.txt, data/graded_data.txt
        (Abaqus XY report: time, RF2 and U2 of the top Reference Point)
Output: figures/stress_strain_comparison.png and a metrics table on stdout

Effective (homogenised) measures:
    sigma_eff = |RF2| / (W * B)      W = 51.96 mm lattice width, B = 5.0 mm out-of-plane depth
    eps_eff   = |U2|  / H            H = 50.0 mm lattice height
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
FIGS = ROOT / "figures"

WIDTH = 51.96   # mm
DEPTH = 5.0     # mm
HEIGHT = 50.0   # mm
AREA = WIDTH * DEPTH  # mm^2

CASES = {
    "Uniform (t = 1.0 mm)": DATA / "uniform_data.txt",
    "Graded (t = 0.7 / 1.0 / 1.3 mm)": DATA / "graded_data.txt",
}


def read_abaqus_report(path):
    """Read an Abaqus XY report, keeping only rows of three numeric columns."""
    rows = []
    for line in path.read_text().splitlines():
        parts = line.split()
        if len(parts) != 3:
            continue
        try:
            rows.append([float(p) for p in parts])
        except ValueError:
            continue  # header line
    arr = np.array(rows)
    return arr[:, 0], arr[:, 1], arr[:, 2]  # time, RF2 [N], U2 [mm]


def metrics(strain, stress, eps_ref=0.10, eps_max=0.15):
    """Initial modulus, peak stress, stress at eps_ref, and energy absorbed up to eps_max."""
    i0 = np.argmax(strain > 0)                      # first non-zero increment
    e_eff = stress[i0] / strain[i0]                 # MPa (initial secant)
    peak = stress.max()                             # MPa
    s_ref = np.interp(eps_ref, strain, stress)      # MPa
    mask = strain <= eps_max + 1e-12
    w_v = np.trapezoid(stress[mask], strain[mask])  # MPa = MJ/m^3
    return e_eff, peak, s_ref, w_v


def main():
    FIGS.mkdir(exist_ok=True)
    fig, ax = plt.subplots(figsize=(6.4, 4.4), dpi=200)
    styles = [dict(color="#1f4e79", ls="-"), dict(color="#c0504d", ls="--")]

    print(f"{'Case':34s} {'E_eff [MPa]':>12s} {'Peak [MPa]':>11s} "
          f"{'s@10% [MPa]':>12s} {'W_v [MJ/m^3]':>13s}")
    results = {}
    for (label, path), style in zip(CASES.items(), styles):
        _, rf2, u2 = read_abaqus_report(path)
        stress = np.abs(rf2) / AREA
        strain = np.abs(u2) / HEIGHT
        res = metrics(strain, stress)
        results[label] = res
        print(f"{label:34s} {res[0]:12.2f} {res[1]:11.2f} {res[2]:12.2f} {res[3]:13.3f}")
        ax.plot(strain * 100, stress, lw=1.8, label=label, **style)

    (u, g) = results.values()
    print("\nChange graded vs. uniform:")
    for name, a, b in zip(["E_eff", "Peak", "Stress@10%", "W_v"], u, g):
        print(f"  {name:11s} {100 * (b - a) / a:+.1f} %")

    ax.set_xlabel("Effective strain, $\\varepsilon_{eff}$ (%)")
    ax.set_ylabel("Effective stress, $\\sigma_{eff}$ (MPa)")
    ax.set_xlim(0, 15)
    ax.set_ylim(bottom=0)
    ax.grid(alpha=0.3)
    ax.legend(frameon=False, loc="lower right")
    ax.set_title("Equal-mass honeycomb lattices under 15% compression", fontsize=10)
    fig.tight_layout()
    out = FIGS / "stress_strain_comparison.png"
    fig.savefig(out)
    print(f"\nSaved {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
