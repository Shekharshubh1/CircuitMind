"""Small, bounded model calls. The model proposes parameters and has no simulator access."""
import base64
import binascii
import json
import os
import re
from functools import lru_cache
from pathlib import Path
from threading import Lock

import httpx
from pydantic import Field

from .domain import AC, NAMES, UNITS, Design, StrictModel
from .physics import objective, readings

PROMPTS = Path(__file__).with_name("prompts")
LOCK = Lock()


class Brief(StrictModel):
    text: str = Field(default="", max_length=1600)
    image: str | None = Field(default=None, max_length=2_800_000)


class ModelError(Exception):
    pass


def mode():
    if os.getenv("CM_GGUF"):
        return "Local GGUF"
    if os.getenv("CM_BASE_URL") and os.getenv("CM_MODEL"):
        return "Model API"
    return "Offline rules"


def vision():
    return mode() == "Model API" and os.getenv("CM_VISION") == "1"


@lru_cache(maxsize=1)
def local_model():
    from llama_cpp import Llama
    return Llama(model_path=os.environ["CM_GGUF"], n_ctx=2048, verbose=False,
                 n_threads=min(os.cpu_count() or 2, 6))


def complete(task, text, image=None):
    system = (PROMPTS/f"{task}.txt").read_text(encoding="utf-8")
    content = text if not image else [
        {"type": "text", "text": text or "Read this schematic."},
        {"type": "image_url", "image_url": {"url": image}}]
    args = dict(messages=[{"role": "system", "content": system},
                          {"role": "user", "content": content}],
                temperature=0, max_tokens=190)
    if task == "design":
        args["response_format"] = {"type": "json_object"}
    try:
        if mode() == "Local GGUF":
            if task == "design":
                args["response_format"]["schema"] = {
                    "type": "object",
                    "properties": {
                        "kind": {"enum": [*NAMES, "unsupported"]},
                        "target": {"type": "number"},
                        "vin": {"type": "number"},
                        "parts": {"type": "object", "properties": {
                            k: {"type": "number"} for k in ("R1", "R2", "C1", "L1")
                        }, "additionalProperties": False},
                    }, "required": ["kind", "target", "vin", "parts"],
                    "additionalProperties": False,
                }
            with LOCK:
                result = local_model().create_chat_completion(**args)
        else:
            url = os.environ["CM_BASE_URL"].rstrip("/") + "/chat/completions"
            headers = {}
            if key := os.getenv("CM_API_KEY"):
                headers["Authorization"] = f"Bearer {key}"
            response = httpx.post(url, headers=headers, timeout=60,
                                  json={"model": os.environ["CM_MODEL"], **args})
            response.raise_for_status()
            result = response.json()
        content = result["choices"][0]["message"]["content"]
        if not isinstance(content, str) or not content.strip():
            raise ValueError
        return content.strip()
    except Exception as exc:
        raise ModelError("Model unavailable or returned an invalid reply. Check model settings or use the form.") from exc


def offline(text):
    t = text.lower().replace("-", " ")
    kinds = [k for k, pattern in {
        "lowpass": r"low\s*pass|\blpf\b", "highpass": r"high\s*pass|\bhpf\b",
        "bandpass": r"band\s*pass|\bbpf\b", "divider": r"divider|divide|step down",
        "amplifier": r"non\s*inverting|amplifier|amplify|\bgain\b",
    }.items() if re.search(pattern, t)]
    if len(kinds) != 1 or re.search(r"(?<!non )\binverting\b|\b(active|second order|butterworth)\b", t):
        raise ValueError("Choose a simple RC low-pass, RC high-pass, series RLC band-pass, divider or non-inverting amplifier.")
    kind = kinds[0]
    volts = [float(v) for v in re.findall(r"(\d+(?:\.\d+)?)\s*v(?:olts?)?\b", t)]
    vin = volts[0] if volts else 5
    if kind in AC:
        m = re.search(r"(\d+(?:\.\d+)?)\s*([km]?)hz\b", t)
        if not m:
            raise ValueError("Include a frequency, for example 2.2 kHz.")
        target = float(m[1])*{"": 1, "k": 1e3, "m": 1e6}[m[2]]
    elif kind == "divider":
        if len(volts) != 2:
            raise ValueError("Give input then output, for example 5 V to 3.3 V divider.")
        target = volts[1]
    else:
        m = re.search(r"gain\s*(?:of|=)?\s*(\d+(?:\.\d+)?)|([\d.]+)\s*[x×]", t)
        if not m:
            raise ValueError("Include a gain, for example gain 11.")
        target = float(m[1] or m[2])
    return Design(kind=kind, target=target, vin=vin)


def interpret(brief):
    if not brief.text.strip() and not brief.image:
        raise ValueError("Enter a brief or attach a schematic.")
    if brief.image:
        if not vision():
            raise ValueError("Enable a vision-capable model to import an image.")
        header, _, data = brief.image.partition(",")
        magic = {"data:image/png;base64": b"\x89PNG\r\n\x1a\n",
                 "data:image/jpeg;base64": b"\xff\xd8\xff"}.get(header)
        try:
            if not magic or not base64.b64decode(data, validate=True).startswith(magic):
                raise ValueError("Use a PNG or JPEG schematic.")
        except binascii.Error as exc:
            raise ValueError("Invalid image encoding.") from exc
    if mode() == "Offline rules":
        return offline(brief.text)
    # Explicit simple briefs have a lossless parser. Skip a paid model round trip.
    fixed = re.search(r"(?i)\b[rcl][12]\b|ohms?|Ω|\d\s*[numµpk]?[fh]\b", brief.text)
    if not brief.image and not fixed:
        try:
            return offline(brief.text)
        except ValueError:
            pass
    try:
        data = json.loads(complete("design", brief.text, brief.image))
        if not brief.image and not fixed and isinstance(data, dict):
            data.pop("parts", None)
        return Design.model_validate(data)
    except ValueError as exc:
        raise ModelError("Could not map the response to a supported circuit. Specify topology and target or use the form.") from exc


def explain(d, parts):
    facts = {"circuit": NAMES[d.kind], "requested": d.target, "actual": objective(d, parts),
             "unit": UNITS[d.kind], "input_V": d.vin, "parts_SI": parts, "readings": readings(d, parts)}
    if mode() == "Offline rules":
        return {
            "lowpass": "The capacitor shunts more signal to ground as frequency rises. Doubling R1 or C1 halves the cutoff. Compare the phase before and after the corner.",
            "highpass": "The series capacitor blocks DC. Increasing either component lowers the cutoff. Compare the output one decade above the corner.",
            "bandpass": "The inductor and capacitor cancel at resonance. Increase R1 to broaden the passband. This ideal model omits winding resistance.",
            "divider": "R2 sets the fraction of the input seen at the output. A load in parallel with R2 lowers that voltage. This sweep assumes no load.",
            "amplifier": "The feedback ratio sets the gain. Raising R2 increases it. The simulated dependent source has no supply rails or clipping.",
        }[d.kind]
    return complete("explain", json.dumps(facts, separators=(",", ":")))
