"""Lossless paths for simple requests keep values out of model completions."""
import re

from .domain import AC, Design

KIND_PATTERNS = {
    "lowpass": r"low\s*pass|\blpf\b",
    "highpass": r"high\s*pass|\bhpf\b",
    "bandpass": r"band\s*pass|\bbpf\b",
    "divider": r"divider|divide|step down|two resistors",
    "amplifier": r"non\s*inverting|amplifier|amplify|\bgain\b",
}
PART_HINT = re.compile(r"\b[rcl][12]\b|ohms?|Ω|\d\s*[numµpk]?[fh]\b", re.I)
PREFIX = {"": 1, "p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "μ": 1e-6,
          "m": 1e-3, "k": 1000, "K": 1000, "M": 1e6}
NUMBER = r"(?:\d+(?:\.\d+)?|\.\d+)"
PART = re.compile(rf"\b([RrCcLl][12])\s*(?:=|:|is|of)?\s*({NUMBER})\s*"
                  r"([pnuµμmkKM]?)\s*(Ω|[Oo]hms?|[FfHh])?(?!\w)")


def fixed_parts(text):
    found = {}
    for name, raw, prefix, unit in PART.findall(text):
        name = name.upper()
        if not unit and name[0] != "R":
            raise ValueError("Specify F or H for capacitors and inductors.")
        if unit and unit.lower() not in {"C": ["f"], "L": ["h"], "R": ["ω", "ohm", "ohms"]}[name[0]]:
            raise ValueError(f"Check units for {name}.")
        if name in found:
            raise ValueError(f"Only specify {name} once.")
        found[name] = float(f"{float(raw)*PREFIX[prefix]:.12g}")
    return found


def offline(text):
    t = text.lower().replace("-", " ")
    kinds = [k for k, pattern in KIND_PATTERNS.items() if re.search(pattern, t)]
    if len(kinds) != 1 or re.search(r"(?<!non )\binverting\b|\b(active|second order|butterworth)\b", t):
        raise ValueError("Choose an RC low-pass, RC high-pass, series RLC band-pass, divider or non-inverting amplifier.")
    kind = kinds[0]
    volts = [float(v) for v in re.findall(rf"({NUMBER})\s*v(?:olts?)?\b", t)]
    vin = volts[0] if volts else 5
    if kind in AC:
        matches = re.findall(rf"({NUMBER})\s*([km]?)hz\b", t)
        if len(matches) != 1:
            raise ValueError("Include one frequency, for example 2.2 kHz.")
        number, prefix = matches[0]
        target = float(number)*{"": 1, "k": 1e3, "m": 1e6}[prefix]
    elif kind == "divider":
        if len(volts) != 2:
            raise ValueError("Give input then output, for example 5 V to 3.3 V divider.")
        target = volts[1]
    else:
        m = re.search(rf"gain\s*(?:of|=)?\s*({NUMBER})|({NUMBER})\s*[x×]", t)
        if not m:
            raise ValueError("Include a gain, for example gain 11.")
        target = float(m[1] or m[2])
    parts = fixed_parts(text)
    if PART_HINT.search(text) and not parts:
        raise ValueError("Label fixed parts, for example R1 = 10 kΩ or C1 = 22 nF.")
    return Design(kind=kind, target=target, vin=vin, parts=parts)
