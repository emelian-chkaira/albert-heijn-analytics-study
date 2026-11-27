"""Adapter: keep chunks and their vectors in the SQL database."""

import numpy as np
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from grocery.features.assistant.domain.chunking import Chunk
from grocery.features.assistant.infrastructure.orm import DocChunkRow


class SqlChunkStore:
    def __init__(self, session: Session) -> None:
        self._db = session

    def replace(self, chunks: list[Chunk], vectors: np.ndarray) -> None:
        self._db.execute(delete(DocChunkRow))
        self._db.add_all(
            DocChunkRow(
                source=c.source, heading=c.heading, text=c.text,
                embedding=np.asarray(v, dtype=np.float32).tobytes(),
            )
            for c, v in zip(chunks, vectors, strict=True)
        )
        self._db.commit()

    def load(self) -> tuple[list[Chunk], np.ndarray]:
        rows = self._db.scalars(select(DocChunkRow).order_by(DocChunkRow.id)).all()
        chunks = [Chunk(r.source, r.heading, r.text) for r in rows]
        matrix = (
            np.vstack([np.frombuffer(r.embedding, dtype=np.float32) for r in rows])
            if rows else np.zeros((0, 0), dtype=np.float32)
        )
        return chunks, matrix
