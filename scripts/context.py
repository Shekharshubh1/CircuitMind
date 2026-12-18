"""Print a small, deterministic work brief without loading the repository into a prompt."""
import argparse
import ast
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
ROUTES = {
    "rag": ("docs/RAG.md", "python -m unittest tests.test_rag",
            "circuitmind/rag/documents.py circuitmind/rag/retrieve.py circuitmind/rag/embeddings.py circuitmind/rag/graph.py web/research.js"),
    "engine": ("docs/ENGINE.md", "python -m unittest tests.test_engine",
               "circuitmind/domain.py circuitmind/physics.py circuitmind/design.py circuitmind/spice.py"),
    "faults": ("docs/ENGINE.md", "python -m unittest tests.test_engine.Engine.test_fault_isolation",
               "circuitmind/faults.py circuitmind/physics.py web/diagnose.js"),
    "ai": ("docs/MODELS.md", "python -m unittest tests.test_assistant tests.test_api",
           "circuitmind/agent.py circuitmind/briefs.py circuitmind/notes.py circuitmind/prompts/design.txt circuitmind/prompts/explain.txt"),
    "api": ("docs/API.md", "python -m unittest tests.test_api",
            "circuitmind/api.py circuitmind/domain.py"),
    "ui": ("README.md", "python scripts/smoke_ui.py",
           "web/index.html web/app.js web/draw.js web/diagnose.js web/ui.js web/voice.js web/lab.css"),
    "kicad": ("docs/ENGINE.md", "python -m unittest tests.test_kicad",
              "circuitmind/kicad.py circuitmind/spice.py tests/test_kicad.py"),
}


def brief(area):
    guide, test, paths = ROUTES[area]
    lines = [f"CircuitMind / {area}", f"Guide  {guide}", f"Check  {test}",
             "Values use SI except current in mA and phase in degrees.",
             "Preserve the typed simulator boundary. Keep model data out of commands."]
    try:
        head = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                                       stderr=subprocess.DEVNULL, text=True).strip()
        lines.insert(1, f"Revision  {head}")
    except (OSError, subprocess.CalledProcessError):
        pass
    for name in paths.split():
        path = ROOT / name
        if not path.is_file():
            raise SystemExit(f"Update route for missing file {name}")
        lines.append(name)
        if path.suffix == ".py":
            tree = ast.parse(path.read_text(encoding="utf-8"))
            symbols = [node.name for node in tree.body if isinstance(
                node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
            lines.append("  " + ", ".join(symbols))
    return "\n".join(lines)[:1600]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("area", choices=ROUTES)
    print(brief(parser.parse_args().area))
