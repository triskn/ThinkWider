"""C00. Keep the answer key and lesson policy server-side.

All persistent state is JSON-compatible. The enclosing service is responsible
for request idempotence, revision checks and committing each action atomically.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import datetime, timezone


@dataclass(frozen=True)
class Scene:
    title: str
    prompt: str
    second_title: str
    labels: tuple[str, str]
    unit: str
    event: str
    rate: str
    missing: str
    comparison: str
    outcome: str
    first_reason: tuple[str, str]
    sample: str
    experiment_label: str


SCENES = {
    "video": Scene(
        "Last month, 10 of a creator’s videos went viral. Eight used the same song.",
        "Which group had a higher viral hit rate?",
        "The creator posted 100 videos that month. Ninety used the song.",
        ("With the song", "Without the song"), "videos", "Viral", "viral rate",
        "How many videos did the creator post in each group?",
        "With the song, 8 of 90 videos went viral (about 8.9%). Without it, 2 of 10 went viral (20%).",
        "Videos without the song had a higher hit rate.",
        ("Eight hits may sound like a lot. How many videos used the song and never went viral?",
         "Two hits could be a lot if the creator rarely skipped the song. We need the total for each group."),
        "Imagine the creator posted 100 videos. Keep the same 10 viral hits.",
        "Videos with the song"),
    "coat": Scene(
        "Shoppers returned 10 coats from one shipment. Eight were black.",
        "Which coats had a higher return rate?",
        "The store sold 100 coats from that shipment. Of those, 90 were black.",
        ("Black coats", "Other colors"), "coats", "Returned", "return rate",
        "How many coats of each color did the store sell?",
        "Shoppers returned 8 of 90 black coats (about 8.9%) and 2 of 10 coats in other colors (20%).",
        "Other colors had a higher return rate.",
        ("Eight black coats came back. If nearly every coat sold was black, those eight might be a small share.",
         "Two returns could be a large share of a few sales or a small share of many. We need the sales totals."),
        "Imagine the store sold 100 coats. The same 10 came back.",
        "Black coats sold"),
    "plant": Scene(
        "Of the 10 seedlings that bloomed, 8 grew by the south window.",
        "Which window had a higher bloom rate?",
        "Of 100 seedlings, 90 grew by the south window and 10 by the north.",
        ("South window", "North window"), "seedlings", "Bloomed", "bloom rate",
        "How many seedlings grew by each window?",
        "At the south window, 8 of 90 seedlings bloomed (about 8.9%). At the north window, 2 of 10 bloomed (20%).",
        "A larger share bloomed at the north window.",
        ("Eight seedlings bloomed at the south window. There might also have been many more seedlings there.",
         "Two blooms could mean two out of two or two out of a hundred. We need both windows’ totals."),
        "Imagine there were 100 seedlings. Keep the same 10 in bloom.",
        "Seedlings at the south window"),
}


@dataclass(frozen=True)
class Problem:
    title: str
    prompt: str
    labels: tuple[str, str]
    hits: tuple[int, int]
    totals: tuple[int | None, int | None]
    unit: str
    event: str
    rate: str
    third: str
    answer: int
    hint: str
    headline: str
    explanation: str
    alternate: str


def _first(scene):
    return Problem(
        scene.title, scene.prompt, scene.labels, (8, 2), (None, None), scene.unit, scene.event,
        scene.rate, "There’s not enough information", 2,
        f"Are these ten {scene.unit} the whole group, or could there be more?",
        "We need both group totals.", "",
        "Imagine two classes. Eight students win a prize in one class and two in the other. "
        "If the classes have eight and two students, everyone wins.",
    )


def _second(scene):
    return Problem(
        scene.second_title, scene.prompt, scene.labels, (8, 2), (90, 10), scene.unit,
        scene.event, scene.rate, "The two rates are equal", 1,
        "Divide the last number in each row by the total in that row.",
        scene.outcome,
        scene.comparison,
        "Multiply both numbers in the smaller group by 9. Two out of 10 becomes 18 out of 90. "
        "Now compare 18 with 8.",
    )


# Each branch has a main question and two optional exercises with the same objective.
TRANSFER = {
    "rate": (
        Problem(
            "Last week, 24 trains ran late across two subway lines.",
            "Which line had a higher percentage of late trains?",
            ("East line", "West line"), (18, 6), (600, 100), "trains", "Late", "delay rate",
            "Both had the same rate", 1, "Compare how many trains ran late per 100 trips on each line.",
            "The West line had twice the delay rate.",
            "On the East line, 18 of 600 trains ran late, or 3%. On the West line, 6 of 100 ran late, or 6%.",
            "Split the 600 East line trips into six sets of 100. The 18 delays average out to 3 per set. "
            "The West line had 6 delays in its 100 trips.",
        ),
        Problem(
            "Two bookstores put new books on their shelves last week.",
            "Which store sold a larger share of its new books?",
            ("Riverside", "Corner Books"), (36, 60), (120, 300), "books", "Sold", "share sold",
            "Both sold the same share", 0, "Compare sales with the number of new books each store started with.",
            "Riverside sold a larger share.",
            "Riverside sold 36 of 120 books, or 30%. Corner Books sold 60 of 300, or 20%.",
            "Picture ten equal sections of new books in each store. Riverside sold enough to empty three "
            "sections. Corner Books sold enough to empty two.",
        ),
        Problem(
            "Students from two schools entered the same competition.",
            "Which school had a higher share of prizewinners?",
            ("East School", "West School"), (12, 4), (240, 80), "entrants", "Won", "win rate",
            "Both had the same share", 2, "How many students entered for every winner at each school?",
            "One in 20 won at each school.",
            "East had 12 winners among 240 entrants. West had 4 among 80. Both schools had a 5% win rate.",
            "East sent three times as many students and won three times as many prizes. "
            "Multiplying both numbers by three leaves the fraction unchanged.",
        ),
    ),
    "count": (
        Problem(
            "Better packaging would cut the number of damaged parcels in half at one warehouse.",
            "Where would the upgrade save more parcels?",
            ("Warehouse A", "Warehouse B"), (18, 6), (900, 100), "parcels", "Damaged", "damage rate",
            "Both would save the same number", 0, "Find half the number of damaged parcels at each warehouse.",
            "Warehouse A would save 9 parcels.",
            "Half of 18 is 9. At Warehouse B, half of 6 is only 3. The upgrade would save six more parcels at A.",
            "B has a higher damage rate, 6% versus 2%. Cover the totals and look at the damaged parcels. "
            "The upgrade saves half of those.",
        ),
        Problem(
            "New crates would cut bruising in half. There are enough crates for one orchard.",
            "Which orchard could save more apples?",
            ("Hilltop", "Valley"), (20, 40), (200, 800), "apples", "Bruised", "bruising rate",
            "Both would save the same number", 1, "How many bruised apples would each orchard avoid?",
            "Valley could save 20 apples.",
            "Hilltop would go from 20 bruised apples to 10. Valley would go from 40 to 20, saving twice as many.",
            "Hilltop has 10 bruised apples per 100 and Valley has 5. Valley grows four times as many apples, "
            "so more apples stand to benefit there.",
        ),
        Problem(
            "A new schedule would cut late starts in half at one cinema.",
            "Which cinema would gain more on-time screenings?",
            ("Cinema A", "Cinema B"), (16, 16), (200, 300), "screenings", "Late starts", "late start rate",
            "Both would gain the same number", 2, "Count the screenings that could move from late to on time.",
            "Each cinema would gain 8 on-time screenings.",
            "Both cinemas had 16 late starts. Halving that number puts eight more screenings on time at each.",
            "Cinema A had fewer screenings, so its 16 late starts made up a larger share. "
            "The new schedule fixes the same number at either cinema.",
        ),
    ),
}


def fresh():
    return {"scene": "video", "round": 1, "step": 1, "practice_index": 0,
            "hinted": False, "attempts": []}


def _qid(s):
    return f"C00.{s.get('edition', 1)}.{s['round']}.{s['scene']}.{s['step']}.{s['practice_index']}"


def _current(s):
    if s["attempts"] and s["attempts"][-1]["question_id"] == _qid(s):
        return s["attempts"][-1]
    return None


# v1 material stays readable for rounds saved by the 0.3 previews.
ADS = Scene(
    "Two ads brought in 50 signups. Ad A brought in 40 of them.",
    "Which ad had the higher signup rate per visit?",
    "This week, Ad A got 30 signups from 300 visits. Ad B got 12 from 200.",
    ("Ad A", "Ad B"), "visits", "Signups", "signup rate",
    "How many visits did each ad bring in?", "", "",
    ("Ad A brought in more signups. It might also have had far more visits.",
     "Ten signups might be a lot for a small audience. How many people visited?"),
    "Keep the same 40 and 10 signups. Change how many visits Ad A received.",
    "Ad A visits",
)
CASES = {**SCENES, "ads": ADS}

# Each setting now has its own comparison and conclusion. Do not reuse
# the original nine-to-one explanation for other ratios.
COMPARISONS = {
    "coat": replace(_second(SCENES["coat"]),
        title="The store sold 100 coats. Forty were black and 60 were other colors.",
        totals=(40, 60), answer=0, headline="Black coats had a higher return rate.",
        explanation="Shoppers returned 8 of 40 black coats (20%) and 2 of 60 other coats (about 3.3%).",
        alternate="At the same rates, selling 120 of each would mean 24 black coats and 4 other coats came back."),
    "plant": replace(_second(SCENES["plant"]),
        title="Eighty seedlings grew by the south window and 20 by the north window.",
        totals=(80, 20), answer=2, headline="Both windows had a 10% bloom rate.",
        explanation="Eight of 80 bloomed at the south window. Two of 20 bloomed at the north window.",
        alternate="The south window had four times as many seedlings and four times as many blooms."),
    "ads": replace(_second(ADS), hits=(30, 12), totals=(300, 200), answer=0,
        headline="Ad A converted a larger share of visits.",
        explanation="Ad A converted 30 of 300 visits (10%). Ad B converted 12 of 200 (6%).",
        alternate="Per 100 visits, Ad A had 10 signups and Ad B had 6. Compare those two groups of 100."),
}


def _problem(s):
    if s["step"] == 1:
        scene = CASES[s["scene"]]
        if scene is ADS:
            return replace(_first(scene), hits=(40, 10),
                           hint="Do the signup counts include people who visited but did not sign up?")
        return _first(scene)
    if s["step"] == 2:
        if s.get("edition") == 2 and s["scene"] in COMPARISONS:
            return COMPARISONS[s["scene"]]
        return _second(SCENES[s["scene"]])
    return TRANSFER[s["branch"]][s["practice_index"]]


def _can_retry(s):
    return (s["step"] == 3 and _current(s) is not None
            and s["practice_index"] + 1 < len(TRANSFER[s["branch"]]))


def _feedback(s, q, a):
    selected = a["selected"]
    text, alternate = q.explanation, q.alternate
    scene = CASES[s["scene"]]
    if s["step"] == 1:
        text = (*scene.first_reason,
                f"We know how the ten {q.unit} split between the groups. {scene.missing}")[selected]
        if scene is ADS and selected == 2:
            text = "We know how many people signed up, but not how many visited from each ad."
    elif not a["correct"]:
        if s["step"] == 2 and selected == 0 and q.totals == (90, 10):
            text = "The first group is nine times as large. " + text
        if s["step"] == 3 and s["branch"] == "rate" and not s["practice_index"] and selected == 0:
            text = "The East line ran six times as many trains. " + text
        if a["confidence"] == "sure":
            text, alternate = alternate, text
    feedback = {"selected": selected, "correct": a["correct"], "answer": q.answer,
                "confidence": a["confidence"], "headline": q.headline,
                "explanation": text, "alternate": alternate}
    if s["step"] == 1:
        feedback["experiment"] = {
            "title": "Change the group sizes",
            "intro": scene.sample,
            "label": scene.experiment_label,
            "choices": [
                {"totals": [80, 20], "summary": "Both rates are 10%. Switch to 40 and compare again."},
                {"totals": [40, 60], "summary": "The first group now has the higher rate. The counts stayed at 8 and 2."},
            ],
        }
        if scene is ADS:
            feedback["experiment"]["choices"] = [
                {"totals": [400, 100], "summary": "Both rates are 10%. Try 800 visits for Ad A."},
                {"totals": [800, 100], "summary": "Ad B now has twice the signup rate. The counts stayed at 40 and 10."},
            ]
    return feedback


def _review(s, item):
    # Only reconstruct a question already checked in this round. Never include a future exercise.
    step = item["step"]
    state = dict(s, step=step, practice_index=item["practice_index"])
    problem = _problem(state)
    result = _feedback(state, problem, item)
    options = (*problem.labels, problem.third)
    return {"question_id": item["question_id"], "title": problem.title, "prompt": problem.prompt,
            "event": problem.event, "unit": problem.unit,
            "groups": [{"label": label, "hits": hits, "total": total}
                       for label, hits, total in zip(problem.labels, problem.hits, problem.totals)],
            "choice": options[item["selected"]], "solution": options[problem.answer],
            "explanation": result["explanation"], "alternate": result["alternate"]}


def mistake(s, question_id):
    """Allow the current mistake, or a completed item already visible in this round's review."""
    current = _current(s)
    if current is None or (s["step"] != 3 and current["question_id"] != question_id):
        return None
    for item in reversed(s["attempts"]):
        if item["round"] != s["round"]:
            break
        if item["question_id"] == question_id and not item["correct"]:
            q = _problem(dict(s, step=item["step"], practice_index=item["practice_index"]))
            return q, item
    return None


