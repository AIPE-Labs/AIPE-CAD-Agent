"""``aipe-cad self-test``: checks that work from an installed package, in any directory, without FreeCAD.

The test uses only files inside the package (schemas, templates, reference values).  It writes nothing
into the current directory; when FreeCAD is found it builds one small model in a temporary directory
that is removed afterwards.
"""
from __future__ import annotations

import copy
import json
import shutil
import tempfile
from pathlib import Path
from typing import Callable, List, Optional, Tuple

from . import KINDS, __version__
from .params import ParameterError, load_json, resolve, resolve_refs
from .runner import find_freecadcmd, freecad_version, run_job
from .schema import SCHEMA_DIR, get_schema, validate_params

PACKAGE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = PACKAGE_DIR / "templates"
REFERENCE_FILE = PACKAGE_DIR / "data" / "self_test_reference.json"
REL_TOL = 1e-9            # closed-form value against the stored FreeCAD measurement of the same solid
MASS_REL_TOL = 5e-3       # transformer total: the fused bobbin differs from its closed form by about 0.4 %


def _close(got: float, want: float, rel: float) -> bool:
    return abs(got - want) <= rel * abs(want)


def _template(kind: str) -> dict:
    path = TEMPLATES_DIR / f"{kind}.json"
    return resolve_refs(load_json(path), path.parent)


