"""One transaction per scan. History records content transitions independently of paths."""
from collections import Counter
from datetime import datetime, timezone
import json
import sqlite3

from .inspection import identify, inspect
from .sources.base import Changed, Source, digest

SCHEMA = """
CREATE TABLE sources(id TEXT PRIMARY KEY, scope TEXT NOT NULL);
CREATE TABLE runs(id INTEGER PRIMARY KEY, source TEXT NOT NULL REFERENCES sources,
 started TEXT NOT NULL, finished TEXT, state TEXT NOT NULL, details TEXT);
CREATE TABLE contents(hash TEXT PRIMARY KEY, size INTEGER NOT NULL);
CREATE TABLE objects(id INTEGER PRIMARY KEY, source TEXT NOT NULL REFERENCES sources,
 path TEXT NOT NULL, seen INTEGER REFERENCES runs, status TEXT NOT NULL, UNIQUE(source,path));
CREATE TABLE versions(object INTEGER NOT NULL REFERENCES objects, seq INTEGER NOT NULL,
 hash TEXT NOT NULL REFERENCES contents, first_run INTEGER NOT NULL REFERENCES runs,
 first_metadata TEXT NOT NULL, first_identity TEXT NOT NULL,
 PRIMARY KEY(object,seq));
CREATE TABLE observations(object INTEGER PRIMARY KEY REFERENCES objects, seq INTEGER NOT NULL,
 token TEXT NOT NULL, mtime_ns INTEGER NOT NULL, metadata TEXT NOT NULL, identity TEXT NOT NULL,
 FOREIGN KEY(object,seq) REFERENCES versions(object,seq));
CREATE INDEX versions_hash ON versions(hash);
CREATE INDEX objects_status ON objects(source,status);
PRAGMA user_version=1;
"""


def now():
    return datetime.now(timezone.utc).isoformat()


def connect(config, *, memory=False, readonly=False):
    path = config.catalog
    if not memory:
        for suffix in ("", "-journal", "-shm", "-wal"):
            candidate = path.with_name(path.name + suffix)
            if candidate.is_symlink() or (candidate.exists() and
                    (not candidate.is_file() or candidate.stat().st_nlink != 1)):
                raise ValueError("unsafe catalog file")
    target = ":memory:" if memory else path.as_uri() + ("?mode=ro" if readonly else "?mode=rwc")
    db = sqlite3.connect(target, uri=True)
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        version = db.execute("PRAGMA user_version").fetchone()[0]
        if version == 0 and not readonly and not db.execute("SELECT 1 FROM sqlite_master").fetchone():
            db.executescript("BEGIN;" + SCHEMA + "COMMIT;")
        elif version != 1:
            raise ValueError("incompatible catalog schema")
        return db
    except BaseException:
        db.close()
        raise


def mark(db, source, path, run, status):
    return db.execute("""INSERT INTO objects(source,path,seen,status) VALUES(?,?,?,?)
        ON CONFLICT(source,path) DO UPDATE SET seen=excluded.seen,status=excluded.status
        RETURNING id""", (source, path, run, status)).fetchone()[0]


def observe(db, source, entry, run):
    name = entry.name or entry.object_id
    with source.reader(entry.object_id, entry.version) as stream:
        sha = digest(stream)
        meta, failure, issues = inspect(stream, name, source.config)
    record = identify(name, meta, failure, issues, source.config)
    record["name"] = name
    obj = mark(db, entry.source_id, entry.object_id, run, record["status"])
    previous = db.execute("SELECT seq,hash FROM versions WHERE object=? ORDER BY seq DESC LIMIT 1",
                          (obj,)).fetchone()
    seq = previous["seq"] if previous else 0
    new = not previous or sha != previous["hash"]
    if new:
        seq += 1
        db.execute("INSERT INTO contents VALUES(?,?) ON CONFLICT(hash) DO NOTHING", (sha, entry.size))
        db.execute("INSERT INTO versions VALUES(?,?,?,?,?,?)",
                   (obj, seq, sha, run, json.dumps(meta), json.dumps(record)))
    db.execute("""INSERT INTO observations VALUES(?,?,?,?,?,?)
        ON CONFLICT(object) DO UPDATE SET seq=excluded.seq, token=excluded.token,
        mtime_ns=excluded.mtime_ns, metadata=excluded.metadata, identity=excluded.identity""",
               (obj, seq, entry.version, entry.mtime_ns, json.dumps(meta), json.dumps(record)))
    return new, seq, record["status"]


