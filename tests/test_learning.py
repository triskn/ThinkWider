"""Synthetic lessons, calendar days and SQLite upgrades. No model or device needed."""

from contextlib import closing
from datetime import datetime, timedelta, timezone
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest
from uuid import uuid4

import curriculum
import learning
import server


DAY_ZERO = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)
MISSING = "There’s not enough information"


class Rates(unittest.TestCase):
    def test_all_27_key_sequences_and_underlying_arithmetic(self):
        # Keep the same round number, no hints, no confidence, in every scene.
        # Use the public ordering and compute the expected winner from the rows.
        comparisons = {"video": ((8, 90), (2, 10)), "coat": ((8, 40), (2, 60)),
                       "plant": ((8, 80), (2, 20)), "ads": ((30, 300), (12, 200))}
        perfect = {}
        for scene, expected in comparisons.items():
            for keys in product(range(3), repeat=3):
                with self.subTest(scene=scene, keys=keys):
                    state = learning.fresh("UTC")
                    learning.apply(state, dict(type="scene", scene=scene), DAY_ZERO)
                    for step, choice in enumerate(keys, start=1):
                        q = learning.session(state, DAY_ZERO)["view"]["question"]
                        a, b = q["groups"]
                        if step == 1:
                            self.assertEqual([a["total"], b["total"]], [None, None])
                            correct = MISSING
                        elif step == 3 and a["label"] == "Warehouse A":
                            self.assertEqual([a["hits"] / 2, b["hits"] / 2], [9, 3])
                            correct = "Warehouse A"
                        else:
                            values = tuple((g["hits"], g["total"]) for g in (a, b))
                            self.assertEqual(values, expected if step == 2 else ((18, 600), (6, 100)))
                            left, right = (Fraction(*pair) for pair in values)
                            correct = ("The two rates are equal" if left == right else
                                       a["label"] if left > right else b["label"])
                        learning.apply(state, dict(type="answer", question_id=q["id"],
                                                   choice=choice, confidence="unknown"), DAY_ZERO)
                        view = learning.session(state, DAY_ZERO)["view"]
                        feedback = view["feedback"]
                        self.assertEqual(q["options"][feedback["answer"]], correct)
                        self.assertEqual(feedback["correct"], q["options"][choice] == correct)
                        if step == 1:
                            trials = feedback["experiment"]["choices"]
                            rates = [[Fraction(g["hits"], n) for g, n in zip((a, b), c["totals"])]
                                     for c in trials]
                            self.assertEqual(rates[0], [Fraction(1, 10)] * 2)
                            self.assertEqual(rates[1], [Fraction(1, 20), Fraction(1, 10)]
                                             if scene == "ads" else [Fraction(1, 5), Fraction(1, 30)])
                        if step < 3:
                            learning.apply(state, dict(type="next"), DAY_ZERO)
                    if all(row["correct"] for row in view["results"]):
                        self.assertNotIn(keys, perfect)
                        perfect[keys] = scene
        self.assertCountEqual(perfect.values(), comparisons)


