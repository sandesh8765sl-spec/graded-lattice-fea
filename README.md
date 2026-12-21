# Equal-mass uniform and graded 2D honeycombs under compression (Abaqus + Python)

## Overview

This study asks how grading strut thickness through the height of a 2D honeycomb, at constant mass, changes its stiffness, where plastic strain concentrates, and how much energy it absorbs under 15% uniaxial compression. A uniform lattice (all struts 1.0 mm) is compared with a graded lattice (0.7 / 1.0 / 1.3 mm, bottom to top) in geometrically nonlinear elastoplastic Abaqus/Standard analyses, and the results are post-processed in Python.

## Model setup

All values below are taken directly from `models/Job_Uniform.inp` and `postprocess.py`.

- Geometry: 3-row symmetric 2D hexagonal honeycomb (3 cells bottom, 2 nested middle, 3 top); 35 struts of length 10 mm, total beam length 350 mm; overall dimensions W × H = 51.96 × 50.0 mm; rectangular beam section t × b with out-of-plane depth b = 5.0 mm
- Elements: 140 `B21` Timoshenko (shear-deformable) 2D beam elements, 4 per strut (element length 2.5 mm), 133 beam nodes plus 1 Reference Point node
- Analysis: `*Static`, `Nlgeom = ON`, initial increment 0.01, max increment 0.02
- Material (`ToughPolymer`): elastic `E = 2500 MPa`, `nu = 0.35`; von Mises plasticity, `45 MPa` at 0.0 plastic strain hardening to `55 MPa` at 0.10 plastic strain
- Loading and boundary conditions:
  - Bottom 3 peaks constrained in `U2 = 0`, with `U1 = 0` on the bottom-left peak only to prevent rigid-body motion (frictionless base)
  - Top 3 peaks kinematically coupled in U2 to Reference Point RP-1, driven to `U2 = -7.5 mm` (15% strain); U1 and UR3 of RP-1 fixed, top peaks free to slide laterally (frictionless platen)
- Thickness cases:
  - Uniform: 35 struts at 1.0 mm
  - Graded: 10 struts at 0.7 mm (bottom row), 15 at 1.0 mm (middle), 10 at 1.3 mm (top row)
- Equal-mass check: `10(0.7) + 15(1.0) + 10(1.3) = 35 = 35(1.0) mm` (total length 350 mm in both models, average thickness 1.000 mm)
- Effective area: `A_eff = W × b = 51.96 × 5.0 = 259.8 mm²`

## Results

Effective stress `σ_eff = |RF2| / A_eff = |RF2| / 259.8 mm²`, effective strain `ε_eff = |U2| / H = |U2| / 50.0`. `E_eff` is the initial secant modulus (first increment), and `W_v` is the area under the σ–ε curve up to 15% strain (`np.trapezoid`).

| Lattice | E_eff (MPa) | Peak σ (MPa) | σ @ 10% (MPa) | W_v (MJ/m³) | Max PEEQ |
|---|---:|---:|---:|---:|---:|
| Uniform (1.0 mm) | 46.45 | 1.98 | 1.96 | 0.244 | 0.36 |
| Graded (0.7 / 1.0 / 1.3 mm) | 44.22 | 1.44 | 1.41 | 0.187 | 4.01 |
| Change | −4.8% | −27.1% | −27.8% | −23.4% | ≈11× |

![Effective stress-strain comparison](figures/stress_strain_comparison.png)

| Uniform: PEEQ at 15% strain | Graded: PEEQ at 15% strain |
|:---:|:---:|
| ![PEEQ uniform](figures/peeq_uniform.png) | ![PEEQ graded](figures/peeq_graded.png) |

## What the results mean

The stiffness hardly changes (−4.8%). Before anything yields, every row bends elastically and shares the load. Bending stiffness goes with `I ∝ t³`, so the 1.3 mm top row (1.3³ ≈ 2.2 times stiffer) partly makes up for the 0.7 mm bottom row (0.7³ ≈ 0.34), and the initial modulus ends up close to the uniform one.

The plateau stress (−27.8%) and the absorbed energy (−23.4%) drop a lot more. Once yielding starts, the weakest row decides. The fully plastic moment goes with `M_p ∝ t²`, so a 0.7 mm strut forms plastic hinges at about half the moment of a 1.0 mm strut (0.7² ≈ 0.49). The bottom row yields first, and that sets the plateau for the whole lattice.

The plastic strain also gathers in that one row. Peak PEEQ is 4.01 in the thin bottom row of the graded lattice, against 0.36 in the uniform one, and the 1.3 mm top row stays almost elastic. In the uniform lattice the plastic hinges spread over every row, so more of the material does work.

In this layout the three rows carry the same force one after the other, so the thinnest row sets the collapse stress. A gradient that puts thicker struts where the local stress is higher would be a different test, and I have not run that yet.