def run_self_test(use_freecad: bool = True, freecadcmd: Optional[str] = None, emit: Callable[[str], None] = print) -> int:
    """Run the checks, print one line per check, return 0 when all passed and 1 otherwise."""
    results: List[Tuple[bool, str]] = []

    def check(ok: bool, text: str) -> None:
        results.append((bool(ok), text))
        emit(f"{'PASS' if ok else 'FAIL'}  {text}")

    emit(f"aipe-cad {__version__} self-test. Reads only files inside the installed package; writes nothing into the current directory.")
    reference = json.loads(REFERENCE_FILE.read_text(encoding="utf-8"))
    hand, measured = reference["hand"], reference["freecad"]

    # 1. the packaged schemas and templates are present and agree with each other
    resolved = {}
    for kind in KINDS:
        try:
            stored = json.loads((SCHEMA_DIR / f"{kind}.schema.json").read_text(encoding="utf-8"))
            params = _template(kind)
            problems = validate_params(kind, params)
            resolved[kind] = resolve(kind, params, base_dir=TEMPLATES_DIR)
            check(stored == get_schema(kind) and not problems,
                  f"{kind}: packaged schema matches the code, packaged template passes the schema and the derived rules"
                  + (f" ({problems[:2]})" if problems else ""))
        except Exception as exc:  # a missing file or a rule error is a failed check, not a crash
            check(False, f"{kind}: schema/template check raised {type(exc).__name__}: {exc}")

    worker_dir = PACKAGE_DIR / "freecad"
    missing = [n for n in ("worker.py", "build_transformer.py", "build_heatsink.py", "build_assembly.py", "checks.py", "_doc.py",
                           "_shapes.py", "_render.py") if not (worker_dir / n).is_file()]
    check(not missing, "FreeCAD worker scripts are installed with the package" + (f" (missing: {missing})" if missing else ""))

    # 2. the rules reject a parameter set that cannot be built (a self-test that accepts everything proves nothing)
    try:
        bad = copy.deepcopy(_template("heatsink"))
        bad["fins"] = {"thickness": 0.002, "height": 0.02, "pitch": 0.001}     # pitch smaller than the fin thickness
        try:
            resolve("heatsink", bad)
            check(False, "heatsink with a fin pitch smaller than the fin thickness is rejected")
        except ParameterError:
            check(True, "heatsink with a fin pitch smaller than the fin thickness is rejected")
    except Exception as exc:
        check(False, f"rejection check raised {type(exc).__name__}: {exc}")

    # 3. closed-form volumes and masses of the template parts against stored values
    def compare(label: str, getter: Callable[[], float], want: float, rel: float, source: str) -> None:
        try:
            got = float(getter())
            check(_close(got, want, rel), f"{label}: computed {got:.9g}, {source} {want:.9g} (tolerance {rel:g})")
        except Exception as exc:
            check(False, f"{label}: raised {type(exc).__name__}: {exc}")

    hs, tr, cp, asm = (resolved.get(k, {}) for k in ("heatsink", "transformer", "coldplate", "assembly"))
    compare("heat sink volume without holes [m^3]", lambda: hs["analytic"]["volume_without_holes"],
            hand["heatsink_volume_without_holes_m3"]["value"], REL_TOL, "hand calculation")
    compare("transformer core half volume [m^3]", lambda: tr["core"]["half_volume"],
            hand["transformer_core_half_volume_m3"]["value"], hand["transformer_core_half_volume_m3"]["rel_tol"], "hand calculation")
    compare("heat sink body volume with holes [m^3]", lambda: hs["analytic"]["volume_without_holes"] - hs["analytic"]["hole_volume_in_base"],
            measured["heatsink"]["body_volume_m3"], REL_TOL, "stored FreeCAD measurement")
    compare("transformer core half volume [m^3]", lambda: tr["core"]["half_volume"],
            measured["transformer"]["core_half_volume_m3"], REL_TOL, "stored FreeCAD measurement")
    compare("transformer total mass [kg]", lambda: tr["analytic_masses"]["total"],
            measured["transformer"]["total_mass_kg"], MASS_REL_TOL, "stored FreeCAD measurement")
    for key in ("plate_volume", "coolant_volume", "cover_volume"):
        compare(f"cold plate {key.replace('_', ' ')} [m^3]", lambda key=key: cp["analytic"][key],
                measured["coldplate"][f"{key}_m3"], REL_TOL, "stored FreeCAD measurement")
    compare("assembly chassis volume [m^3]", lambda: asm["chassis"]["analytic"]["volume"],
            measured["assembly"]["chassis_volume_m3"], REL_TOL, "stored FreeCAD measurement")

    # 4. FreeCAD, when it is there: build one small model and measure it
    exe = find_freecadcmd(freecadcmd) if use_freecad else None
    geometry_built = False
    if exe is not None:
        work = Path(tempfile.mkdtemp(prefix="aipe-cad-self-test-"))
        try:
            params = copy.deepcopy(_template("heatsink"))
            params.update(devices=[], mounting_holes=None, checks={})
            job = run_job("heatsink", params, work, name="self_test_heatsink", freecadcmd=str(exe),
                          outputs={"render": False, "checks": False}, timeout=600)
            meta = json.loads(Path(job.files["metadata"]).read_text(encoding="utf-8"))
            body = next(b for b in meta["bodies"] if b["name"] == "body")
            step = meta["step_reimport"]
            want = hand["heatsink_volume_without_holes_m3"]["value"]
            geometry_built = True
            check(body["is_valid"] and _close(body["volume_m3"], want, 1e-9) and step["valid"] and step["relative_error"] < 1e-9,
                  f"FreeCAD ({freecad_version(exe)}) built the plain heat sink in a temporary directory: solid valid, "
                  f"volume {body['volume_m3']:.9g} m^3 against hand calculation {want:.9g}, STEP re-import volume equal")
        except Exception as exc:
            geometry_built = True
            check(False, f"FreeCAD was found at {exe} but the heat-sink build failed: {type(exc).__name__}: {str(exc)[:300]}")
        finally:
            shutil.rmtree(work, ignore_errors=True)

    failed = [text for ok, text in results if not ok]
    emit("")
    emit(f"{len(results) - len(failed)} of {len(results)} checks passed.")
    emit("A pass shows: the package is complete (schemas, templates, FreeCAD worker scripts are installed), parameter files are "
         "validated and rejected correctly, and the closed-form volumes and masses of the template transformer, heat sink, cold "
         "plate and chassis equal hand calculations and the values FreeCAD measured on the same models.")
    if geometry_built:
        emit("FreeCAD was found and one model was built and measured. Not shown: the other three kinds, interference and "
             "clearance checks, renders (run `aipe-cad example dab-10kw --out-dir <dir>` for those).")
    else:
        why = "FreeCAD was not used (--no-freecad)" if not use_freecad else "FreeCAD (freecadcmd) was not found on this machine"
        emit(f"NOT shown: no geometry was built and no STEP file was written, because {why}. "
             "`aipe-cad build`, `check` and `example` need FreeCAD 1.x; `aipe-cad find-freecad` reports what is found.")
    return 1 if failed else 0
