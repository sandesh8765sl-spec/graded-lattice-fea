"""
Post-process Abaqus reaction-force / displacement histories for the
equal-mass uniform vs. graded 2D honeycomb lattice compression study.

Inputs  (Abaqus XY reports: time, RF2 and U2 of the top Reference Point)
    data/uniform_data.txt      uniform 1.0 mm, n = 4 B21 elements/strut
    data/graded_data.txt       graded 0.7 / 1.0 / 1.3 mm (bottom to top)
    data/graded_rev_data.txt   reversed 1.3 / 1.0 / 0.7 mm (bottom to top)
    data/mesh_n{2,8,16}.txt    uniform lattice with n = 2, 8, 16 elements/strut

Outputs
    figures/stress_strain_comparison.png   three equal-mass curves
    figures/mesh_convergence.png           mesh convergence study (uniform)
    metrics tables on stdout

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
AREA = WIDTH * DEPTH  # mm^2 (259.8)

CASES = {
    "Uniform (1.0 mm)": "uniform_data.txt",
    "Graded (0.7 / 1.0 / 1.3 mm)": "graded_data.txt",
    "Graded reversed (1.3 / 1.0 / 0.7 mm)": "graded_rev_data.txt",
}

MESH = {2: "mesh_n2.txt", 4: "uniform_data.txt", 8: "mesh_n8.txt", 16: "mesh_n16.txt"}

METRIC_NAMES = ["E_eff", "Peak", "Stress@10%", "W_v"]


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


def load_curve(filename):
    """Return effective strain [-] and effective stress [MPa] for one data file."""
    _, rf2, u2 = read_abaqus_report(DATA / filename)
    return np.abs(u2) / HEIGHT, np.abs(rf2) / AREA


def metrics(strain, stress, eps_ref=0.10, eps_max=0.15):
    """Initial modulus, peak stress, stress at eps_ref, and energy absorbed up to eps_max."""
    i0 = np.argmax(strain > 0)                      # first non-zero increment
    e_eff = stress[i0] / strain[i0]                 # MPa (initial secant)
    peak = stress.max()                             # MPa
    s_ref = np.interp(eps_ref, strain, stress)      # MPa
    mask = strain <= eps_max + 1e-12
    w_v = np.trapezoid(stress[mask], strain[mask])  # MPa = MJ/m^3
    return np.array([e_eff, peak, s_ref, w_v])


def print_table(rows):
    print(f"{'Case':38s} {'E_eff [MPa]':>12s} {'Peak [MPa]':>11s} "
          f"{'s@10% [MPa]':>12s} {'W_v [MJ/m^3]':>13s}")
    for label, m in rows.items():
        print(f"{label:38s} {m[0]:12.2f} {m[1]:11.2f} {m[2]:12.2f} {m[3]:13.3f}")


def equal_mass_comparison():
    """Plot the three equal-mass lattices and check the reversed gradient."""
    fig, ax = plt.subplots(figsize=(6.4, 4.4), dpi=200)
    styles = [dict(color="#1f4e79", ls="-", lw=1.8),
              dict(color="#c0504d", ls="-", lw=2.6),
              dict(color="#f2b134", ls="--", lw=1.4)]

    results = {}
    for (label, filename), style in zip(CASES.items(), styles):
        strain, stress = load_curve(filename)
        results[label] = metrics(strain, stress)
        ax.plot(strain * 100, stress, label=label, **style)

    print_table(results)
    uniform, graded, reversed_ = results.values()

    print("\nGraded vs. uniform:")
    for name, a, b in zip(METRIC_NAMES, uniform, graded):
        print(f"  {name:11s} {100 * (b - a) / a:+.1f} %")

    print("\nReversed vs. graded (verification):")
    for name, a, b in zip(METRIC_NAMES, graded, reversed_):
        print(f"  {name:11s} {100 * (b - a) / a:+.4f} %")

    ax.set_xlabel("Effective strain, $\\varepsilon_{eff}$ (%)")
    ax.set_ylabel("Effective stress, $\\sigma_{eff}$ (MPa)")
    ax.set_xlim(0, 15)
    ax.set_ylim(bottom=0)
    ax.grid(alpha=0.3)
    ax.legend(frameon=False, loc="lower right", fontsize=8)
    ax.set_title("Equal-mass honeycomb lattices under 15% compression", fontsize=10)
    fig.tight_layout()
    fig.savefig(FIGS / "stress_strain_comparison.png")
    plt.close(fig)


def mesh_convergence():
    """Two-panel mesh study: curves for each n, and metrics normalised by n = 16."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2), dpi=200)
    colors = plt.cm.viridis(np.linspace(0.0, 0.85, len(MESH)))

    results = {}
    for (n, filename), color in zip(MESH.items(), colors):
        strain, stress = load_curve(filename)
        results[n] = metrics(strain, stress)
        ax1.plot(strain * 100, stress, color=color, lw=1.6, label=f"n = {n}")

    print("\nMesh convergence (uniform lattice, B21 elements per strut):")
    print_table({f"n = {n}": m for n, m in results.items()})

    ns = np.array(list(results))
    ref = results[ns.max()]
    print("\nChange relative to n = 16:")
    for n, m in results.items():
        diffs = "  ".join(f"{name} {100 * (v / r - 1):+6.2f} %"
                          for name, v, r in zip(METRIC_NAMES, m, ref))
        print(f"  n = {n:<3d} {diffs}")

    for idx, label, marker in [(0, "$E_{eff}$", "o"),
                               (2, "$\\sigma_{10\\%}$", "s"),
                               (3, "$W_v$ (0-15%)", "^")]:
        ax2.plot(ns, [results[n][idx] / ref[idx] for n in ns],
                 marker=marker, lw=1.5, label=label)

    ax1.set_xlabel("Effective strain, $\\varepsilon_{eff}$ (%)")
    ax1.set_ylabel("Effective stress, $\\sigma_{eff}$ (MPa)")
    ax1.set_xlim(0, 15)
    ax1.set_ylim(bottom=0)
    ax1.grid(alpha=0.3)
    ax1.legend(frameon=False, loc="lower right")
    ax1.set_title("Uniform lattice: stress-strain vs. mesh density", fontsize=10)

    ax2.axhline(1.0, color="0.5", lw=0.8, ls=":")
    ax2.set_xscale("log", base=2)
    ax2.set_xticks(ns)
    ax2.set_xticklabels([str(n) for n in ns])
    ax2.set_xlabel("B21 elements per strut, n")
    ax2.set_ylabel("Value / value at n = 16")
    ax2.grid(alpha=0.3)
    ax2.legend(frameon=False)
    ax2.set_title("Normalised metrics", fontsize=10)

    fig.tight_layout()
    fig.savefig(FIGS / "mesh_convergence.png")
    plt.close(fig)


def main():
    FIGS.mkdir(exist_ok=True)
    equal_mass_comparison()
    mesh_convergence()
    print("\nSaved figures/stress_strain_comparison.png and figures/mesh_convergence.png")


if __name__ == "__main__":
    main()
