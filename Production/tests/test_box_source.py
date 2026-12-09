"""Exercise the installed SDK down to its HTTP transport using synthetic responses."""
from contextlib import closing, redirect_stderr, redirect_stdout
from dataclasses import replace
import hashlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from moss.catalog import connect, inventory, records
from moss.cli import main
from moss.config import load_config
from moss.sources.box import BoxSource, client_for
from moss.sources.local import LocalSource

try:
    from requests import Response
    import box_sdk_gen
except ImportError:
    box_sdk_gen = None


def photo(fmt, color):
    buf = io.BytesIO()
    Image.new("RGB", (3, 4), color).save(buf, format=fmt)
    return buf.getvalue()


class Archive:
    def __init__(self):
        self.original = photo("JPEG", "green")
        self.history = {"11": self.original, "10": b"old version", "12": photo("PNG", "red")}
        self.pages = {}
        self.requests = []
        self.failures = []
        self.body = None
        self.folder = self.item("folder", "2", "2024-01-01", "123")
        self.sub = self.item("folder", "3", "raw_masks", "2")
        self.rgb = self.file("101", "RGB-C-PICAM-3-2024-01-01-080001.jpg", "2", "11")
        self.ir = self.file("102", self.rgb["name"].replace("RGB", "IR"), "2", "11")
        self.mask = self.file("103", self.rgb["name"][:-4] + "_mask.png", "3", "12")
        self.pages.update({("123", None): ([self.folder], None),
                           ("2", None): ([self.rgb, self.sub], "more"),
                           ("2", "more"): ([self.rgb, self.ir], None),
                           ("3", None): ([self.mask], None)})
        self.files = {i["id"]: i for i in (self.rgb, self.ir, self.mask)}

    def item(self, kind, key, name, parent):
        return dict(type=kind, id=key, name=name, parent=dict(type="folder", id=parent))

    def file(self, key, name, parent, version):
        data = self.history[version]
        return dict(self.item("file", key, name, parent), file_version=dict(id=version, type="file_version"),
                    etag="e", modified_at="2024-01-01T00:00:00Z", size=len(data),
                    sha1=hashlib.sha1(data).hexdigest())

    def request(self, method, url, params, headers, **kwargs):
        assert method == "GET" and headers["Authorization"] == "Bearer synthetic"
        parts = url.split("/2.0/")[1].split("/")
        kind, key = parts[:2]
        marker = params.get("marker")
        self.requests.append((parts, params))
        status = self.failures.pop(0) if self.failures else 200
        if status != 200:
            data = {"message": "private-diagnostic-example"}
        elif kind == "folders" and len(parts) == 2:
            data = dict(id=key, type="folder", path_collection={"entries": [{"type": "folder", "id": "123"}]})
        elif kind == "folders":
            page = self.pages[(key, marker)]
            if isinstance(page, int):
                status, data = page, {}
            else:
                data = dict(entries=page[0], next_marker=page[1])
        elif len(parts) == 2:
            data = dict(self.files[key])
            data.setdefault("path_collection", {"entries": [self.folder, dict(type="folder", id="123")]})
        elif parts[2] == "versions":
            version = parts[3]
            if version in self.history:
                body = self.history[version]
                data = dict(id=version, type="file_version", size=len(body), sha1=hashlib.sha1(body).hexdigest())
            else:
                status, data = 404, {}
        else:
            data = self.body if self.body is not None else self.history[params["version"]]
        response = Response()
        response.url = url
        response.status_code = status
        response.headers["Retry-After"] = "0"
        response._content = data if isinstance(data, bytes) else json.dumps(data).encode()
        response._content_consumed = True
        return response

    def downloads(self):
        return sum(parts[-1] == "content" for parts, _ in self.requests)


