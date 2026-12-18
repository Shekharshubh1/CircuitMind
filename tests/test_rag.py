"""Routing, isolation, prompt limits and retrieval quality. Offline unless explicitly enabled."""
import base64
from io import BytesIO
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient
from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from circuitmind.agent import ModelError
from circuitmind.api import app
from circuitmind.domain import Design
from circuitmind.rag.documents import Attachment, corpus
from circuitmind.rag.graph import answer
from circuitmind.rag.retrieve import CircuitRetriever

LOW = Design(kind="lowpass", target=1000, parts={"R1": 10000, "C1": 16e-9})
client = TestClient(app)


def attachment(data, name="notes.txt"):
    return Attachment(name=name, data=base64.b64encode(data).decode())


def sample_pdf():
    pdf = PdfWriter()
    pdf.add_blank_page(300, 300)
    page = pdf.add_blank_page(300, 300)
    font = DictionaryObject({NameObject("/Type"): NameObject("/Font"),
                             NameObject("/Subtype"): NameObject("/Type1"),
                             NameObject("/BaseFont"): NameObject("/Helvetica")})
    page[NameObject("/Resources")] = DictionaryObject({
        NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})})
    stream = DecodedStreamObject()
    stream.set_data(b"BT /F1 11 Tf 15 250 Td (Jade calibration uses a ceramic reference.) Tj ET")
    page[NameObject("/Contents")] = pdf._add_object(stream)
    out = BytesIO()
    pdf.write(out)
    return out.getvalue()


@patch.dict(os.environ, {}, clear=True)
class RetrievalTests(unittest.TestCase):
    def test_topology_specific_queries(self):
        for kind, question, expected in [
            ("lowpass", "How does increasing C1 affect cutoff?", "halves"),
            ("highpass", "Why does it block DC?", "blocks DC"),
            ("bandpass", "bandwidth quality factor", "broadens"),
            ("divider", "external load resistance", "loading"),
            ("amplifier", "why clip at supply rails?", "saturation")]:
            with self.subTest(kind=kind):
                hits = CircuitRetriever(documents=corpus(kind)).invoke(question)
                self.assertIn(expected, hits[0].page_content)
                self.assertLessEqual(len(hits), 3)
                self.assertTrue(all(d.metadata["name"] in [kind+".md", "common.md"] for d in hits))

    def test_no_evidence_skips_generation(self):
        generate = Mock()
        result = answer(LOW, LOW.parts, generate, "cricket tournament")
        generate.assert_not_called()
        self.assertEqual(result["route"], "abstain")
        self.assertEqual(result["citations"], [])

    def test_success_and_prompt_bound(self):
        model = Mock(return_value="Increasing C1 lowers the cutoff [1].")
        extra = attachment(("Capacitor cutoff details. " * 300).encode())
        result = answer(LOW, LOW.parts, model, "What happens to the cutoff when C1 increases?", extra)
        self.assertEqual(result["route"], "answer")
        self.assertIn("994.72 Hz", result["text"])
        self.assertEqual(model.call_count, 1)
        self.assertLess(len(model.call_args.args[1]), 1800)
        self.assertTrue(all(len(c["excerpt"]) <= 420 for c in result["citations"]))

    def test_close_paraphrase_can_use_retrieved_source(self):
        gen = Mock(return_value="Doubling C1 halves the cutoff frequency.")
        result = answer(LOW, LOW.parts, gen, "What happens if I double C1?")
        self.assertEqual(result["route"], "answer")
        self.assertIn("matched by text", result["source"])
        self.assertTrue(result["text"].endswith("[1]"))

    def test_reject_invalid_generations(self):
        for draft in ("Invented 95 volts [1]", "No evidence [77]", "[1] [1]", "No sources here"):
            result = answer(LOW, LOW.parts, lambda *_: draft, "cutoff")
            self.assertEqual(result["route"], "extract")
            self.assertNotIn(draft, result["text"])

    def test_unreachable_model(self):
        result = answer(LOW, LOW.parts, Mock(side_effect=ModelError("offline")), "cutoff")
        self.assertIn("unavailable", result["source"])
        self.assertEqual(result["route"], "extract")

    def test_pdf_page_and_request_isolation(self):
        body = {"design": LOW.model_dump(), "question": "Jade calibration"}
        ref = attachment(sample_pdf(), "bench.pdf")
        r = client.post("/api/ask", json={**body, "attachment": ref.model_dump()})
        self.assertEqual(r.status_code, 200, r.text)
        citation = r.json()["citations"][0]
        self.assertEqual((citation["page"], citation["name"]), (2, "bench.pdf"))
        self.assertIn("ceramic reference", citation["excerpt"])
        self.assertEqual(client.post("/api/ask", json=body).json()["route"], "abstain")

    def test_local_files_refresh_and_isolation(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ, {"CM_REFERENCES": tmp}):
            path = Path(tmp) / "lowpass.md"
            path.write_text("Jade calibration is nominal.")
            self.assertEqual(answer(LOW, LOW.parts, question="Jade")["citations"][0]["origin"], "local")
            self.assertNotIn("Jade", str(corpus("divider")))
            path.write_text("Ruby calibration")
            self.assertFalse(answer(LOW, LOW.parts, question="Jade")["citations"])

    def test_invalid_uploads(self):
        for invalid in [dict(name="../input.txt", data="WA=="), dict(name="input.txt", data="bad!"),
                        dict(name="a.pdf", data="WA=="), dict(name="data.txt", data=""),
                        dict(name="program.py", data="WA==")]:
            r = client.post("/api/ask", json={"design": LOW.model_dump(), "attachment": invalid})
            self.assertEqual(r.status_code, 422)

    def test_old_api_routes_through_graph(self):
        r = client.post("/api/explain", json=LOW.model_dump())
        self.assertEqual(r.json()["citations"][0]["name"], "lowpass.md")
        self.assertEqual(r.json()["route"], "extract")


class SemanticTests(unittest.TestCase):
    @unittest.skipUnless(os.getenv("CM_EMBED_DIR"), "enable optional MiniLM to run this test")
    def test_real_dense_search(self):
        from circuitmind.rag.embeddings import configured
        vector = configured().embed_query("capacitor")
        self.assertEqual(len(vector), 384)
        self.assertAlmostEqual(sum(n*n for n in vector), 1)
        result = CircuitRetriever(documents=corpus("lowpass")).invoke("capacitance and resistance")
        self.assertEqual(result[0].metadata["name"], "lowpass.md")
