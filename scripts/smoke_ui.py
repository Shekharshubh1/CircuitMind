"""Exercise the browser against a temporary local server. Requires Playwright and Chromium."""
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen
from xml.etree import ElementTree

from playwright.sync_api import expect, sync_playwright


def exercise(base):
    with sync_playwright() as browser_tools:
        browser = browser_tools.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
        page = browser.new_page(viewport={"width": 1366, "height": 900})
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.add_init_script("""window.SpeechRecognition=class {
            start(){this.onstart(); this.onresult({results:[[{transcript:"RC low-pass 1 kHz"}]]}); this.onend()}
        }""")
        page.on("dialog", lambda dialog: dialog.accept())
        page.goto(base)
        page.click("#dictate")
        expect(page.locator("#brief")).to_have_value("RC low-pass 1 kHz")
        expect(page.locator("#metric")).to_contain_text("994.72")
        page.fill("#question", "What happens if I double C1?")
        page.click("#ask")
        expect(page.locator("#explanation")).to_contain_text("halves the cutoff")
        page.locator("#sources summary").first.click()
        expect(page.locator("#sources p").first).to_be_visible()
        page.set_input_files("#paper", {"name": "bench.txt", "mimeType": "text/plain",
                                       "buffer": b"Jade calibration reference <b>ceramic</b>."})
        page.fill("#question", "Jade calibration")
        page.click("#ask")
        expect(page.locator("#sources summary").first).to_contain_text("bench.txt")
        expect(page.locator("#explanation")).to_contain_text("<b>ceramic</b>")
        expect(page.locator("#explanation b")).to_have_count(0)
        page.click("#clearPaper")
        expect(page.locator("#answerPanel")).to_be_hidden()
        page.click("#ask")
        expect(page.locator("#origin")).to_contain_text("No matching reference")
        page.click("#phase")
        expect(page.locator("#readout")).to_contain_text("°")
        page.click("#wave")
        expect(page.locator("#readout")).to_contain_text("V in")
        page.click("#netlist")
        expect(page.locator("#deck")).to_contain_text("R1 in out 10000")
        page.click("#diagram")
        for i, ext in enumerate(["cir", "json", "csv", "svg", "kicad_sch"]):
            page.click("#export")
            with page.expect_download() as download:
                page.locator("#content button").nth(i).click()
            file = download.value
            assert file.suggested_filename.endswith(ext)
            data = file.path().read_text()
            if ext == "json":
                assert json.loads(data)["met"]
            elif ext == "svg":
                ElementTree.fromstring(data)
            elif ext == "kicad_sch":
                assert data.startswith("(kicad_sch")
            elif ext == "cir":
                assert data.endswith(".end\n")
            else:
                assert len(data.splitlines()) == 122
        page.click("#fault")
        page.click("#demo")
        expect(page.locator("#next")).to_contain_text("Branch current")
        page.fill('[name="current"]', "0.22384")
        page.click("#diagnostics .primary")
        expect(page.locator("#finding")).to_contain_text("R1 × 2")
        page.click("#work")
        page.fill("#brief", "A divider from 5 V to 3.3 V")
        page.click("#parse")
        expect(page.locator("#kind")).to_have_value("divider")
        for number, kind in enumerate(["divider", "amplifier", "highpass", "bandpass", "lowpass"], 2):
            page.select_option("#kind", kind)
            page.click("#simulate")
            expect(page.locator("#runName")).to_contain_text(f"RUN {number:02}")
            expect(page.locator("#drawing svg")).to_be_visible()
            expect(page.locator("#error")).to_be_hidden()
            page.click("#explain")
            expect(page.locator("#explanation")).to_be_visible()
            for w in [1366, 820, 375, 320]:
                page.set_viewport_size({"width": w, "height": 820})
                page.wait_for_timeout(70)
                assert page.evaluate("document.documentElement.scrollWidth<=innerWidth"), (kind,w)
        page.click("#pins summary")
        page.fill("#lockR1", "1000")
        page.fill("#lockC1", "1000")
        page.click("#simulate")
        expect(page.locator("#met")).to_have_text("Outside limit")
        assert not errors, errors
        browser.close()
        print("Browser checks passed for 5 topologies, 4 viewport widths, 5 exports and fault isolation.")


if __name__ == "__main__":
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    url = f"http://127.0.0.1:{port}"
    env = {k: v for k, v in os.environ.items() if not k.startswith("CM_")}
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "circuitmind.api:app",
                               "--port", str(port), "--log-level", "warning"],
                              cwd=Path(__file__).resolve().parents[1], env=env)
    try:
        for attempt in range(100):
            try:
                with urlopen(url + "/api/config", timeout=1):
                    break
            except OSError:
                time.sleep(0.1)
        else:
            raise RuntimeError("Server did not start")
        exercise(url)
    finally:
        server.terminate()
        server.wait(timeout=10)
