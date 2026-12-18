# Ask about a circuit

CircuitMind uses LangChain to split and search documents and LangGraph to decide whether to generate an answer, quote a passage or report insufficient evidence. The numerical solver supplies the design result separately.

## First query

1. Install the current [requirements](../requirements.txt) and start the server as described in the [README](../README.md).
2. Run the default 1 kHz RC low-pass simulation.
3. Under **Ask about this circuit**, enter “What happens if I double C1?” and select **Ask**.
4. Expand the source labelled **[1]**. The RC time constant doubles and the nominal cutoff halves. The computed figure at the start of the answer describes the current simulation. To simulate the change, fix R1 at 10,000 Ω and C1 at 32 nF, then run again.

The base installation searches terms locally with BM25. Without a configured model, it quotes the best match. A [configured language model](MODELS.md) enables generated answers. Retrieval and generation are independent settings.

## Optional semantic search

From the repository root, activate the environment and run the following commands.

```sh
python -m pip install -r requirements-semantic.txt
python scripts/fetch_embeddings.py
export CM_EMBED_DIR="$PWD/models/minilm"
python -m uvicorn circuitmind.api:app --host 127.0.0.1 --port 8000
```

In PowerShell use `$env:CM_EMBED_DIR = "$PWD\models\minilm"`. The downloader verifies SHA-256 hashes for the [MiniLM tokenizer and quantized ONNX weights](https://huggingface.co/Xenova/all-MiniLM-L6-v2) before installation. An upstream file change requires reviewing the checksums. Unset `CM_EMBED_DIR` to return to lexical search.

The optional encoder runs on CPU with 384-dimensional normalized vectors. LangChain's in-memory vector store ranks passages by cosine similarity. The retriever combines ranks from BM25 and the eight strongest semantic candidates, ignoring similarities below 0.38. Reciprocal rank contributions are 1/(10 + zero-based rank). These are retrieval heuristics, not calibrated confidence levels.

## References and privacy

| Source | How to provide it | Scope |
|---|---|---|
| Built-in handbook | Included under `circuitmind/rag/knowledge/` | Current topology plus common simulation notes |
| Local collection | Set `CM_REFERENCES` to a directory outside the repository | Files named after the topology or `shared`, with .md, .txt or .pdf extensions |
| Attachment | Select **Attach reference** | One selected document sent with each question until removed or the page reloads |

For a divider, the local files can be named `divider.pdf` and `shared.md`. Use UTF-8 text or a text-based, unencrypted PDF. Each document must fit within 2,000,000 bytes, 30 PDF pages, 60,000 extracted characters per page and 120 passages. Image-only PDFs need OCR before import. Source cards show the filename, origin, passage number and PDF page when available.

The server builds a request-local index. Only the optional encoder is cached. No uploaded document, vector collection or chat history is saved by the app. Keep provider tracing off for private references. A configured remote language model can receive the current question and matching passages. Only use material you are authorized to share. The server is intended for local use with trusted documents.

## Execution

```mermaid
flowchart TD
    A[Compute nominal result] --> B[Retrieve up to three passages]
    B -->|No evidence| C[Explain the gap]
    B -->|No model| D[Quote the best passage]
    B -->|Evidence and model| E[Generate once]
    E --> F[Check figures and citation IDs]
    F -->|Accept| G[Show draft and sources]
    F -->|Reject or model unavailable| D
```

The graph uses one bounded model call at most. The question is capped at 360 characters. The splitter limits each passage to 420 characters with up to 55 characters of overlap within a paragraph. The model never receives the entire sweep, repository, previous questions or original PDF as a prompt.

Model-provided citation IDs must exist and share vocabulary with the answer. A draft without IDs for a specific question can be linked to the top passage if it has at least three distinct content terms and at least 80% occur in that passage. The interface labels this match. A reply with additional numerical figures, a missing or invalid source match, or only citation markers falls back to reference text. A citation helps you check a claim. These checks do not establish that every statement follows from its source.

## Focused maintenance

```sh
python scripts/context.py rag
python -m unittest tests.test_rag -v
```

Use `CM_EMBED_DIR` during the tests to exercise the optional real encoder. The [API guide](API.md) includes a reproducible request.

## Retrieval evaluation

Run `python -m scripts.evaluate_retrieval` from the project root. It ignores local references and uses 15 labelled development questions spanning the five topologies. Set `CM_EMBED_DIR` to compare BM25 and hybrid ranking. Top 1 and Top 3 count how often the designated passage appears within those ranks. MRR@3 averages its reciprocal rank, with zero for a miss.

Both configurations initially ranked the expected passage first on 14 of 15 questions. The resonance query preferred a phase discussion. After clarifying the two handbook passages, both rank the intended passage first on all 15 development questions. This small set was used to tune the text. It does not estimate accuracy on new datasheets or measure generated answer correctness. BM25 remains the default because the semantic model added no ranking improvement on this set.
