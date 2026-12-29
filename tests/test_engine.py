"""C00. Test the public view separately from the durable record."""
import itertools
import json
import unittest
from pathlib import Path

import engine


def act(s, action_type, **fields):
    engine.apply(s, {"type": action_type, **fields})
    return engine.view(s)


def answer(s, choice, confidence="unknown"):
    question = engine.view(s)["question"]
    return act(s, "answer", question_id=question["id"], choice=choice, confidence=confidence)


def reopen(s):
    return json.loads(json.dumps(s, ensure_ascii=False))


class Lesson(unittest.TestCase):
    def test_takeaway_only_after_the_last_answer_and_survives_review(self):
        for scene in engine.SCENES:
            for second, marker in ((1, "highest risk"), (0, "out of")):
                s = engine.fresh()
                act(s, "scene", scene=scene)
                for pick in (0, second):
                    self.assertNotIn("takeaway", answer(s, pick)["feedback"])
                    self.assertNotIn("takeaway", json.dumps(act(s, "next")))
                result = answer(s, 0)
                question = result["feedback"]["takeaway"]
                self.assertIn(marker, question)
                self.assertEqual(question, engine.view(reopen(s))["feedback"]["takeaway"])
                self.assertEqual(len(result["results"]), 3)
                for pick in (1, 2):
                    self.assertNotIn("takeaway", json.dumps(act(s, "retry")))
                    practice = answer(s, pick)
                    self.assertEqual(practice["feedback"]["takeaway"], question)
                    self.assertEqual(practice["results"][:3], result["results"])
                self.assertNotIn("takeaway", json.dumps(act(s, "restart", scene=scene)))

    def test_visible_fields_and_no_preanswer_leaks(self):
        s = engine.fresh()
        for step, answer_key in enumerate([2, 1, 0], 1):
            v = engine.view(s)
            self.assertIsNone(v["hint"])
            self.assertIsNone(v["feedback"])
            self.assertEqual(v["step"], step)
            self.assertFalse(v["can_retry"])
            self.assertEqual(set(v), {"scene", "step", "round", "practice", "question",
                                      "hint", "feedback", "can_retry", "results", "previous_rounds"})
            self.assertEqual(set(v["question"]), {"id", "title", "prompt", "groups",
                                                    "event", "rate", "unit", "options"})
            self.assertEqual(len(set(v["question"]["options"])), 3)
            self.assertNotIn("answer", json.dumps(v))
            self.assertNotIn("20%", json.dumps(v))
            self.assertNotIn("8.9%", json.dumps(v))
            for g in v["question"]["groups"]:
                self.assertEqual(set(g), {"label", "hits", "total"})
            self.assertEqual(v, engine.view(reopen(s)))
            after = answer(s, answer_key)
            self.assertTrue(after["feedback"]["correct"])
            self.assertEqual(after["feedback"]["answer"], answer_key)
            self.assertEqual(after["feedback"]["confidence"], "unknown")
            self.assertTrue(after["feedback"]["alternate"])
            self.assertEqual(after, engine.view(reopen(s)))
            if step < 3:
                act(s, "next")

    def test_experiment_only_after_submission(self):
        static = "".join(f.read_text() for f in (Path(engine.__file__).parent / "web").glob("*") if f.is_file() and f.suffix != ".woff2")
        for scene in engine.SCENES:
            s = engine.fresh()
            before = static + json.dumps(act(s, "scene", scene=scene), ensure_ascii=False)
            after = answer(s, 0)
            exp = after["feedback"]["experiment"]
            variants = exp["choices"]
            for text in (exp["title"], exp["intro"], exp["label"], variants[0]["summary"],
                         variants[1]["summary"], after["feedback"]["headline"], "8.9%", "Both rates are 10%"):
                self.assertNotIn(text, before)
            for v, totals, expected in zip(variants, [[80, 20], [40, 60]], [[10, 10], [20, 3.3]]):
                self.assertEqual(v["totals"], totals)
                self.assertEqual([round(100*g["hits"]/n, 1) for g, n in
                                  zip(after["question"]["groups"], v["totals"])], expected)
            act(s, "next")
            self.assertNotIn("experiment", answer(s, 0)["feedback"])

    def test_three_scenes_and_typed_attempts(self):
        s = engine.fresh()
        ids = set()
        for scene, event in (("coat", "Returned"), ("plant", "Bloomed"), ("video", "Viral")):
            v = act(s, "scene", scene=scene)
            self.assertEqual(v["results"], [])
            q = v["question"]
            ids.add(q["id"])
            self.assertEqual(q["event"], event)
            self.assertEqual([(g["hits"], g["total"]) for g in q["groups"]], [(8, None), (2, None)])
            self.assertEqual(s["attempts"], [])
        self.assertEqual(len(ids), 3)
        self.assertIsInstance(act(s, "hint")["hint"], str)
        self.assertIsNone(engine.view(s)["feedback"])
        wrong = answer(s, 1, "sure")
        self.assertEqual(wrong["feedback"]["selected"], 1)
        self.assertEqual(wrong["feedback"]["answer"], 2)
        self.assertEqual(wrong["results"], [{"step": 1, "practice": False, "correct": False,
                                             "confidence": "sure", "hinted": True}])
        self.assertNotIn("8.9%", str(wrong))
        self.assertEqual(len(s["attempts"]), 1)

    def test_every_q2_fork_and_same_target_retries(self):
        for scene, choice, conf, hint in itertools.product(
                ("video", "coat", "plant"), range(3), ("sure", "unsure", "unknown"), (True, False)):
            with self.subTest(scene=scene, choice=choice, conf=conf, hint=hint):
                s = engine.fresh()
                act(s, "scene", scene=scene)
                answer(s, 0)
                q = act(s, "next")["question"]
                self.assertEqual([(g["hits"], g["total"]) for g in q["groups"]],
                                 [(8, 90), (2, 10)])
                if hint:
                    self.assertTrue(act(s, "hint")["hint"])
                v = answer(s, choice, conf)
                self.assertEqual(v["feedback"]["correct"], choice == 1)
                self.assertEqual(v["feedback"]["confidence"], conf)
                self.assertEqual(v["results"][-1]["hinted"], hint)
                for text in ("8.9%", "20%", "18"):
                    self.assertIn(text, str(v["feedback"]))
                self.assertNotIn("West line", str(v))
                self.assertNotIn("Warehouse A", str(v))
                boundary = choice == 1 and not hint and conf != "unsure"
                cases = ([("Damaged", 0), ("Bruised", 1), ("Late starts", 2)] if boundary else
                         [("Late", 1), ("Sold", 0), ("Won", 2)])
                ids = set()
                for i, (event, key) in enumerate(cases):
                    v = act(s, "next" if not i else "retry")
                    self.assertEqual(v["question"]["event"], event)
                    self.assertIs(v["practice"], i != 0)
                    self.assertIsNone(v["hint"])
                    self.assertIsNone(v["feedback"])
                    ids.add(v["question"]["id"])
                    a, b = v["question"]["groups"]
                    if boundary:
                        x, y = a["hits"] // 2, b["hits"] // 2
                    else:
                        x, y = a["hits"] / a["total"], b["hits"] / b["total"]
                    self.assertEqual(key, 2 if x == y else int(y > x))
                    v = answer(s, (key + 1) % 3 if i == 0 else key)
                    self.assertEqual(v["feedback"]["answer"], key)
                    self.assertEqual(v["can_retry"], i < len(cases) - 1)
                    self.assertEqual(v, engine.view(reopen(s)))
                self.assertEqual(len(ids), 3)
                self.assertEqual([r["correct"] for r in v["results"][2:]], [False, True, True])
                self.assertEqual([r["practice"] for r in v["results"]], [False] * 3 + [True] * 2)
                self.assertEqual(len(s["attempts"]), 5)
                with self.assertRaises(ValueError):
                    act(s, "retry")
                prior = reopen(s["attempts"])
                v = act(s, "restart", scene="plant")
                self.assertEqual(v["round"], 2)
                self.assertEqual(v["step"], 1)
                self.assertEqual(v["results"], [])
                self.assertEqual(v["scene"], "plant")
                self.assertEqual(len(v["previous_rounds"]), 1)
                history = v["previous_rounds"][0]
                self.assertEqual(history["scene"], scene)
                self.assertEqual(history["round"], 1)
                self.assertEqual(len(history["results"]), 5)
                self.assertEqual([r["correct"] for r in history["results"][2:]], [False, True, True])
                self.assertEqual(set(history["results"][0]), {"step", "practice", "correct", "confidence", "hinted"})
                self.assertNotIn("selected", str(v))
                self.assertNotIn("answer", str(v))
                self.assertEqual(s["attempts"], prior)
                answer(s, 2)
                self.assertEqual(s["attempts"][:5], prior)

    def test_bad_inputs_and_illegal_transitions_are_atomic(self):
        s = engine.fresh()
        good = dict(type="answer", question_id=engine.view(s)["question"]["id"],
                    choice=0, confidence="unsure")

        def reject(*inputs):
            original = reopen(s)
            for action in inputs:
                with self.subTest(action=action):
                    with self.assertRaises(ValueError):
                        engine.apply(s, action)
                    self.assertEqual(s, original)

        reject({}, None, [], False, 4, {"type": []}, {"type": "bogus"},
               {"type": "next"}, {"type": "retry"}, {"type": "restart", "scene": "coat"},
               {"type": "scene", "scene": []}, {"type": "scene", "scene": "invented"},
               {"type": "hint", "choice": 0}, dict(good, correct=True))
        for key, bad_values in {
            "choice": [-1, 3, 1.0, True, False, [], "1", None],
            "confidence": ["", [], "yes", False, None],
            "question_id": [None, 0, "", [], "other"],
        }.items():
            reject(*[dict(good, **{key: bad}) for bad in bad_values],
                   {k: v for k, v in good.items() if k != key})
        act(s, "scene", scene="plant")
        reject(good)
        answer(s, 1)
        reject({"type": "hint"}, {"type": "scene", "scene": "coat"},
               {"type": "retry"}, {"type": "restart", "scene": "video"})
        act(s, "next")
        reject({"type": "scene", "scene": "video"}, {"type": "next"}, good)
        answer(s, 1)
        act(s, "next")
        answer(s, 0)
        reject({"type": "next"}, {"type": "restart"}, {"type": "restart", "scene": []})

    def test_feedback_is_for_selected_option_and_retries_remain_distinct(self):
        messages = []
        s = engine.fresh()
        for i in range(3):
            a = engine.fresh()
            messages.append(answer(a, i)["feedback"]["explanation"])
        self.assertEqual(len(set(messages)), 3)
        for i in range(2):
            answer(s, 2)
            act(s, "next")
            answer(s, 0)
            act(s, "next")
            answer(s, 0)
            act(s, "retry")
            answer(s, 1)
            act(s, "retry")
            answer(s, 1)
            self.assertEqual(len(engine.view(s)["results"]), 5)
            act(s, "restart", scene="video")
        self.assertEqual(len(s["attempts"]), 10)
        self.assertEqual(len({a["question_id"] for a in s["attempts"]}), 10)

    def test_confident_error_leads_with_a_concrete_comparison(self):
        texts = {}
        for confidence in ("sure", "unsure"):
            s = engine.fresh()
            answer(s, 2)
            act(s, "next")
            feedback = answer(s, 0, confidence)["feedback"]
            texts[confidence] = feedback["explanation"]
            self.assertNotEqual(feedback["explanation"], feedback["alternate"])
        self.assertIn("by 9", texts["sure"])
        self.assertIn("8.9%", texts["unsure"])

    def test_hint_cannot_be_removed_by_switching_scenes(self):
        s = engine.fresh()
        act(s, "hint")
        act(s, "scene", scene="plant")
        result = answer(s, 2)
        self.assertTrue(result["results"][0]["hinted"])
        self.assertFalse(act(s, "next")["hint"])

    def test_objective_does_not_change_after_a_retry(self):
        for choice, objective in [(0, "rate"), (1, "count")]:
            s = engine.fresh()
            answer(s, 2)
            act(s, "next")
            answer(s, choice)
            act(s, "next")
            answer(s, 1)
            act(s, "retry")
            answer(s, 2)
            self.assertEqual([a["objective"] for a in s["attempts"]],
                             ["missing_total", "rate", objective, objective])
            self.assertEqual(s["attempts"][2]["evidence"],
                             "transfer" if objective == "rate" else "boundary")
            self.assertEqual(s["attempts"][3]["evidence"], "practice")


if __name__ == "__main__":
    unittest.main()
