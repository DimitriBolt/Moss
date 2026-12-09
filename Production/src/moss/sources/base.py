"""Source identifiers and version tokens are opaque to consumers."""
from dataclasses import dataclass
from contextlib import AbstractContextManager
from hashlib import sha256
from pathlib import Path
from typing import BinaryIO, Protocol

from ..config import Config


@dataclass(frozen=True)
class Entry:
    source_id: str
    object_id: str
    size: int
    version: str
    mtime_ns: int
    name: str | None = None  # descriptive relative name when object_id is opaque


@dataclass(frozen=True)
class Page:
    entries: tuple[Entry, ...]
    next_cursor: str | None


class Changed(OSError):
    """The requested version could not be verified."""


def digest(stream, out=None):
    h = sha256()
    while chunk := stream.read(1024 * 1024):
        h.update(chunk)
        if out is not None:
            out.write(chunk)
    return h.hexdigest()


@dataclass(frozen=True)
class Completion:
    # Per-object failures and scan-wide reasons (e.g. directory membership).
    issues: dict[str, str]
    reasons: tuple[str, ...] = ()

    def __bool__(self):
        return not self.issues and not self.reasons


class Source(Protocol):
    @property
    def config(self) -> Config: ...

    # next_cursor=None ends pagination; complete() separately verifies the scan.
    def list_page(self, cursor: str | None = None) -> Page: ...
    def complete(self) -> Completion: ...
    # First access: seekable bytes, validated against the listed version on exit.
    def reader(self, object_id: str, version: str) -> AbstractContextManager[BinaryIO]: ...
    # Catalogued delivery additionally requires the independently recorded digest.
    def fetch(self, object_id: str, version: str, destination: Path, *, sha256: str) -> None: ...
