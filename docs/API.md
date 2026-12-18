# Local API

Start the service as described in the [README](../README.md). API bodies use JSON. The interactive schema is at [localhost:8000/docs](http://127.0.0.1:8000/docs).

| Method and path | Body | Output |
|---|---|---|
| GET /api/config | None | Mode, vision flag, availability of ngspice |
| POST /api/interpret | text plus optional image data URI | Proposed design for user review |
| POST /api/simulate | Design | Parts, error, trace, readings, sweep, SPICE deck and verification |
| POST /api/diagnose | design and observations | Ranked hypotheses, next measurement, ambiguity and fit flags |
| POST /api/explain | Design | Explanation and source |
| POST /api/kicad | Design | Editable .kicad_sch text in source |

## Design object

`kind` is one of `lowpass`, `highpass`, `bandpass`, `divider`, `amplifier`. Set `target` in Hz, volts or V/V as appropriate. Optional fields are `vin` (default 5 V), `series` (E24 or E12), `tolerance` (default 2 percent), and `parts` (fixed values in Ω, F and H). Unspecified parts are searched. Extra fields are rejected.

Run from the repository root with a second terminal.

```sh
curl -sS http://127.0.0.1:8000/api/interpret \
  -H 'Content-Type: application/json' -d '{"text":"5 V to 3.3 V divider"}'

curl -sS http://127.0.0.1:8000/api/simulate \
  -H 'Content-Type: application/json' -d @examples/lowpass.json

curl -sS http://127.0.0.1:8000/api/diagnose \
  -H 'Content-Type: application/json' -d @examples/fault.json
```

AC `plot` rows contain [Hz, gain dB, phase degrees]. DC rows contain [input V, output V, 0]. The compact browser CSV omits the unused DC phase. `met` describes the nominal design error limit and is independent of `spice.status`. Only `verified` indicates that ngspice matched the analytical result.

## Observations

Use an array of objects like `{"metric":"current","value":0.22384}`. Each metric can be supplied once. Use `output` in volts, `current` in mA, `phase` in degrees and `upper` for volts at ten times the target frequency. Phase and upper apply only to filters. Current refers to the amplifier feedback branch or the series current for the other models.

Validation errors return 422. An unsupported content type returns 415. Missing or excessive request lengths return 413. Model errors return 502. Responses contain a human-readable `detail` field on errors.
