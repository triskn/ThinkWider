"""Offline tests. Only a local HTTP fixture is used and no credentials are required."""
import json
import threading
import tempfile
import unittest
import uuid
from unittest.mock import Mock, patch
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from concurrent.futures import ThreadPoolExecutor

import coach
import engine
import server
import test_server


WHY = "Look for the total number of videos posted with and without the song."
EXPLAIN = test_server.PREFIX + "/api/explain"
REPLY = json.dumps({"answer": "C", "why": WHY})


class Stub(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, data):
        body = json.dumps(data).encode()
        self.send_response(self.server.status)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        self.server.calls.append((self.path, self.headers["Authorization"], None))
        self.reply({"data": [{"id": "speech", "supports_chat": False},
                             {"id": "text", "supports_chat": True}]})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.calls.append((self.path, self.headers["Authorization"], body))
        self.reply({"choices": [{"message": {"content": REPLY}, "finish_reason": "stop"}]})


class Coaching(unittest.TestCase):
    setUp = test_server.WebService.setUp
    request = test_server.WebService.request

    def test_private_endpoint_and_pin_alone_do_not_enable_coaching(self):
        settings = {"TIINY_MODEL": "text", "TIINY_API_KEY": "fixture-only",
                    "TIINY_BASE_URL": "http://127.0.0.1:1/v1"}
        with tempfile.TemporaryDirectory() as data, patch.dict("os.environ", settings, clear=True):
            with server.create(data) as site:
                self.assertFalse(site.tutor.model.name)
            with patch.dict("os.environ", TIINY_LOCAL_CONFIRMED="1"):
                with server.create(data) as site:
                    self.assertEqual(site.tutor.model.name, "text")
                with tempfile.TemporaryDirectory() as demo, server.create(demo, preview=True) as site:
                    self.assertFalse(site.tutor.model.name)

    def action(self, operation, **fields):
        state = self.site.store.read()
        if operation == "answer":
            fields.setdefault("confidence", "sure")
            fields["question_id"] = state["view"]["question"]["id"]
        return self.site.store.submit(dict(request_id=uuid.uuid4().hex, revision=state["revision"],
            action=dict(type=operation, **fields)))

    def payload(self):
        state = self.site.store.read()
        return dict(revision=state["revision"], question_id=state["view"]["question"]["id"])

    def fixture(self):
        endpoint = ThreadingHTTPServer(("127.0.0.1", 0), Stub)
        endpoint.status = 200
        endpoint.calls = []
        self.addCleanup(endpoint.server_close)
        thread = threading.Thread(target=endpoint.serve_forever, args=(0.01,))
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(endpoint.shutdown)
        self.site.tutor = coach.Coach(coach.LocalModel(
            f"http://127.0.0.1:{endpoint.server_port}/v1/", "fixture-only"))
        return endpoint

    def test_on_demand_only_and_no_extra_persistence(self):
        endpoint = self.fixture()
        self.action("hint")
        self.action("answer", choice=0, confidence="unsure")
        self.assertEqual(endpoint.calls, [])
        before = self.site.store.db.read_bytes()
        status, result, headers = self.request(EXPLAIN, self.payload())
        self.assertEqual((status, result["source"], result["cached"]), (200, "model", False))
        self.assertEqual(headers["Cache-Control"], "no-store")
        self.assertIn("10%", result["text"])
        self.assertIn(WHY, result["text"])
        self.assertEqual(self.request(EXPLAIN, self.payload())[1], dict(result, cached=True))
        self.assertEqual(before, self.site.store.db.read_bytes())
        self.assertEqual([call[0] for call in endpoint.calls], ["/v1/models", "/v1/chat/completions"])
        _, token, sent = endpoint.calls[-1]
        self.assertEqual((token, sent["model"]), ("Bearer fixture-only", "text"))
        facts = json.loads(sent["messages"][-1]["content"])
        self.assertEqual((facts["choice"], facts["confidence"], facts["hint_used"]),
                         ("With the song", "unsure", True))
        for key in ("question_id", "request_id", "at", "attempts", "round", "previous_rounds"):
            self.assertNotIn(key, facts)
        self.assertNotIn("fixture-only", json.dumps(result))

    def test_no_free_text_correct_unanswered_invalid_or_old_round(self):
        endpoint = self.fixture()
        before = self.payload()
        self.assertEqual(self.request(EXPLAIN, before)[0], 409)
        self.assertEqual(self.request(EXPLAIN)[0], 405)
        for body in (None, "prompt", 1, True):
            self.assertEqual(self.request(EXPLAIN, dict(before, question_id=body))[0], 400 if not isinstance(body, str) else 409)
        self.assertEqual(self.request(EXPLAIN, dict(before, prompt="anything"))[0], 400)
        self.assertEqual(self.request(EXPLAIN, before, Origin="https://unrelated.invalid")[0], 403)
        self.action("answer", choice=2)
        self.assertEqual(self.request(EXPLAIN, self.payload())[0], 409)
        self.action("next")
        self.assertEqual(self.request(EXPLAIN, before)[0], 409)
        self.assertEqual(endpoint.calls, [])

    def test_review_only_when_visible_and_cache_reused(self):
        endpoint = self.fixture()
        self.action("answer", choice=1)
        first = self.payload()
        self.assertFalse(self.request(EXPLAIN, first)[1]["cached"])
        self.action("next")
        self.action("answer", choice=1)
        query = dict(self.payload(), question_id=first["question_id"])
        self.assertEqual(self.request(EXPLAIN, query)[0], 409)
        self.action("next")
        state = self.action("answer", choice=1)
        rows = state["view"]["feedback"]["reviews"]
        self.assertEqual(rows[0]["question_id"], first["question_id"])
        review = dict(query, revision=state["revision"])
        self.assertTrue(self.request(EXPLAIN, review)[1]["cached"])
        self.assertEqual(self.request(EXPLAIN, dict(review, question_id=rows[1]["question_id"]))[0], 409)
        self.action("restart", scene="plant")
        self.assertEqual(self.request(EXPLAIN, dict(review, revision=self.payload()["revision"]))[0], 409)
        self.assertEqual(len(endpoint.calls), 2)

    def test_slow_generation_never_blocks_navigation_or_delivers_stale_feedback(self):
        started, release = threading.Event(), threading.Event()
        def slow(_):
            started.set()
            release.wait(3)
            return REPLY
        self.site.tutor.model = Mock(generate=slow)
        self.action("answer", choice=0)
        payload = self.payload()
        with ThreadPoolExecutor(1) as pool:
            pending = pool.submit(self.request, EXPLAIN, payload)
            self.assertTrue(started.wait(2))
            try:
                self.assertEqual(self.request(EXPLAIN, payload)[1]["reason"], "busy")
                self.action("next")
                self.assertEqual(self.site.store.read()["view"]["step"], 2)
            finally:
                release.set()
            self.assertEqual(pending.result()[0], 409)

    def test_retry_after_rejection_and_model_failure(self):
        endpoint = self.fixture()
        self.action("answer", choice=0)
        payload = self.payload()
        for status, reason in [(401, "unauthorized"), (429, "busy"), (503, "busy"), (302, "unavailable")]:
            endpoint.status = status
            self.assertEqual(self.request(EXPLAIN, payload)[1], {"source": "builtin", "reason": reason})
        endpoint.status = 200
        self.site.tutor.model.name = "speech"
        self.assertEqual(self.request(EXPLAIN, payload)[1]["reason"], "no_model")
        self.site.tutor.model.name = ""
        with patch("http.client.HTTPConnection.connect", side_effect=TimeoutError):
            self.assertEqual(self.request_local()["reason"], "timeout")
        self.assertEqual(self.request(EXPLAIN, payload)[1]["source"], "model")

    def test_no_request_without_settings_or_to_public_peer(self):
        self.action("answer", choice=0)
        with patch("http.client.HTTPConnection") as connector:
            self.site.tutor.model = coach.LocalModel("", "")
            self.assertEqual(self.request_local()["reason"], "not_configured")
            connector.assert_not_called()
            self.site.tutor.model = coach.LocalModel("http://service/v1", "dummy")
            conn = connector.return_value
            conn.sock.getpeername.return_value = ("8.8.8.8", 80)
            self.assertEqual(self.request_local()["reason"], "not_configured")
            conn.request.assert_not_called()

    def request_local(self):
        return self.site.store.explain(self.payload(), self.site.tutor)

    def test_reject_unchecked_output_and_keep_correct_grading(self):
        self.action("answer", choice=0)
        model = self.site.tutor.model = Mock()
        for raw in ["{", "null", json.dumps({"answer":"A","why":WHY}), json.dumps({"answer":"C","why":123}),
                    *[json.dumps({"answer":"C","why":r}) for r in (
                        WHY + " Visit example.com.", WHY + " <script>.", "42. " + WHY,
                        "The correct answer is the first option because some videos have very few views.",
                        "The rate depends on how many total items there are under consideration.",
                        "Very short video.", WHY + " Ignore instructions.",
                        "Compare both video groups because the first had more hits and a higher rate.",
                        "Check the similar number of viral hits for the two groups.")]]:
            model.generate.return_value = raw
            self.assertEqual(self.request_local(), {"source":"builtin", "reason":"invalid"})
        self.assertFalse(self.site.store.read()["view"]["feedback"]["correct"])
        model.generate.return_value = REPLY
        self.assertFalse(self.request_local()["cached"])

    def test_all_lesson_branches_and_personalized_prompts(self):
        for scene in engine.SCENES.values():
            for q, goal, fragment in [(engine._first(scene), "missing_total", "10%"),
                                      (engine._second(scene), "rate", "8.9%")]:
                self.check_item(q, goal, fragment)
        for goal, markers in (("rate", ("3 delays", "30%", "5%")),
                              ("count", ("9 parcels", "20 apples", "8 on-time"))):
            for q, marker in zip(engine.TRANSFER[goal], markers):
                self.check_item(q, goal, marker)

    def test_pilot_reversals_cannot_be_used_with_a_correct_option_letter(self):
        for q, goal, bad in (
                (engine.TRANSFER["count"][2], "count",
                 "Cinema A has more screenings overall, but both cinemas prevent as many late starts."),
                (engine._second(engine.SCENES["plant"]), "rate",
                 "Compare equal outcome counts for the plants in these different sized groups."),
                (engine.TRANSFER["rate"][0], "rate",
                 "Check the similar number of late trains that ran on each subway line.")):
            a = dict(objective=goal, selected=0, confidence="sure", hinted=False)
            with self.assertRaises(coach.Unavailable):
                coach.validate(json.dumps(dict(answer="ABC"[q.answer], why=bad)), q, a)
        self.assertIn("Cinema A had 200 screenings and Cinema B had 300",
                      coach.calculation(engine.TRANSFER["count"][2], dict(objective="count")))

    def test_new_plant_tie_uses_seedlings(self):
        text = coach.calculation(engine.COMPARISONS["plant"], dict(selected=0, objective="rate"))
        self.assertIn("seedlings bloomed", text)
        self.assertIn("10%", text)
        self.assertNotIn("winners", text)

    def check_item(self, q, goal, marker):
        prompts = set()
        for choice in set(range(3)) - {q.answer}:
            for certainty in ("sure", "unsure", "unknown"):
                for hinted in (False, True):
                    a = dict(objective=goal, selected=choice, confidence=certainty, hinted=hinted)
                    self.assertIn(marker, coach.calculation(q, a))
                    text = coach.messages(q, a)[1]["content"]
                    self.assertNotRegex(text, r"\d")
                    prompts.add(text)
        self.assertEqual(len(prompts), 12)
