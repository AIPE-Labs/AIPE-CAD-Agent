# Validation record

## Test suites

| Marker | What it covers | Where it runs |
| --- | --- | --- |
| (none) | parameter rules, derived geometry, JSON Schemas (sync with `schema.py`), CLI, capability manifest against the vendored Registry schema, the self-test command — 62 tests | every push, GitHub Actions `Tests / pure-Python tests` on Python 3.10, 3.11, 3.12 |
| `freecad` | body volumes against closed-form formulas, STEP re-import volume check, a deliberate 1 mm interference (2.5e-6 m³) detected, clearance against an analytic 14.79 mm case, the full 10 kW DAB example build; hand-calculated bounding boxes, volumes, masses and centre of mass; core mass against the data sheet; STEP product names; PNG render; three scaling probes; the self-test with FreeCAD — 16 tests | every push, GitHub Actions job `FreeCAD geometry tests and DAB example`: FreeCAD 1.1.3 from conda-forge on a clean Ubuntu runner; a missing `freecadcmd` is an error there (`AIPE_CAD_REQUIRE_FREECAD=1`), not a skip |
| `cadquery` | optional CadQuery backend (heat-sink body) — 2 tests | locally when `cadquery` is installed |

Commands:

```bash
python -m pytest                        # everything; FreeCAD/CadQuery tests skip with a reason when the tool is absent
python -m pytest -m "not freecad and not cadquery"
python -m pytest -m freecad
AIPE_CAD_SKIP_FREECAD=1 python -m pytest
```

## Self-test of an installed package

`aipe-cad self-test` needs no checkout and no FreeCAD. It checks that the packaged schemas, templates and
worker scripts are present and consistent, that an unbuildable parameter set is rejected, and that the
closed-form volumes and masses of the template parts equal hand calculations (heat sink 89.0 cm³, core half
43.52 cm³) and the values FreeCAD measured on the same models (stored in the package and kept equal to
`examples/dab-10kw/*.metadata.json` by a test). Without FreeCAD it passes and states that no geometry was
built; with FreeCAD it also builds the plain heat sink in a temporary directory and compares its volume with
the hand calculation. CI runs it both ways: from the built wheel in an empty directory on a runner without
FreeCAD, and in the FreeCAD job. It does not replace the FreeCAD test suite.

## What is checked for each generated model

| question | how it is answered | where |
| --- | --- | --- |
| Do the dimensions follow the inputs? | bounding boxes of the heat-sink body and both core halves equal the parameter values to 1 nm; a second heat sink with different inputs moves accordingly; windings and bobbin lie inside the core window | `tests/test_freecad_geometry_checks.py` |
| Are volume and mass right? | heat sink: 89.0 cm³, 240.3 g and centre of mass −5.13 mm, worked out by hand in the test; core half 43.52 cm³ by hand; every body against the closed-form value of the parameter layer (1e-6; fused bobbin 0.5 %) | both FreeCAD test files |
| Is the model close to the real part? | E 65/32/27 core set mass within +10 % of the data-sheet 394 g (the sharp-cornered model is about 7 % heavy). This is the only comparison with a physical part | `test_transformer_core_dimensions_and_datasheet_mass` |
| Is it a valid solid that exports? | `isValid()` for every body, one solid per body, STEP written, re-imported, solid count and total volume compared (1e-9), product names present | both FreeCAD test files |
| Are interferences and clearances detected? | a board sunk 1 mm into the chassis is found with the exact common volume; a 14.79 mm air gap is measured to 1e-6 and passes or fails against two required values | `test_assembly_detects_deliberate_interference_and_measures_clearance` |
| Does it reproduce elsewhere? | CI rebuilds the DAB example on Linux and compares volume, mass, body count and check status with the recorded Windows results (1e-6) | `.github/workflows/tests.yml` |

Not checked anywhere: manufacturability, creepage, solid insulation, thermal or electromagnetic behaviour,
and the dimensions of any part other than the one core mass above (see `scope-and-scaling.md`).

## Execution in CI (clean machine, no person)

First run, 2026-11-28, `ubuntu-latest`, FreeCAD 1.1.3 (conda-forge), Python 3.11: FreeCAD environment
installed in 49 s; the 8 FreeCAD tests of release 0.1.0 passed in 93 s; `aipe-cad example dab-10kw` built
all four kinds in 130 s (transformer 7.5 s, heat sink 3.4 s, cold plate 27 s, assembly 92 s) with masses
0.7086, 0.2546, 1.1840 and 2.7888 kg, equal to the recorded values below. The outputs of every run are
attached to it as the artifact `freecad-geometry`.

## Last validated local execution

2026-10-21, Windows 11, system Python 3.10.11, FreeCAD 1.1.4 (`freecadcmd`), cadquery 2.7.0:
`python -m pytest` → **63 passed** (53 pure-Python, 8 FreeCAD, 2 CadQuery) in 123 s.

Executed 10 kW DAB example (`aipe-cad example dab-10kw`, ≈100 s): all four kinds produced `.FCStd`, `.step`,
`.keepouts.step`, `.metadata.json`, `.checks.json`, renders and `summary.json`; STEP re-import volume errors
1e-15 … 1e-16; FreeCAD volumes match the closed-form values to < 1e-14 (fused bobbin 0.37 %).

| model | bodies | bbox (mm) | volume | mass | checks |
| --- | --- | --- | --- | --- | --- |
| transformer (E65/32/27, 21:10, litz/foil) | 18 | 89.2 × 62.6 × 69.1 | 159.0 cm³ | 708.6 g | 0 interference, fit 3/3 pass; pri/pe and sec/pe pass (15.85 mm); pri/sec review (0.5 mm barrier) |
| heat sink (12 fins, 2 × TO-247-4L) | 19 | 83.3 × 80.0 × 59.5 | 92.7 cm³ | 254.6 g | 0 interference; pri/pe review (one-bend path 2.75 mm ≥ 2.0 mm, tab-to-screw through bushing listed) |
| cold plate (4-pass serpentine, 8 devices) | 77 | 260 × 120 × 31.5 | 451.0 cm³ | 1184 g | pri/sec pass 36.5 mm; pri/pe, sec/pe review |
| assembly (chassis, 4 sinks, 3 boards, transformer, 2 DC blocks) | 119 | 440 × 240 × 116.6 | 967.5 cm³ | 2.789 kg | 0 interference/keep-out/envelope, fit 3/3; pri/control, sec/control pass (10.83 mm); pri/sec, pri/pe, sec/pe review |

The example files committed under `examples/dab-10kw/` are those Windows results; they were not regenerated
for release 0.2.0 because the geometry code did not change.

In the AIPE-Workflows DAB reference run (2026-10-21) the adapter built the selected E 70/33/32 20:10 transformer
(0.864 kg, no interference, pri/sec review) and the Stage A heat-sink candidate (sink mass 0.275 kg, −1.3 % versus the
correlation model) from the Engineering State; see AIPE-Workflows `examples/dab-10kw/results/`.

These are geometry checks only: no manufacturability, thermal, electromagnetic or standards-compliance claim follows.
