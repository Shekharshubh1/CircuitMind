# CircuitMind

Design a small analog circuit, inspect its response and work out which measurement will distinguish competing faults. The assistant interprets a brief. The solver chooses parts, calculates the response and can compare it with ngspice.

**Try it** · A 1 kHz low-pass filter with 5 V input selects 10 kΩ and 16 nF. Its nominal corner is 994.72 Hz. If the output at 1 kHz falls to 2.227 V, doubling either part explains the observation. Branch current separates the two possibilities.

## Start locally

Use Python 3.11 or 3.12. From a terminal, run the following commands.

```sh
git clone https://github.com/Shekharshubh1/CircuitMind.git
cd CircuitMind
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m uvicorn circuitmind.api:app --host 127.0.0.1 --port 8000
```

On Windows PowerShell, activate the environment with `.venv\Scripts\Activate.ps1`. Open [the workbench](http://127.0.0.1:8000) or the [interactive API](http://127.0.0.1:8000/docs).

The default mode works without accounts or model downloads. Install the `ngspice` executable on PATH for independent checks. On Debian or Ubuntu, use `sudo apt install ngspice`. Restart the server after changing its environment.

For generative interpretation, explanations and optional schematic images, see [model setup](docs/MODELS.md). A compatible browser can dictate a brief. Review the transcript and the proposed values before running a simulation.

## Ask questions with sources

Open **Ask about this circuit** and try “What happens if I double C1?” Attach a PDF datasheet, Markdown note or text file to bring your own reference. Expand the numbered sources to inspect the matching passages.

LangChain retrieves references and LangGraph routes each question. BM25 works offline. You can enable local MiniLM semantic search and a language model independently. See [RAG setup, limits and workflow](docs/RAG.md).

## A two-minute demonstration

1. Start with the default **RC low-pass filter**. Open **Optimization history** to inspect selected improvements from 36,673 E24 combinations.
2. Switch between **Magnitude**, **Phase** and **Waveform**. Hover or use the arrow keys to read a point. The waveform represents a steady sinusoid at the requested frequency.
3. Open **Fault finder** and choose **Load sample fault**. Both R1 × 2 and C1 × 2 fit. Enter `0.22384` mA under **Branch current** and select **Diagnose**. R1 × 2 becomes the leading explanation. Try `0.44769` mA instead.
4. Use **Export** for a SPICE deck, KiCad concept schematic, SVG, JSON report or CSV sweep.

## Supported designs

| Topology | Target | Example brief |
|---|---|---|
| RC low-pass | Cutoff in Hz | 1 kHz low-pass, R1 = 10 kΩ |
| RC high-pass | Cutoff in Hz | High-pass filter at 120 Hz |
| Series RLC band-pass | Centre in Hz | Band-pass filter at 440 Hz |
| Unloaded divider | Output in V | 5 V to 3.3 V divider |
| Non-inverting amplifier | Gain in V/V | Amplifier gain 11 with 0.2 V input |

These are idealized educational models. The amplifier is a finite-gain controlled source without rails, clipping or bandwidth limits. The schematic uses named ports and embedded symbols. It needs real components, power connections and footprints before PCB work. Arbitrary circuits, distortion analysis and hardware validation are outside this release.

## Verification

```sh
python -m unittest discover -v
python -m pip install playwright
python -m playwright install chromium
python scripts/smoke_ui.py
```

ngspice and KiCad CLI tests skip when their executables are absent. The browser tests start and stop an isolated local server. Set `CHROMIUM_PATH` to use a system Chromium binary.

## Documentation

| Goal | Read |
|---|---|
| Resume work with a short prompt | [AGENTS.md](AGENTS.md) and [current status](docs/STATUS.md) |
| See what changed and why | [Build log](docs/PROGRESS.md) |
| Understand calculations and diagnosis | [Engine](docs/ENGINE.md) |
| Search datasheets or change retrieval | [RAG](docs/RAG.md) |
| Configure a language or vision model | [Models](docs/MODELS.md) |
| Call the service from code | [API](docs/API.md) and [examples](examples/) |

Keep the development server on loopback. It has no user authentication or public deployment controls.
