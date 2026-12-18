"""SPICE serialization is deliberately one-way. Only fixed templates and finite numbers run."""
import math
import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from .domain import AC, Design
from .physics import OPEN_GAIN, response

WIRES = {
    "lowpass": ("R1 in out", "C1 out 0"),
    "highpass": ("C1 in out", "R1 out 0"),
    "bandpass": ("L1 in mid", "C1 mid out", "R1 out 0"),
    "divider": ("R1 in out", "R2 out 0"),
    "amplifier": ("R1 fb 0", "R2 out fb"),
}


def netlist(d: Design, p: dict) -> str:
    lines = [f"CircuitMind {d.kind}", f"Vin in 0 DC {d.vin:.12g} AC 1"]
    for wire in WIRES[d.kind]:
        lines.append(f"{wire} {p[wire.split()[0]]:.12g}")
    if d.kind == "amplifier":
        lines.append(f"Eop out 0 in fb {OPEN_GAIN:g}")
    if d.kind in AC:
        lines.extend([f".ac dec 30 {d.target/100:.12g} {100*d.target:.12g}",
                      ".print ac vr(out) vi(out)"])
    else:
        lines.extend([f".dc Vin 0 {d.vin*(1+1e-9):.14g} {d.vin/120:.14g}", ".print dc v(out)"])
    return "\n".join([*lines, ".end", ""])


def verify(d: Design, p: dict) -> dict:
    exe = shutil.which("ngspice")
    if not exe:
        return {"status": "unavailable", "points": 0}
    text = netlist(d, p)
    head, sweep = text.split(".print", 1)[0].strip().rsplit("\n", 1)
    expr = "real(v(out)) imag(v(out))" if d.kind in AC else "v(out)"
    deck = f"{head}\n.control\nset numdgt=15\nset wr_singlescale\n{sweep[1:]}\nwrdata check.txt {expr}\nquit\n.endc\n.end\n"
    try:
        with TemporaryDirectory() as folder:
            Path(folder, "check.cir").write_text(deck)
            subprocess.run([exe, "-n", "-b", "check.cir"], cwd=folder, timeout=4,
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            rows = Path(folder, "check.txt").read_text().strip().splitlines()
            error = 0.0
            if len(rows) != 121:
                raise ValueError("Unexpected sweep length")
            for i, row in enumerate(rows):
                x, *values = map(float, row.split())
                ac = d.kind in AC
                expected_x = d.target * 10**(-2+i/30) if ac else d.vin*i/120
                if (len(values) != (2 if ac else 1) or not all(map(math.isfinite, [x, *values]))
                        or not math.isclose(x, expected_x, rel_tol=1e-7, abs_tol=1e-12)):
                    raise ValueError("Unexpected sweep data")
                y = response(d, p, x)[0] * (1 if ac else x)
                error = max(error, abs(complex(*values) - y))
            return {"status": "verified" if error <= 1e-6 else "mismatch",
                    "points": len(rows), "max_error_v": error}
    except (OSError, subprocess.SubprocessError, ValueError):
        return {"status": "failed", "points": 0}
