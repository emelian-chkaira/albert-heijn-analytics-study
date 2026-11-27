"""Adapter: read the project's own documents (markdown and the HTML build journal)."""

import re
from html.parser import HTMLParser
from pathlib import Path

from grocery.features.assistant.domain.chunking import Chunk, pack, split_markdown

DEFAULT_FILES = ("README.md", "docs/build-journal.html", "backend/open_data/README.md")
SKIP_TAGS = {"script", "style", "pre"}   # code listings match on noise
BLOCK_TAGS = {"p", "li", "tr", "div", "section", "header", "table", "ul", "ol", "dt", "dd"}


class _JournalParser(HTMLParser):
    """Collects (heading, paragraphs) pairs; a new h2 or h3 starts a new group."""

    def __init__(self) -> None:
        super().__init__()
        self.groups: list[tuple[str, list[str]]] = []
        self._chapter = ""
        self._heading = ""
        self._paragraphs: list[str] = []
        self._buffer: list[str] = []
        self._capture: str | None = None   # "h2" / "h3" while reading a heading
        self._skip = 0
        self._num = ""
        self._in_num = False

    def _flush_text(self) -> None:
        text = re.sub(r"\s+", " ", "".join(self._buffer)).strip()
        self._buffer.clear()
        if text:
            self._paragraphs.append(text)

    def _flush_group(self) -> None:
        self._flush_text()
        if self._paragraphs:
            self.groups.append((self._heading or "Build journal", self._paragraphs))
        self._paragraphs = []

    def handle_starttag(self, tag, attrs):
        classes = dict(attrs).get("class", "") or ""
        if tag in SKIP_TAGS:
            self._skip += 1
        elif tag in ("h2", "h3"):
            self._flush_group()
            self._capture = tag
        elif tag == "span" and "num" in classes.split():
            self._in_num = True
        elif tag in BLOCK_TAGS:
            self._flush_text()

    def handle_endtag(self, tag):
        if tag in SKIP_TAGS:
            self._skip = max(0, self._skip - 1)
        elif tag in ("h2", "h3") and self._capture == tag:
            title = re.sub(r"\s+", " ", "".join(self._buffer)).strip()
            self._buffer.clear()
            if tag == "h2":
                self._chapter = f"{self._num}: {title}" if self._num else title
                self._heading = self._chapter
            else:
                self._heading = f"{self._chapter} / {title}"
            self._capture = None
        elif tag == "span" and self._in_num:
            self._in_num = False
        elif tag in BLOCK_TAGS:
            self._flush_text()

    def handle_data(self, data):
        if self._skip:
            return
        if self._in_num:
            self._num = data.strip()
        else:
            self._buffer.append(data)

    def close(self):
        super().close()
        self._flush_group()


class FileDocuments:
    def __init__(self, root: Path, files: tuple[str, ...] = DEFAULT_FILES) -> None:
        self._root, self._files = root, files

    def chunks(self) -> list[Chunk]:
        chunks: list[Chunk] = []
        for name in self._files:
            path = self._root / name
            if not path.exists():
                continue
            text = path.read_text(encoding="utf-8")
            if path.suffix == ".html":
                parser = _JournalParser()
                parser.feed(text)
                parser.close()
                for heading, paragraphs in parser.groups:
                    chunks.extend(pack(name, heading, paragraphs))
            else:
                chunks.extend(split_markdown(name, text))
        return chunks
