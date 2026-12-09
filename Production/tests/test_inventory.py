import hashlib
import io
import json
import os
from contextlib import redirect_stdout
from dataclasses import replace
from pathlib import Path
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image
from moss.catalog import connect, inventory, records, summary
from moss.cli import main
from moss.config import load_config
from moss.sources.local import Changed, LocalSource


class InventoryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.work = Path(tmp.name)
        self.root = self.work / "archive"
        self.root.mkdir()
        self.conf = self.work / "local.toml"
        example = Path(__file__).resolve().parents[1] / "examples/local_source.toml"
        self.conf.write_text(example.read_text())
        self.cfg = replace(load_config(self.conf), page_size=1)
        self.db = connect(self.cfg)
        self.addCleanup(self.db.close)
        self.name = "RGB-C-PICAM-3-2024-01-01-080001.jpg"

    def photo(self, name=None, size=(6, 8), **options):
        p = self.root / (name or self.name)
        p.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGB", size).save(p, **options)
        return p

    def scan(self):
        return inventory(self.db, LocalSource(self.cfg))

    def rows(self, **filters):
        return list(records(self.db, self.cfg.source_id, filters))

    def test_catalog_scope_allows_local_archive_relocation(self):
        self.photo()
        self.assertEqual(self.scan()["added"], 1)
        self.root.rename(self.work / "relocated")
        self.conf.write_text(self.conf.read_text().replace('root = "archive"', 'root = "relocated"'))
        commands = (("catalog", "list", "--status", "original"), ("inventory",), ("catalog", "summary"))
        results = []
        for command in commands:
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main([*command, "--config", str(self.conf), "--json"]), 0)
            results.append(json.loads(out.getvalue()))
        rows, scan, report = results
        self.assertEqual((len(rows), rows[0]["freshness"]), (1, "confirmed"))
        self.assertEqual((scan["added"], scan["changed"]), (0, 0))
        self.assertEqual(report["objects"], 1)
        self.assertEqual(self.db.execute("PRAGMA user_version").fetchone()[0], 1)

    def test_identification_and_filtering(self):
        for camera in self.cfg.cameras:
            self.photo(self.name.replace("PICAM-3", f"PICAM-{camera}"))
        self.photo(self.name.replace("RGB", "IR"))
        for folder, (suffix, _) in self.cfg.derivatives.items():
            self.photo(folder + "/" + self.name[:-4] + suffix + ".png")
        self.photo("unknown.jpg")
        self.photo(self.name.replace("PICAM-3", "PICAM-77"))
        stats = self.scan()
        self.assertEqual(stats["problems"], 2)
        self.assertEqual(len(self.rows(status="original")), 6)
        self.assertEqual(self.rows(modality="IR")[0]["metadata"]["mode"], "RGB")
        self.assertEqual(len(self.rows(date_from="2024-01-01", date_to="2024-01-01",
                                       slope="C", camera="3", product="original")), 2)
        self.assertEqual({r["product"] for r in self.rows(status="derived")},
                         {"raw_mask", "color_mask", "overlay"})
        self.assertTrue(all(r["camera"] is None for r in self.rows(status="needs_review")))

    def test_version_history_and_full_hash(self):
        p = self.photo()
        a = p.read_bytes()
        self.scan()
        first = self.rows()[0]
        p2 = self.root / self.name.replace("PICAM-3", "PICAM-9")
        p2.write_bytes(a)
        self.assertEqual(self.scan()["added"], 1)
        self.assertEqual(summary(self.db, self.cfg.source_id)["duplicate_paths"], 1)
        self.assertEqual(self.scan()["added"], 0)
        stamp = p.stat()
        p.write_bytes(a[:-2] + b"xx")
        os.utime(p, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
        self.assertEqual(self.scan()["changed"], 1)
        p.write_bytes(a)
        self.assertEqual(self.scan()["changed"], 1)
        versions = self.db.execute("SELECT hash FROM versions WHERE object=? ORDER BY seq",
                                   (first["id"],)).fetchall()
        self.assertEqual(len(versions), 3)
        self.assertEqual(versions[0], versions[2])
        self.assertNotEqual(versions[1], versions[2])
        self.assertEqual(self.db.execute("PRAGMA foreign_key_check").fetchall(), [])
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO contents SELECT * FROM contents")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("INSERT INTO objects(source,path,status) VALUES('absent','x','missing')")

    def test_missing_interruption_and_partial(self):
        p = self.photo()
        self.scan()
        p.unlink()
        (self.root / "external").symlink_to(self.work)
        self.assertEqual(self.scan()["state"], "partial")
        self.assertEqual(len(self.rows(status="missing")), 0)
        (self.root / "external").unlink()
        self.photo("other.jpg")
        with patch.object(LocalSource, "complete", side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            self.scan()
        self.assertFalse(any(r["path"] == "other.jpg" for r in self.rows()))
        self.assertEqual(self.db.execute("SELECT state FROM runs ORDER BY id DESC").fetchone()[0], "interrupted")
        self.scan()
        self.assertEqual(self.rows(status="missing")[0]["seq"], 1)
        self.assertEqual(len(self.rows(status="missing")), 2)

    def test_metadata_and_image_integrity(self):
        p = self.photo()
        self.scan()
        self.assertEqual(self.rows()[0]["metadata"]["exif_state"], "absent")
        exif = Image.Exif()
        exif[306] = "2024:01:01 08:00:01"
        exif[274] = 6
        self.photo("2024-01-02/" + self.name, exif=exif)
        self.photo("wrong.jpg", format="PNG")
        (self.root / "broken.jpg").write_bytes(p.read_bytes()[:-20])
        self.photo(size=(7, 5))
        self.scan()
        self.assertEqual(self.rows(status="original")[0]["metadata"]["width"], 7)
        by_name = {r["path"]: r for r in self.rows()}
        mismatch = by_name["2024-01-02/" + self.name]
        self.assertIn("conflicting_dates", mismatch["reasons"])
        self.assertEqual(mismatch["metadata"]["exif"], {"orientation": 6, "datetime": "2024:01:01 08:00:01"})
        self.assertIn("extension_format_mismatch", by_name["wrong.jpg"]["reasons"])
        self.assertEqual(by_name["broken.jpg"]["status"], "corrupt")

    def test_page_replay_and_verified_fetch(self):
        p = self.photo()
        self.photo("second.jpg")
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        src = LocalSource(self.cfg)
        page = src.list_page()
        self.assertEqual(page, src.list_page())
        self.assertEqual(src.list_page(page.next_cursor), src.list_page(page.next_cursor))
        entry, = page.entries
        dest = self.work / "copy.jpg"
        src.fetch(entry.object_id, entry.version, dest, sha256=h)
        with self.assertRaises(FileExistsError):
            src.fetch(entry.object_id, entry.version, dest, sha256=h)
        with self.assertRaises(ValueError):
            src.fetch(self.name, entry.version, self.root / "copy", sha256=h)
        self.scan()
        self.assertEqual(h, hashlib.sha256(p.read_bytes()).hexdigest())
        self.assertEqual(p.read_bytes(), dest.read_bytes())
        with self.assertRaises(Changed):
            src.fetch(self.name, entry.version, self.work / "bad", sha256="0"*64)
        self.photo(size=(5, 5))
        with self.assertRaises(Changed):
            src.fetch(self.name, entry.version, self.work / "bad", sha256=h)
        self.assertFalse((self.work / "bad").exists())
        self.assertFalse(src.complete())

    def test_cli_dry_run_and_schema_guard(self):
        self.photo()
        before = self.cfg.catalog.read_bytes()
        with redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(["inventory", "--config", str(self.conf), "--dry-run", "--json"]), 0)
            self.assertEqual(json.loads(output.getvalue())["summary"]["decoded"], 1)
        self.assertEqual(self.cfg.catalog.read_bytes(), before)
        self.db.execute("PRAGMA user_version=99")
        with self.assertRaisesRegex(ValueError, "incompatible"):
            connect(self.cfg)
        self.conf.write_text(self.conf.read_text().replace('catalog = "inventory.sqlite"', 'catalog = "archive/db"'))
        with self.assertRaises(ValueError):
            load_config(self.conf)

    def test_replayed_page_and_mutation_during_read(self):
        from moss.inspection import inspect
        from moss.sources.base import Page
        self.photo()
        source = LocalSource(self.cfg)
        page = source.list_page()
        with patch.object(source, "list_page", side_effect=[Page(page.entries, "again"), page]):
            self.assertEqual(inventory(self.db, source)["files"], 1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM versions").fetchone()[0], 1)
        def mutate(stream, name, config):
            meta = inspect(stream, name, config)
            self.photo(size=(9, 9))
            return meta
        with patch("moss.catalog.inspect", side_effect=mutate):
            result = self.scan()
        self.assertEqual(result["state"], "partial")
        self.assertEqual(self.rows()[0]["status"], "changed")
        self.assertIsNone(self.rows()[0]["seq"])

    def test_process_restart_and_installed_cli(self):
        import subprocess
        import sys
        self.photo()
        command = [sys.executable, "-Im", "moss.cli"]
        def cli(*args):
            return subprocess.run(command + list(args) + ["--config", str(self.conf), "--json"],
                                  cwd=self.work, capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(cli("inventory").stdout)["added"], 1)
        code = """
import os,sys
from moss.catalog import connect, inventory
from moss.config import load_config
from moss.sources.local import LocalSource
c=load_config(sys.argv[1])
source=LocalSource(c)
source.complete=lambda: os._exit(42)
inventory(connect(c),source)
"""
        self.photo("other.jpg")
        killed = subprocess.run([sys.executable, "-Ic", code, str(self.conf)], cwd=self.work)
        self.assertEqual(killed.returncode, 42)
        self.assertEqual(len(self.rows()), 1)
        self.assertEqual(self.scan()["added"], 1)
        self.assertEqual([r[0] for r in self.db.execute("SELECT state FROM runs ORDER BY id")],
                         ["complete", "interrupted", "complete"])
        self.assertEqual(json.loads(cli("catalog", "summary").stdout)["decoded"], 2)
        self.assertEqual(len(json.loads(cli("catalog", "list", "--status", "original").stdout)), 1)

    def test_symlink_parent_swap_and_catalog_limits(self):
        from moss.sources.local import digest
        name = "nested/" + self.name
        p = self.photo(name)
        with p.open("rb") as stream:
            sha = digest(stream)
        source = LocalSource(self.cfg)
        entry, = source.list_page().entries
        outside = self.work / "outside"
        p.parent.rename(outside)
        p.parent.symlink_to(outside)
        with self.assertRaises(OSError):
            source.fetch(name, entry.version, self.work / "fetched", sha256=sha)
        self.assertFalse((self.work / "fetched").exists())
        self.assertFalse(source.complete())
        with self.assertRaises(ValueError):
            source.fetch("../outside/" + self.name, entry.version, self.work / "fetched", sha256=sha)
        other = replace(self.cfg, source_id="other", root=outside, max_pixels=1)
        inventory(self.db, LocalSource(other))
        self.assertEqual(next(records(self.db, "other"))["status"], "unsupported")
