"""
Post-process Abaqus reaction-force / displacement histories for the
equal-mass uniform vs. graded 2D honeycomb lattice compression study.

Inputs  (Abaqus reports: time, RF2 and U2 of the top Reference Point)
    n = number of B21 elements per strut
    data/mesh_n{2,8,16}.txt, uniform_data.txt (n = 4)      uniform 1.0 mm
    data/graded_n{8,16}.txt, graded_data.txt (n = 4)       0.7 / 1.0 / 1.3 mm, bottom to top
    data/graded_rev_n16.txt, graded_rev_data.txt (n = 4)   1.3 / 1.0 / 0.7 mm, bottom to top

Outputs
    figures/stress_strain_comparison.png   three equal-mass curves (n = 16)
    figures/mesh_convergence.png           mesh convergence study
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

# Equal-mass comparison, all at n = 16
CASES = {
    "Uniform (1.0 mm)": "mesh_n16.txt",
    "Graded (0.7 / 1.0 / 1.3 mm)": "graded_n16.txt",
    "Graded reversed (1.3 / 1.0 / 0.7 mm)": "graded_rev_n16.txt",
}

MESH_UNIFORM = {2: "mesh_n2.txt", 4: "uniform_data.txt", 8: "mesh_n8.txt", 16: "mesh_n16.txt"}
MESH_GRADED = {4: "graded_data.txt", 8: "graded_n8.txt", 16: "graded_n16.txt"}

METRIC_NAMES = ["E_eff", "s@10%", "s@15%", "W(10%)", "W(15%)"]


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


def energy(strain, stress, eps_max):
    """Area under the stress-strain curve from 0 to eps_max [MPa = MJ/m^3]."""
    inside = strain < eps_max
    x = np.append(strain[inside], eps_max)
    y = np.append(stress[inside], np.interp(eps_max, strain, stress))
    return np.trapezoid(y, x)


def metrics(strain, stress):
    """E_eff (first increment), stress at 10% and 15% strain, energy to 10% and 15% strain."""
    e_eff = stress[1] / strain[1]   # row 0 is the unloaded state
    return np.array([e_eff,
                     np.interp(0.10, strain, stress), np.interp(0.15, strain, stress),
                     energy(strain, stress, 0.10), energy(strain, stress, 0.15)])


def print_table(rows):
    print(f"{'Case':38s}" + "".join(f"{name:>9s}" for name in METRIC_NAMES))
    for label, m in rows.items():
        print(f"{label:38s}{m[0]:9.2f}" + "".join(f"{v:9.4f}" for v in m[1:]))


def print_change(label, new, ref, digits=1):
    print(f"{label:38s}" + "".join(f"{100 * (v / r - 1):+8.{digits}f}%" for v, r in zip(new, ref)))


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

    print("Equal-mass comparison, n = 16 (E and s in MPa, W in MJ/m^3)")
    print_table(results)
    uniform, graded, reversed_ = results.values()
    print_change("Graded vs. uniform", graded, uniform)
    print_change("Reversed vs. graded", reversed_, graded, digits=3)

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
    """Two-panel mesh study: uniform-lattice curves, and metrics normalised by n = 16."""
    for name, files in [("uniform", MESH_UNIFORM), ("graded", MESH_GRADED)]:
        results = {n: metrics(*load_curve(f)) for n, f in files.items()}
        print(f"\nMesh convergence, {name} lattice")
        print_table({f"n = {n}": m for n, m in results.items()})
        for n in list(results)[:-1]:
            print_change(f"n = {n} vs. n = 16", results[n], results[16])
        if name == "uniform":
            uniform = results

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11, 4.2), dpi=200)
    colors = plt.cm.viridis(np.linspace(0.0, 0.85, len(MESH_UNIFORM)))
    for (n, filename), color in zip(MESH_UNIFORM.items(), colors):
        strain, stress = load_curve(filename)
        ax1.plot(strain * 100, stress, color=color, lw=1.6, label=f"n = {n}")

    ns = np.array(list(uniform))
    for idx, label, marker in [(0, "$E_{eff}$", "o"),
                               (1, "$\\sigma_{10\\%}$", "s"),
                               (4, "$W_v$ (0-15%)", "^")]:
        ax2.plot(ns, [uniform[n][idx] / uniform[16][idx] for n in ns],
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
    ax2.set_title("Uniform lattice: metrics relative to n = 16", fontsize=10)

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
