"""Reproducible passage-ranking check. Run with python -m scripts.evaluate_retrieval."""
import os
from unittest.mock import patch

from circuitmind.rag.documents import corpus
from circuitmind.rag.retrieve import CircuitRetriever

# Known-answer probes for the bundled handbook. Neither LLM output nor external files are used.
CASES = [
    ("lowpass", "What happens if I double C1?", 1),
    ("lowpass", "Why is output phase negative at the corner?", 2),
    ("lowpass", "Two faults have identical voltage. Which reading separates them?", 3),
    ("highpass", "Why does the capacitor block DC?", 1),
    ("highpass", "Does the output lead the input?", 2),
    ("highpass", "Can current distinguish a change in R1 from a change in C1?", 3),
    ("bandpass", "What determines resonance?", 1),
    ("bandpass", "How does resistance affect bandwidth and Q?", 2),
    ("bandpass", "Which side of resonance has negative phase?", 3),
    ("divider", "What is the unloaded output ratio?", 1),
    ("divider", "How much does an external load matter?", 2),
    ("divider", "What if both resistors scale together?", 3),
    ("amplifier", "Which resistor sets the feedback gain?", 1),
    ("amplifier", "Why might an op amp clip at its supply rails?", 2),
    ("amplifier", "What limits the amplifier frequency range?", 3),
]


def evaluate():
    ranks = []
    for kind, query, target in CASES:
        hits = CircuitRetriever(documents=corpus(kind)).invoke(query)
        rank = next((i for i, doc in enumerate(hits, 1)
                     if doc.metadata["name"] == kind+".md" and doc.metadata["chunk"] == target), 0)
        ranks.append(rank)
        if rank != 1:
            print(f"  {kind} | expected passage {target} | rank {rank or 'miss'} | {query}")
    size = len(ranks)
    mrr = sum(1/r for r in ranks if r)/size
    print(f"Top 1 {ranks.count(1)}/{size}   Top 3 {sum(bool(r) for r in ranks)}/{size}   MRR@3 {mrr:.3f}")


if __name__ == "__main__":
    with patch.dict(os.environ, {"CM_REFERENCES": ""}):
        with patch.dict(os.environ, {"CM_EMBED_DIR": ""}):
            print("BM25")
            evaluate()
        if os.getenv("CM_EMBED_DIR"):
            print("BM25 + MiniLM")
            evaluate()
