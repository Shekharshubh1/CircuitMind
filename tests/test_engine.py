import math
import shutil
import unittest

from circuitmind.design import optimize, simulate
from circuitmind.domain import Design, Diagnosis
from circuitmind.faults import diagnose
from circuitmind.physics import objective, readings
from circuitmind.spice import verify

DESIGNS = [Design(kind=k, target=v) for k, v in [
    ("lowpass", 1000), ("highpass", 120), ("bandpass", 440),
    ("divider", 3.3), ("amplifier", 11)]]


class Engine(unittest.TestCase):
    def test_cutoff(self):
        for kind, sign in [("lowpass", -1), ("highpass", 1)]:
            d = Design(kind=kind, target=1e3, vin=1, parts={"R1": 1e3, "C1": 1/(2e6*math.pi)})
            y = readings(d, d.parts)
            self.assertAlmostEqual(y["output"], 1/math.sqrt(2))
            self.assertAlmostEqual(y["phase"], 45*sign)
            self.assertEqual(optimize(d)["evaluated"], 1)

    def test_divider(self):
        self.assertEqual(objective(DESIGNS[3], {"R1": 1e3, "R2": 1e3}), 2.5)

    def test_invalid_input(self):
        for bad in [dict(target=5), dict(target=float("nan")), dict(target=2, parts={"R1": -1}),
                    dict(target=2, parts={"C1": 1e-6}), dict(target=2, spice="shell")]:
            with self.assertRaises(ValueError):
                Design(kind="divider", **bad)

    def test_search(self):
        for d in DESIGNS:
            with self.subTest(d=d.kind):
                result = optimize(d)
                self.assertTrue(result["met"])
                self.assertGreater(result["evaluated"], 20)
                self.assertLessEqual(result["error"], result["trace"][0]["error"])

    def test_fixed_and_missed(self):
        d = Design(kind="lowpass", target=1000, parts={"R1": 1000, "C1": 1e-6})
        self.assertFalse(optimize(d)["met"])

    def test_fault_isolation(self):
        d = DESIGNS[0]
        p = optimize(d)["parts"]
        obs = readings(d, {**p, "R1": 2*p["R1"]})
        data = [dict(metric="output", value=obs["output"])]
        first = diagnose(Diagnosis(design=d, observations=data))
        self.assertTrue(first["ambiguous"])
        self.assertEqual(first["next"], "current")
        data.append(dict(metric="current", value=obs["current"]))
        second = diagnose(Diagnosis(design=d, observations=data))
        self.assertEqual(second["ranked"][0]["label"], "R1 × 2")
        self.assertFalse(second["ambiguous"])

    def test_unknown_fault(self):
        q = Diagnosis(design=DESIGNS[0], observations=[dict(metric="output", value=90)])
        self.assertTrue(diagnose(q)["outside"])

    @unittest.skipUnless(shutil.which("ngspice"), "ngspice missing")
    def test_spice_parity(self):
        for d in DESIGNS:
            with self.subTest(d=d.kind):
                result = simulate(d)
                self.assertEqual(result["spice"]["status"], "verified", result["spice"])
                self.assertEqual(result["spice"]["points"], 121)
                self.assertTrue(result["deck"].endswith(".end\n"))

    @unittest.skipUnless(shutil.which("ngspice"), "ngspice missing")
    def test_fractional_dc_sweep(self):
        d = Design(kind="divider", target=0.5, vin=3.333)
        self.assertEqual(verify(d, {"R1": 1e3, "R2": 1e3})["status"], "verified")
