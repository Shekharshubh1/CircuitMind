# Simulation and fault isolation

## Design loop

1. Validate a `Design` in `circuitmind/domain.py`. Filters take 1 Hz to 1 MHz. The input spans 0.01 to 24 V. Divider output must be at least 1 mV and strictly below the input. Amplifier gain spans (1, 100].
2. Generate nominal E12 or E24 combinations in `design.py`. Fixed values can fall between series entries. Search bounds are 1 Ω to 10 MΩ, 1 pF to 1 mF and 1 µH to 1 H. A fully fixed design runs once.
3. Evaluate each candidate analytically, minimizing absolute relative error. Prefer R1 near 10 kΩ on ties. For RLC, choose the nearest standard R to √(L/C) unless fixed, then break equal frequency errors by proximity to Q = 1 and R = 1 kΩ. Return the closest result even when it misses the error limit. The UI displays up to five improving candidates.
4. Compute 121 samples in `physics.py`. If available, `spice.py` runs the winning design through an independent ngspice sweep. It verifies every sample on the same grid. Candidate search uses equations, so SPICE is invoked once per run.

The error limit is a target deviation percentage. It does not model manufacturing variation.

## Transfer functions

Use s = j2πf. The filter output is measured across the final shunt element.

| Circuit | Response or gain | Design quantity |
|---|---|---|
| Low-pass | 1 / (1 + sRC) | 1 / (2πRC) |
| High-pass | sRC / (1 + sRC) | 1 / (2πRC) |
| Band-pass | R / (R + sL + 1/(sC)) | 1 / (2π√(LC)) |
| Divider | R2 / (R1 + R2) | Vin × gain |
| Amplifier | 1 / (1/A + R1/(R1 + R2)) | Gain, A = 10⁷ |

AC sweeps cover two decades either side of the requested frequency at 30 intervals per decade. SPICE uses an AC input of 1 V to compare the complex transfer function directly. Displayed output and current use the specified input peak amplitude. The waveform combines the calculated gain and phase at the target. DC sweeps cover zero through Vin. A small upper-bound margin prevents floating-point rounding from dropping the final DC sample.

A verified result requires 121 matching abscissae and maximum absolute output error at most 1 µV. Missing ngspice, tool failure and mismatches have separate states. The process receives a numeric template in a temporary directory with a four-second timeout. Raw uploaded decks and model-written commands are never executed.

## Diagnosis

`faults.py` compares the nominal circuit and four alternatives per component, multiplying one part at a time by 0.1, 0.5, 2 or 10. It ranks the squared residuals normalized by a 2% scale, with floors of 2 mV, 0.001 mA or 1° for phase. Relative weights use exp(−Δloss/2). They describe this small candidate set.

For every unused reading, compute the weighted pairwise separation between candidates in noise widths, capped at ten per pair. The greatest useful separation determines the next measurement. A best-fit normalized RMS residual above four produces a no-close-match warning. Multiple faults, parasitics, saturation and broken connections can fall outside the model.

The default demonstration deliberately makes R1 and C1 indistinguishable from voltage alone. Both cases have the same RC product, but doubling R1 halves the branch current relative to doubling C1.

## Editing a schematic

`kicad.py` embeds concept symbols with named ports `in`, `out`, `0` and, where needed, `mid` or `fb`. The op amp has three signal pins. The SPICE deck includes its own source. The KiCad drawing leaves the input as a port. The integration test exports KiCad XML and checks each component's nets against the SPICE wiring table.
