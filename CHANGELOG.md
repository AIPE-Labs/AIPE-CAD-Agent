# Changelog

## 0.2.0 - 2026-11-28

First release from the AIPE-Labs organisation.

### Added
- CI now installs FreeCAD 1.1.3 from conda-forge on a clean Ubuntu runner, runs every FreeCAD test, builds
  the 10 kW DAB example and compares its volumes, masses and check status with the recorded example.
  Before this release the FreeCAD job installed nothing (Ubuntu 24.04 has no `freecad` package), skipped
  all FreeCAD tests and reported success.
- `AIPE_CAD_REQUIRE_FREECAD=1` turns a missing `freecadcmd` into a test error instead of a skip.
- Geometry tests with typed-in hand calculations: bounding boxes against input parameters, volume, mass and
  centre of mass, core mass against the data-sheet figure, STEP product names, PNG render.
- `examples/scaling/`: E 42-class and stacked E 100-class transformers and a 300 mm heat sink, built in CI.
- `aipe-cad template <kind>` (a complete starting parameter file, shipped inside the package) and
  `aipe-cad describe` (commands, outputs and exit codes as JSON).
- `aipe-cad example` works when the package is installed without the repository checkout.
- Documentation: `docs/agent-interface.md`, `docs/scope-and-scaling.md`.

### Changed
- Repository address is `https://github.com/AIPE-Labs/AIPE-CAD-Agent`; schema identifiers are pinned to the
  release tag (`.../AIPE-CAD-Agent/v0.2.0/src/aipe_cad/schemas/<kind>.schema.json`).
- No change to parameter files, output file names, metadata or check-report fields, or existing commands.

## 0.1.0 - 2026-10-22

Initial implementation: transformer, heat sink, cold plate and assembly generators, STEP/FCStd export,
metadata, interference and clearance checks, command line and tests. Not tagged.
