"""Local authorization-code callback and private, rotating Box credentials."""
from contextlib import contextmanager
import fcntl
from getpass import GetPassWarning, getpass
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from secrets import compare_digest, token_urlsafe
import stat
from tempfile import NamedTemporaryFile
from time import monotonic
from urllib.parse import parse_qs, urlsplit
import warnings
import webbrowser

from box_sdk_gen import BoxOAuth, GetAuthorizeUrlOptions, OAuthConfig
from box_sdk_gen.networking.network import NetworkSession
from box_sdk_gen.networking.retries import BoxRetryStrategy
from box_sdk_gen.schemas.access_token import AccessToken

from .box import call

CALLBACK = "/moss/box/callback"
CALLBACK_ORIGIN = "http://127.0.0.1"
READ_SCOPE = "root_readonly"


class TokenStore:
    def __init__(self, directory):
        self.directory = directory
        metadata = directory.lstat()
        if not stat.S_ISDIR(metadata.st_mode) or metadata.st_uid != os.getuid() or metadata.st_mode & 0o077:
            raise OSError("Box OAuth directory must be private and owned by the current user")
        self.path = directory / "oauth-session.json"
        self.credentials = None

    def read(self):
        try:
            fd = os.open(self.path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        except FileNotFoundError:
            raise OSError("Box OAuth session missing; run moss box authorize") from None
        with os.fdopen(fd, encoding="utf-8") as stream:
            metadata = os.fstat(stream.fileno())
            if (not stat.S_ISREG(metadata.st_mode) or metadata.st_uid != os.getuid()
                    or metadata.st_mode & 0o077 or metadata.st_nlink != 1):
                raise OSError("unsafe Box OAuth session file")
            try:
                session = json.load(stream)
                fields = ("client_id", "client_secret", "access_token", "refresh_token")
                if not isinstance(session, dict) or not all(
                    isinstance(session.get(field), str) and session[field] for field in fields
                ):
                    raise ValueError
            except (ValueError, UnicodeError):
                raise OSError("invalid Box OAuth session file") from None
        return session

    def get(self):
        session = self.read()
        credentials = session["client_id"], session["client_secret"]
        if credentials != self.credentials:
            raise OSError("Box OAuth client changed; restart the command")
        return AccessToken(access_token=session["access_token"], refresh_token=session["refresh_token"])

    def store(self, token):
        if not token.access_token or not token.refresh_token:
            raise OSError("Box OAuth response did not include both tokens")
        client_id, client_secret = self.credentials
        session = dict(client_id=client_id, client_secret=client_secret,
                       access_token=token.access_token, refresh_token=token.refresh_token)
        with NamedTemporaryFile(mode="w", dir=self.directory, encoding="utf-8", delete_on_close=False) as out:
            json.dump(session, out)
            out.flush()
            os.fsync(out.fileno())
            os.replace(out.name, self.path)
        directory_fd = os.open(self.directory, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)

    @contextmanager
    def lock(self):
        path = self.directory / "oauth.lock"
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
        try:
            metadata = os.fstat(fd)
            if (not stat.S_ISREG(metadata.st_mode) or metadata.st_uid != os.getuid()
                    or metadata.st_mode & 0o077 or metadata.st_nlink != 1):
                raise OSError("unsafe Box OAuth lock file")
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            os.close(fd)


class MossBoxOAuth(BoxOAuth):
    def __init__(self, store, credentials, timeout_config):
        store.credentials = credentials
        super().__init__(OAuthConfig(*credentials, token_storage=store))
        # Authorization codes and refresh tokens are single-use. Do not replay POSTs.
        self.token_session = NetworkSession(
            retry_strategy=BoxRetryStrategy(max_attempts=1, max_retries_on_exception=0),
            timeout_config=timeout_config,
        )

    def refresh_token(self, *, network_session=None):
        with self.token_storage.lock():
            return super().refresh_token(network_session=self.token_session)

    def exchange(self, code):
        with self.token_storage.lock():
            self.get_tokens_authorization_code_grant(code, network_session=self.token_session)


def saved_auth(directory, timeout_config):
    store = TokenStore(directory)
    session = store.read()
    return MossBoxOAuth(store, (session["client_id"], session["client_secret"]), timeout_config)


def browser_code(auth):
    state = token_urlsafe(32)
    result = {}

    class Callback(BaseHTTPRequestHandler):
        def setup(self):
            super().setup()
            self.connection.settimeout(5)

        def log_message(self, *args):
            # The request URL contains a single-use code.
            pass

        def do_GET(self):
            address = urlsplit(self.path)
            params = parse_qs(address.query)
            state_values = params.get("state", [])
            if (address.path != CALLBACK or len(state_values) != 1
                    or not compare_digest(state_values[0].encode(), state.encode())):
                self.send_error(400, "Invalid OAuth callback")
                return
            codes = params.get("code", [])
            if len(codes) == 1 and not params.get("error"):
                result["code"] = codes[0]
                message = b"Box authorization received. Return to the terminal."
            else:
                reason = params.get("error", [""])[0]
                result["error"] = reason if reason in {"access_denied", "invalid_scope", "unauthorized_client"} else "authorization_failed"
                message = b"Box authorization failed. Return to the terminal."
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.end_headers()
            self.wfile.write(message)

    with HTTPServer(("127.0.0.1", 0), Callback) as server:
        redirect_uri = f"{CALLBACK_ORIGIN}:{server.server_port}{CALLBACK}"
        options = GetAuthorizeUrlOptions(redirect_uri=redirect_uri, state=state, scope=READ_SCOPE)
        url = auth.get_authorize_url(options=options)
        if not webbrowser.open(url):
            print("Open the Box authorization page locally:", url, flush=True)
        end = monotonic() + 180
        while not result and monotonic() < end:
            server.timeout = max(0, end - monotonic())
            server.handle_request()
    if "code" not in result:
        raise OSError(result.get("error", "Box authorization timed out"))
    return result["code"]


def authorize(directory, timeout_config):
    directory.mkdir(mode=0o700, exist_ok=True)
    store = TokenStore(directory)
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", GetPassWarning)
            client_id = getpass("Box application Client ID: ").strip()
            secret = getpass("Box application Client Secret: ").strip()
    except (GetPassWarning, EOFError):
        raise OSError("run moss box authorize from a private interactive terminal") from None
    if not client_id or not secret:
        raise OSError("Box application credentials are required")
    auth = MossBoxOAuth(store, (client_id, secret), timeout_config)
    call(auth.exchange, browser_code(auth))
