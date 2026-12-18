"""Enumerate preferred values, simulate, rank and independently verify the best fit."""
from bisect import bisect_left
from itertools import product
from math import log10, pi, sqrt

from .domain import AC, LIMITS, NAMES, PARTS, UNITS, Design
from .physics import objective, plot, readings
from .spice import netlist, verify

SERIES = {
    "E12": (10, 12, 15, 18, 22, 27, 33, 39, 47, 56, 68, 82),
    "E24": (10, 11, 12, 13, 15, 16, 18, 20, 22, 24, 27, 30,
            33, 36, 39, 43, 47, 51, 56, 62, 68, 75, 82, 91),
}


def preferred(letter, series):
    lo, hi = LIMITS[letter]
    return [v for e in range(-13, 7) for m in SERIES[series]
            if lo <= (v := float(f"{m}e{e}")) <= hi]


def candidates(d):
    choices = {}
    for name in PARTS[d.kind]:
        if name in d.parts:
            choices[name] = [d.parts[name]]
        elif name == "R1" and d.kind == "bandpass":
            # Series R controls bandwidth, not centre. Select it after L and C.
            continue
        else:
            choices[name] = preferred(name[0], d.series)
    resistors = preferred("R", d.series)
    for values in product(*choices.values()):
        p = dict(zip(choices, values))
        if "R1" not in p:
            r = sqrt(p["L1"] / p["C1"])  # Q close to one
            i = bisect_left(resistors, r)
            p["R1"] = min(resistors[max(0, i-1):i+1], key=lambda x: abs(x-r))
        yield p


def optimize(d: Design) -> dict:
    best = (float("inf"),)
    history = []
    total = 0
    for total, p in enumerate(candidates(d), 1):
        value = objective(d, p)
        error = abs(value/d.target - 1)*100
        if d.kind == "bandpass":
            tie = (round(abs(log10(sqrt(p["L1"]/p["C1"])/p["R1"])), 10),
                   abs(log10(p["R1"]/1000)))
        else:
            tie = abs(log10(p["R1"]/10000))
        score = (round(error, 10), tie)
        if score < best:
            best = score
            history.append(dict(index=total, parts=p, actual=value, error=error))
    win = history[-1]
    # Keep a bounded set of representative improvements even for a large search.
    n = min(5, len(history))
    trace = [history[round(i*(len(history)-1)/max(n-1, 1))] for i in range(n)]
    return {**win, "trace": trace, "evaluated": total, "met": win["error"] <= d.tolerance}


def simulate(d: Design):
    result = optimize(d)
    p = result["parts"]
    if d.kind == "bandpass":
        result["q"] = sqrt(p["L1"]/p["C1"])/p["R1"]
    return {**result, "spec": d.model_dump(), "title": NAMES[d.kind],
            "unit": UNITS[d.kind], "ac": d.kind in AC, "readings": readings(d, p),
            "plot": plot(d, p), "deck": netlist(d, p), "spice": verify(d, p)}
