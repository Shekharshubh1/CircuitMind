"""Local API. Static assets share the API origin. No model key is exposed to the page."""
import os
import shutil
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from . import __version__, agent
from .rag.graph import Question, answer
from .design import optimize, simulate
from .domain import Design, Diagnosis
from .faults import diagnose
from .kicad import schematic

app = FastAPI(title="CircuitMind", version=__version__)


@app.middleware("http")
async def bounds(request: Request, call_next):
    if request.method == "POST":
        length = request.headers.get("content-length", "")
        if not length.isdecimal() or int(length) > 2_810_000:
            return JSONResponse({"detail": "Please send a PNG or JPEG below 2 MB."}, 413)
        if request.headers.get("content-type", "").split(";")[0] != "application/json":
            return JSONResponse({"detail": "Expected a JSON body."}, 415)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    if request.url.path not in {"/docs", "/redoc"}:
        response.headers["Content-Security-Policy"] = "default-src 'self'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'"
    return response


@app.exception_handler(RequestValidationError)
async def invalid(_, error):
    first = error.errors()[0]
    path = ".".join(map(str, first["loc"][1:]))
    return JSONResponse({"detail": f"{path} {first['msg']}".strip()}, 422)


@app.exception_handler(agent.ModelError)
async def bad_model(_, error):
    return JSONResponse({"detail": str(error)}, 502)


@app.exception_handler(ValueError)
async def bad_value(_, error):
    return JSONResponse({"detail": str(error).split("\n")[0]}, 422)


@app.get("/api/config")
def config():
    return {"mode": agent.mode(), "vision": agent.vision(), "spice": bool(shutil.which("ngspice")),
            "retrieval": "BM25 + MiniLM" if os.getenv("CM_EMBED_DIR") else "BM25"}


@app.post("/api/interpret", response_model=Design)
def interpret(brief: agent.Brief):
    return agent.interpret(brief)


@app.post("/api/simulate")
def run(design: Design):
    return simulate(design)


@app.post("/api/diagnose")
def investigate(request: Diagnosis):
    return diagnose(request)


@app.post("/api/kicad")
def export_schematic(design: Design):
    return {"source": schematic(design, optimize(design)["parts"])}


@app.post("/api/explain")
def explain(design: Design):
    return ask(Question(design=design))


@app.post("/api/ask")
def ask(request: Question):
    design = request.design
    generate = None if agent.mode() == "Offline rules" else agent.complete
    return answer(design, optimize(design)["parts"], generate, request.question, request.attachment)


app.mount("/", StaticFiles(directory=Path(__file__).resolve().parent.parent/"web", html=True), name="web")
