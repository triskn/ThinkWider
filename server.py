"""M1 single-learner service. Storage and grading stay on the device."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
from socketserver import TCPServer
import sqlite3
import sys
import uuid
from contextlib import closing
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

import coach
import learning
from datetime import datetime, timezone

VERSION = "0.4.0"
WEB = Path(__file__).resolve().parent / "web"
FILES = {"sampling.js": "text/javascript", "learning.css": "text/css",
         "index.html": "text/html", "app.js": "text/javascript",
         "app.css": "text/css", "mark.svg": "image/svg+xml",
         "dm-sans.woff2": "font/woff2", "OFL.txt": "text/plain", "art.js": "text/javascript"}
MAX_BODY = 2048
AGENT_PATH = re.compile(r"^/agents/[a-zA-Z0-9_-][a-zA-Z0-9._-]{0,127}(?=/|$)")


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"), sort_keys=True,
                      allow_nan=False)


class Conflict(ValueError):
    pass


def utc_now():
    return datetime.now(timezone.utc)


class Store:
    """A calendar and versioned rounds, committed with their request receipts."""

    def __init__(self, data, *, preview=False, clock=utc_now, tz="Local", resume_only=False):
        data = Path(data)
        if not data.is_dir():
            raise RuntimeError("Mount a writable data directory first.")
        self.db = data.resolve() / "learning.sqlite3"
        self.preview = preview
        self.coaching = False
        self.clock = clock
        self.marker = data.resolve() / ".thinkwider-volume"
        if self.db.is_symlink() or self.marker.is_symlink() or (preview and any(data.iterdir())):
            raise RuntimeError("Use a new empty directory for a preview.")
        existing = self.db.exists()
        if not existing and (resume_only or any(data.iterdir())):
            raise RuntimeError("Missing learning database. Restore the original data directory.")
        if existing and (not self.db.is_file() or self.db.stat().st_size == 0):
            raise RuntimeError("Invalid learning database. Check the data directory.")
        with closing(sqlite3.connect(self.db)) as cx, cx:
            cx.execute("BEGIN IMMEDIATE")
            version = cx.execute("PRAGMA user_version").fetchone()[0]
            if version not in (0, 1, 2) or (existing and version == 0):
                raise RuntimeError("This database version is incompatible. Your data is unchanged.")
            if version < 2 and self.marker.exists():
                raise RuntimeError("Database and volume versions do not match.")
            if version == 0:
                cx.execute("CREATE TABLE session(id INTEGER PRIMARY KEY CHECK(id=1), "
                           "revision INTEGER NOT NULL, payload TEXT NOT NULL)")
                cx.execute("CREATE TABLE receipts(request_id TEXT PRIMARY KEY, "
                           "input TEXT NOT NULL, response TEXT NOT NULL, "
                           "created TEXT DEFAULT CURRENT_TIMESTAMP)")
                cx.execute("INSERT INTO session VALUES(1,0,?)", (encode(learning.fresh(tz)),))
            elif version == 1:
                old = json.loads(cx.execute("SELECT payload FROM session WHERE id=1").fetchone()[0])
                converted = learning.migrate(old, tz)
                cx.execute("UPDATE session SET revision=revision+1,payload=? WHERE id=1", (encode(converted),))
                # Old receipts contain v1 response bodies. Their revisions are now stale.
                cx.execute("DELETE FROM receipts")
            if version < 2:
                cx.execute("PRAGMA user_version=2")
                self.volume_id = uuid.uuid4().hex
                cx.execute("CREATE TABLE installation(volume TEXT NOT NULL)")
                cx.execute("INSERT INTO installation VALUES(?)", (self.volume_id,))
            else:
                if not self.marker.is_file():
                    raise RuntimeError("Restore the complete data directory, including its volume marker.")
                self.volume_id = self.marker.read_text(encoding="ascii")
                self.verify_volume(cx)
            rev, state = self.load(cx)
            if not preview and state["offset"]:
                raise RuntimeError("A simulated calendar cannot be used for real progress.")
            self.result(rev, state, clock())
            cx.execute("SELECT request_id FROM receipts LIMIT 1")
            cx.execute("UPDATE session SET revision=revision WHERE 0")
            if version < 2:
                with self.marker.open("x", encoding="ascii") as marker:
                    marker.write(self.volume_id)
                    marker.flush()
                    os.fsync(marker.fileno())

    def verify_volume(self, cx):
        if (not re.fullmatch(r"[0-9a-f]{32}", self.volume_id) or
                cx.execute("SELECT volume FROM installation").fetchall() != [(self.volume_id,)]):
            raise sqlite3.DatabaseError("The learning volume identity does not match.")

    def result(self, rev, state, instant):
        return dict(revision=rev, coaching=self.coaching, **learning.session(state, instant, self.preview))

    def connect(self):
        if (self.db.is_symlink() or self.marker.is_symlink() or
                self.marker.read_bytes() != self.volume_id.encode("ascii")):
            raise sqlite3.DatabaseError("The learning volume changed.")
        cx = sqlite3.connect(self.db.as_uri() + "?mode=rw", uri=True, timeout=5)
        try:
            self.verify_volume(cx)
        except sqlite3.Error:
            cx.close()
            raise
        return cx

    @staticmethod
    def load(cx):
        row = cx.execute("SELECT revision,payload FROM session WHERE id=1").fetchone()
        if row is None:
            raise sqlite3.DatabaseError("Missing session")
        try:
            state = json.loads(row[1])
            if not state["rounds"] or not isinstance(state["tasks"], list):
                raise ValueError("Incomplete study record")
        except (ValueError, KeyError, TypeError, IndexError) as exc:
            raise sqlite3.DatabaseError("Unreadable learning data") from exc
        return row[0], state

    def read(self):
        with closing(self.connect()) as cx:
            return self.result(*self.load(cx), self.clock())

    def history(self):
        with closing(self.connect()) as cx:
            rev, state = self.load(cx)
            return dict(revision=rev, rounds=learning.history(state, self.clock()))

    def explain(self, data, tutor):
        if (not isinstance(data, dict) or set(data) != {"revision", "question_id"} or
                type(data["revision"]) is not int or data["revision"] < 0 or
                not isinstance(data["question_id"], str) or not 0 < len(data["question_id"]) <= 128):
            raise ValueError("Select a checked answer to review.")
        with closing(self.connect()) as cx:
            rev, state = self.load(cx)
        item = learning.mistake(state, data["question_id"], self.clock())
        if rev != data["revision"] or not item:
            raise Conflict("That mistake is no longer open for review.")
        # A model call must never hold a database lock or change an answer.
        reply = tutor.explain(*item)
        with closing(self.connect()) as cx:
            if self.load(cx)[0] != rev:
                raise Conflict("Your progress changed. Refresh to see the latest question.")
        return reply

    def submit(self, data):
        if not isinstance(data, dict) or set(data) != {"request_id", "revision", "action"}:
            raise ValueError("Invalid action format.")
        key = data["request_id"]
        if not isinstance(key, str) or not re.fullmatch(r"[a-zA-Z0-9_-]{16,96}", key):
            raise ValueError("Invalid request ID.")
        if type(data["revision"]) is not int or data["revision"] < 0:
            raise ValueError("Invalid progress version.")
        request = encode(data)
        with closing(self.connect()) as cx, cx:
            cx.execute("BEGIN IMMEDIATE")
            previous = cx.execute("SELECT input,response FROM receipts WHERE request_id=?",
                                  (key,)).fetchone()
            if previous is not None:
                if request != previous[0]:
                    raise Conflict("This request ID is already in use. Refresh to check your progress.")
                return json.loads(previous[1])
            rev, state = self.load(cx)
            if rev != data["revision"]:
                raise Conflict("Your progress changed in another window. Loading the latest step.")
            instant = self.clock()
            learning.apply(state, data["action"], instant, self.preview)
            result = self.result(rev + 1, state, instant)
            if data["action"]["type"] == "clear":
                cx.execute("DELETE FROM receipts")
            cx.execute("UPDATE session SET revision=?,payload=? WHERE id=1",
                       (rev + 1, encode(state)))
            cx.execute("INSERT INTO receipts(request_id,input,response) VALUES(?,?,?)",
                       (key, request, encode(result)))
            return result


class DeviceServer(ThreadingHTTPServer):
    def server_bind(self):
        # HTTPServer normally resolves the device hostname here, which blocks
        # readiness when no resolver is reachable. Routes never need the FQDN.
        TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


class Handler(BaseHTTPRequestHandler):
    server_version = "Expand/" + VERSION
    sys_version = ""
    timeout = 10

    def log_message(self, *args):
        # Do not write request URLs, bodies or authentication headers to logs.
        pass

    def respond(self, status, body, content_type="application/json"):
        if not isinstance(body, bytes):
            body = encode(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type if content_type.startswith("font/") else content_type + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'none'; script-src 'self'; style-src 'self'; "
                         "img-src 'self'; font-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def authorized_request(self):
        h = self.headers
        if h.get("X-Lesson") != "1" or h.get("Sec-Fetch-Site", "same-origin") != "same-origin":
            return False
        if "Origin" in h:
            try:
                url = urlsplit(h["Origin"])
            except ValueError:
                return False
            # A platform reverse proxy can rewrite Host. Only accept the
            # documented desktop origin with explicit same-origin browser metadata.
            desktop = (h["Origin"] == "http://127.0.0.1:60000" and
                       h.get("Sec-Fetch-Site") == "same-origin")
            if (url.scheme not in ("http", "https") or
                    (url.netloc.lower() != h.get("Host", "").lower() and not desktop)):
                return False
        # The platform must isolate its ingress. No permissive CORS or forwarded-host trust.
        return True

    def dispatch(self):
        path = self.path.split("?", 1)[0]
        is_get = self.command in ("GET", "HEAD")
        prefix = self.server.prefix
        # Both prefix-preserving and prefix-stripping gateways are supported.
        if not prefix:
            match = AGENT_PATH.match(path)
            if match:
                prefix = match[0]
        if prefix and path == prefix:
            self.send_response(308)
            self.send_header("Location", prefix + "/")
            self.end_headers()
            return
        if prefix and path.startswith(prefix + "/"):
            path = path[len(prefix):]
        if is_get:
            if path in ("/healthz", "/readyz"):
                if path == "/readyz":
                    self.server.store.read()
                    if not all((WEB / f).is_file() for f in FILES):
                        return self.respond(503, {"ok": False})
                return self.respond(200, {"ok": True, "version": VERSION})
            resource = "index.html" if path == "/" else path[1:]
            if resource in FILES:
                return self.respond(200, (WEB / resource).read_bytes(), FILES[resource])
        if path not in ("/api/history", "/api/session", "/api/action", "/api/explain"):
            return self.respond(404, {"error": "Page not found."})
        if not self.authorized_request():
            return self.respond(403, {"error": "Open the lesson from the app."})
        if path == "/api/history" and is_get:
            return self.respond(200, self.server.store.history())
        if path == "/api/session" and is_get:
            return self.respond(200, self.server.store.read())
        if path not in ("/api/action", "/api/explain") or self.command != "POST":
            return self.respond(405, {"error": "Unsupported request method."})
        h = self.headers
        if (h.get_content_type() != "application/json" or "Transfer-Encoding" in h or
                len(h.get_all("Content-Length", [])) != 1 or
                not re.fullmatch("[0-9]{1,8}", h["Content-Length"])):
            return self.respond(400, {"error": "Send the request as JSON."})
        length = int(h["Content-Length"])
        if not 0 < length <= MAX_BODY:
            return self.respond(413, {"error": "Request size is outside the allowed range."})
        try:
            data = json.loads(self.rfile.read(length).decode("utf-8"))
            encode(data).encode("utf-8")
        except (ValueError, RecursionError):
            return self.respond(400, {"error": "Invalid request."})
        try:
            if path == "/api/explain":
                result = self.server.store.explain(data, self.server.tutor)
            else:
                result = self.server.store.submit(data)
                if data["action"]["type"] == "clear":
                    self.server.tutor = coach.Coach(self.server.tutor.model)
        except Conflict as exc:
            return self.respond(409, {"error": str(exc)})
        except ValueError as exc:
            return self.respond(400, {"error": str(exc)})
        return self.respond(200, result)

    def handle_request(self):
        try:
            self.dispatch()
        except (ConnectionError, TimeoutError):
            return
        except (OSError, sqlite3.Error):
            self.respond(503, {"error": "We can’t access your progress. Check the data volume and try again."})

    do_POST = do_GET = do_HEAD = handle_request


def create(data, host="127.0.0.1", port=0, prefix="", *, preview=False, clock=utc_now, tz="Local",
           resume_only=False):
    if preview and host != "127.0.0.1":
        raise ValueError("Run the temporary calendar only on loopback.")
    if prefix and not re.fullmatch(r"(/[a-zA-Z0-9_-]+)+", prefix):
        raise ValueError("Invalid route prefix")
    storage = Store(data, preview=preview, clock=clock, tz=tz, resume_only=resume_only)
    site = DeviceServer((host, port), Handler)
    site.store = storage
    # A private gateway alone cannot substantiate a local processing claim.
    # Require the operator to choose a verified model before sending any attempt.
    model = coach.LocalModel.configured()
    if preview or not model.name or os.getenv("TIINY_LOCAL_CONFIRMED") != "1":
        model = coach.LocalModel("", "")
    storage.coaching = bool(model.name and model.key and model.base)
    site.tutor = coach.Coach(model)
    site.prefix = prefix
    return site


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", default="/data")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--prefix", default=os.environ.get("EXPAND_PREFIX", ""))
    parser.add_argument("--preview", action="store_true", help="Temporary calendar, loopback only")
    parser.add_argument("--resume-only", action="store_true", help="Refuse to initialize a new volume")
    parser.add_argument("--timezone", default="Local", help="Initial zone, e.g. Asia/Shanghai")
    args = parser.parse_args()
    with create(args.data, args.host, args.port, args.prefix, preview=args.preview, tz=args.timezone,
                resume_only=args.resume_only) as server:
        print(f"ThinkWider {VERSION} listening on {server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            sys.exit(0)
