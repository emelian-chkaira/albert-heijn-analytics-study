"""The assistant's retrieval: chunking, ranking, metrics, and the search use case.

The real embedding model is replaced by a tiny fake, so these tests need no download
and no network. What they check is OUR logic, not the Hugging Face model.
"""

import numpy as np
import pytest

from grocery.features.assistant.application.use_cases import BuildIndex, SearchDocs
from grocery.features.assistant.domain.chunking import MAX_CHARS, Chunk, pack, split_markdown
from grocery.features.assistant.domain.evaluation import Question, evaluate_search, first_hit_rank
from grocery.features.assistant.domain.questions import QUESTIONS
from grocery.features.assistant.domain.ranking import top_k
from grocery.features.assistant.infrastructure.documents import _JournalParser
from grocery.shared.errors import NotReadyError


class FakeEmbedder:
    """Three-word vocabulary: each text becomes counts of 'milk', 'bread', 'cheese'."""

    WORDS = ("milk", "bread", "cheese")

    def _vec(self, text: str) -> np.ndarray:
        return np.array([text.lower().count(w) for w in self.WORDS], dtype=np.float32)

    def embed_documents(self, texts):
        return np.vstack([self._vec(t) for t in texts])

    def embed_query(self, text):
        return self._vec(text)


class MemoryStore:
    def __init__(self):
        self.chunks, self.matrix = [], np.zeros((0, 0), dtype=np.float32)

    def replace(self, chunks, vectors):
        self.chunks, self.matrix = list(chunks), np.asarray(vectors)

    def load(self):
        return self.chunks, self.matrix


class FixedSource:
    def chunks(self):
        return [Chunk("a.md", "Dairy", "Milk is sold fresh every day, with milk next to the eggs."),
                Chunk("a.md", "Bakery", "Bread comes out of the oven at six in the morning."),
                Chunk("a.md", "Deli", "Cheese ripens for months in the cellar of the shop.")]


def test_markdown_is_split_by_heading_and_code_blocks_are_skipped():
    text = ("# Title\nIntro paragraph that is long enough to keep as a chunk of text.\n\n"
            "## Part\nBody of the part, also long enough to survive the length filter.\n"
            "```\nthis code must not be indexed\n```\n")
    chunks = split_markdown("x.md", text)
    assert [c.heading for c in chunks] == ["Title", "Part"]
    assert all("must not be indexed" not in c.text for c in chunks)


def test_chunks_never_exceed_the_limit_and_long_paragraphs_are_split():
    long = "This is a sentence about groceries. " * 80
    chunks = pack("x.md", "H", [long])
    assert len(chunks) > 1
    assert all(len(c.text) <= MAX_CHARS for c in chunks)


def test_the_heading_is_part_of_what_gets_embedded():
    assert Chunk("a", "Flyer rules", "Body").embedding_text.startswith("Flyer rules")


def test_the_closest_vector_ranks_first_and_scores_are_cosine_similarities():
    matrix = np.array([[1, 0, 0], [0, 1, 0], [1, 1, 0]], dtype=np.float32)
    ranked = top_k(np.array([[1.0, 0.0, 0.0]]), matrix, 2)
    assert [i for i, _ in ranked] == [0, 2]
    assert ranked[0][1] == pytest.approx(1.0)
    assert top_k(np.array([[1.0, 0, 0]]), np.zeros((0, 3)), 3) == []


def test_hit_rank_and_the_metrics():
    assert first_hit_rank(["a", "the Cat sat", "b"], ("cat",)) == 2
    assert first_hit_rank(["a"], ("cat",)) is None
    questions = [Question("q1", ("x",)), Question("q2", ("y",))]
    texts = {"q1": ["x", "z"], "q2": ["z", "z", "y"]}
    report = evaluate_search(questions, lambda q, k: texts[q][:k])
    assert report["hit_at_1"] == 0.5 and report["hit_at_3"] == 1.0
    assert report["mrr"] == pytest.approx((1 + 1 / 3) / 2)
    assert report["missed"] == []


def test_search_returns_the_right_chunk_for_a_question():
    store, embedder = MemoryStore(), FakeEmbedder()
    report = BuildIndex(FixedSource(), embedder, store).execute()
    assert report["chunks"] == 3 and report["dimensions"] == 3
    hits = SearchDocs(embedder, store).execute("when is the bread baked?", k=2)
    assert hits[0].chunk.heading == "Bakery"


def test_searching_an_empty_index_says_it_is_not_ready():
    with pytest.raises(NotReadyError):
        SearchDocs(FakeEmbedder(), MemoryStore()).execute("anything")


def test_journal_html_becomes_chunks_with_chapter_headings_and_no_code():
    html = ('<section><header><span class="num">Chapter 7</span><h2>Docker</h2></header>'
            "<p>Docker keeps old images until you rebuild them, so changes do not show up.</p>"
            "<h3>Fix</h3><p>Run compose with the build flag to rebuild the images first.</p>"
            "<pre><code>docker compose up --build</code></pre></section>")
    parser = _JournalParser()
    parser.feed(html)
    parser.close()
    headings = [h for h, _ in parser.groups]
    assert headings == ["Chapter 7: Docker", "Chapter 7: Docker / Fix"]
    assert all("up --build" not in p for _, ps in parser.groups for p in ps)


def test_the_question_set_is_well_formed():
    assert len(QUESTIONS) >= 20
    assert all(q.expect and q.text.endswith("?") for q in QUESTIONS)
    assert len({q.text for q in QUESTIONS}) == len(QUESTIONS)


def test_search_endpoint_validates_input_and_reports_a_missing_index(client):
    assert client.get("/api/assistant/search?q=x").status_code == 422      # too short
    response = client.get("/api/assistant/search?q=what is a flyer")
    assert response.status_code in (200, 503)                               # depends on index
