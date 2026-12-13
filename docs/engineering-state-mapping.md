# Mapping between the AIPE Engineering State and the parameter files

This package reads and writes **no** Engineering State. Its input is a parameter file and its output is
geometry, metadata and a check report. The mapping below is documentation; the code that executes it is the
adapter `src/aipe_workflows/adapters/cad_agent.py` in [AIPE-Workflows](https://github.com/AIPE-Labs/AIPE-Workflows)
(read at release v0.3.0), which calls `aipe-cad build` and records the results. This is why the manifest
declares `integration: mapped` on the Engineering State 0.1 line, and not `native`.

Fixed values the adapter chooses (clips, pins, base plate, pads, mounting holes, required clearances) are
its own defaults, labelled illustrative; they do not come from the state.

## Transformer (`kind: transformer`)

| parameter | taken from |
| --- | --- |
| `core.total_width`, `half_height`, `depth`, `window_height`, `inner_width`, `centre_leg_width` | outline dimensions of the catalogue core record selected by the magnetics design (AIPE-Magnetics-Database), named in `core.reference` |
| `windings[]`: one entry per layout layer, ordered from the centre leg outwards; `turns`, `net` (primary/secondary) | the selected magnetics candidate's parametric winding layout |
| `windings[].conductor`: litz, `outer_diameter` = radial thickness of the layer, `strand_count` and `strand_diameter` when the candidate states them | the candidate's conductor description |
| `windings[].margin` | what remains of the window height after flanges, window clearance and the layout's winding height |
| `insulation.inter_winding_barrier` | smallest radial gap between successive layers of the layout (at least 0.1 mm) |
| `bobbin.wall_thickness` | inner radial position of the first layer minus the core clearance (at least 0.8 mm) |
| `checks.clearance_pairs` | task parameters, otherwise the adapter's illustrative defaults |

## Heat sink (`kind: heatsink`)

| parameter | taken from |
| --- | --- |
| `base.length`, `base.width`, `base.thickness`, `base.material` | the heat-sink candidate selected by the thermal screening (AIPE-Thermal-Design) |
| `fins.thickness`, `fins.height`, `fins.count`, `fins.pitch` = fin thickness + effective gap, `fins.length` = base length | the same candidate |
| `devices[]`: two `to247_4l` devices, `net` = the bridge the thermal result names as the worst one | the thermal result (which bridge) and a task parameter for the spacing; the package outline is this package's library entry, not the selected part's drawing |

## Results recorded in the state by AIPE-Workflows

From `NAME.metadata.json` and `NAME.checks.json`: bounding box, size, volume, mass, mass by material, body
count, the check summary, the clearance rows (nets, required values, status, message), the STEP re-import
check and warnings, together with the files as artefacts (STEP, FCStd, metadata, check report, render).
A build with an interference, a fit failure, a keep-out violation or a failed clearance pair is recorded as
a failed task; `review` items are recorded and passed on for a person to judge.

The cold plate and the assembly have no mapping yet: no upstream AIPE capability produces their inputs.
