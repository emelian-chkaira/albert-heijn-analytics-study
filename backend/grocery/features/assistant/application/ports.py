"""Ports of the assistant feature: what the use cases need from the outside world."""

from typing import Protocol

import numpy as np

from grocery.features.assistant.domain.chunking import Chunk


class Embedder(Protocol):
    """Turns text into vectors where similar meaning means similar numbers."""

    def embed_documents(self, texts: list[str]) -> np.ndarray: ...
    def embed_query(self, text: str) -> np.ndarray: ...


class DocumentSource(Protocol):
    def chunks(self) -> list[Chunk]: ...


class ChunkStore(Protocol):
    def replace(self, chunks: list[Chunk], vectors: np.ndarray) -> None: ...
    def load(self) -> tuple[list[Chunk], np.ndarray]: ...
