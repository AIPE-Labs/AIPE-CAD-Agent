# Scope, and what changes from a few kilowatts to a hundred

## What "illustrative" means here

The models are correct as *geometry*: every solid is built from the input parameters by closed-form
rules, and the tests compare FreeCAD's volumes, bounding boxes and masses with hand calculations
(see `validation.md`). They are not designs. Specifically, a model from this tool does **not** tell you:

* whether the part can be made: no draft angles, radii, tolerances, wall-thickness or tool-access rules;
* how a winding is really wound: each winding is one homogenised ring with the right build, mean turn
  length and copper mass; turns, lead-outs, crossovers and terminations are not modelled;
* the true shape of a core: E halves are sharp-cornered blocks from the outline letters (the E 65/32/27
  model is about 7 % heavier than the data-sheet set);
* whether insulation is adequate: clearance is measured through air on straight or one-bend paths against
  values the caller supplies; creepage along surfaces is not traced, solid insulation is not judged, and
  nothing is checked against a standard;
* anything thermal, electromagnetic or structural: the tool prepares geometry and mesh hints for those
  analyses and performs none of them;
* that a data-sheet dimension is current: package and core dimensions are nominal values typed in from the
  cited drawings.

What it is good for: envelope and mass budgets, layout, interference and keep-out checks, first-pass air
clearances, and clean named solids (STEP) for meshing.

## What is tied to the 10 kW example, and what is not

Nothing in the code is fixed to 10 kW: every dimension is a parameter and the rules are scale-free.
`examples/scaling/` holds three probes that CI builds as valid solids with no interference:

| probe | what it shows |
| --- | --- |
| `transformer-e42.json` | E 42/21/20-class set, 16:8 turns, about 0.20 kg: the small end works after reducing `clip_width` (the 10 mm default does not fit a 20 mm deep core) |
| `transformer-e100x3.json` | three stacked E 100/60/28-class sets as one core of 82.5 mm depth, 12:6 turns, about 6.0 kg |
| `heatsink-300mm.json` | 300 x 300 mm base, 38 fins of 80 mm, six TO-247 devices, about 8.6 kg |

These are geometric probes with round numbers, not designed components.

What *is* fixed is the list of constructions:

| item | supported today | consequence |
| --- | --- | --- |
| core shape | `E` pair only (stacking by increasing `depth`) | no round-leg shapes (ETD, PQ, RM), no U/UI cores, no toroids, no planar E/ER with PCB windings |
| winding | concentric rings on a bobbin: litz, round wire or foil | no PCB/planar windings, no split or sectioned bobbins, no separate inductor component |
| terminals | pins on the bobbin flange | no flying leads, lugs or busbar terminals |
| air cooling | extruded plate-fin sink, fins on one side | no pin fins, bonded or skived fins, fans or ducts |
| liquid cooling | serpentine channel with cover and two ports | no pin-fin or micro-channel plates, no manifolds |
| devices | `to247_4l`, `to247_3`, or a TO-style package described inline (body, tab, in-line leads, one screw) | no power modules, no surface-mount packages |
| assembly | flat chassis plate, heat sinks or one cold plate, one transformer, boards with copper zones and keep-outs, DC terminal blocks | no capacitors, busbars, enclosure walls, fans, inductors or cabling as bodies |

### Around 3 kW

The existing constructions mostly still apply (discrete devices, E or similar cores, a small extruded
sink), so the tool is usable, with these gaps: converters of this size often use planar magnetics with
PCB windings (not available), surface-mount devices cooled through the board (not available), and the
fixed defaults for clips, pins and plate margins must be reduced by hand because they do not scale with
the core.

### Around 100 kW

The geometry rules still run, but the constructions stop matching practice:

* devices are power modules on a cold plate, not TO-247 parts; there is no module package, and the
  TO-247 footprint rules (one screw through the body, in-line leads through a board) do not describe one;
* current is carried by laminated busbars and the DC link is a capacitor bank; neither exists as a body, so
  mass, envelope and clearance results for an assembly would omit the largest parts;
* transformers at this power are usually wound on large U or stacked cores with foil or cable windings and
  forced or liquid cooling; an E stack with a bobbin is only a rough envelope;
* an enclosure with walls is needed for clearance to earth; the chassis is a single flat plate.

## Proposal

The code is structured so that additions are local: a component is a parameter resolver in
`aipe_cad/params/`, a builder returning a list of named `Body` objects, and a schema; export, metadata,
interference and clearance checks then work unchanged, and the assembly places any list of bodies. The
proposed order, by value to a full converter:

1. **Generic block and cylinder components in the assembly** (`components[]` with size, material, net,
   terminals): covers film and electrolytic capacitors, inductors as envelopes, fans and connectors without
   new geometry code. Smallest step that makes assembly mass and envelope complete.
2. **Power-module package** (base plate, housing, screw terminals, mounting holes) on the cold plate and
   heat sink, alongside the TO-247 library.
3. **Busbars** as extruded plates between named terminals, with nets, so that clearance checks include them.
4. **Enclosure** (box with walls, lid, cut-outs) replacing the flat chassis as an option.
5. **More core shapes**: round-leg (ETD/PQ) and U/UI pairs; then planar E/ER with PCB windings as stacked
   copper layers.
6. **Dimensions from the AIPE databases**: take core outlines from AIPE-Magnetics-Database records and
   package outlines from AIPE-Semiconductor-Database instead of typed-in values (AIPE-Workflows already does
   this for the core in its adapter).

Items 1 to 4 fit the current design without changing existing parameter files. Item 5 needs the
transformer resolver to be split by core family. None of this is implemented.

## Relation to the FreeCAD skill in AIPE-Simulation-Skills

`pe-freecad-converter-packaging` in AIPE-Simulation-Skills is written guidance for an agent modelling
packaging by hand in FreeCAD. It contains no generator and shares no code with this repository; this tool
is one way to carry that guidance out for the component types listed above.