def check_scope(db, config, *, register=False):
    # Preserve both v1 representations. A local archive may move on disk.
    selection = sorted(config.include)
    scope = json.dumps(["box", config.box["folder_id"], selection] if config.box else selection)
    if register:
        db.execute("INSERT OR IGNORE INTO sources VALUES(?,?)", (config.source_id, scope))
    stored = db.execute("SELECT scope FROM sources WHERE id=?", (config.source_id,)).fetchone()
    if stored is not None and stored["scope"] != scope:
        raise ValueError("source scope mismatch: restore the original scope or use a different source_id")


def inventory(db, source: Source):
    cfg = source.config
    stats = dict(files=0, bytes=0, added=0, changed=0, problems=0, missing=0)
    with db:
        check_scope(db, cfg, register=True)
        db.execute("UPDATE runs SET state='interrupted',finished=? WHERE source=? AND state='running'",
                   (now(), cfg.source_id))
        run = db.execute("INSERT INTO runs(source,started,state) VALUES(?,?,'running')",
                         (cfg.source_id, now())).lastrowid
    try:
        with db:
            db.execute("BEGIN IMMEDIATE")
            cursor = None
            seen = {}
            reasons = Counter()
            while True:
                page = source.list_page(cursor)
                for entry in page.entries:
                    if entry.source_id != cfg.source_id:
                        raise ValueError("entry belongs to another source")
                    if entry.object_id in seen:
                        if seen[entry.object_id] != entry.version:
                            reasons["conflicting_page_version"] += 1
                            mark(db, cfg.source_id, entry.object_id, run, "changed")
                            stats["problems"] += 1
                        continue
                    seen[entry.object_id] = entry.version
                    try:
                        new, seq, status = observe(db, source, entry, run)
                        if new:
                            stats["added" if seq == 1 else "changed"] += 1
                    except OSError as exc:
                        status = "changed" if isinstance(exc, (Changed, FileNotFoundError)) else "inaccessible"
                        mark(db, cfg.source_id, entry.object_id, run, status)
                        reasons[status] += 1
                    stats["files"] += 1
                    stats["bytes"] += entry.size
                    stats["problems"] += status not in ("original", "derived")
                cursor = page.next_cursor
                if cursor is None:
                    break
            completion = source.complete()
            for path, reason in completion.issues.items():
                reasons[reason] += 1
                mark(db, cfg.source_id, path, run, reason)
                stats["problems"] += 1
            reasons.update(completion.reasons)
            stats["problems"] += len(completion.reasons)
            stats["reasons"] = dict(reasons)
            complete = not reasons
            if complete:
                stats["missing"] = db.execute("""UPDATE objects SET status='missing'
                    WHERE source=? AND seen<>? AND status<>'missing'""", (cfg.source_id, run)).rowcount
            stats["run_id"] = run
            stats["state"] = "complete" if complete else "partial"
            db.execute("UPDATE runs SET finished=?,state=?,details=? WHERE id=?",
                       (now(), stats["state"], json.dumps(stats), run))
    except BaseException:
        with db:
            db.execute("UPDATE runs SET state='interrupted',finished=? WHERE id=?", (now(), run))
        raise
    return stats


