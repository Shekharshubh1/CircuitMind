# Current state · v0.2.0

CircuitMind runs locally with FastAPI and plain browser modules. The numerical path works offline. Generative features require a local GGUF or a compatible model API. Start with the README for setup or AGENTS.md for focused edits.

**RAG** — The workbench supports questions with sources from scoped notes or a PDF, TXT or Markdown attachment. LangChain retrieval uses BM25 by default and optionally adds MiniLM. LangGraph routes generation, quotation and abstention. See [RAG.md](RAG.md).

**Verified** — 32 tests with optional MiniLM enabled, all five ngspice sweeps, all five KiCad connectivity checks, browser interactions at four widths, five exports and a five-question local model check. The vision request and speech recognition event used fixtures.

**Model boundary** — Only five ideal topologies are supported. Keep AI suggestions reviewable. Avoid sending untrusted text to ngspice. The application has no public deployment configuration.

**Next useful tests** — Run a labelled set of schematic images against a real vision model, verify microphone dictation on a phone, and compare bench measurements with the single-fault model.

Use `python scripts/context.py faults` to generate a small task brief. Other routes are `rag`, `engine`, `ai`, `api`, `ui` and `kicad`.
