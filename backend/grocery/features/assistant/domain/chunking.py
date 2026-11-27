"""Cut documents into chunks a search can return.

A chunk is a few paragraphs under one heading. Too small and it loses its
context; too large and it matches everything a little. About 900 characters
(a short paragraph or two) works well for question answering.
"""

from dataclasses import dataclass

MAX_CHARS = 900
MIN_CHARS = 40


@dataclass(frozen=True)
class Chunk:
    source: str    # file the text came from, e.g. "README.md"
    heading: str   # the heading the text sits under
    text: str

    @property
    def embedding_text(self) -> str:
        """What the embedding model reads: the heading gives the text its context."""
        return f"{self.heading}\n{self.text}"


def _sentences(paragraph: str) -> list[str]:
    parts = [p.strip() for p in paragraph.replace("\n", " ").split(". ")]
    return [p if p.endswith(".") else p + "." for p in parts if p]


def pack(source: str, heading: str, paragraphs: list[str]) -> list[Chunk]:
    """Greedily merge paragraphs until MAX_CHARS; split a huge paragraph by sentences."""
    pieces: list[str] = []
    for paragraph in (p.strip() for p in paragraphs if p.strip()):
        pieces.extend([paragraph] if len(paragraph) <= MAX_CHARS else _sentences(paragraph))

    chunks: list[str] = []
    current = ""
    for piece in pieces:
        if current and len(current) + len(piece) + 1 > MAX_CHARS:
            chunks.append(current)
            current = piece
        else:
            current = f"{current}\n{piece}" if current else piece
    if current:
        chunks.append(current)
    return [Chunk(source, heading, c) for c in chunks if len(c) >= MIN_CHARS]


def split_markdown(source: str, text: str) -> list[Chunk]:
    """One chunk group per heading. Code blocks are skipped: they match on noise."""
    chunks: list[Chunk] = []
    heading, paragraphs, buffer, in_code = source, [], [], False

    def flush_paragraph() -> None:
        if buffer:
            paragraphs.append("\n".join(buffer))
            buffer.clear()

    def flush_section() -> None:
        flush_paragraph()
        chunks.extend(pack(source, heading, paragraphs))
        paragraphs.clear()

    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if line.startswith("#"):
            flush_section()
            heading = line.lstrip("#").strip() or source
        elif not line.strip():
            flush_paragraph()
        else:
            buffer.append(line.strip())
    flush_section()
    return chunks
