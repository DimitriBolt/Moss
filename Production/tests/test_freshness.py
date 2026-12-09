"""Independent regressions for the three findings on the published P2a."""
from contextlib import closing, contextmanager, redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
from moss.catalog import connect, inventory, records
from moss.cli import main
from moss.config import load_config
from moss.sources.base import Changed, Completion, Entry, Page
from moss.sources.local import LocalSource


class MemorySource:
    """The object ID is independent of the photograph's name."""
    def __init__(self, config, name, payload):
        self.config = config
        self.payload = payload
        self.entry = Entry(config.source_id, "object-7", len(payload), "revision-1", 0, name)

    def list_page(self, cursor=None):
        return Page((self.entry,), None)

    def complete(self):
        return Completion({})

    @contextmanager
    def reader(self, object_id, version):
        if (object_id, version) != (self.entry.object_id, self.entry.version):
            raise Changed("unknown version")
        with io.BytesIO(self.payload) as stream:
            yield stream

    def fetch(self, object_id, version, destination, *, sha256):
        with self.reader(object_id, version) as stream:
            data = stream.read()
        if hashlib.sha256(data).hexdigest() != sha256:
            raise Changed("digest mismatch")
        with destination.open("xb") as out:
            out.write(data)


class FreshnessTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.root = self.work / "archive"
        self.root.mkdir()
        self.config_path = self.work / "config.toml"
        self.config_path.write_bytes((Path(__file__).resolve().parents[1] /
                                      "examples/local_source.toml").read_bytes())
        self.cfg = load_config(self.config_path)
        self.photo = self.root / "RGB-C-PICAM-3-2024-01-01-080001.jpg"
        Image.new("RGB", (6, 8)).save(self.photo)

    def cli(self, *args, code=0):
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main([*args, "--config", str(self.config_path), "--json"]), code)
        return json.loads(out.getvalue())

    def test_unseen_after_partial_and_restoration(self):
        payload = self.photo.read_bytes()
        first = self.cli("inventory")
        self.photo.unlink()
        link = self.root / "external"
        link.symlink_to(self.work)
        second = self.cli("inventory", code=1)
        self.assertEqual(self.cli("catalog", "list", "--status", "original"), [])
        stale, = self.cli("catalog", "list", "--status", "unconfirmed")
        self.assertEqual((stale["seen_run"], stale["seen_state"]), (first["run_id"], "complete"))
        self.assertEqual((stale["latest_run"], stale["latest_state"]), (second["run_id"], "partial"))
        self.assertEqual(stale["freshness"], "unconfirmed")
        self.assertIsNone(stale["hash"])
        self.assertEqual(stale["metadata"], {})
        report = self.cli("catalog", "summary")
        self.assertEqual(report["decoded"], 0)
        self.assertEqual(report["latest_run"]["reasons"], {"excluded_special": 1})
        link.unlink()
        self.photo.write_bytes(payload)
        self.cli("inventory")
        current, = self.cli("catalog", "list", "--freshness", "confirmed", "--status", "original")
        self.assertEqual((current["id"], current["seq"]), (stale["id"], 1))

    def test_replacement_during_recheck_and_history(self):
        old_hash = hashlib.sha256(self.photo.read_bytes()).hexdigest()
        finish = LocalSource.complete
        def replace_and_check(source):
            Image.new("RGB", (9, 7)).save(self.photo)
            return finish(source)
        with patch.object(LocalSource, "complete", replace_and_check):
            partial = self.cli("inventory", code=1)
        self.assertGreater(partial["problems"], 0)
        self.assertIn("changed_at_recheck", partial["reasons"])
        self.assertEqual(partial["summary"]["decoded"], 0)
        self.assertFalse(self.cli("catalog", "list", "--status", "original"))
        row, = self.cli("catalog", "list")
        self.assertIn("changed_at_recheck", row["reasons"])
        self.assertEqual((row["freshness"], row["metadata"], row["hash"]), ("unconfirmed", {}, None))
        self.cli("inventory")
        current, = self.cli("catalog", "list", "--status", "original")
        self.assertEqual((current["metadata"]["width"], current["metadata"]["height"]), (9, 7))
        with closing(connect(self.cfg, readonly=True)) as db:
            versions = db.execute("SELECT seq,hash FROM versions ORDER BY seq").fetchall()
        self.assertEqual([tuple(v) for v in versions], [(1, old_hash), (2, current["hash"])])

    def test_nonlocal_contract(self):
        source = MemorySource(self.cfg, self.photo.name, self.photo.read_bytes())
        with closing(connect(self.cfg)) as db:
            self.assertEqual(inventory(db, source)["state"], "complete")
            row, = records(db, self.cfg.source_id, {"status": "original"})
        self.assertEqual((row["path"], row["name"]), ("object-7", self.photo.name))
        dest = self.work / "copy"
        with self.assertRaises(Changed):
            source.fetch(row["path"], row["token"], dest, sha256="wrong")
        source.fetch(row["path"], row["token"], dest, sha256=row["hash"])
        self.assertEqual(dest.read_bytes(), self.photo.read_bytes())
