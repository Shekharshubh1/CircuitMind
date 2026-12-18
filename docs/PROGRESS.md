# Build log

## 19 December 2026 · initial working release

| Commit | What changed | Evidence |
|---|---|---|
| [e1015ab](https://github.com/Shekharshubh1/CircuitMind/commit/e1015ab) | Five circuit models, component search, netlist verification and fault isolation | Nine engine tests. A fractional DC step originally lost the final point. The regression now requires all 121 samples. |
| [52bb73a](https://github.com/Shekharshubh1/CircuitMind/commit/52bb73a) | FastAPI service, small task prompts, GGUF and HTTP adapters | API tests check explicit requests, invalid outputs, and the image payload using a stub. |
| [30d2476](https://github.com/Shekharshubh1/CircuitMind/commit/30d2476) | Interactive lab with plots, schematic, fault demonstration, downloads and examples | Chromium exercised every circuit at 1366, 820, 375 and 320 px. |
| [f2d2d11](https://github.com/Shekharshubh1/CircuitMind/commit/f2d2d11) | Editable KiCad export with embedded symbols | KiCad CLI 10.0.8 produced XML nets for each design. Passive connections and op-amp pin mapping matched the expected nets. |
| [69fb922](https://github.com/Shekharshubh1/CircuitMind/commit/69fb922) | Explicit SI values, bounded reference lookup, qualitative AI explanations and browser dictation | The local model initially confused quantities. Solver-generated figures and a numerical guard now protect displayed design notes. |
| Documentation | Separate setup, engine, API, model, status and task-routing files | Each route points to a focused test command and the relevant sources. |

## Reproducible results

With a 5 V input and E24 values, ngspice 44.2 agreed with the analytical response at 121 points for each row. These are simulations of idealized circuits.

| Circuit | Requested | Achieved | Selected components |
|---|---:|---:|---|
| Low-pass | 1 kHz | 994.718 Hz | 10 kΩ, 16 nF |
| High-pass | 120 Hz | 120.572 Hz | 11 kΩ, 120 nF |
| Band-pass | 440 Hz | 439.393 Hz | 430 Ω, 160 mH, 820 nF |
| Divider | 3.3 V | 3.2971 V | 4.7 kΩ, 9.1 kΩ |
| Amplifier | 11 V/V | 10.99999 V/V | 10 kΩ, 100 kΩ |

A local Qwen2.5 0.5B Instruct test interpreted “A passive filter to keep low frequencies below 350 Hz” as a low-pass design. The solver returned 346.59 Hz. This is a single smoke test. Earlier exploratory prompts produced wrong topology selections and invented values. Users review the fields before simulation.

## Decisions and limits

- The numerical search uses closed-form responses for speed and sends the selected design to ngspice for an independent check. Model output cannot insert SPICE commands.
- The frontend uses native modules, SVG and a shared API origin. Running it requires no Node build or external asset service.
- The API works without external credentials. Images need a compatible vision model. Voice capture depends on browser support. Live vision, physical hardware and microphone accuracy remain unverified.
- Development progress is recorded through small Git commits. Keep STATUS short. Append significant milestones here instead of pasting the full build history into prompts.
