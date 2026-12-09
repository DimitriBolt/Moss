"""Read-only, version-pinned Box pilot. All SDK imports are optional and lazy."""
from collections import Counter, deque
from contextlib import contextmanager
from dataclasses import dataclass, field, asdict
import hashlib
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile

from ..inspection import EXTENSIONS, identify
from .base import Changed, Completion, Entry, Page, digest

FIELDS = ["type", "id", "name", "parent", "size", "file_version", "etag", "modified_at", "sha1"]


def call(method, *args, **kwargs):
    """SDK exceptions may include request URLs and headers."""
    try:
        return method(*args, **kwargs)
    except Exception as exc:
        response = getattr(exc, "response_info", None)
        status = getattr(response, "status_code", None)
        body = getattr(response, "body", None)
        error = body.get("error") if isinstance(body, dict) else None
        error = error or getattr(response, "code", None)
        reason = f"box_http_{status}" if type(status) is int else "box_request_failed"
        if isinstance(error, str) and error in {
            "access_denied", "access_denied_insufficient_permissions", "insufficient_scope",
            "invalid_client", "invalid_grant", "invalid_scope", "unauthorized_client"
        }:
            reason += "_" + error
    raise OSError(reason)


def client_for(config, *, oauth_action=None):
    try:
        from box_sdk_gen import BoxClient, BoxDeveloperTokenAuth
        from box_sdk_gen.networking.network import NetworkSession
        from box_sdk_gen.networking.box_network_client import BoxNetworkClient
        from requests import Session
        from box_sdk_gen.networking.timeout_config import TimeoutConfig
        from box_sdk_gen.networking.retries import BoxRetryStrategy
    except ImportError:
        raise OSError("install moss-leo[box]") from None
    timeout = config.box["timeout_ms"]
    timeouts = TimeoutConfig(connection_timeout_ms=timeout, read_timeout_ms=timeout)
    oauth_dir = config.box.get("oauth_dir")
    if oauth_dir is not None:
        from .box_oauth import authorize, saved_auth

        if oauth_action == "authorize":
            authorize(oauth_dir, timeouts)
            return {"authorized": True}
        auth = saved_auth(oauth_dir, timeouts)
        if oauth_action == "refresh":
            call(auth.refresh_token)
            return {"refreshed": True}
    else:
        if oauth_action:
            raise ValueError("Box OAuth requires oauth_dir in the configuration")
        token = os.environ.get(config.box["token_env"])
        if not token:
            raise OSError("box_credentials_unavailable")
        auth = BoxDeveloperTokenAuth(token)

    class BoxReadRetry(BoxRetryStrategy):
        def should_retry(self, fetch_options, fetch_response, attempt_number):
            if fetch_response.status == 401 and (oauth_dir is None or attempt_number != 1):
                return False
            return super().should_retry(fetch_options, fetch_response, attempt_number)

    class BoxReadSession(Session):
        def rebuild_auth(self, prepared_request, response):
            super().rebuild_auth(prepared_request, response)
            if self.should_strip_auth(response.request.url, prepared_request.url):
                prepared_request.headers.pop("BoxApi", None)

    session = NetworkSession(retry_strategy=BoxReadRetry(max_attempts=3, max_retries_on_exception=1),
                             network_client=BoxNetworkClient(BoxReadSession()), timeout_config=timeouts)
    return BoxClient(auth, network_session=session)


def shared_link_header(path):
    if path is None:
        return {}
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        info = os.fstat(stream.fileno())
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or info.st_mode & 0o077 or info.st_nlink != 1):
            raise ValueError("Box shared link file must be private")
        link = stream.read(1024).strip()
    if not re.fullmatch(rb"https://(?:[a-z0-9-]+\.)?(?:app\.)?box\.com/s/[a-zA-Z0-9_-]+", link):
        raise ValueError("expected a Box HTTPS shared link")
    return {"boxapi": "shared_link=" + link.decode("ascii")}


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[0-9]+", value):
        raise OSError("invalid_box_id")
    return value


@dataclass(frozen=True)
class Remote:
    entry: Entry
    etag: str | None
    sha1: str | None


@dataclass
class Snapshot:
    files: dict = field(default_factory=dict)
    nodes: dict = field(default_factory=dict)
    reasons: list = field(default_factory=list)


