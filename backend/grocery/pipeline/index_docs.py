"""Build the document search index (the composition root of the assistant's batch side).

    uv run python -m grocery.pipeline.index_docs          # build the index
    uv run python -m grocery.pipeline.index_docs --eval   # also measure retrieval quality

The first run downloads the embedding model (about 130 MB) into artifacts/models.
"""

import argparse
import time

from sqlalchemy.orm import sessionmaker

from grocery.features.assistant.application.use_cases import (
    BuildIndex,
    EvaluateRetrieval,
    SearchDocs,
)
from grocery.features.assistant.domain.questions import QUESTIONS
from grocery.features.assistant.infrastructure.documents import FileDocuments
from grocery.features.assistant.infrastructure.fastembed_embedder import FastEmbedEmbedder
from grocery.features.assistant.infrastructure.sql_store import SqlChunkStore
from grocery.shared.config import get_settings
from grocery.shared.database import Base, get_engine


def main() -> None:
    parser = argparse.ArgumentParser(description="Index the project documents for search")
    parser.add_argument("--eval", action="store_true", help="measure retrieval on the question set")
    args = parser.parse_args()

    settings = get_settings()
    Base.metadata.create_all(get_engine())   # makes the doc_chunks table if it is missing
    embedder = FastEmbedEmbedder(settings.embedding_model, settings.models_dir)
    with sessionmaker(bind=get_engine(), expire_on_commit=False)() as session:
        store = SqlChunkStore(session)
        started = time.time()
        report = BuildIndex(FileDocuments(settings.knowledge_root), embedder, store).execute()
        print(f"Indexed {report['chunks']} chunks from {', '.join(report['sources'])} "
              f"({report['dimensions']} dimensions, {time.time() - started:.1f}s)")
        if args.eval:
            result = EvaluateRetrieval(SearchDocs(embedder, store)).execute(list(QUESTIONS))
            print(f"Questions: {result['questions']}")
            for k in (1, 3, 5):
                print(f"  answer in top {k}: {result[f'hit_at_{k}']:.1%}")
            print(f"  mean reciprocal rank: {result['mrr']:.3f}")
            for question in result["missed"]:
                print(f"  missed: {question}")


if __name__ == "__main__":
    main()
