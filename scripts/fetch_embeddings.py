"""Fetch the optional quantized MiniLM graph and tokenizer. Verify both before use."""
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen

DEST = Path(__file__).resolve().parents[1] / "models" / "minilm"
BASE = "https://huggingface.co/Xenova/all-MiniLM-L6-v2/resolve/main/"
FILES = {
    "tokenizer.json": "da0e79933b9ed51798a3ae27893d3c5fa4a201126cef75586296df9b4d2c62a0",
    "onnx/model_quantized.onnx": "afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1",
}


def fetch():
    DEST.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=DEST) as tmp:
        for name, expected in FILES.items():
            dest = DEST / Path(name).name
            if dest.exists() and hashlib.sha256(dest.read_bytes()).hexdigest() == expected:
                continue
            with urlopen(BASE + name, timeout=90) as response:
                data = response.read(32 * 1024 * 1024)
            if hashlib.sha256(data).hexdigest() != expected:
                raise SystemExit(f"Checksum mismatch for {name}. No unverified file installed.")
            path = Path(tmp) / dest.name
            path.write_bytes(data)
            path.replace(dest)
    print(f"Verified MiniLM files in {DEST}")


if __name__ == "__main__":
    fetch()
