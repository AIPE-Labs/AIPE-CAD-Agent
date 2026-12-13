# AIPE — CAD Agent

Parametric engineering geometry for power-electronics converters, generated headlessly with
[FreeCAD](https://www.freecad.org/) (`freecadcmd`) from JSON parameter files in SI units. It is the
mechanical-geometry specialist of the AIPE ecosystem: AIPE-Workflows derives its parameters from the
selected magnetics, thermal and electrical results and calls it through a documented adapter. The
models are illustrative geometry for layout, mass, interference and clearance studies — not
manufacturable designs, and nothing asserts compliance with any standard.

## Features

- Transformer: E-core pair, bobbin, winding sections sized from wire data, barriers, pins, clips, base plate
- Plate-fin heat sink with TO-247 devices on isolation pads, bushings, screws and mounting holes
- Liquid cold plate with serpentine channel, cover, ports and a fluid body for meshing
- Converter assembly: chassis, cooling, boards with copper zones and keep-outs, transformer, connectors
- Editable `.FCStd` and STEP export, per-body volume/mass/bounding-box metadata, Gmsh mesh hints
- Interference, keep-out, fit and net-to-net clearance checks against caller-supplied requirements
- Pure-Python parameter layer (schemas and derived rules) usable without FreeCAD, CLI and Python API
- A PNG render of every model (isometric view and three projections) so that a person can look at the result

## Installation

Without a checkout, to try the command line and validate parameter files (no FreeCAD needed for these):

```bash
python -m pip install "aipe-cad @ git+https://github.com/AIPE-Labs/AIPE-CAD-Agent@v0.3.0"
aipe-cad self-test      # passes without FreeCAD and says what it could not check
aipe-cad describe       # commands, parameter kinds, output files and exit codes as JSON
```

Building geometry needs FreeCAD:

Python ≥ 3.10 and FreeCAD 1.x providing `freecadcmd`. This repository is all you need; no other AIPE
package is required.

Linux or macOS, in one environment (this is what CI does on a clean Ubuntu machine, FreeCAD 1.1.3):

```bash
conda create -n aipe-cad -c conda-forge python=3.11 freecad=1.1.3 matplotlib-base pip   # or mamba / micromamba
conda activate aipe-cad
git clone https://github.com/AIPE-Labs/AIPE-CAD-Agent
cd AIPE-CAD-Agent
python -m pip install -e .[dev]
aipe-cad find-freecad
```

Ubuntu 24.04 has no `freecad` apt package. With a FreeCAD installed another way (Windows:
`winget install FreeCAD.FreeCAD --scope user`; the FreeCAD installers bundle matplotlib for the renders),
install the package with any Python and point to the executable with `--freecadcmd` or
`AIPE_CAD_FREECADCMD` if it is not on `PATH` or in a standard install folder.

## Usage

A parametric heat sink from nothing, with a picture:

```bash
aipe-cad template heatsink -o heatsink.json     # a complete parameter file (SI units) to edit
aipe-cad validate heatsink heatsink.json        # schema and rules, no FreeCAD needed
aipe-cad build heatsink heatsink.json --out-dir out
# out/dab_heatsink.step, .FCStd, .metadata.json, .checks.json and out/renders/dab_heatsink.png
```

The same works for `transformer`, `coldplate` and `assembly`. `aipe-cad schema <kind>` lists every
field; `aipe-cad describe` prints the commands, output files and exit codes as JSON for agents
(see [docs/agent-interface.md](docs/agent-interface.md)).

```bash
aipe-cad example dab-10kw --out-dir out/dab-10kw      # all four kinds + summary.json, about 2 minutes
```

```python
from aipe_cad.params import resolve, load_json
from aipe_cad.runner import run_job

params = load_json("examples/dab-10kw/params/heatsink.json")
params["fins"]["pitch"] = 0.0045                       # metres
resolved = resolve("heatsink", params)                 # rules and derived geometry, no FreeCAD needed
job = run_job("heatsink", params, "out/hs")            # spawns freecadcmd: FCStd, STEP, metadata, checks
print(job.totals["mass_kg"], job.check_summary["status"], job.files["render_png"])
```

## Project Information

- Version: 0.3.0 ([changelog](CHANGELOG.md))
- Status: Prototype (geometry and checks executed in CI with FreeCAD 1.1.3 on Linux, and locally with 1.1.4 on Windows; illustrative models only)
- Developer: Fulong Li
- Organisation: Spirit Connect / AIPE Labs
- License: MIT (FreeCAD is used as an external LGPL executable; CadQuery is an optional Apache-2.0 backend)

## Documentation

- [Parameters and derived rules](docs/parameters.md)
- [Interface for agents and scripts](docs/agent-interface.md)
- [Outputs, checks and limitations](docs/outputs-and-checks.md)
- [Mapping between the AIPE Engineering State and the parameter files](docs/engineering-state-mapping.md)
- [Scope, and what changes from a few kilowatts to a hundred](docs/scope-and-scaling.md)
- [Validation record and test matrix](docs/validation.md)
- [10 kW DAB example](examples/dab-10kw/README.md)
