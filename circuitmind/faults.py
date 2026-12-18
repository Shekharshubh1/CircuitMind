"""Single-component fault isolation with an explicit, finite hypothesis set."""
from itertools import combinations
from math import exp, sqrt

from .design import optimize
from .domain import Diagnosis
from .physics import readings

# Resolution floors in V, mA, degrees and V respectively.
FLOORS = {"output": 0.002, "current": 0.001, "phase": 1, "upper": 0.002}
FACTORS = (0.1, 0.5, 2, 10)


def sigma(metric, expected):
    return 1.0 if metric == "phase" else max(FLOORS[metric], 0.02*abs(expected))


def distance(metric, a, b):
    return abs(a-b) / max(sigma(metric, a), sigma(metric, b))


def diagnose(request: Diagnosis):
    d = request.design
    p = optimize(d)["parts"]
    observed = {o.metric: o.value for o in request.observations}
    cases = [("Nominal", p)]
    for name, value in p.items():
        for factor in FACTORS:
            cases.append((f"{name} × {factor:g}", {**p, name: value*factor}))
    hypotheses = []
    for label, parts in cases:
        y = readings(d, parts)
        loss = sum(((v-y[k])/sigma(k, y[k]))**2 for k, v in observed.items())
        hypotheses.append({"label": label, "predicted": y, "loss": loss})
    hypotheses.sort(key=lambda h: h["loss"])
    minimum = hypotheses[0]["loss"]
    weights = [exp(-0.5*(h["loss"]-minimum)) for h in hypotheses]
    total = sum(weights)
    for h, w in zip(hypotheses, weights):
        h["weight"] = w/total
    # Prefer measurements that separate plausible pairs by several noise widths.
    scores = {}
    for k in FLOORS:
        if k in observed or k not in hypotheses[0]["predicted"]:
            continue
        scores[k] = sum(a["weight"] * b["weight"] *
                        min(10, distance(k, a["predicted"][k], b["predicted"][k]))
                        for a, b in combinations(hypotheses, 2))
    outside = sqrt(minimum/len(observed)) > 4
    best = max(scores, key=scores.get) if scores else None
    if outside or not best or scores[best] < 0.01:
        best = None
    return {"ranked": hypotheses, "next": best, "outside": outside,
            "ambiguous": hypotheses[0]["weight"] < 0.9}