## Reversed gradient check (1.3 / 1.0 / 0.7 mm)

The graded lattice was rerun with the thickness gradient flipped (`models/Job_Graded_Rev.inp`): 1.3 mm struts in the bottom row, 0.7 mm in the top row, same mass and same boundary conditions.

- The global response is reproduced to within 0.01%: E_eff = 44.22 MPa (identical), Peak = 1.44 MPa (+0.001%), σ@10% = 1.41 MPa (+0.002%), W_v = 0.187 MJ/m³ (−0.010%). The two curves overlap in `figures/stress_strain_comparison.png`.
- The local collapse moves from the bottom row to the top row (`figures/graded_rev_deformed.png`, von Mises contour at 15% strain).

So the collapse follows the 0.7 mm row wherever it sits, and flipping the gradient does not change the global curve. For this load case, the boundary conditions at the top and bottom do not seem to favor either end.

<img src="figures/graded_rev_deformed.png" alt="Reversed graded lattice, collapsed top row" width="480">

## Mesh convergence (n = 2, 4, 8, 16 B21 elements per strut, uniform lattice)

![Mesh convergence](figures/mesh_convergence.png)

| n (elements/strut) | Elements | Nodes | E_eff (MPa) | σ@10% (MPa) | W_v (MJ/m³) |
|---|---:|---:|---:|---:|---:|
| 2 | 70 | 63 | 47.17 | 2.45 (+43.5%) | 0.299 |
| 4 | 140 | 133 | 46.45 | 1.96 (+14.4%) | 0.244 |
| 8 | 280 | 273 | 46.27 | 1.80 (+5.2%) | 0.226 |
| 16 | 560 | 553 | 46.23 | 1.71 (Ref) | 0.219 |

- The elastic modulus converges early: E_eff is within +0.48% of the n = 16 value already at n = 4.
- The plastic collapse converges slowly. The plastic-hinge collapse stress is still +14.4% high at n = 4 and +5.2% at n = 8. Linear `B21` elements have constant curvature within each element, so a plastic hinge needs several elements per strut before it is resolved.
- The three-way comparison uses n = 4 for a practical reason. Refining the *graded* model to n = 8 and n = 16 makes the static solution diverge in the 0.7 mm row. The material has no hardening beyond 0.10 plastic strain, so the row snaps through. The n = 16 run stops at about 9.6% strain and the n = 8 run at about 13.5%. The uniform / graded / reversed comparison is therefore made at n = 4, where all three runs reach 15% with no artificial stabilization. Tracking the post-collapse response on finer meshes would need Abaqus/Explicit dynamics or post-yield hardening. So the equal-mass comparison is a relative one at a fixed mesh. Absolute plateau stresses at n = 4 are higher than their converged values (by 14% for the uniform lattice).

## Limitations

- There is no fracture or damage model. A peak PEEQ of 4.01 means 400% equivalent plastic strain in the thin struts, which is far more than most printed polymers can take before they break. Past the start of collapse, the graded results are only good for the trend; a real sample would likely crack first. Adding a failure criterion is the next thing I want to try.
- The hardening curve stops at 0.10 plastic strain, so beyond that the material is perfectly plastic. This is probably also why the finer graded meshes stop converging.
- The struts are 2D beams that meet at a point. A printed joint has a finite size and often extra material at the node, and the beam model cannot show that.
- At n = 4 the collapse stress is about 14% higher than the converged value, so the absolute numbers should not be compared with tests.
- Only one small lattice, one gradient and one material model were run, and there is no physical test yet.

## Repository structure

```
graded-lattice-fea/
├── README.md
├── postprocess.py              # metrics, equal-mass comparison, mesh convergence plots
├── models/
│   ├── Job_Uniform.inp         # uniform lattice (n = 4)
│   ├── Job_Graded.inp          # graded 0.7 / 1.0 / 1.3 mm
│   └── Job_Graded_Rev.inp      # reversed 1.3 / 1.0 / 0.7 mm
├── data/                       # RF2, U2 history of the top Reference Point
│   ├── uniform_data.txt
│   ├── graded_data.txt
│   ├── graded_rev_data.txt
│   ├── mesh_n2.txt
│   ├── mesh_n8.txt
│   └── mesh_n16.txt
└── figures/
    ├── stress_strain_comparison.png
    ├── mesh_convergence.png
    ├── peeq_uniform.png
    ├── peeq_graded.png
    └── graded_rev_deformed.png
```

## Reproduce

```bash
pip install "numpy>=2.0" matplotlib
python postprocess.py
```

The models can be rerun with `abaqus job=Job_Uniform` and `abaqus job=Job_Graded` (Abaqus/Standard 2026 Learning Edition was used).