@unittest.skipUnless(box_sdk_gen, "install optional box extra for transport tests")
class BoxTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.toml = self.root / "box.toml"
        sample = Path(__file__).resolve().parents[1] / "examples/box_source.toml"
        self.toml.write_text(sample.read_text())
        self.cfg = replace(load_config(self.toml), include=("101", "102", "103"))
        self.archive = Archive()
        self.enterContext(patch.dict(os.environ, MOSS_BOX_ACCESS_TOKEN="synthetic"))
        self.enterContext(patch("requests.Session.request", side_effect=self.archive.request))
        self.enterContext(patch("time.sleep"))
        self.db = connect(self.cfg, memory=True)
        self.addCleanup(self.db.close)

    def source(self):
        return BoxSource(self.cfg)

    def scan(self):
        return inventory(self.db, self.source())

    def test_manifest_probe_and_dry_run(self):
        source = self.source()
        self.assertTrue(source.probe()["authorized"])
        a = self.archive
        a.pages["2", None] = ([], "empty")
        a.pages["2", "empty"] = ([a.rgb, a.sub], "repeat")
        a.pages["2", "repeat"] = ([a.rgb, a.sub], "more")
        m = source.manifest()
        self.assertEqual((m["state"], m["files"], m["dated_folders"]), ("complete", 3, 1))
        self.assertEqual(m["preliminary"]["product"], {"original": 2, "raw_mask": 1})
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(["inventory", "--dry-run", "--config", str(self.toml)]), 0)
        self.assertEqual(json.loads(out.getvalue())["files"], 2)
        self.assertFalse(self.cfg.catalog.exists())
        self.assertEqual(self.archive.downloads(), 0)

    def test_shared_link_used_for_folder_metadata_versions_and_content(self):
        link = "https://example.app.box.com/s/synthetic_link"
        link_file = self.root / "share.url"
        link_file.write_text(link + "\n")
        link_file.chmod(0o600)
        self.toml.write_text(self.toml.read_text().replace(
            "[box]", '[box]\nshared_link_file = "share.url"'))
        cfg = load_config(self.toml)
        seen = []

        def request(method, url, params, headers, **kwargs):
            seen.append(url)
            self.assertEqual({k.lower(): v for k, v in headers.items()}["boxapi"],
                             "shared_link=" + link)
            return self.archive.request(method, url, params, headers, **kwargs)

        with patch("requests.Session.request", side_effect=request):
            source = BoxSource(cfg)
            self.assertTrue(source.probe()["listed"])
            with source.reader("101", "10") as stream:
                self.assertEqual(stream.read(), self.archive.history["10"])
        self.assertTrue(any(url.endswith("/versions/10") for url in seen))
        self.assertTrue(any(url.endswith("/content") for url in seen))
        link_file.chmod(0o644)
        with self.assertRaisesRegex(ValueError, "shared link file must be private"):
            BoxSource(cfg)

    def test_manifest_distinguishes_unsupported_items_extensions_and_products(self):
        archive = self.archive
        pdf = archive.file("104", "notes.pdf", "2", "10")
        unclassified = archive.file("105", "unclassified.JPG", "2", "11")
        link = archive.item("web_link", "106", "reference", "2")
        archive.pages["2", "more"] = ([archive.ir, pdf, unclassified, link], None)

        for formats, unsupported in ((("JPEG", "PNG"), 1), (("JPEG",), 2)):
            with self.subTest(formats=formats):
                manifest = BoxSource(replace(self.cfg, formats=formats)).manifest()
                self.assertEqual(manifest["state"], "complete")
                self.assertEqual(manifest["files"], 5)
                self.assertEqual(manifest["unsupported"], 1)
                self.assertEqual(manifest["unsupported_file_extensions"], unsupported)
                self.assertEqual(manifest["unknown_products"], 2)
                self.assertEqual(manifest["preliminary"]["product"]["unknown"], 2)
                self.assertTrue(all("format" not in entry for entry in manifest["entries"]))
        self.assertEqual(archive.downloads(), 0)

    def test_catalog_commands_reject_incompatible_scope(self):
        commands = (("catalog", "list", "--status", "original"), ("catalog", "summary"))

        def run(*args):
            with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()) as err:
                result = main([*args, "--config", str(self.toml), "--json"])
            return result, out.getvalue(), err.getvalue()

        self.assertEqual(run("inventory")[0], 0)
        original = self.toml.read_text()
        db_before = self.cfg.catalog.read_bytes()
        local_root = self.root / "local"
        local_root.mkdir()
        local_scope = original.replace('root = "."', 'root = "local"')
        local_scope = local_scope.split("[box]")[0] + "[derivatives]" + local_scope.split("[derivatives]")[1]
        changed_configs = {
            "folder": original.replace('folder_id = "123"', 'folder_id = "999"'),
            "selection": original.replace('["101", "102"]', '["101"]'),
            "source type": local_scope,
        }
        requests_before = len(self.archive.requests)
        for change, config in changed_configs.items():
            self.toml.write_text(config)
            for command in commands:
                with self.subTest(change=change, command=command):
                    code, out, err = run(*command)
                    self.assertEqual(code, 3, out)
                    self.assertEqual(out, "")
                    self.assertIn("source scope mismatch", err)
            config = load_config(self.toml)
            source = BoxSource(config) if config.box else LocalSource(config)
            with closing(connect(config)) as db:
                with self.assertRaisesRegex(ValueError, "source scope mismatch"):
                    inventory(db, source)
        self.assertEqual(len(self.archive.requests), requests_before)
        self.assertEqual(self.cfg.catalog.read_bytes(), db_before)

        self.toml.write_text(original.replace('["101", "102"]', '["102", "101"]'))
        code, out, _ = run(*commands[0])
        self.assertEqual(code, 0)
        self.assertEqual([row["freshness"] for row in json.loads(out)], ["confirmed", "confirmed"])
        code, out, _ = run(*commands[1])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["objects"], 2)

    def test_retries_and_sanitization(self):
        for status in (429, 500):
            self.archive.failures = [status, 200]
            with patch("time.sleep") as wait:
                self.source().probe()
                wait.assert_called_once_with(0.)
            self.archive.failures = [status] * 3
            with self.assertRaisesRegex(OSError, f"box_http_{status}"):
                self.source().probe()
            self.assertFalse(self.archive.failures)
        with patch.dict(os.environ, clear=True), redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(main(["box", "probe", "--config", str(self.toml)]), 3)
            self.assertIn("box_credentials_unavailable", errors.getvalue())
        self.archive.failures = [403]
        with redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(main(["box", "probe", "--config", str(self.toml)]), 3)
            self.assertNotIn("synthetic", errors.getvalue())
            self.assertNotIn("private-diagnostic-example", errors.getvalue())

    def test_catalog_and_history(self):
        a = self.archive
        self.assertEqual(self.scan()["problems"], 0)
        self.assertEqual(self.scan()["added"], 0)
        rows = list(records(self.db, self.cfg.source_id))
        self.assertEqual([r["status"] for r in rows], ["original", "original", "derived"])
        self.assertEqual(rows[1]["modality"], "IR")
        a.rgb["name"] = a.rgb["name"].replace("PICAM-3", "PICAM-9")
        a.history["13"] = a.original
        a.rgb["file_version"]["id"] = "13"
        self.assertEqual(self.scan()["changed"], 0)
        row = next(records(self.db, self.cfg.source_id))
        self.assertEqual((row["token"], row["camera"], row["seq"]), ("13", "9", 1))
        new = photo("JPEG", "blue")
        a.history["14"] = new
        a.rgb.update(file_version={"id":"14"}, size=len(new), sha1=hashlib.sha1(new).hexdigest())
        self.assertEqual(self.scan()["changed"], 1)
        (self.root / a.ir["name"]).write_bytes(a.original)
        local = replace(self.cfg, box=None, source_id="local", include=(a.ir["name"],))
        self.assertEqual(inventory(self.db, LocalSource(local))["added"], 1)
        self.assertEqual(self.db.execute("SELECT count(*) FROM contents").fetchone()[0], 3)
        self.assertEqual(self.db.execute("SELECT count(*) FROM objects").fetchone()[0], 4)

    def test_partial_and_recheck(self):
        a = self.archive
        self.scan()
        for error in (401, 403, 404):
            a.pages["3", None] = error
            result = self.scan()
            self.assertEqual((result["state"], result["missing"]), ("partial", 0))
            self.assertIn(f"box_http_{error}", result["reasons"])
            self.assertTrue(all(r["freshness"] == "unconfirmed" for r in records(self.db, self.cfg.source_id)))
        a.pages["3", None] = ([a.mask], None)
        source = self.source()
        source.list_page()
        a.rgb["etag"] = "changed"
        self.assertFalse(source.complete())
        a.pages["2", "more"] = ([a.ir], "more")
        self.assertIn("invalid_or_repeated_marker", self.source().prepare().reasons)
        a.pages["2", "more"] = ([dict(a.rgb, etag="another")], None)
        self.assertIn("conflicting_page_version", self.source().prepare().reasons)

    def test_versions_integrity_and_publication(self):
        target = self.root / "result.jpg"
        a = self.archive
        def fetch(version, data):
            self.source().fetch("101", version, target, sha256=hashlib.sha256(data).hexdigest())
        for version, data in [("99", b""), ("11", b"wrong")]:
            with self.assertRaises(OSError):
                fetch(version, data)
            self.assertFalse(target.exists())
        for body in (a.original[:-1], a.original+b"x", bytes(len(a.original))):
            a.body = body
            with self.assertRaises(OSError):
                fetch("11", body)
            self.assertFalse(target.exists())
        a.body = None
        with patch.object(client := client_for(self.cfg), "downloads", create=True) as downloads:
            downloads.download_file.return_value.read.side_effect = TimeoutError("sensitive")
            with self.assertRaisesRegex(OSError, "box_request_failed"):
                BoxSource(self.cfg, client).fetch("101","11",target,sha256="")
        self.assertFalse(target.exists())
        self.assertEqual(set(self.root.iterdir()), {self.toml})
        fetch("10", a.history["10"])
        with self.assertRaises(FileExistsError):
            fetch("11", a.original)
        self.assertEqual(target.read_bytes(), a.history["10"])
        with self.assertRaisesRegex(OSError, "changed"):
            with self.source().reader("101", "11") as stream:
                self.assertEqual(stream.read(), a.original)
                a.rgb["etag"] = "updated"

    def test_scope_and_limits(self):
        for cfg in (replace(self.cfg, include=()), replace(self.cfg, include=("999",)),
                    replace(self.cfg, box=dict(self.cfg.box, max_bytes=1)),
                    replace(self.cfg, box=dict(self.cfg.box, max_files=1))):
            result = inventory(self.db, BoxSource(replace(cfg, source_id=str(id(cfg)))))
            self.assertEqual(result["state"], "partial")
        source = self.source()
        self.archive.rgb["path_collection"] = {"entries":[]}
        with self.assertRaisesRegex(OSError, "outside_box_folder"):
            with source.reader("101", "11"):
                pass
        with self.assertRaises(ValueError):
            source.fetch("101", "11", self.root.parent/"outside.jpg", sha256="")
        self.archive.rgb["name"] = "../bad"
        self.assertIn("invalid_box_name", self.source().prepare().reasons)
        self.assertEqual(self.archive.downloads(), 0)
