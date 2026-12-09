"""POSIX read-only traversal. One LocalSource instance represents one scan."""
from contextlib import contextmanager, ExitStack
import os
from pathlib import Path
import stat
import tempfile

from .base import Changed, Completion, Entry, Page, digest


def token(s):
    return ":".join(str(i) for i in (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns))


class LocalSource:
    def __init__(self, config):
        self.config = config
        self.root = config.root
        self.entries = None
        self.issues = {}

    @contextmanager
    def _open(self, name, directory=False):
        parts = Path(name).parts
        if Path(name).is_absolute() or ".." in parts or (not parts and not directory):
            raise ValueError("invalid relative name")
        flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
        with ExitStack() as stack:
            fd = os.open(self.root, flags | os.O_DIRECTORY)
            stack.callback(os.close, fd)
            for i, part in enumerate(parts):
                subdir = directory or i < len(parts) - 1
                fd = os.open(part, flags | (os.O_DIRECTORY if subdir else 0), dir_fd=fd)
                stack.callback(os.close, fd)
            if not directory and not stat.S_ISREG(os.fstat(fd).st_mode):
                raise Changed("not a regular file")
            yield fd

    def _snapshot(self):
        entries, directories, issues = {}, {}, {}
        wanted = self.config.include
        def walk(name):
            with self._open(name, directory=True) as fd:
                before = token(os.fstat(fd))
                for child in sorted(os.listdir(fd)):
                    rel = str(Path(name) / child)
                    if wanted and rel not in wanted and not any(p.startswith(rel + "/") for p in wanted):
                        continue
                    try:
                        s = os.stat(child, dir_fd=fd, follow_symlinks=False)
                        if stat.S_ISDIR(s.st_mode):
                            walk(rel)
                        elif stat.S_ISREG(s.st_mode):
                            entries[rel] = Entry(self.config.source_id, rel, s.st_size, token(s), s.st_mtime_ns)
                        else:
                            issues[rel] = "excluded_special"
                    except OSError as exc:
                        issues[rel] = "inaccessible" if isinstance(exc, PermissionError) else "changed"
                directories[name] = before
                if token(os.fstat(fd)) != before:
                    issues[name] = "changed"
        walk(".")
        return entries, directories, issues

    def list_page(self, cursor=None):
        if self.entries is None:
            self.entries, self.directories, self.issues = self._snapshot()
            self.names = sorted(self.entries)
        start = int(cursor or 0)
        if not 0 <= start <= len(self.names):
            raise ValueError("invalid cursor")
        stop = min(start + self.config.page_size, len(self.names))
        return Page(tuple(self.entries[n] for n in self.names[start:stop]),
                    str(stop) if stop < len(self.names) else None)

    def complete(self):
        try:
            entries, dirs, issues = self._snapshot()
        except OSError:
            return Completion(dict(self.issues), ("recheck_unavailable",))
        failures = self.issues | issues
        for name in self.entries.keys() | entries.keys():
            if name in failures:
                continue
            if name not in self.entries:
                failures[name] = "appeared_at_recheck"
            elif name not in entries:
                failures[name] = "absent_at_recheck"
            elif entries[name] != self.entries[name]:
                failures[name] = "changed_at_recheck"
        reasons = ("directory_changed_at_recheck",) if dirs != self.directories else ()
        return Completion(failures, reasons)

    @contextmanager
    def reader(self, name, version):
        if self.config.include and name not in self.config.include:
            raise ValueError("outside configured scope")
        with self._open(name) as fd:
            if token(os.fstat(fd)) != version:
                raise Changed("listed version changed")
            with os.fdopen(os.dup(fd), "rb") as stream:
                yield stream
            with self._open(name) as current:
                if token(os.fstat(fd)) != version or token(os.fstat(current)) != version:
                    raise Changed("file or path changed during read")

    def fetch(self, object_id, version, destination, *, sha256):
        destination = Path(destination)
        parent = destination.parent.resolve(strict=True)
        if parent.is_relative_to(self.root):
            raise ValueError("destination inside archive")
        with tempfile.NamedTemporaryFile(dir=parent, delete_on_close=False) as temp:
            with self.reader(object_id, version) as stream:
                if digest(stream, temp) != sha256:
                    raise Changed("content digest mismatch")
            temp.flush()
            os.fsync(temp.fileno())
            os.link(temp.name, parent / destination.name)
