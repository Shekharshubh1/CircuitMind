import os
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from circuitmind.api import app

client = TestClient(app)
remote = {"CM_BASE_URL": "http://localhost:11434/v1", "CM_MODEL": "demo", "CM_VISION": "1"}


class Api(unittest.TestCase):
    @patch.dict(os.environ, {}, clear=True)
    def test_briefs(self):
        for t, k, v in [
            ("RC low-pass 2.2 kHz", "lowpass", 2200),
            ("highpass 100 Hz", "highpass", 100),
            ("5V to 3.3V voltage divider", "divider", 3.3),
            ("amplifier gain 11", "amplifier", 11),
            ("RLC bandpass at 300 Hz", "bandpass", 300)]:
            r = client.post("/api/interpret", json={"text": t})
            self.assertEqual(r.status_code, 200, r.text)
            self.assertEqual((r.json()["kind"], r.json()["target"]), (k, v))

    @patch.dict(os.environ, {}, clear=True)
    def test_offline_errors(self):
        for t in ["", "inverting amplifier gain 5", "boost voltage", "lowpass", "active lowpass 2 kHz"]:
            self.assertEqual(client.post("/api/interpret", json={"text": t}).status_code, 422)
        self.assertEqual(client.post("/api/interpret", json={"image": "data:fake"}).status_code, 422)

    def test_roundtrip(self):
        data = dict(kind="lowpass", target=1000, vin=5)
        result = client.post("/api/simulate", json=data).json()
        self.assertEqual(len(result["plot"]), 121)
        y = result["readings"]["output"]
        r = client.post("/api/diagnose", json=dict(design=data, observations=[dict(metric="output", value=y)]))
        self.assertEqual(r.json()["ranked"][0]["label"], "Nominal")
        self.assertEqual(client.post("/api/simulate", json={**data, "text": ".control"}).status_code, 422)

    @patch.dict(os.environ, remote, clear=True)
    @patch("circuitmind.agent.complete")
    def test_explicit_skips_model(self, complete):
        r = client.post("/api/interpret", json={"text": "non-inverting amplifier with gain 3"})
        self.assertEqual(r.json()["kind"], "amplifier")
        complete.assert_not_called()

    @patch.dict(os.environ, remote, clear=True)
    @patch("circuitmind.agent.complete")
    def test_untrusted_response(self, complete):
        complete.return_value = '{"kind":"lowpass","target":22,"cmd":"bad"}'
        r = client.post("/api/interpret", json={"text": "smooth noise"})
        self.assertEqual(r.status_code, 502)
        complete.return_value = '{"kind":"lowpass","target":22,"parts":{"C1":12}}'
        r = client.post("/api/interpret", json={"text": "smooth noise above 22 Hz"})
        self.assertEqual(r.json()["parts"], {})

    @patch.dict(os.environ, remote, clear=True)
    @patch("circuitmind.agent.httpx.post")
    def test_vision_transport(self, post):
        post.return_value.json.return_value = {"choices": [{"message": {
            "content": '{"kind":"divider","target":2,"parts":{"R1":1500,"R2":1000}}'}}]}
        png = "data:image/png;base64,iVBORw0KGgo="
        r = client.post("/api/interpret", json={"image": png, "text": "Find output"})
        self.assertEqual(r.json()["parts"]["R1"], 1500)
        msg = post.call_args.kwargs["json"]["messages"][-1]["content"]
        self.assertEqual(msg[-1]["image_url"]["url"], png)
        self.assertEqual(client.post("/api/interpret", json={"image": "data:image/png;base64,AAAA"}).status_code, 422)

    @patch.dict(os.environ, {}, clear=True)
    def test_offline_explanation(self):
        r = client.post("/api/explain", json={"kind": "divider", "target": 3.3})
        self.assertIn("R2", r.json()["text"])
