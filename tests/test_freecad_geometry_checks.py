"""Geometry checks against the input parameters and hand calculations (marker ``freecad``).

The expected numbers in this file are typed in from the parameter files and
worked out by hand (comments show the arithmetic); they do not come from the
parameter layer, so a mistake shared by ``aipe_cad.params`` and the FreeCAD
builders would still be caught.
"""
import copy
import json
from pathlib import Path

import pytest

from aipe_cad.params import load_json, resolve

pytestmark = pytest.mark.freecad

SCALING = Path(__file__).resolve().parents[1] / "examples" / "scaling"


def _body(meta, name):
    return next(b for b in meta["bodies"] if b["name"] == name)


def _plain_heatsink(example_params):
    params = copy.deepcopy(example_params("heatsink"))
    params["devices"] = []
    params["mounting_holes"] = None
    params["checks"] = {}
    return params


def test_heatsink_dimensions_volume_and_mass_by_hand(build, example_params):
    result, meta, _ = build("heatsink", _plain_heatsink(example_params), "g_heatsink_plain")
    body = _body(meta, "body")
    assert meta["invalid_shapes"] == [] and body["is_valid"] and body["solid_count"] == 1
    # 80 x 80 x 8 mm base on z = 0..8 mm, 35 mm fins below it
    assert body["bbox_m"] == pytest.approx([-0.040, -0.040, -0.035, 0.040, 0.040, 0.008], abs=1e-9)
    # base 80*80*8 = 51 200 mm^3; 12 fins of 60*1.5*35 = 3 150 mm^3 -> 37 800 mm^3; total 89 000 mm^3
    assert body["volume_m3"] == pytest.approx(89.0e-6, rel=1e-9)
    # 89.0 cm^3 * 2.70 g/cm^3 = 240.3 g
    assert body["mass_kg"] == pytest.approx(0.2403, rel=1e-9)
    # centre of mass: (51.2 * 4 mm + 37.8 * (-17.5 mm)) / 89.0 = -5.1315 mm
    assert body["centre_of_mass_m"][2] == pytest.approx(-5.1315e-3, abs=1e-7)
    assert meta["step_reimport"]["valid"] and meta["step_reimport"]["solids"] == 1


def test_heatsink_follows_changed_inputs(build, example_params):
    params = _plain_heatsink(example_params)
    params["base"].update(length=0.100, thickness=0.010)
    params["fins"] = {"thickness": 0.002, "height": 0.050, "pitch": 0.008}   # count = floor((80-2)/8)+1 = 10
    _, meta, _ = build("heatsink", params, "g_heatsink_changed")
    body = _body(meta, "body")
    assert body["bbox_m"] == pytest.approx([-0.050, -0.040, -0.050, 0.050, 0.040, 0.010], abs=1e-9)
    # base 100*80*10 = 80 000 mm^3; 10 fins of 100*2*50 = 10 000 mm^3 -> 100 000 mm^3; total 180 000 mm^3
    assert body["volume_m3"] == pytest.approx(180.0e-6, rel=1e-9)


def test_transformer_core_dimensions_and_datasheet_mass(build, example_params):
    _, meta, _ = build("transformer", example_params("transformer"), "g_transformer")
    assert meta["invalid_shapes"] == []
    assert all(b["is_valid"] and b["solid_count"] == 1 for b in meta["bodies"])
    lower, upper = _body(meta, "core_lower"), _body(meta, "core_upper")
    # E 65/32/27: A = 65.2 mm wide, F = 27.4 mm deep, B = 32.6 mm per half, mating plane at z = 0
    assert lower["bbox_m"] == pytest.approx([-0.0326, -0.0137, -0.0326, 0.0326, 0.0137, 0.0], abs=1e-9)
    assert upper["bbox_m"] == pytest.approx([-0.0326, -0.0137, 0.0, 0.0326, 0.0137, 0.0326], abs=1e-9)
    # half volume: 65.2*27.4*32.6 - 2 * 12.1*27.4*22.2 = 58 239.0 - 14 720.4 = 43 518.6 mm^3
    assert lower["volume_m3"] == pytest.approx(43.5186e-6, rel=1e-5)
    # the sharp-cornered block model is heavier than the data-sheet set (approx. 394 g) but within 10 %
    set_mass = lower["mass_kg"] + upper["mass_kg"]
    assert 0.394 < set_mass < 1.10 * 0.394
    # windings stay inside the window: |x| <= C/2 = 22.1 mm, |z| <= D = 22.2 mm
    for name in ("primary", "secondary", "outer_wrap", "bobbin"):
        box = _body(meta, name)["bbox_m"]
        assert box[0] >= -0.0221 and box[3] <= 0.0221 and box[2] >= -0.0222 and box[5] <= 0.0222, name


def test_step_file_has_named_products_and_render_is_an_image(build, example_params):
    result, meta, _ = build("heatsink", example_params("heatsink"), "g_heatsink_render", outputs={"render": True})
    step = Path(result.files["step"]).read_text(encoding="utf-8", errors="replace")
    assert step.startswith("ISO-10303-21;")
    for body in meta["bodies"]:
        if body["role"] in ("solid", "fluid"):
            assert f"PRODUCT('{body['name']}'" in step, body["name"]
    assert "render_error" not in result.files, result.files.get("render_error")
    png = Path(result.files["render_png"]).read_bytes()
    assert png[:8] == b"\x89PNG\r\n\x1a\n" and len(png) > 20_000


@pytest.mark.parametrize("kind,stem,size_m,mass_range_kg", [
    # E 42/21/20: A + 2*12 mm plate margin, F + flange overhang, see the parameter file
    ("transformer", "transformer-e42", (0.042 + 0.024, None, None), (0.15, 0.26)),
    ("transformer", "transformer-e100x3", (0.1003 + 0.024, None, None), (5.0, 7.0)),
    # 300 x 300 base; 15 mm base + 80 mm fins + devices above
    ("heatsink", "heatsink-300mm", (0.300, 0.300, None), (8.0, 9.5)),
])
def test_scaling_examples_build_as_valid_solids(build, kind, stem, size_m, mass_range_kg):
    params = load_json(SCALING / f"{stem}.json")
    resolved = resolve(kind, params)
    result, meta, checks = build(kind, params, f"g_{stem}")
    assert result.ok and meta["invalid_shapes"] == []
    assert meta["step_reimport"]["valid"] and meta["step_reimport"]["relative_error"] < 1e-9
    assert meta["step_reimport"]["solids"] == meta["totals"]["body_count"]
    assert checks["summary"]["interference_count"] == 0 and checks["summary"]["fit_failures"] == 0
    for got, want in zip(meta["totals"]["size_m"], size_m):
        if want is not None:
            assert got == pytest.approx(want, abs=1e-9)
    assert mass_range_kg[0] < meta["totals"]["mass_kg"] < mass_range_kg[1]
    if kind == "transformer":
        assert meta["totals"]["mass_kg"] == pytest.approx(resolved["analytic_masses"]["total"], rel=1e-2)
