"""Exercise authorization-code exchange and rotation through the official SDK."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import urlopen

try:
    import box_sdk_gen
    from requests import Response
except ImportError:
    box_sdk_gen = None

from moss.config import load_config
from moss.sources.box import client_for


@unittest.skipUnless(box_sdk_gen, "install optional box extra")
class BoxOAuthTests(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(TemporaryDirectory()))
        self.session_dir = root / "session"
        sample = Path(__file__).resolve().parents[1] / "examples/box_source.toml"
        config = root / "box.toml"
        config.write_text(sample.read_text().replace('token_env = "MOSS_BOX_ACCESS_TOKEN"',
                                                     'oauth_dir = "session"'))
        self.config = load_config(config)
        self.requests = []
        self.enterContext(patch("requests.Session.request", side_effect=self.request))
        self.enterContext(patch("box_sdk_gen.networking.box_network_client.time.sleep"))

    def request(self, method, url, *, data, headers, **kwargs):
        self.requests.append((method, headers.get("Authorization")))
        status = 200
        if method == "POST":
            fields = parse_qs(data)
            self.assertEqual(fields["client_id"], ["test-client"])
            self.assertEqual(fields["client_secret"], ["test-secret"])
            grant = fields["grant_type"]
            if grant == ["authorization_code"]:
                self.assertEqual(fields["code"], ["synthetic-code"])
                body = {"access_token": "first", "refresh_token": "one"}
            else:
                self.assertEqual(grant, ["refresh_token"])
                if fields["refresh_token"] == ["one"]:
                    body = {"access_token": "second", "refresh_token": "two"}
                elif fields["refresh_token"] == ["two"]:
                    body = {"access_token": "third", "refresh_token": "three"}
                else:
                    status, body = 400, {"error": "invalid_grant", "error_description": "test-secret"}
        elif headers["Authorization"] == "Bearer first":
            status, body = 401, {}
        else:
            body = {"type": "folder", "id": "123"}
        response = Response()
        response.url = url
        response.status_code = status
        response._content = json.dumps(body).encode()
        response._content_consumed = True
        return response

    def test_authorize_and_reopen_rotating_session(self):
        from moss.sources.box_oauth import CALLBACK, READ_SCOPE

        outcomes = []

        def open_callback(url):
            query = parse_qs(urlsplit(url).query)
            self.assertEqual(query["scope"], [READ_SCOPE])
            callback = query["redirect_uri"][0]
            self.assertEqual(urlsplit(callback).path, CALLBACK)

            def send():
                try:
                    urlopen(callback + "?state=spoof&code=bad", timeout=5).close()
                except HTTPError as exc:
                    with exc:
                        outcomes.append(exc.code)
                params = urlencode({"state": query["state"][0], "code": "synthetic-code"})
                with urlopen(callback + "?" + params, timeout=5) as response:
                    outcomes.append(response.status)
            self.callback = Thread(target=send)
            self.callback.start()
            return True

        with patch("moss.sources.box_oauth.getpass", side_effect=["test-client", "test-secret"]), \
                patch("moss.sources.box_oauth.webbrowser.open", side_effect=open_callback):
            self.assertEqual(client_for(self.config, oauth_action="authorize"), {"authorized": True})
        self.callback.join(5)
        self.assertEqual(outcomes, [400, 200])
        session = self.session_dir / "oauth-session.json"
        self.assertEqual(session.stat().st_mode & 0o777, 0o600)
        client = client_for(self.config)
        client.folders.get_folder_by_id("123")
        self.assertEqual(self.requests, [("POST", None), ("GET", "Bearer first"),
                                         ("POST", None), ("GET", "Bearer second")])
        self.assertEqual(client_for(self.config, oauth_action="refresh"), {"refreshed": True})
        self.assertEqual(json.loads(session.read_text())["refresh_token"], "three")
        with self.assertRaisesRegex(OSError, "^box_http_400_invalid_grant$"):
            client_for(self.config, oauth_action="refresh")
        self.assertEqual(json.loads(session.read_text())["refresh_token"], "three")
        session.chmod(0o644)
        with self.assertRaisesRegex(OSError, "unsafe Box OAuth session"):
            client_for(self.config)
