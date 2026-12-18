"""A LangChain retriever with lexical ranking and optional in-memory semantic fusion."""
import re

from langchain_core.documents import Document
from langchain_core.retrievers import BaseRetriever
from langchain_core.vectorstores import InMemoryVectorStore
from rank_bm25 import BM25Plus

from .embeddings import configured

IGNORE = set("""a an the in on with at what this of as is it do i how to does will would you if
               my about me explain why for by or and can that increase change changes happens
               are circuit tell when which should from be affect affects""".split())
DEFAULT_QUERIES = {
    "lowpass": "RC low-pass cutoff capacitor C1 R1",
    "highpass": "RC high-pass cutoff capacitor C1 R1",
    "bandpass": "RLC band-pass resonance centre L1 C1",
    "divider": "voltage divider ratio R1 R2 unloaded",
    "amplifier": "non-inverting amplifier feedback gain R1 R2",
}


def terms(text):
    return [w for w in re.findall(r"[a-z0-9µω]+", text.lower()) if w not in IGNORE]


class CircuitRetriever(BaseRetriever):
    documents: list[Document]
    k: int = 3

    def _get_relevant_documents(self, query, *, run_manager):
        tokens = list(dict.fromkeys(terms(query)))
        if not tokens:
            return []
        bag = [terms(doc.page_content) or ["_"] for doc in self.documents]
        # delta=0 keeps documents with no lexical overlap at zero.
        scores = BM25Plus(bag, delta=0).get_scores(tokens)
        lexical = [int(i) for i in scores.argsort()[::-1] if scores[i] > 0]
        fused = {i: 1/(10+rank) for rank, i in enumerate(lexical)}
        if embed := configured():
            store = InMemoryVectorStore(embedding=embed)
            store.add_documents(self.documents, ids=[str(i) for i in range(len(bag))])
            hits = store.similarity_search_with_score(query, k=8)
            for rank, (doc, similarity) in enumerate(hits):
                if similarity >= 0.38:
                    idx = int(doc.id)
                    fused[idx] = fused.get(idx, 0.0) + 1/(10+rank)
        selected, seen = [], set()
        for idx in sorted(fused, key=fused.get, reverse=True):
            doc = self.documents[idx]
            normalized = " ".join(doc.page_content.lower().split())
            if normalized in seen:
                continue
            seen.add(normalized)
            selected.append(doc)
            if len(selected) == self.k:
                break
        return selected
