"""The self-test command: passes without FreeCAD, says what it did not show, fails on a real defect."""
import json
import os
from pathlib import Path

import pytest

from aipe_cad import cli, selftest

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "dab-10kw"


def _body(meta, name):
    return next(b for b in meta["bodies"] if b["name"] == name)


def test_self_test_passes_without_freecad_and_says_so(capsys, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert cli.main(["self-test", "--no-freecad"]) == 0
    out = capsys.readouterr().out
    assert "FAIL" not in out and out.count("PASS") == 15
    assert "NOT shown: no geometry was built" in out
    assert os.listdir(tmp_path) == []          # nothing written into the current directory


def test_self_test_without_freecad_on_path_is_a_pass_with_a_statement(monkeypatch):
    monkeypatch.setattr(selftest, "find_freecadcmd", lambda explicit=None: None)
    lines = []
    assert selftest.run_self_test(emit=lines.append) == 0
    assert any("FreeCAD (freecadcmd) was not found on this machine" in line for line in lines)


def test_self_test_fails_when_a_stored_value_does_not_match(monkeypatch, tmp_path):
    reference = json.loads(selftest.REFERENCE_FILE.read_text(encoding="utf-8"))
    reference["freecad"]["coldplate"]["coolant_volume_m3"] *= 1.001
    altered = tmp_path / "reference.json"
    altered.write_text(json.dumps(reference), encoding="utf-8")
    monkeypatch.setattr(selftest, "REFERENCE_FILE", altered)
    lines = []
    assert selftest.run_self_test(use_freecad=False, emit=lines.append) == 1
    assert [line for line in lines if line.startswith("FAIL")] == [line for line in lines if "cold plate coolant volume" in line]


def test_self_test_fails_when_a_packaged_file_is_missing(monkeypatch, tmp_path):
    monkeypatch.setattr(selftest, "TEMPLATES_DIR", tmp_path)   # no templates there
    lines = []
    assert selftest.run_self_test(use_freecad=False, emit=lines.append) == 1


def test_stored_freecad_values_equal_the_recorded_example():
    """The reference shipped in the wheel is a copy of what FreeCAD measured on the recorded example."""
    stored = json.loads(selftest.REFERENCE_FILE.read_text(encoding="utf-8"))["freecad"]
    meta = {k: json.loads((EXAMPLE / f"{n}.metadata.json").read_text(encoding="utf-8"))
            for k, n in (("transformer", "dab_transformer"), ("heatsink", "dab_heatsink"), ("coldplate", "dab_coldplate"), ("assembly", "dab_10kw_assembly"))}
    assert stored["transformer"]["core_half_volume_m3"] == _body(meta["transformer"], "core_lower")["volume_m3"]
    assert stored["transformer"]["total_mass_kg"] == meta["transformer"]["totals"]["mass_kg"]
    assert stored["heatsink"]["body_volume_m3"] == _body(meta["heatsink"], "body")["volume_m3"]
    for key, body in (("plate_volume_m3", "plate"), ("coolant_volume_m3", "coolant"), ("cover_volume_m3", "cover")):
        assert stored["coldplate"][key] == _body(meta["coldplate"], body)["volume_m3"]
    assert stored["assembly"]["chassis_volume_m3"] == _body(meta["assembly"], "chassis.plate")["volume_m3"]


@pytest.mark.freecad
def test_self_test_with_freecad_builds_and_measures_one_model(capsys, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert cli.main(["self-test"]) == 0
    out = capsys.readouterr().out
    assert out.count("PASS") == 16 and "built the plain heat sink" in out and "NOT shown: no geometry" not in out
    assert os.listdir(tmp_path) == []
