"""Retrieve one short reference for a qualitative model explanation."""
import re
from pathlib import Path
import os

from .domain import NAMES, UNITS
from .physics import objective

NOTES = {
    "lowpass": "The capacitor shunts more signal to ground as frequency rises. Doubling R1 or C1 halves the cutoff. Compare the phase before and after the corner.",
    "highpass": "The series capacitor blocks DC. Increasing either component lowers the cutoff. Compare the output one decade above the corner.",
    "bandpass": "The inductor and capacitor cancel at resonance. Increase R1 to broaden the passband. This ideal model omits winding resistance.",
    "divider": "R2 sets the fraction of the input seen at the output. A load in parallel with R2 lowers that voltage. This sweep assumes no load.",
    "amplifier": "The feedback ratio sets the gain. Raising R2 increases it. The simulated dependent source has no supply rails or clipping.",
}


def excerpt(kind):
    """Optional local datasheet excerpts, scoped to a topology, maximum 480 characters."""
    path = os.getenv("CM_REFERENCES")
    if not path:
        return ""
    source = Path(path) / f"{kind}.md"
    if not source.is_file():
        return ""
    with source.open(encoding="utf-8", errors="replace") as f:
        chunks = f.read(16000).split("\n\n")
    terms = set(re.findall(r"[a-z]{4,}", (NAMES[kind]+" "+NOTES[kind]).lower()))
    return max(chunks, key=lambda s: len(terms.intersection(re.findall(r"[a-z]{4,}", s.lower()))))[:480]


def explain(d, parts, generate=None):
    note = NOTES[d.kind]
    source = "Reference notes"
    if generate:
        content = f"{NAMES[d.kind]}. Reference: {note}"
        extra = excerpt(d.kind)
        if extra:
            content += f"\nExcerpt: {extra}"
        reply = generate("explain", content)
        # Numbers come from the solver. Small models can confuse V, Hz and mA.
        if not re.search(r"\d", re.sub(r"\b[RLC][12]\b", "", reply)):
            note = reply
            source = "AI draft" + (f" · {d.kind}.md" if extra else "")
        else:
            source = "Reference notes · model added unverified numbers"
    measured = objective(d, parts)
    return {"text": f"Computed {measured:.5g} {UNITS[d.kind]} for a target of {d.target:g} {UNITS[d.kind]}. {note}",
            "source": source}
