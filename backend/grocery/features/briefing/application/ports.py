from typing import Protocol


class BriefingWriter(Protocol):
    def pdf(self) -> bytes: ...
