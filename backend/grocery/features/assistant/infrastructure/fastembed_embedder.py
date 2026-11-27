"""Adapter: Hugging Face embedding model, run locally with fastembed (ONNX, CPU)."""

from pathlib import Path

import numpy as np

DEFAULT_MODEL = "BAAI/bge-small-en-v1.5"   # 384 numbers per text, about 130 MB


class FastEmbedEmbedder:
    def __init__(self, model_name: str = DEFAULT_MODEL, cache_dir: Path | None = None) -> None:
        from fastembed import TextEmbedding  # imported here: loading it is slow

        self._model = TextEmbedding(
            model_name=model_name, cache_dir=str(cache_dir) if cache_dir else None
        )

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        return np.array(list(self._model.embed(texts)), dtype=np.float32)

    def embed_query(self, text: str) -> np.ndarray:
        # bge models are trained to see questions with a special prefix; fastembed adds it.
        return np.array(list(self._model.query_embed([text])), dtype=np.float32)
