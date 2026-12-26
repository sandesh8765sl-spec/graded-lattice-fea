# Equal-mass uniform and graded 2D honeycombs under compression (Abaqus + Python)

## Overview

This study asks how grading strut thickness through the height of a 2D honeycomb, at constant mass, changes its stiffness, where plastic strain concentrates, and how much energy it absorbs under 15% uniaxial compression. A uniform lattice (all struts 1.0 mm) is compared with a graded lattice (0.7 / 1.0 / 1.3 mm, bottom to top) in geometrically nonlinear elastoplastic Abaqus/Standard analyses, and the results are post-processed in Python.

## Model setup

All values below are taken from the `.inp` files in `models/` and from `postprocess.py`.

- Geometry: 3-row symmetric 2D hexagonal honeycomb (3 cells bottom, 2 nested middle, 3 top); 35 struts of length 10 mm, total beam length 350 mm; overall dimensions W × H = 51.96 × 50.0 mm; rectangular strut section with in-plane thickness t and out-of-plane depth b = 5.0 mm
- Beam profile: Abaqus `RECT` takes the out-of-plane width first and the in-plane thickness second, so a 1.0 mm strut is entered as `5., 1.`
- Elements: `B21` Timoshenko (shear-deformable) 2D beam elements. The main results use n = 16 per strut (560 elements, 553 beam nodes plus 1 Reference Point node). n = 2, 4 and 8 are used for the mesh study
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

Effective stress `σ_eff = |RF2| / A_eff = |RF2| / 259.8 mm²`, effective strain `ε_eff = |U2| / H = |U2| / 50.0`. `E_eff` is the initial secant modulus (first increment), and `W_v` is the area under the σ–ε curve up to the given strain (`np.trapezoid`). All values are at n = 16.

| Lattice | E_eff (MPa) | σ @ 10% (MPa) | σ @ 15% (MPa) | W_v to 10% (MJ/m³) | W_v to 15% (MJ/m³) | Max PEEQ |
|---|---:|---:|---:|---:|---:|---:|
| Uniform (1.0 mm) | 3.76 | 0.273 | 0.294 | 0.0162 | 0.0304 | 0.10 |
| Graded (0.7 / 1.0 / 1.3 mm) | 2.95 | 0.152 | 0.160 | 0.0104 | 0.0183 | 0.32 |
| Change | −21.5% | −44.2% | −45.6% | −35.4% | −39.9% | ≈3× |

![Effective stress-strain comparison](figures/stress_strain_comparison.png)

| Uniform: PEEQ at 15% strain | Graded: PEEQ at 15% strain |
|:---:|:---:|
| ![PEEQ uniform](figures/peeq_uniform.png) | ![PEEQ graded](figures/peeq_graded.png) |

Struts are drawn at their real thickness and the deformation is not scaled. Colors stop at PEEQ = 0.10; grey is above that.

As a check on the elastic part, the Gibson–Ashby formula for a large regular honeycomb gives `E* = 2.31 (t/l)³ E = 5.8 MPa` for t = 1.0 mm. This lattice is softer (3.76 MPa) because it is only three cells wide and its sides are free.

## What the results mean

Grading the rows at equal mass makes this lattice worse in every measure I looked at.

The stiffness drops by 21.5%. The three rows carry the same force one after the other, so their compliances add up. Bending stiffness goes with `I ∝ t³`, so the 0.7 mm row keeps only about a third of the stiffness of a 1.0 mm row (0.7³ ≈ 0.34). The 1.3 mm row is about 2.2 times stiffer, but that saves less compliance than the thin row adds.

The stress at 10% strain drops by 44.2% and the absorbed energy up to 15% strain by 39.9%. Once yielding starts, the weakest row decides. The fully plastic moment goes with `M_p ∝ t²`, so a 0.7 mm strut forms plastic hinges at about half the moment of a 1.0 mm strut (0.7² ≈ 0.49). The thin row collapses first and that limits the stress in the whole lattice.

The plastic strain also gathers in that one row. In the graded lattice the 1.3 mm row never yields, and the 1.0 mm row yields only next to the thin row. In the uniform lattice the plastic hinges spread over all three rows, so more of the material does work.

A gradient that puts thicker struts where the local stress is higher would be a different test, and I have not run that yet.

## Reversed gradient check (1.3 / 1.0 / 0.7 mm)

The graded lattice was rerun with the thickness gradient flipped (`models/Job_Graded_Rev_n16.inp`): 1.3 mm struts in the bottom row, 0.7 mm in the top row, same mass and same boundary conditions.

- The global response is the same: E_eff, σ@10%, σ@15% and W_v all agree with the graded lattice to within 0.001%. The two curves overlap in `figures/stress_strain_comparison.png`.
- The local collapse moves from the bottom row to the top row (`figures/graded_rev_deformed.png`, PEEQ at 15% strain).

So the collapse follows the 0.7 mm row wherever it sits, and flipping the gradient does not change the global curve. This is expected, because with these boundary conditions the reversed lattice is the graded one turned upside down. It is a check that the model is set up consistently, not a new result.

