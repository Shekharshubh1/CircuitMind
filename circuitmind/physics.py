"""Closed-form responses for the same topologies serialized in spice.py."""
from cmath import phase
from math import degrees, log10, pi, sqrt

from .domain import AC, Design

OPEN_GAIN = 1e7


def objective(d: Design, p: dict) -> float:
    r = p["R1"]
    if d.kind == "divider":
        return d.vin * p["R2"] / (r + p["R2"])
    if d.kind == "amplifier":
        return 1 / (1 / OPEN_GAIN + r / (r + p["R2"]))
    if d.kind == "bandpass":
        return 1 / (2 * pi * sqrt(p["L1"] * p["C1"]))
    return 1 / (2 * pi * r * p["C1"])


def response(d: Design, p: dict, hz: float) -> tuple[complex, float]:
    """Return Vout/Vin and branch current magnitude in mA at the requested drive."""
    if d.kind not in AC:
        y = objective(d, p)
        if d.kind == "divider":
            return complex(y / d.vin), 1000 * d.vin / (p["R1"] + p["R2"])
        return complex(y), 1000 * d.vin * y / (p["R1"] + p["R2"])
    jw = 2j * pi * hz
    zc = 1 / (jw * p["C1"])
    zsum = p["R1"] + zc + jw * p.get("L1", 0)
    load = zc if d.kind == "lowpass" else p["R1"]
    return load / zsum, 1000 * d.vin / abs(zsum)


def readings(d: Design, p: dict) -> dict:
    ratio, ma = response(d, p, d.target)
    data = {"output": abs(ratio) * d.vin, "current": ma}
    if d.kind in AC:
        data.update(phase=degrees(phase(ratio)), upper=abs(response(d, p, 10*d.target)[0])*d.vin)
    return data


def plot(d: Design, p: dict, n=121) -> list:
    if d.kind not in AC:
        gain = response(d, p, 1)[0].real
        return [[d.vin*i/(n-1), gain*d.vin*i/(n-1), 0] for i in range(n)]
    rows = []
    for i in range(n):
        hz = d.target * 10 ** (-2 + 4*i/(n-1))
        ratio, _ = response(d, p, hz)
        rows.append([hz, 20*log10(abs(ratio)), degrees(phase(ratio))])
    return rows