class BoxSource:
    def __init__(self, config, client=None):
        if not config.box:
            raise ValueError("Box configuration required")
        self.config = config
        self._client = client
        self.folder = config.box["folder_id"]
        self.share = shared_link_header(config.box.get("shared_link_file"))
        self.initial = None
        self.selection_reasons = []
        self.downloads = self.reserved = 0

    @property
    def client(self):
        if self._client is None:
            self._client = client_for(self.config)
        return self._client

    def scope(self, item, root=False):
        identifier(item.id)
        if root and item.id == self.folder:
            return
        collection = getattr(item, "path_collection", None)
        ancestors = collection.get("entries") if isinstance(collection, dict) else getattr(collection, "entries", None)
        ids = [a.get("id") if isinstance(a, dict) else a.id for a in ancestors or ()]
        if self.folder not in ids:
            raise OSError("outside_box_folder")

    def folder_info(self, folder):
        item = call(self.client.folders.get_folder_by_id, folder, fields=["id", "path_collection"], **self.share)
        if item.id != folder:
            raise Changed("folder_identity_changed")
        self.scope(item, root=True)

    def listing(self, folder, marker):
        return call(self.client.folders.get_folder_items, folder, fields=FIELDS, usemarker=True,
                    marker=marker, limit=self.config.page_size, **self.share)

    def probe(self):
        self.folder_info(self.folder)
        page = self.listing(self.folder, None)
        sample = Snapshot()
        try:
            for item in page.entries:
                self.add(sample, self.folder, "", item, deque())
        except (AttributeError, TypeError, ValueError):
            raise OSError("malformed_box_metadata") from None
        return dict(authorized=True, listed=True, first_page_entries=len(page.entries),
                    file_metadata_observed=bool(sample.files))

    def add(self, snap, folder, prefix, item, queue):
        key = identifier(item.id)
        name = item.name
        if not isinstance(name, str) or not name or name in (".", "..") or re.search(r"[/\\\x00]", name):
            raise OSError("invalid_box_name")
        parent = getattr(item, "parent", None)
        parent_id = parent.get("id") if isinstance(parent, dict) else getattr(parent, "id", None)
        if parent_id != folder:
            raise OSError("unexpected_parent")
        path = prefix + name
        kind = getattr(item.type, "value", item.type)
        node = (kind, path)
        previous = snap.nodes.setdefault((kind, key), node)
        if previous != node or (kind == "folder" and key == self.folder):
            raise Changed("conflicting_membership")
        if kind == "folder":
            queue.append((key, path + "/"))
        elif kind == "file":
            if type(item.size) is not int or item.size < 0 or not item.modified_at or not item.modified_at.tzinfo:
                raise OSError("missing_version_metadata")
            version = identifier(item.file_version.id)
            entry = Entry(self.config.source_id, key, item.size, version,
                          int(item.modified_at.timestamp() * 1_000_000) * 1000, path)
            remote = Remote(entry, item.etag, item.sha_1)
            if snap.files.setdefault(key, remote) != remote:
                raise Changed("conflicting_page_version")

    def snapshot(self):
        snap = Snapshot()
        pending = deque([(self.folder, "")])
        visited = set()
        while pending:
            folder, prefix = pending.popleft()
            if folder in visited:
                continue
            visited.add(folder)
            markers = set()
            marker = None
            try:
                while True:
                    self.folder_info(folder)
                    page = self.listing(folder, marker)
                    if page.entries is None:
                        raise OSError("missing_page_entries")
                    for item in page.entries:
                        self.add(snap, folder, prefix, item, pending)
                    marker = page.next_marker
                    if marker is None:
                        break
                    if not isinstance(marker, str) or not marker or marker in markers:
                        raise OSError("invalid_or_repeated_marker")
                    markers.add(marker)
            except (AttributeError, TypeError, ValueError):
                snap.reasons.append("malformed_box_metadata")
            except OSError as exc:
                snap.reasons.append(str(exc))
        return snap

    def prepare(self):
        if self.initial is None:
            self.initial = self.snapshot()
        return self.initial

    def manifest(self):
        snap = self.prepare()
        counts = {key: Counter() for key in ("date", "camera", "modality", "product")}
        files = []
        unsupported_file_extensions = 0
        for key, r in sorted(snap.files.items()):
            e = r.entry
            extension_hint = EXTENSIONS.get(Path(e.name).suffix.lower())
            unsupported_file_extensions += extension_hint not in self.config.formats
            # Reuse the product naming rules using an extension hint only.
            identity = identify(e.name, {"format": extension_hint, "exif": {}},
                                None, [], self.config)
            for k in counts:
                counts[k][identity[k] or "unknown"] += 1
            files.append(dict(**asdict(e), etag=r.etag, sha1=r.sha1))
        comparison = self.complete()
        folders = [path for kind, path in snap.nodes.values() if kind == "folder"]
        return dict(state="complete" if comparison else "partial", reasons=comparison.reasons,
                    folders=len(folders), dated_folders=sum(bool(re.fullmatch(r"\d{4}-\d\d-\d\d", Path(p).name)) for p in folders),
                    files=len(files), bytes=sum(f["size"] for f in files), preliminary=counts,
                    unsupported=sum(k not in ("file", "folder") for k, p in snap.nodes.values()),
                    unsupported_file_extensions=unsupported_file_extensions,
                    unknown_products=counts["product"]["unknown"], entries=files)

    def plan(self):
        snap = self.prepare()
        ids = self.config.include
        chosen = [snap.files[k].entry for k in ids if k in snap.files]
        size = sum(e.size for e in chosen)
        free = shutil.disk_usage(self.config.root).free
        reasons = list(snap.reasons)
        if not ids or len(chosen) != len(ids):
            reasons.append("explicit_available_selection_required")
        if len(ids) > self.config.box["max_files"] or size > min(self.config.box["max_bytes"], free):
            reasons.append("pilot_limit")
        return dict(object_ids=ids, files=len(chosen), bytes=size, free_bytes=free,
                    max_bytes=self.config.box["max_bytes"], max_files=self.config.box["max_files"],
                    requests="metadata traversal, pinned content per selected file, metadata recheck",
                    reasons=reasons)

    def list_page(self, cursor=None):
        plan = self.plan()
        self.selection_reasons.extend(plan["reasons"])
        entries = [] if plan["reasons"] else [self.initial.files[k].entry for k in self.config.include]
        start = int(cursor or 0)
        stop = start + self.config.page_size
        return Page(tuple(entries[start:stop]), str(stop) if stop < len(entries) else None)

    def complete(self):
        initial = self.prepare()
        latest = self.snapshot()
        reasons = list(dict.fromkeys(initial.reasons + latest.reasons + self.selection_reasons))
        if latest.nodes.keys() - initial.nodes.keys():
            reasons.append("appeared_at_recheck")
        if initial.nodes.keys() - latest.nodes.keys() and not latest.reasons:
            reasons.append("absent_at_recheck")
        if any(initial.nodes[k] != latest.nodes[k] for k in initial.nodes.keys() & latest.nodes.keys()):
            reasons.append("path_changed_at_recheck")
        if any(initial.files[k] != latest.files[k] for k in initial.files.keys() & latest.files.keys()):
            reasons.append("file_metadata_changed_at_recheck")
        return Completion({}, tuple(reasons))

    def version_info(self, key, version):
        item = call(self.client.files.get_file_by_id, key, fields=FIELDS + ["path_collection"], **self.share)
        self.scope(item)
        if item.id != key:
            raise Changed("file_identity_changed")
        current = identifier(item.file_version.id)
        if current == version:
            detail = item
        else:
            detail = call(self.client.file_versions.get_file_version_by_id, key, version,
                          fields=["id", "size", "sha1"], extra_headers=self.share or None)
            if detail.id != version:
                raise Changed("version_unavailable")
        if type(detail.size) is not int or detail.size < 0:
            raise Changed("version_size_unavailable")
        return current, item.etag, detail.size, detail.sha_1

    @contextmanager
    def reader(self, object_id, version):
        identifier(version)
        plan = self.plan()
        if plan["reasons"] or object_id not in self.config.include:
            raise OSError("outside_verified_selection")
        listed = self.initial.files[object_id]
        before = self.version_info(object_id, version)
        current, etag, size, sha1 = before
        if current != listed.entry.version or etag != listed.etag:
            raise Changed("listed_version_changed")
        if current == version and (size != listed.entry.size or sha1 != listed.sha1):
            raise Changed("listed_integrity_changed")
        if self.downloads >= plan["max_files"] or size > min(plan["free_bytes"], plan["max_bytes"] - self.reserved):
            raise OSError("pilot_limit")
        self.downloads += 1
        self.reserved += size
        with tempfile.TemporaryFile(dir=self.config.root) as temp:
            stream = call(self.client.downloads.download_file, object_id, version=version, **self.share)
            if stream is None:
                raise OSError("content_unavailable")
            checksum = hashlib.sha1(usedforsecurity=False)
            count = 0
            try:
                while chunk := call(stream.read, min(65536, size - count + 1)):
                    count += len(chunk)
                    if count > size:
                        raise Changed("download_size_mismatch")
                    checksum.update(chunk)
                    temp.write(chunk)
            finally:
                if hasattr(stream, "close"):
                    call(stream.close)
            if count != size or (sha1 is not None and checksum.hexdigest() != sha1):
                raise Changed("download_integrity_mismatch")
            if self.version_info(object_id, version) != before:
                raise Changed("version_changed_during_download")
            temp.seek(0)
            yield temp
            if self.version_info(object_id, version) != before:
                raise Changed("version_changed_during_read")

    def fetch(self, object_id, version, destination, *, sha256):
        destination = Path(destination)
        parent = destination.parent.resolve(strict=True)
        if not parent.is_relative_to(self.config.root) or destination.name in ("", ".", ".."):
            raise ValueError("destination outside work directory")
        with tempfile.NamedTemporaryFile(dir=parent, delete_on_close=False) as out:
            with self.reader(object_id, version) as stream:
                if digest(stream, out) != sha256:
                    raise Changed("content_digest_mismatch")
            out.flush()
            os.fsync(out.fileno())
            os.link(out.name, parent / destination.name)
