# CircuitMind | start here

Read `docs/STATUS.md` and one relevant row below. Run `python scripts/context.py ai` or substitute another area for a route capped at 1,600 characters. Use `git status -sb` to see local edits. The full history, charts, generated files and other subsystems are unnecessary for most changes.

| Task | Start with | Test |
|---|---|---|
| New topology or part limit | docs/ENGINE.md, circuitmind/domain.py | tests.test_engine |
| Search or sweep | circuitmind/{design,physics,spice}.py | tests.test_engine |
| Diagnose | circuitmind/faults.py, web/diagnose.js | tests.test_engine.Engine.test_fault_isolation |
| Document retrieval or graph | docs/RAG.md, circuitmind/rag/graph.py, web/research.js | tests.test_rag |
| AI or images | docs/MODELS.md, circuitmind/agent.py, circuitmind/prompts/ | tests.test_api |
| HTTP | docs/API.md, circuitmind/api.py | tests.test_api |
| UI | web/app.js, then draw.js, ui.js or lab.css as needed | scripts/smoke_ui.py |
| Run locally | README.md | python -m unittest discover -v |

Use `python -m unittest <test>` for a focused run. Run the full suite before release. Keep all physical values in SI except branch current (mA) and phase (degrees). Only numeric templates may reach ngspice. Keep secrets, weights and screenshots out of commits. Update the short status file when behavior changes.
