"""Loopback only. The platform gateway and the text model are simulated."""
import http.client
import json
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from unittest.mock import patch

import model_probe
import server


PREFIX = "/agents/tiiny-expand"
DESKTOP = "http://127.0.0.1:60000"
HINT = {"revision": 0, "request_id": "a" * 16, "action": {"type": "hint"}}


class WebService(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data = folder.name
        self.site = server.create(self.data)
        self.addCleanup(self.site.server_close)
        thread = threading.Thread(target=self.site.serve_forever, args=(0.01,))
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(self.site.shutdown)

    def request(self, path="/api/session", data=None, **extra):
        headers = {"X-Lesson": "1", "Content-Type": "application/json", **extra}
        if isinstance(data, dict):
            data = json.dumps(data).encode()
        with closing(http.client.HTTPConnection(*self.site.server_address, timeout=5)) as c:
            c.request("GET" if data is None else "POST", path, data, headers)
            response = c.getresponse()
            body = response.read()
            self.assertNotIn("Access-Control-Allow-Origin", response.headers)
            if response.headers.get_content_type() == "application/json":
                body = json.loads(body)
            return response.status, body, response.headers

    def test_gateway_paths_and_assets(self):
        status, _, headers = self.request(PREFIX)
        self.assertEqual((status, headers.get("Location")), (308, PREFIX + "/"))
        for prefix in ("", PREFIX):
            for name in server.FILES:
                url = prefix + "/" + ("" if name == "index.html" else name)
                status, body, headers = self.request(url + "?v=1")
                self.assertEqual((status, body), (200, (server.WEB / name).read_bytes()))
                self.assertEqual(headers["Cache-Control"], "no-store")
            self.assertTrue(self.request(prefix + "/readyz")[1]["ok"])
            status, state, _ = self.request(prefix + "/api/session")
            self.assertEqual((status, state["revision"], state["view"]["feedback"]), (200, 0, None))
            self.assertEqual(self.request(prefix + "/../server.py")[0], 404)

    def test_host_rewrite_and_rejected_origins(self):
        path = PREFIX + "/api/action"
        host = "backend:8080"
        for headers in ({"Origin": DESKTOP}, {"X-Lesson": ""},
                        {"Origin": DESKTOP, "Sec-Fetch-Site": "cross-site"},
                        {"Origin": "https://other.invalid", "X-Forwarded-Host": "other.invalid",
                         "Sec-Fetch-Site": "same-origin"}):
            self.assertEqual(self.request(path, HINT, Host=host, **headers)[0], 403)
        self.assertEqual(self.request()[1]["revision"], 0)
        status, state, _ = self.request(path, HINT, Host=host, Origin=DESKTOP,
                                        **{"Sec-Fetch-Site": "same-origin"})
        self.assertEqual(status, 200)
        self.assertEqual(self.request(Host=host, Origin="http://" + host)[1], state)

    def test_bad_requests_do_not_change_state(self):
        path = "/api/action"
        self.assertEqual(self.request(path)[0], 405)
        for bad in (b"{", b"\xff", {}, dict(HINT, revision=True), dict(HINT, request_id="x"),
                    dict(HINT, action={"type": "next"})):
            self.assertEqual(self.request(path, bad)[0], 400)
        self.assertEqual(self.request(path, HINT, **{"Content-Type": "text/plain"})[0], 400)
        self.assertEqual(self.request(path, b"x" * (server.MAX_BODY + 1))[0], 413)
        self.assertEqual(self.request()[1]["revision"], 0)

    def test_replay_after_reopen_and_key_collision(self):
        path = "/api/action"
        status, state, _ = self.request(path, HINT)
        self.assertEqual((status, state["revision"]), (200, 1))
        collision = dict(HINT, action={"type": "scene", "scene": "coat"})
        self.assertEqual(self.request(path, collision)[0], 409)
        second = dict(collision, revision=1, request_id="b" * 16)
        self.assertEqual(self.request(path, second)[1]["revision"], 2)
        reopened = server.Store(self.data)
        self.assertEqual(reopened.submit(HINT), state)
        self.assertEqual(reopened.read(), self.request()[1])
        self.assertEqual(reopened.read()["revision"], 2)

    def test_two_clients_only_one_first_answer(self):
        qid = self.request()[1]["view"]["question"]["id"]
        start = threading.Barrier(2, timeout=5)

        def submit(i):
            action = dict(type="answer", choice=i, confidence="unknown", question_id=qid)
            start.wait()
            return self.request("/api/action", dict(HINT, request_id=str(i)*16, action=action))[0]

        with ThreadPoolExecutor(2) as pool:
            self.assertEqual(sorted(pool.map(submit, [0, 1])), [200, 409])
        current = self.request()[1]
        self.assertEqual((current["revision"], len(current["view"]["results"])), (1, 1))

    def test_missing_database_fails_closed(self):
        db = self.site.store.db
        db.rename(db.with_suffix(".saved"))
        self.assertEqual(self.request("/healthz")[0], 200)
        self.assertEqual(self.request("/readyz")[0], 503)
        self.assertEqual(self.request()[0], 503)
        self.assertEqual(self.request("/api/action", HINT)[0], 503)
        self.assertFalse(db.exists())

    def test_restart_cannot_treat_a_lost_or_replaced_database_as_new(self):
        self.assertEqual(self.request("/api/action", HINT)[0], 200)
        db = self.site.store.db
        db.rename(db.with_suffix(".saved"))
        with self.assertRaises(RuntimeError):
            server.Store(self.data)
        self.assertFalse(db.exists())
        with tempfile.TemporaryDirectory() as elsewhere:
            with self.assertRaises(RuntimeError):
                server.Store(elsewhere, resume_only=True)
            other = server.Store(elsewhere)
            db.write_bytes(other.db.read_bytes())
            self.assertEqual(self.request("/readyz")[0], 503)
            with self.assertRaises(server.sqlite3.DatabaseError):
                server.Store(self.data)
        self.assertEqual(self.request("/api/history")[0], 503)

    def test_incompatible_database_untouched(self):
        self.assertEqual(self.request("/api/action", HINT)[0], 200)
        with closing(self.site.store.connect()) as cx, cx:
            cx.execute("PRAGMA user_version=99")
        original = self.site.store.db.read_bytes()
        with self.assertRaises(RuntimeError):
            server.Store(self.data)
        self.assertEqual(self.site.store.db.read_bytes(), original)


class Probe(unittest.TestCase):
    @patch("model_probe.http.client.HTTPConnection")
    def test_unconfigured_does_not_call_model(self, client):
        self.assertEqual(model_probe.probe(None, None, "")["status"], "not_configured")
        self.assertEqual(model_probe.probe("http://test", "dummy", "")["status"],
                         "select_running_model")
        client.assert_not_called()

    @patch("model_probe.http.client.HTTPConnection")
    def test_mock_completion_and_failure(self, client):
        conn = client.return_value
        response = conn.getresponse.return_value
        response.status = 200
        response.read.return_value = b'{"choices":[{"message":{"content":"42"}}]}'
        for root in ("http://test", "http://test/v1/"):
            result = model_probe.probe(root, "dummy", "fixture")
            self.assertEqual(result, {"ok": True, "status": "text_confirmed"})
            method, path, body, headers = conn.request.call_args.args
            self.assertEqual((method, path), ("POST", "/v1/chat/completions"))
            self.assertEqual(headers["Authorization"], "Bearer dummy")
            self.assertEqual(json.loads(body)["model"], "fixture")
        response.status = 401
        self.assertEqual(model_probe.probe("http://test", "dummy", "fixture"),
                         {"ok": False, "status": "http_401"})
        self.assertEqual(conn.close.call_count, 3)
