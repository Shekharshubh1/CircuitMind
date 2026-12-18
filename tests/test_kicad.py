import shutil
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

from circuitmind.design import optimize
from circuitmind.kicad import schematic
from circuitmind.spice import WIRES
from tests.test_engine import DESIGNS


class KiCad(unittest.TestCase):
    def test_stable_schematic(self):
        for design in DESIGNS:
            parts = optimize(design)["parts"]
            result = schematic(design, parts)
            self.assertEqual(result, schematic(design, parts))
            self.assertIn("(lib_symbols", result)
            self.assertEqual(result.count("("), result.count(")"))

    @unittest.skipUnless(shutil.which("kicad-cli"), "KiCad CLI missing")
    def test_connectivity(self):
        for d in DESIGNS:
            with self.subTest(d=d.kind), TemporaryDirectory() as tmp:
                source = Path(tmp, "circuit.kicad_sch")
                output = Path(tmp, "nets.xml")
                source.write_text(schematic(d, optimize(d)["parts"]))
                subprocess.run(["kicad-cli", "sch", "export", "netlist", "--format",
                                "kicadxml", "-o", str(output), str(source)], check=True, timeout=30)
                found = {}
                for net in ElementTree.parse(output).findall("nets/net"):
                    for node in net.findall("node"):
                        key = node.attrib["ref"]
                        found.setdefault(key, {})[node.attrib["pin"]] = net.attrib["name"].strip("/")
                for branch in WIRES[d.kind]:
                    ref, n1, n2 = branch.split()
                    self.assertCountEqual(found[ref].values(), [n1, n2])
                if d.kind == "amplifier":
                    self.assertEqual(found["U1"], {"1": "in", "2": "fb", "3": "out"})
