"""Use cases of the assistant: build the search index, search it, measure it."""

from dataclasses import dataclass

import numpy as np

from grocery.features.assistant.application.ports import ChunkStore, DocumentSource, Embedder
from grocery.features.assistant.domain.chunking import Chunk
from grocery.features.assistant.domain.evaluation import Question, evaluate_search
from grocery.features.assistant.domain.ranking import top_k
from grocery.shared.errors import NotReadyError


@dataclass(frozen=True)
class Hit:
    chunk: Chunk
    score: float


class BuildIndex:
    """Read the documents, embed every chunk, store the vectors."""

    def __init__(self, source: DocumentSource, embedder: Embedder, store: ChunkStore) -> None:
        self._source, self._embedder, self._store = source, embedder, store

    def execute(self) -> dict:
        chunks = self._source.chunks()
        vectors = self._embedder.embed_documents([c.embedding_text for c in chunks])
        self._store.replace(chunks, vectors)
        sources = sorted({c.source for c in chunks})
        return {"chunks": len(chunks), "sources": sources, "dimensions": int(vectors.shape[1])}


class SearchDocs:
    """Find the chunks closest in meaning to a question."""

    def __init__(self, embedder: Embedder, store: ChunkStore) -> None:
        self._embedder, self._store = embedder, store
        self._loaded: tuple[list[Chunk], np.ndarray] | None = None

    def _index(self) -> tuple[list[Chunk], np.ndarray]:
        if self._loaded is None:
            self._loaded = self._store.load()
        if not self._loaded[0]:
            raise NotReadyError(
                "The document index is empty. Run: python -m grocery.pipeline.index_docs"
            )
        return self._loaded

    def execute(self, query: str, k: int = 5) -> list[Hit]:
        chunks, matrix = self._index()
        vector = self._embedder.embed_query(query)
        return [Hit(chunks[i], score) for i, score in top_k(vector, matrix, k)]


class EvaluateRetrieval:
    """How often does the search put the right passage in the top results?"""

    def __init__(self, search: SearchDocs) -> None:
        self._search = search

    def execute(self, questions: list[Question]) -> dict:
        return evaluate_search(
            questions, lambda q, k: [h.chunk.text for h in self._search.execute(q, k)]
        )
