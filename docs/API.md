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

## Questions with sources

`POST /api/ask` accepts a design, a question of up to 360 characters and one optional reference. A blank question requests the general explanation. The original `POST /api/explain` endpoint continues to take a bare design.

```sh
curl -sS http://127.0.0.1:8000/api/ask \
  -H 'Content-Type: application/json' -d @examples/ask.json
```

To attach a file, include an `attachment` object with `name` and `data` fields. Encode bytes as standard base64 without a data URI prefix. See [reference limits](RAG.md).

```python
from base64 import b64encode
from pathlib import Path
import httpx

path = Path("examples/bench.md")
response = httpx.post("http://127.0.0.1:8000/api/ask", json={
    "design": {"kind": "lowpass", "target": 1000},
    "question": "What does the jade calibration check?",
    "attachment": {"name": path.name, "data": b64encode(path.read_bytes()).decode()}
}, timeout=90)
response.raise_for_status()
print(response.json())
```

The response includes `text`, `source`, `route` (answer, extract or abstain) and `citations`. Each retrieved passage includes an ID, name, origin, page, chunk and verbatim excerpt. IDs are local to the response. The source list contains retrieved candidates, so a generated answer may cite only a subset. An abstention has no citations.