def records(db, source, filters=None):
    rows = db.execute("""SELECT o.id,o.source,o.path,o.status,o.seen AS seen_run,
        seen.state AS seen_state, latest.id AS latest_run, latest.state AS latest_state,b.seq,b.token,b.mtime_ns,
        b.identity,b.metadata,v.hash,c.size FROM objects o LEFT JOIN observations b ON b.object=o.id
        LEFT JOIN versions v ON v.object=b.object AND v.seq=b.seq LEFT JOIN contents c ON c.hash=v.hash
        JOIN runs seen ON seen.id=o.seen
        JOIN runs latest ON latest.id=(SELECT MAX(id) FROM runs WHERE source=o.source)
        WHERE o.source=? ORDER BY o.path""", (source,))
    for row in rows:
        data = dict(row)
        identity = json.loads(data.pop("identity") or "{}")
        identity.pop("status", None)
        status = data["status"]
        confirmed_run = data["latest_state"] == "complete"
        fresh = confirmed_run and data["seen_run"] == data["latest_run"]
        failure = status in ("changed", "inaccessible", "excluded_special",
                             "changed_at_recheck", "absent_at_recheck", "appeared_at_recheck")
        if confirmed_run and status == "missing":
            data["freshness"] = "absent"
        elif fresh and not failure:
            data["freshness"] = "confirmed"
        else:
            data["freshness"] = "unconfirmed"
            if not failure:
                data["status"] = "unconfirmed"
            elif status.endswith("_at_recheck"):
                data["status"] = "changed"
            # A past version is still queryable in history but cannot describe today's bytes.
            for key in ("token", "hash", "size", "mtime_ns", "seq"):
                data[key] = None
            reason = status if failure else "scan_" + data["latest_state"]
            identity = {"reasons": [reason]}
            data["metadata"] = None
        data.update(identity)
        data["metadata"] = json.loads(data["metadata"] or "{}")
        if matches(data, filters or {}):
            yield data


def matches(record, filters):
    for key, value in filters.items():
        if value is None:
            continue
        if key in ("date_from", "date_to"):
            day = record.get("date")
            if not day or (key == "date_from" and day < value) or (key == "date_to" and day > value):
                return False
        elif record.get(key) != value:
            return False
    return True


def summary(db, source):
    # A concurrent scan may commit between the run lookup and the row iteration.
    db.execute("SAVEPOINT read_summary")
    try:
        return _summary(db, source)
    finally:
        db.execute("RELEASE read_summary")


def _summary(db, source):
    counts = {key: Counter() for key in ("camera", "modality", "product", "status", "dimensions", "freshness")}
    hashes, dates = set(), set()
    total = decoded = hashed = 0
    last = db.execute("SELECT id,state,details FROM runs WHERE source=? ORDER BY id DESC LIMIT 1",
                      (source,)).fetchone()
    latest = None
    if last:
        details = json.loads(last["details"] or "{}")
        reasons = details.get("reasons", {})
        if last["state"] == "partial" and not reasons:
            reasons = {"legacy_partial_unspecified": 1}
        latest = dict(id=last["id"], state=last["state"], reasons=reasons)
    for r in records(db, source):
        counts["freshness"][r["freshness"]] += 1
        if r["status"] == "missing":
            counts["status"]["missing"] += 1
            continue
        total += 1
        for key in ("camera", "modality", "product", "status"):
            counts[key][r.get(key) or "unknown"] += 1
        if r["freshness"] != "confirmed":
            continue
        meta = r["metadata"]
        if meta.get("decoded"):
            decoded += 1
            counts["dimensions"][f"{meta['width']}x{meta['height']}"] += 1
        if r["hash"]:
            hashed += 1
            hashes.add(r["hash"])
        if r.get("date"):
            dates.add(r["date"])
    return dict(latest_run=latest, objects=total, decoded=decoded, unique_hashes=len(hashes),
                duplicate_paths=hashed-len(hashes), dates=len(dates), **counts)
