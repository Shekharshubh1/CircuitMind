"""Editable concept schematics with embedded symbols, no external library required."""
from uuid import NAMESPACE_URL, uuid5

from .domain import Design

FONT = "(effects (font (size 1.27 1.27)))"
STROKE = "(stroke (width 0.254) (type default)) (fill (type none))"
BODY = {
    "R": "(-5.08,0) (-4,1.6) (-2,-1.6) (0,1.6) (2,-1.6) (4,1.6) (5.08,0)",
    "C": "(-5.08,0) (-1,0) (-1,3) (-1,-3)| (1,3) (1,-3) (1,0) (5.08,0)",
    "L": "(-5.08,0) (-5.08,1) (-4,2) (-3.5,2) (-2.54,1) (-2.54,0) (-2.54,1) (-1.5,2) (-1,2) (0,1) (0,0) (0,1) (1,2) (1.5,2) (2.54,1) (2.54,0) (2.54,1) (3.5,2) (4,2) (5.08,1) (5.08,0)",
    "U": "(-5.08,-7.62) (-5.08,7.62) (5.08,0) (-5.08,-7.62)",
}


def uid(key):
    return str(uuid5(NAMESPACE_URL, "circuitmind/" + key))


def symbol(letter):
    graphics = []
    for line in BODY[letter].split("|"):
        pts = " ".join("(xy " + p.strip("()").replace(",", " ") + ")" for p in line.split())
        graphics.append(f"(polyline (pts {pts}) {STROKE})")
    if letter == "U":
        pins = [(-10.16, 2.54, 0, "+"), (-10.16, -2.54, 0, "-"), (10.16, 0, 180, "OUT")]
    else:
        pins = [(-10.16, 0, 0, "~"), (10.16, 0, 180, "~")]
    for n, (x, y, a, name) in enumerate(pins, 1):
        graphics.append(f'(pin passive line (at {x} {y} {a}) (length 5.08) '
                        f'(name "{name}" {FONT}) (number "{n}" {FONT}))')
    return f'''(symbol "CircuitMind:{letter}" (pin_numbers hide) (pin_names (offset 0.6))
      (in_bom yes) (on_board no)
      (property "Reference" "{letter}" (at 0 6 0) {FONT})
      (property "Value" "{letter}" (at 0 -6 0) {FONT})
      (symbol "{letter}_1_1" {" ".join(graphics)}))'''


def human(n):
    for factor, suffix in [(1e6, "M"), (1e3, "k"), (1, ""), (1e-3, "m"),
                           (1e-6, "u"), (1e-9, "n"), (1e-12, "p")]:
        if n >= factor:
            return f"{n/factor:.9g}{suffix}"
    raise ValueError("Part outside supported range")


def schematic(d: Design, parts: dict) -> str:
    """Input and output are named ports. All coordinates in mm on a 1.27 mm grid."""
    root = uid(d.kind)
    body, used = [], set()

    def place(name, x, y, angle=0):
        letter = name[0]
        used.add(letter)
        value = human(parts[name]) if letter != "U" else "Ideal op amp"
        gap = 11 if letter == "U" else 5.08
        dx, dy = (0, gap) if not angle else (10.16, 1.27)
        ident = uid(d.kind + name)
        pin_ids = " ".join(f'(pin "{n}" (uuid "{uid(ident+str(n))}"))'
                           for n in range(1, 4 if letter == "U" else 3))
        body.append(f'''(symbol (lib_id "CircuitMind:{letter}") (at {x} {y} {angle}) (unit 1)
         (in_bom yes) (on_board no) (uuid "{ident}")
         (property "Reference" "{name}" (at {x+dx:g} {y-dy:g} 0) {FONT})
         (property "Value" "{value}" (at {x+dx:g} {y+dy:g} 0) {FONT})
         {pin_ids} (instances (project "CircuitMind" (path "/{root}" (reference "{name}") (unit 1)))))''')

    def label(name, x, y):
        body.append(f'(label "{name}" (at {x} {y} 0) (effects (font (size 1.27 1.27)) '
                    f'(justify left bottom)) (uuid "{uid(name+str(x)+str(y))}"))')

    def wire(*coords):
        for (x1, y1), (x2, y2) in zip(coords, coords[1:]):
            body.append(f'(wire (pts (xy {x1} {y1}) (xy {x2} {y2})) (stroke (width 0) '
                        f'(type default)) (uuid "{uid(str((x1,y1,x2,y2)))}"))')

    def junction(x, y):
        body.append(f'(junction (at {x} {y}) (diameter 0) (color 0 0 0 0) (uuid "{uid(str((x,y)))}"))')

    if d.kind == "amplifier":
        place("U1", 127, 76.2)
        place("R2", 127, 104.14)
        place("R1", 91.44, 104.14)
        wire((88.9, 73.66), (116.84, 73.66))
        label("in", 88.9, 73.66)
        wire((137.16, 76.2), (152.4, 76.2), (165.1, 76.2))
        junction(152.4, 76.2)
        label("out", 165.1, 76.2)
        wire((152.4, 76.2), (152.4, 104.14), (137.16, 104.14))
        wire((101.6, 104.14), (109.22, 104.14), (116.84, 104.14))
        wire((109.22, 104.14), (109.22, 78.74), (116.84, 78.74))
        junction(109.22, 104.14)
        label("fb", 109.22, 78.74)
        wire((81.28, 104.14), (71.12, 104.14))
        label("0", 71.12, 104.14)
    else:
        first = {"highpass": "C1", "bandpass": "L1"}.get(d.kind, "R1")
        shunt = {"lowpass": "C1", "divider": "R2"}.get(d.kind, "R1")
        place(first, 101.6, 76.2)
        wire((76.2, 76.2), (91.44, 76.2))
        label("in", 76.2, 76.2)
        if d.kind == "bandpass":
            place("C1", 134.62, 76.2)
            wire((111.76, 76.2), (124.46, 76.2))
            label("mid", 111.76, 76.2)
            start = 144.78
        else:
            start = 111.76
        wire((start, 76.2), (157.48, 76.2), (177.8, 76.2))
        junction(157.48, 76.2)
        label("out", 177.8, 76.2)
        place(shunt, 157.48, 101.6, 270)
        wire((157.48, 76.2), (157.48, 91.44))
        wire((157.48, 111.76), (157.48, 121.92))
        label("0", 157.48, 121.92)
    libs = " ".join(symbol(k) for k in sorted(used))
    return f'''(kicad_sch (version 20231120) (generator "circuitmind")
      (uuid "{root}") (paper "A4")
      (title_block (title "CircuitMind - {d.kind}") (comment 1 "Concept only. Named ports in, out, 0. No footprints."))
      (lib_symbols {libs})
      {chr(10).join(body)}
      (sheet_instances (path "/" (page "1"))))
'''
