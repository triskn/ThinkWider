"""Content and rendering contracts for the two-lesson preview. No network required."""
import json
import re
import unittest
from dataclasses import asdict
from fractions import Fraction
from pathlib import Path
from urllib.parse import urlsplit

from curriculum import EARLY_FOCUS, REVIEWS, SAMPLING, SOURCES, GUIDED_BOUNDARY, REINFORCEMENT


ROOT = Path(__file__).resolve().parents[1]


def solution(item):
    return item.options[item.answer]


def values(item):
    return [int(n) for n in re.findall(r"\d+", item.title)]


class Curriculum(unittest.TestCase):
    def test_complete_cards_and_distinct_checkpoints(self):
        self.assertEqual(set(SAMPLING), {
            "first", "compare", "basic", "advanced", "basic1", "basic2", "advanced1", "advanced2",
        })
        self.assertEqual(set(REVIEWS), {"sampling", "rates"})
        self.assertEqual(set(EARLY_FOCUS["rates"]), {"rate", "count"})
        self.assertEqual(set(EARLY_FOCUS["sampling"]), {"compare", "basic", "advanced"})
        cards = [*SAMPLING.values(), *GUIDED_BOUNDARY.values(), *REINFORCEMENT.values()]
        drawing = (ROOT / "web" / "sampling.js").read_text()
        for unit, checkpoints in REVIEWS.items():
            self.assertEqual(set(checkpoints), {1, 3, 7, 14, 30})
            cards.extend(checkpoints.values())
            cards.extend(EARLY_FOCUS[unit].values())
            source = SOURCES[unit]
            self.assertTrue(source["title"])
            self.assertEqual(urlsplit(source["url"]).scheme, "https")
            self.assertIn("fictional", source["note"])
        self.assertEqual(len({card.title for card in cards}), len(cards))
        for card in cards:
            with self.subTest(title=card.title):
                self.assertEqual(len(card.options), 3)
                self.assertEqual(len(set(card.options)), 3)
                self.assertIn(card.answer, range(3))
                self.assertTrue(all(card.options))
                self.assertTrue(all((card.title, card.prompt, card.hint, card.headline, card.explanation)))
                self.assertNotEqual(card.explanation, card.alternate)
                self.assertIn("  " + card.art + ": ", drawing)
                self.assertEqual(card.demo is not None, card is SAMPLING["first"])
                self.assertNotRegex(json.dumps(asdict(card), ensure_ascii=False), r"[\u3400-\u9fff]")

    def test_holdout_titles_and_explanations_never_bundled_with_client(self):
        static = "\n".join(f.read_text() for f in (ROOT / "web").iterdir()
                           if f.suffix in {".js", ".html", ".css", ".svg"})
        lesson = json.dumps([asdict(x) for x in SAMPLING.values()], ensure_ascii=False)
        for group in (*REVIEWS.values(), *EARLY_FOCUS.values(), GUIDED_BOUNDARY, REINFORCEMENT):
            for item in group.values():
                for text in (item.title, item.prompt, item.explanation, item.alternate):
                    self.assertNotIn(text, static)
                    self.assertNotIn(text, lesson)

    def test_experiment_uses_same_speed_for_all_three_camera_gaps(self):
        choices = SAMPLING["first"].demo["choices"]
        self.assertEqual([c["label"] for c in choices], ["1 s", "¼ s", "¾ s"])
        for choice, gap in zip(choices, (1, 0.25, 0.75)):
            frames = choice["frames"]
            self.assertEqual(len(frames), 4)
            for i, frame in enumerate(frames):
                seconds = gap * i
                self.assertEqual(frame["seconds"], seconds)
                self.assertEqual(frame["angle"], (360 * seconds) % 360)
                self.assertEqual(frame["position"], ("top", "right", "bottom", "left")[int(seconds * 4) % 4])

    def test_sampling_solutions(self):
        self.assertIn("can’t tell", solution(SAMPLING["first"]))
        compare = SAMPLING["compare"]
        turn_time, = values(compare)
        self.assertIn("half a second", compare.prompt)
        self.assertEqual(Fraction(1, 2) / turn_time, Fraction(1, 4))
        self.assertEqual(solution(compare), "On the right")
        self.assertEqual(solution(SAMPLING["basic"]), "4 seconds")
        self.assertEqual(solution(SAMPLING["advanced"]), "Either direction is possible")
        fountain = SAMPLING["basic1"]
        times = values(fountain)
        self.assertFalse(any(0 <= t - launch < 1 for t in times[3:] for launch in times[:3]))
        self.assertEqual(solution(fountain), "None")
        sign = SAMPLING["basic2"]
        sun, moon = values(sign)
        correct = [opt for opt in sign.options if int(opt.split()[0]) % (sun + moon) >= sun]
        self.assertEqual(correct, [solution(sign)])
        self.assertEqual(solution(SAMPLING["advanced1"]), "It didn’t turn")
        self.assertEqual(solution(SAMPLING["advanced2"]), "3 seconds after a photo")
        self.assertEqual(solution(EARLY_FOCUS["sampling"]["compare"]), f"At {12 * 30 // 40}")
        self.assertEqual(solution(EARLY_FOCUS["sampling"]["basic"]), "After 4 seconds")
        self.assertEqual(solution(EARLY_FOCUS["sampling"]["advanced"]), "Another 5 seconds later")
        self.assertIn("gone unseen", solution(REVIEWS["sampling"][7]))
        self.assertIn("maximum", solution(REVIEWS["sampling"][14]))
        self.assertIn("timer", solution(REVIEWS["sampling"][30]))
        pump = REVIEWS["sampling"][30]
        minutes_on, duration, _ = values(pump)
        self.assertIn(f"{24 * minutes_on // duration} hours", pump.alternate)

    def test_rates_distinguish_larger_share_from_more_repairs(self):
        cards = REVIEWS["rates"]
        self.assertIn("each day", solution(cards[1]))
        self.assertIn("each shift", solution(cards[7]))
        lake, bikes, city, total = values(cards[3])
        self.assertLess(Fraction(lake, bikes), Fraction(city, total))
        self.assertGreater(lake, city)
        self.assertEqual(solution(cards[3]), "At the lake")
        june, j1, july, j2 = values(cards[14])
        self.assertEqual(Fraction(june, j1), Fraction(july, j2))
        self.assertEqual(solution(cards[14]), "It stayed the same")
        desks, d, floors, f = values(cards[30])
        self.assertGreater(Fraction(f, floors), Fraction(d, desks))
        self.assertGreater(d, f)
        self.assertEqual(solution(cards[30]), "Higher rate on floor lamps, fix desk lamps")
        self.assertEqual(solution(EARLY_FOCUS["rates"]["count"]), "Maple")
        self.assertEqual(solution(EARLY_FOCUS["rates"]["rate"]), "Wednesday")