class Learning(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data = Path(folder.name)
        self.now = DAY_ZERO
        self.reopen()

    def reopen(self):
        self.store = server.Store(self.data, clock=lambda: self.now, tz="UTC")

    def day(self, offset):
        self.now = DAY_ZERO + timedelta(days=offset)
        return self.store.read()["today"]

    def request(self, kind, **fields):
        return dict(request_id=uuid4().hex, revision=self.store.read()["revision"],
                    action=dict(type=kind, **fields))

    def act(self, kind, **fields):
        return self.store.submit(self.request(kind, **fields))

    def answer(self, label, confidence="unknown"):
        q = self.store.read()["view"]["question"]
        return self.act("answer", question_id=q["id"], choice=q["options"].index(label),
                        confidence=confidence)["view"]

    def video(self, *, miss=False):
        if miss:
            self.answer("With the song", "sure")
        else:
            self.answer(MISSING)
        self.act("next")
        self.answer("Without the song")
        self.act("next")
        return self.answer("Warehouse A")

    def wheel(self, *, unsure=False):
        self.act("start")
        self.answer("The photos alone can’t tell us")
        self.act("next")
        self.answer("On the right", "unsure" if unsure else "unknown")
        self.act("next")
        return self.answer("4 seconds" if unsure else "Either direction is possible")

    def review(self, card):
        task = self.store.read()["today"]["due"][0]
        view = self.act("review", id=task["id"])["view"]
        self.assertTrue(view["review"])
        self.assertIsNone(view["feedback"])
        self.assertEqual(view["question"]["title"], card.title)
        self.assertFalse({"answer", "solution", "explanation", "context"} & view["question"].keys())
        return view

    def test_independent_path_through_both_day_30_checks(self):
        result = self.video()
        self.assertEqual(result["feedback"]["next_date"], "2026-01-04")
        self.act("finish")
        with self.assertRaises(ValueError):
            self.act("start")
        self.assertTrue(self.day(1)["can_start"])
        self.assertEqual(self.wheel()["feedback"]["next_date"], "2026-01-05")
        self.act("finish")
        schedule = {delay + start: (unit, delay) for start, unit in enumerate(("rates", "sampling"))
                    for delay in (3, 7, 14, 30)}
        for day in range(2, 32):
            with self.subTest(day=day):
                today = self.day(day)
                self.assertFalse(today["can_start"])
                self.assertEqual(len(today["due"]), int(day in schedule))
                if day in schedule:
                    unit, delay = schedule[day]
                    card = curriculum.REVIEWS[unit][delay]
                    self.review(card)
                    feedback = self.answer(card.options[card.answer])["feedback"]
                    self.assertTrue(feedback["correct"])
                    self.assertIn("without a hint", feedback["context"])
                    self.act("finish")
        self.assertIsNone(self.store.read()["today"]["next_date"])
        for r in self.store.history()["rounds"]:
            self.assertEqual([c["delay"] for c in r["checks"]], [3, 7, 14, 30])
            for check in r["checks"]:
                self.assertEqual(check["status"], "checked")
                row = check["row"]
                self.assertEqual(row["date"], check["due"])
                self.assertFalse(row["late"] or row["hinted"])
                self.assertEqual(row["choice"], row["solution"])

    def test_confident_miss_later_and_hint_survive_leaving_and_reopening(self):
        summary = self.video(miss=True)["feedback"]
        self.assertIn("With the song", summary["insight"])
        self.assertEqual(summary["next_date"], "2026-01-02")
        self.act("finish")
        due, = self.day(1)["due"]
        later = self.act("later", id=due["id"])["today"]
        self.assertEqual((later["due"], later["later"], later["done_today"]), ([], 1, 0))
        self.assertEqual(self.store.history()["rounds"][0]["checks"][0]["status"], "later")
        with self.assertRaises(ValueError):
            self.act("review", id=due["id"])
        self.wheel(unsure=True)
        self.act("finish")
        self.assertEqual(len(self.day(2)["due"]), 2)
        card = curriculum.REVIEWS["rates"][1]
        original = self.review(card)
        self.act("hint")
        self.act("leave")
        self.reopen()
        self.assertTrue(self.store.read()["today"]["due"][0]["resumed"])
        resumed = self.review(card)
        self.assertEqual(original["question"], resumed["question"])
        self.assertEqual(resumed["hint"], card.hint)
        self.assertIn("with a hint", self.answer("How many emails arrived each day")["feedback"]["context"])
        self.act("finish")
        self.review(curriculum.EARLY_FOCUS["sampling"]["compare"])
        self.answer("At 9")
        today = self.act("finish")["today"]
        self.assertEqual((today["done_today"], today["due"]), (2, []))
        self.day(7)
        self.review(curriculum.REVIEWS["rates"][7])
        self.act("hint")
        self.assertIn("with a hint", self.answer("Parts produced on each shift")["feedback"]["context"])
        wheel, rates = self.store.history()["rounds"]
        self.assertEqual(wheel["rows"][1]["confidence"], "unsure")
        early, week = [c["row"] for c in rates["checks"][:2]]
        self.assertTrue(early["late"] and early["hinted"])
        self.assertTrue(week["hinted"] and week["correct"])
        self.assertFalse(week["late"])
        self.assertFalse(rates["rows"][0]["correct"])

    def test_focus_prefers_confident_error_over_earlier_guess_and_hint(self):
        self.act("hint")
        self.act("scene", scene="ads")
        self.answer("Ad A")
        self.act("next")
        self.answer("Ad B", "sure")
        self.act("next")
        feedback = self.answer("West line")["feedback"]
        self.assertTrue(feedback["reviews"][0]["hinted"])
        self.assertIn("Ad B", feedback["insight"])
        self.day(1)
        self.review(curriculum.EARLY_FOCUS["rates"]["rate"])

    def test_no_reviews_in_session_or_history_before_opening(self):
        def check_hidden():
            encoded = server.encode([self.store.read(), self.store.history()])
            for bank in (*curriculum.REVIEWS.values(), *curriculum.EARLY_FOCUS.values()):
                for card in bank.values():
                    for field in (card.title, card.prompt, card.hint, card.explanation, card.alternate):
                        self.assertNotIn(field, encoded)

        check_hidden()
        self.video(miss=True)
        with self.assertRaises(ValueError):
            self.act("review", id=1)
        self.act("retry")
        check_hidden()
        self.act("results")
        self.day(1)
        self.wheel()
        self.day(7)
        check_hidden()
        card = curriculum.REVIEWS["rates"][7]
        view = self.review(card)
        self.assertNotIn(card.explanation, server.encode(view))
        self.assertNotIn(card.title, server.encode(self.store.history()))
        self.assertIsNone(view["hint"])
        self.assertIn("context", self.answer("Hours worked on each shift")["feedback"])
        self.assertFalse(self.store.history()["rounds"][-1]["checks"][1]["row"]["correct"])

    def test_later_at_window_end_and_expired_open_review(self):
        self.video(miss=True)
        due, = self.day(3)["due"]
        later = self.act("later", id=due["id"])
        self.assertEqual(later["today"]["next_date"], "2026-01-08")
        self.assertEqual(later["view"]["feedback"]["next_date"], "2026-01-08")
        self.day(7)
        view = self.review(curriculum.REVIEWS["rates"][7])
        stale = self.request("answer", question_id=view["question"]["id"], choice=1, confidence="sure")
        self.assertTrue(self.day(8)["due"][0]["resumed"])
        self.assertEqual(self.day(9)["due"], [])
        with self.assertRaises(ValueError):
            self.store.submit(stale)
        self.assertEqual(self.day(20)["next_date"], "2026-01-21")
        self.assertEqual(self.day(21)["next_date"], "2026-01-31")
        self.assertIsNone(self.day(37)["next_date"])
        for check in self.store.history()["rounds"][0]["checks"]:
            self.assertEqual(check["status"], "missed")
            self.assertIsNone(check["row"])

    def test_weekly_review_precedes_second_lessons_early_review(self):
        self.video()
        self.day(6)
        self.wheel(unsure=True)
        self.assertEqual(len(self.day(7)["due"]), 2)
        self.review(curriculum.REVIEWS["rates"][7])
        self.answer("Parts produced on each shift")
        self.act("finish")
        self.review(curriculum.EARLY_FOCUS["sampling"]["compare"])

    def test_practice_resume_preserves_first_answers_and_schedule(self):
        self.video(miss=True)
        before = self.store.history()["rounds"][0]
        self.act("retry")
        parked = self.act("hint")["view"]
        self.assertTrue(parked["practice"])
        summary = self.act("results")["view"]
        self.assertFalse(summary["practice"])
        self.assertEqual(summary["feedback"]["reviews"], before["rows"])
        self.reopen()
        self.assertEqual(self.act("retry")["view"], parked)
        self.answer("Valley")
        self.act("results")
        self.act("retry")
        self.answer("Both would gain the same number")
        self.assertFalse(self.act("results")["view"]["can_retry"])
        after = self.store.history()["rounds"][0]
        self.assertEqual(after["checks"], before["checks"])
        self.assertEqual(after["rows"][:3], before["rows"])
        self.assertEqual([r["practice"] for r in after["rows"]], [False] * 3 + [True] * 2)
        self.assertTrue(after["rows"][3]["hinted"])
        self.assertEqual(after["insight"], before["insight"])
        self.act("restart", scene="plant")
        self.answer(MISSING)
        self.assertEqual(self.store.history()["rounds"][1], after)

    def test_finish_day_uses_saved_time_zone_across_midnight_and_dst(self):
        self.now = datetime(2026, 3, 8, 4, 59, tzinfo=timezone.utc)
        self.act("zone", zone="America/New_York")
        self.answer(MISSING)
        self.act("next")
        self.act("hint")
        self.answer("Without the song")
        self.act("next")
        self.now += timedelta(minutes=2)
        self.reopen()
        self.assertTrue(self.store.read()["today"]["start_home"])
        self.answer("West line")
        before = self.store.history()["rounds"][0]
        self.assertEqual([r["date"] for r in before["rows"]], ["2026-03-07"] * 2 + ["2026-03-08"])
        self.assertEqual(before["checks"][0]["due"], "2026-03-09")
        self.assertFalse(self.store.read()["today"]["can_start"])
        self.now += timedelta(hours=23)
        self.assertTrue(self.store.read()["today"]["can_start"])
        self.review(curriculum.EARLY_FOCUS["rates"]["rate"])
        self.act("leave")
        bound = self.store.history()["rounds"][0]
        self.act("zone", zone="Asia/Shanghai")
        self.reopen()
        self.assertEqual(self.store.read()["today"]["zone"], "Asia/Shanghai")
        self.assertEqual(self.store.history()["rounds"][0], bound)

    def test_interrupted_receipt_write_does_not_commit_score_or_schedule(self):
        self.answer(MISSING)
        self.act("next")
        self.answer("Without the song")
        pending = self.act("next")
        with closing(self.store.connect()) as cx, cx:
            cx.execute("""CREATE TRIGGER stop_receipt BEFORE INSERT ON receipts
                          BEGIN SELECT RAISE(ABORT, 'simulated interruption'); END""")
        with self.assertRaises(sqlite3.DatabaseError):
            self.answer("Warehouse A")
        self.reopen()
        self.assertEqual(self.store.read(), pending)
        r, = self.store.history()["rounds"]
        self.assertEqual(len(r["rows"]), 2)
        self.assertEqual(r["checks"], [])
        with closing(self.store.connect()) as cx, cx:
            cx.execute("DROP TRIGGER stop_receipt")
        self.answer("Warehouse A")
        self.assertEqual(len(self.store.history()["rounds"][0]["checks"]), 4)

    def test_duplicate_finish_and_confirmed_clear_are_atomic_across_restarts(self):
        self.answer(MISSING)
        self.act("next")
        self.answer("Without the song")
        q = self.act("next")["view"]["question"]
        submit = self.request("answer", choice=q["options"].index("Warehouse A"),
                              confidence="sure", question_id=q["id"])
        saved = self.store.submit(submit)
        self.reopen()
        self.assertEqual(self.store.submit(submit), saved)
        self.assertEqual(self.store.read(), saved)
        rounds = self.store.history()["rounds"]
        self.assertEqual(len(rounds[0]["checks"]), 4)
        with self.assertRaises(ValueError):
            self.act("clear", confirm="")
        self.assertEqual(self.store.history()["rounds"], rounds)
        cleared = self.act("clear", confirm="clear-this-installation")
        self.reopen()
        with self.assertRaises(server.Conflict):
            self.store.submit(submit)
        self.assertEqual(self.store.read(), cleared)
        self.assertEqual(self.store.history()["rounds"], [])
        self.assertEqual(self.day(7)["due"], [])
        self.assertEqual(self.store.read()["view"]["results"], [])


    def test_real_midnight_releases_checked_review_and_keeps_next_lesson_available(self):
        self.video(miss=True)
        self.day(1)
        self.review(curriculum.REVIEWS["rates"][1])
        self.answer("How many emails arrived each day")
        self.day(2)
        self.reopen()
        self.assertIsNone(self.store.read()["today"]["active_review"])
        self.assertEqual(self.act("start")["view"]["unit"], "sampling")
        self.assertEqual(len(self.store.history()["rounds"][0]["checks"]), 4)

    def test_expired_hint_cannot_land_on_the_unfinished_lesson(self):
        self.video(miss=True)
        self.day(1)
        lesson = self.act("start")["view"]
        self.day(3)
        old = self.review(curriculum.REVIEWS["rates"][1])["question"]["id"]
        self.day(4)
        self.reopen()
        for fields in (dict(question_id=old), {}):
            with self.assertRaises(ValueError):
                self.act("hint", **fields)
        resumed = self.act("resume")["view"]
        self.assertEqual(resumed, lesson)
        self.assertTrue(self.act("hint", question_id=lesson["question"]["id"])["view"]["hint"])

    def test_day_seven_practice_cannot_raise_first_score_or_move_due_dates(self):
        self.video()
        self.day(7)
        self.review(curriculum.REVIEWS["rates"][7])
        result = self.answer("Hours worked on each shift")
        self.assertTrue(result["feedback"]["reinforce"])
        practice = self.act("reinforce")["view"]
        self.assertTrue(practice["practice"])
        self.assertIsNone(practice["feedback"])
        self.assertNotIn("solution", practice["question"])
        self.act("hint", question_id=practice["question"]["id"])
        self.reopen()
        self.assertTrue(self.answer("The team that checked 50")["feedback"]["correct"])
        self.assertEqual(self.act("finish")["today"]["done_today"], 1)
        checks = self.store.history()["rounds"][0]["checks"]
        self.assertFalse(checks[1]["row"]["correct"])
        self.assertTrue(checks[1]["practice"]["hinted"])
        self.assertTrue(checks[1]["practice"]["practice"])
        self.assertEqual(checks[2]["due"], "2026-01-15")
        self.day(14)
        self.review(curriculum.GUIDED_BOUNDARY["rates"])

    def test_hint_at_one_week_uses_a_separate_sampling_example(self):
        self.video()
        self.day(1)
        self.wheel()
        self.day(8)
        self.act("review", id=self.store.read()["today"]["due"][-1]["id"])
        self.act("hint")
        ans = self.answer("A brief rise could have gone unseen")
        self.assertTrue(ans["feedback"]["reinforce"])
        self.assertEqual(self.act("reinforce")["view"]["question"]["title"],
                         curriculum.REINFORCEMENT["sampling"].title)
        self.answer("It was on for the entire ten minutes")
        self.act("finish")
        self.day(15)
        self.act("review", id=self.store.read()["today"]["due"][-1]["id"])
        self.assertEqual(self.store.read()["view"]["question"]["title"],
                         curriculum.GUIDED_BOUNDARY["sampling"].title)

    def test_bonus_mistake_never_replaces_the_first_three_attempts(self):
        self.video()
        self.act("retry")
        choice = self.store.read()["view"]["question"]["options"][0]
        self.answer(choice, "sure")
        first = self.store.history()["rounds"][0]
        self.assertEqual(first["focus"], 1)
        self.assertEqual(first["checks"][0]["delay"], 3)

    def test_replay_cannot_block_lesson_two(self):
        self.video()
        self.act("restart", scene="ads")
        self.answer("Ad A")
        self.day(1)
        self.assertTrue(self.store.read()["today"]["can_start"])
        self.assertEqual(self.act("start")["view"]["unit"], "sampling")
        self.assertEqual(self.store.history()["rounds"][0]["rows"][0]["choice"], "Ad A")


class Upgrade(unittest.TestCase):
    """Frozen synthetic v1 rows, independent of the current question generator.

    0.3.0 and 0.3.1 use the same on-disk schema. Only 0.3.1 included a
    takeaway in its end-of-round feedback, cached inside old receipts.
    """

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.data = Path(folder.name)
        self.db = self.data / "learning.sqlite3"

    def write_v1(self, *, completed=False, corrupt=False):
        attempts = []
        for step, practice, objective, evidence, selected, confidence, hinted, correct in (
            (1, 0, "missing_total", "recognition", 0, "sure", False, False),
            (2, 0, "rate", "application", 1, "unsure", True, True),
            (3, 0, "rate", "transfer", 0, "unknown", False, False),
            (3, 1, "rate", "practice", 0, "sure", False, True),
        ):
            attempts.append(dict(question_id=f"C00.1.1.coat.{step}.{practice}", scene="coat",
                                 round=1, step=step, practice_index=practice, practice=bool(practice),
                                 objective=objective, evidence=evidence, selected=selected, hinted=hinted,
                                 correct=correct, confidence=confidence, at=DAY_ZERO.isoformat()))
        if corrupt:
            attempts[0]["correct"] = True
        session = dict(round=1, scene="coat", attempts=attempts[:1], step=2,
                       practice_index=0, hinted=True)
        feedback = None
        if completed:
            session.update(round=2, scene="plant", attempts=attempts, step=1)
            feedback = {"takeaway": "Before we compare these numbers, what’s each one out of?"}
        with closing(sqlite3.connect(self.db)) as cx, cx:
            cx.executescript("""
                CREATE TABLE session(id INTEGER PRIMARY KEY CHECK(id=1),
                                     revision INTEGER NOT NULL, payload TEXT NOT NULL);
                CREATE TABLE receipts(request_id TEXT PRIMARY KEY, input TEXT NOT NULL,
                                      response TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP);
                PRAGMA user_version=1;
            """)
            cx.execute("INSERT INTO session VALUES(1,12,?)", (json.dumps(session),))
            cx.execute("INSERT INTO receipts(request_id,input,response) VALUES(?,?,?)",
                       ("a" * 16, "{}", json.dumps({"view": {"feedback": feedback}})))

    def upgrade(self):
        return server.Store(self.data, tz="UTC", clock=lambda: DAY_ZERO)

    def test_030_resumes_original_comparison_after_hint(self):
        self.write_v1()
        store = self.upgrade()
        current = store.read()
        self.assertEqual(current["revision"], 13)
        self.assertTrue(current["view"]["hint"])
        q = current["view"]["question"]
        self.assertEqual(q["id"], "C00.1.1.coat.2.0")
        self.assertEqual([g["total"] for g in q["groups"]], [90, 10])
        self.assertEqual(q["options"], ["Black coats", "Other colors", "The two rates are equal"])
        result = store.submit(dict(revision=13, request_id=uuid4().hex,
                                   action=dict(type="answer", question_id=q["id"],
                                               choice=1, confidence="unknown")))
        self.assertTrue(result["view"]["feedback"]["correct"])
        reopened = self.upgrade()
        self.assertEqual(reopened.read(), result)
        r, = reopened.history()["rounds"]
        self.assertEqual(r["checks"], [])
        self.assertTrue(r["rows"][1]["hinted"])
        self.assertEqual(r["rows"][1]["choice"], "Other colors")

    def test_031_preserves_practice_and_an_unanswered_second_round(self):
        self.write_v1(completed=True)
        store = self.upgrade()
        current = store.read()["view"]
        self.assertEqual(current["question"]["id"], "C00.1.2.plant.1.0")
        self.assertTrue(current["hint"])
        r, = store.history()["rounds"]
        self.assertEqual([x["choice"] for x in r["rows"]],
                         ["Black coats", "Other colors", "East line", "Riverside"])
        self.assertEqual([x["confidence"] for x in r["rows"]], ["sure", "unsure", "unknown", "sure"])
        self.assertEqual([x["correct"] for x in r["rows"]], [False, True, False, True])
        self.assertEqual([x["practice"] for x in r["rows"]], [False, False, False, True])
        self.assertEqual([x["date"] for x in r["rows"]], ["2026-01-01"] * 4)
        self.assertEqual([x["delay"] for x in r["checks"]], [1, 7, 14, 30])
        self.assertIn("8.9%", r["rows"][1]["explanation"])
        self.assertEqual(self.upgrade().history(), store.history())
        with closing(store.connect()) as cx:
            self.assertEqual(cx.execute("PRAGMA user_version").fetchone()[0], 2)
            self.assertEqual(cx.execute("SELECT count(*) FROM receipts").fetchone()[0], 0)

    def test_inconsistent_grade_cannot_replace_original_file(self):
        self.write_v1(corrupt=True)
        original = self.db.read_bytes()
        with self.assertRaises((ValueError, sqlite3.DatabaseError, RuntimeError)):
            self.upgrade()
        self.assertEqual(self.db.read_bytes(), original)

    def test_sql_failure_after_session_update_rolls_back_whole_upgrade(self):
        self.write_v1(completed=True)
        with closing(sqlite3.connect(self.db)) as cx, cx:
            cx.execute("""CREATE TRIGGER stop_upgrade BEFORE DELETE ON receipts
                          BEGIN SELECT RAISE(ABORT, 'simulated interruption'); END""")
        original = self.db.read_bytes()
        with self.assertRaises(sqlite3.DatabaseError):
            self.upgrade()
        self.assertEqual(self.db.read_bytes(), original)
