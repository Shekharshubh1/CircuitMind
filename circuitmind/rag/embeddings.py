"""Optional offline sentence embeddings. No downloads or remote inference on request."""
from functools import lru_cache
import os
from pathlib import Path

from langchain.embeddings import Embeddings
import numpy as np


class MiniLM(Embeddings):
    def __init__(self, path):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self.tokenizer = Tokenizer.from_file(str(path / "tokenizer.json"))
        self.tokenizer.enable_truncation(max_length=256)
        self.tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")
        opts = ort.SessionOptions()
        opts.intra_op_num_threads = 2
        self.model = ort.InferenceSession(str(path / "model_quantized.onnx"), opts,
                                          providers=["CPUExecutionProvider"])

    def embed_documents(self, texts):
        result = []
        for start in range(0, len(texts), 16):
            enc = self.tokenizer.encode_batch(texts[start:start+16])
            inputs = {name: np.array([getattr(row, key) for row in enc], dtype=np.int64)
                      for name, key in [("input_ids", "ids"), ("attention_mask", "attention_mask"),
                                        ("token_type_ids", "type_ids")]}
            hidden = self.model.run(["last_hidden_state"], inputs)[0]
            mask = inputs["attention_mask"][:, :, None]
            vectors = (hidden*mask).sum(1)/np.maximum(mask.sum(1), 1)
            vectors /= np.maximum(np.linalg.norm(vectors, axis=1, keepdims=True), 1e-12)
            result.extend(vectors.tolist())
        return result

    def embed_query(self, text):
        return self.embed_documents([text])[0]


@lru_cache(maxsize=1)
def load(path):
    try:
        return MiniLM(Path(path))
    except Exception as exc:
        raise ValueError("MiniLM could not start. Check CM_EMBED_DIR or unset it for BM25.") from exc


def configured():
    path = os.getenv("CM_EMBED_DIR")
    return load(path) if path else None