def view(s):
    """Only the active prompt is public. Never serialize internal state to the page."""
    q, a = _problem(s), _current(s)
    question = {
        "id": _qid(s), "title": q.title, "prompt": q.prompt,
        "options": [*q.labels, q.third], "unit": q.unit, "event": q.event, "rate": q.rate,
        "groups": [{"label": label, "hits": hits, "total": total}
                   for label, hits, total in zip(q.labels, q.hits, q.totals)],
    }
    fields = ("step", "practice", "correct", "confidence", "hinted")
    # Only display outcomes. The learner may face the same prompt in a new round.
    current = []
    previous = {}
    reviews = []
    for item in s["attempts"]:
        result = {k: item[k] for k in fields}
        number = item["round"]
        if number == s["round"]:
            current.append(result)
            if a and s["step"] == 3:
                reviews.append(_review(s, item))
        elif number == 1 or number >= s["round"] - 10:
            group = previous.setdefault(number, {"round": number, "scene": item["scene"], "results": []})
            group["results"].append(result)
    feedback = _feedback(s, q, a) if a else None
    if reviews:
        feedback["reviews"] = reviews
        # Give the learner a reusable question after the transfer task, never as an early hint.
        feedback["takeaway"] = (
            "Before we compare these numbers, what’s each one out of?"
            if s["branch"] == "rate" else
            "Which group has the highest risk, and where could we prevent the most problems?"
        )
    return {
        "scene": s["scene"], "step": s["step"], "round": s["round"],
        "practice": bool(s["practice_index"]), "question": question,
        "hint": q.hint if s["hinted"] else None,
        "feedback": feedback,
        "results": current, "previous_rounds": list(reversed(previous.values())),
        "can_retry": _can_retry(s),
    }


