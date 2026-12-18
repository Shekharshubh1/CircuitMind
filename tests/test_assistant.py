import unittest

from circuitmind.briefs import offline
from circuitmind.notes import explain


class Assistant(unittest.TestCase):
    def test_explicit_components(self):
        result = offline("1 kHz low-pass filter, R1 = 10 kΩ and C1 = 16 nF")
        self.assertEqual(result.parts, {"R1": 10000, "C1": 16e-9})

    def test_units(self):
        for request in ("1 kHz highpass R1 = 1 nF", "2 Hz lowpass with 2 nF",
                        "1 kHz lowpass C1 = 200 M", "2 Hz lowpass with C1 = 2 nF, C1 = 10 nF"):
            with self.assertRaises(ValueError):
                offline(request)

    def test_numeric_guard(self):
        d = offline("5 V to 3.3 V divider")
        result = explain(d, {"R1": 4700, "R2": 9100}, lambda *_: "The current is 88 A.")
        self.assertNotIn("88 A", result["text"])
        self.assertIn("unverified", result["source"])
        result = explain(d, {"R1": 4700, "R2": 9100}, lambda *_: "Try increasing R1.")
        self.assertIn("Try increasing R1", result["text"])
