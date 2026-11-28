# Scaling probes

Three parameter files that exercise the same generators well below and well above the 10 kW example.
They are **geometric probes with round numbers, not designed components**: no electrical, magnetic or
thermal sizing stands behind them. CI builds each one with FreeCAD and checks that every body is a valid
solid, that nothing interferes and that the STEP file re-imports with the same volume
(`tests/test_freecad_geometry_checks.py`).

| file | model | approximate mass |
| --- | --- | --- |
| `transformer-e42.json` | E 42/21/20-class core set, 16:8 turns | 0.20 kg |
| `transformer-e100x3.json` | three stacked E 100/60/28-class sets (one core body, 82.5 mm deep), 12:6 turns | 6.0 kg |
| `heatsink-300mm.json` | 300 x 300 mm plate-fin sink, 38 fins of 80 mm, six TO-247-4L devices | 8.6 kg |

```bash
aipe-cad build transformer examples/scaling/transformer-e100x3.json --out-dir out/scaling
```

What these probes do not cover (planar magnetics, power modules, busbars, enclosures) is listed in
[`docs/scope-and-scaling.md`](../../docs/scope-and-scaling.md).
