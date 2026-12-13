# Driving `aipe-cad` from an agent or a script

Everything an automated caller needs is on the command line; no source reading is required.
`aipe-cad describe` prints this page's content as JSON.

## Sequence

```bash
aipe-cad self-test                            # is the installed package complete and correct? exit 0/1; needs no FreeCAD
aipe-cad find-freecad                         # {"found": true, "executable": ..., "version": ...}; exit 2 when absent
aipe-cad template heatsink -o heatsink.json   # a complete, valid parameter file to edit
aipe-cad schema heatsink                      # JSON Schema (draft 2020-12): every field, type, unit and default
aipe-cad validate heatsink heatsink.json      # schema + derived rules, no FreeCAD; exit 1 with {"valid": false, "errors": [...]}
aipe-cad resolve heatsink heatsink.json       # derived geometry and closed-form volumes/masses, no FreeCAD
aipe-cad build heatsink heatsink.json --out-dir out
```

Kinds: `transformer`, `heatsink`, `coldplate`, `assembly`. All lengths are metres, masses kilograms,
volumes cubic metres, angles degrees.

Installed without a checkout:
`python -m pip install "aipe-cad @ git+https://github.com/AIPE-Labs/AIPE-CAD-Agent@v0.3.0"`.
`validate`, `resolve`, `schema`, `template`, `describe`, `materials` and `self-test` work without FreeCAD;
`build`, `check` and `example` need it.

`self-test` prints one `PASS`/`FAIL` line per check and ends with what a pass shows and what it does not.
Without FreeCAD the last line starts with `NOT shown: no geometry was built`.

## Input

One JSON file per model. The schema of each kind is shipped in the package and has the identifier
`https://raw.githubusercontent.com/AIPE-Labs/AIPE-CAD-Agent/v<version>/src/aipe_cad/schemas/<kind>.schema.json`.
Unknown keys are rejected. Rule violations (a winding that does not fit the window, a device off the plate)
are reported as plain sentences in `errors`; non-fatal findings are in `warnings`.

## Output of `build`

Standard output is one JSON object:

```json
{"status": "ok", "kind": "heatsink", "name": "dab_heatsink",
 "files": {"fcstd": "/abs/out/dab_heatsink.FCStd", "step": "/abs/out/dab_heatsink.step",
           "step_keepouts": "/abs/out/dab_heatsink.keepouts.step", "checks": "/abs/out/dab_heatsink.checks.json",
           "render_png": "/abs/out/renders/dab_heatsink.png", "metadata": "/abs/out/dab_heatsink.metadata.json"},
 "duration_s": 2.8,
 "totals": {"bbox_m": [xmin, ymin, zmin, xmax, ymax, zmax], "size_m": [dx, dy, dz], "volume_m3": 9.27e-05,
            "mass_kg": 0.2546, "surface_area_m2": 0.074, "body_count": 19, "mass_by_material_kg": {"aluminium_6063": 0.2386}},
 "check_summary": {"status": "review", "interference_count": 0, "fit_failures": 0,
                   "clearance_pairs": {"pass": 0, "fail": 0, "review": 1, "no_bodies": 0}},
 "warnings": []}
```

On failure `status` is `parameter_error` (with `errors`), `freecad_not_found` or `worker_error` (with `error`
and the path of the FreeCAD `log`).

| file key | file | for |
| --- | --- | --- |
| `render_png` | `renders/NAME.png` | a person: shaded isometric view plus top, front and side projections |
| `step` | `NAME.step` | any CAD or meshing tool; product names equal the body names in the metadata |
| `fcstd` | `NAME.FCStd` | editing in FreeCAD |
| `metadata` | `NAME.metadata.json` | programs: per-body volume, mass, bounding box, centre of mass; totals; STEP re-import check; mesh hints |
| `checks` | `NAME.checks.json` | programs: interference, contacts, keep-outs, fit pairs, clearance pairs |
| `step_keepouts` | `NAME.keepouts.step` | keep-out and clearance-envelope volumes |

Switches: `--no-render`, `--no-checks`, `--no-step`, `--no-fcstd`, `--svg` (hidden-line views), `--name`,
`--timeout`, `--freecadcmd PATH`, `--fail-on-check`.

## Exit codes

| code | meaning |
| --- | --- |
| 0 | success (for `build`, also when checks fail unless `--fail-on-check` is given) |
| 1 | parameter or schema error |
| 2 | FreeCAD not found, or the FreeCAD worker failed |
| 3 | the checks reported a failure (`check`, and `build --fail-on-check`) |
| 4 | usage error |

## Reading the check status

`pass`: every evaluated item passes. `fail`: an interference, a keep-out or envelope intrusion, a fit
failure, or an air path shorter than the caller's required clearance. `review`: no failure, but at least one
pair of conductors is separated only by solid insulation (a winding behind a barrier, a device tab and its
screw through a bushing); the tool does not judge solid insulation or trace creepage, so a person has to.
A `review` is the normal result for a transformer.

## Python

```python
from aipe_cad.params import load_json, resolve
from aipe_cad.runner import run_job

params = load_json("heatsink.json")
resolved = resolve("heatsink", params)          # no FreeCAD
job = run_job("heatsink", params, "out")         # raises ParameterError, FreeCADNotFoundError or WorkerError
job.files["render_png"], job.totals["mass_kg"], job.check_summary["status"]
```

There is no MCP server in this repository; the command line above is the supported machine interface.
