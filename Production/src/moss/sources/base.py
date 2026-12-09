"""Source identifiers and version tokens are opaque to consumers."""
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol


@dataclass(frozen=True)
class Entry:
    source_id: str
    object_id: str
    size: int
    version: str
    mtime_ns: int


@dataclass(frozen=True)
class Page:
    entries: tuple[Entry, ...]
    next_cursor: str | None


class Source(Protocol):
    def list_page(self, cursor: str | None = None) -> Page: ...
    def fetch(self, object_id: str, version: str, destination: Path, *, sha256: str) -> None: ...
