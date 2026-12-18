"""Backwards-compatible entry for existing integrations using notes.explain."""
from .rag.graph import answer as explain

__all__ = ["explain"]