<img src="figures/graded_rev_deformed.png" alt="Reversed graded lattice, collapsed top row" width="480">

## Mesh convergence (n = B21 elements per strut)

![Mesh convergence](figures/mesh_convergence.png)

| Lattice | n | Elements | Nodes | E_eff (MPa) | σ@10% (MPa) | W_v to 15% (MJ/m³) |
|---|---:|---:|---:|---:|---:|---:|
| Uniform | 2 | 70 | 63 | 3.93 (+4.3%) | 0.336 (+23.0%) | 0.0372 (+22.5%) |
| Uniform | 4 | 140 | 133 | 3.80 (+1.0%) | 0.292 (+6.8%) | 0.0326 (+7.3%) |
| Uniform | 8 | 280 | 273 | 3.77 (+0.2%) | 0.281 (+3.0%) | 0.0310 (+1.8%) |
| Uniform | 16 | 560 | 553 | 3.76 (Ref) | 0.273 (Ref) | 0.0304 (Ref) |
| Graded | 4 | 140 | 133 | 2.98 (+1.0%) | 0.169 (+10.9%) | 0.0199 (+8.8%) |
| Graded | 8 | 280 | 273 | 2.96 (+0.2%) | 0.156 (+2.0%) | 0.0186 (+1.8%) |
| Graded | 16 | 560 | 553 | 2.95 (Ref) | 0.152 (Ref) | 0.0183 (Ref) |

- The elastic modulus converges early: at n = 4 it is within 1.0% of the n = 16 value.
- The plastic collapse converges more slowly. Linear `B21` elements have constant curvature within each element, so a plastic hinge needs several elements per strut before it is resolved. From n = 8 to n = 16 the stress at 10% strain still changes by 2 to 3%.
- The comparison between the lattices does not depend much on the mesh. The drop in σ@10% is 42.0% at n = 4, 44.7% at n = 8 and 44.2% at n = 16.
- All runs reach 15% strain with no artificial stabilization.

## Limitations

- The runs use perfect geometry, and the struts are slender enough to buckle sideways. Abaqus reports negative eigenvalues from about 7.4% strain (graded) and 9.5% (uniform). I reran both lattices twice with the joints and strut midpoints moved by up to 0.1 mm at random (`checks/imperfection/`). Up to 10% strain little changes: σ@10% is 2 to 3% lower for the uniform lattice and 4 to 5% lower for the graded one, and the drop between them is 45 to 46%. After that both lattices lean to one side and the stress falls, by 15% strain to about 0.25 MPa (uniform) and 0.12 MPa (graded).
- Contact with the plates is not modeled. Only the three peaks at each end are held, so from about 11.6% strain the lower joints of the thin row pass through the plane of the plate by up to 1.5 mm. A real plate would stop them. For this reason the values at 10% strain are more reliable than those at 15%.
- There is no fracture or damage model. Peak PEEQ reaches 0.32 in the hinges of the thin row, and it still grows when the mesh is refined, so it only shows where the strain goes. Many printed polymers would crack there first. Adding a failure criterion is the next thing I want to try.
- The hardening curve stops at 0.10 plastic strain, so beyond that the material is perfectly plastic.
- The struts are 2D beams that meet at a point. A printed joint has a finite size and often extra material at the node, and the beam model cannot show that.
- Only one small lattice, one gradient and one material model were run, and there is no physical test yet.

## Correction (24 December 2026)

Earlier versions of this repository had the two numbers of the beam profile the wrong way round (`1., 5.` instead of `5., 1.`), so the struts were 5 mm thick in the loading plane instead of 0.7 to 1.3 mm. All models were fixed and rerun, and every number and figure here was replaced. The old values (E_eff = 46.45 MPa and changes of −4.8%, −27.8% and −23.4%) should not be used.

## Repository structure

```
graded-lattice-fea/
├── README.md
├── postprocess.py                  # metrics, equal-mass comparison, mesh convergence plots
├── models/                         # Abaqus input files
│   ├── Job_Uniform.inp             # uniform, n = 4
│   ├── Job_Mesh_n2 / n8 / n16.inp  # uniform, other meshes
│   ├── Job_Graded.inp              # graded, n = 4
│   ├── Job_Graded_n8 / n16.inp     # graded, other meshes
│   └── Job_Graded_Rev.inp, Job_Graded_Rev_n16.inp   # reversed, n = 4 and 16
├── data/                           # RF2, U2 history of the top Reference Point
│   ├── uniform_data.txt, mesh_n2.txt, mesh_n8.txt, mesh_n16.txt
│   ├── graded_data.txt, graded_n8.txt, graded_n16.txt
│   └── graded_rev_data.txt, graded_rev_n16.txt
├── checks/imperfection/            # 4 runs with 0.1 mm random imperfections (inputs and results)
└── figures/
```

## Reproduce

```bash
pip install "numpy>=2.0" matplotlib
python postprocess.py
```

The models can be rerun from the `models/` folder with, for example, `abaqus job=Job_Mesh_n16` and `abaqus job=Job_Graded_n16` (Abaqus/Standard 2026 Learning Edition was used).