_FIELDS = {
    "scene": {"type", "scene"}, "hint": {"type"}, "next": {"type"},
    "answer": {"type", "question_id", "choice", "confidence"},
    "retry": {"type"}, "restart": {"type", "scene"},
}


def apply(s, action):
    """Validate the entire transition before mutating state."""
    kind = action.get("type") if isinstance(action, dict) else None
    if not isinstance(kind, str) or set(action) != _FIELDS.get(kind):
        raise ValueError("That action is unavailable.")
    current = _current(s)
    step = s["step"]

    if kind in ("scene", "restart"):
        scene = action["scene"]
        if not isinstance(scene, str) or scene not in (CASES if s.get("edition") == 2 else SCENES):
            raise ValueError("Choose one of the three topics.")
        if kind == "scene" and step == 1 and not current:
            # Scene switches test the same judgment. A hint already seen still counts.
            s["scene"] = scene
            return
        if kind == "restart" and step == 3 and current:
            s.update(fresh() | {"scene": scene, "round": s["round"] + 1, "attempts": s["attempts"]})
            s.pop("branch", None)
            return
    elif kind == "hint" and not current:
        s["hinted"] = True
        return
    elif kind == "answer" and not current:
        choice, confidence = action["choice"], action["confidence"]
        if action["question_id"] != _qid(s):
            raise ValueError("The question changed. Refresh before choosing again.")
        if type(choice) is not int or choice not in (0, 1, 2):
            raise ValueError("Choose one answer.")
        if confidence not in ("sure", "unsure", "unknown"):
            raise ValueError("Choose a confidence level or leave it blank.")
        q = _problem(s)
        objective = {1: "missing_total", 2: "rate", 3: s.get("branch")}[step]
        evidence = {1: "recognition", 2: "application", 3: "boundary" if objective == "count" else "transfer"}[step]
        s["attempts"].append({
            "question_id": _qid(s), "round": s["round"], "scene": s["scene"], "step": step,
            "practice": bool(s["practice_index"]), "practice_index": s["practice_index"],
            "objective": objective, "evidence": "practice" if s["practice_index"] else evidence,
            "selected": choice, "correct": choice == q.answer, "confidence": confidence,
            "hinted": s["hinted"], "at": datetime.now(timezone.utc).isoformat(),
        })
        return
    elif kind == "next" and current and step < 3:
        if step == 2:
            direct = current["correct"] and not current["hinted"] and current["confidence"] != "unsure"
            s["branch"] = "count" if direct else "rate"
        s.update(step=step + 1, hinted=False)
        return
    elif kind == "retry" and _can_retry(s):
        s.update(practice_index=s["practice_index"] + 1, hinted=False)
        return
    raise ValueError("This round has moved on. Refresh to see your progress.")
