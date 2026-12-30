"""Persistent single-learner course, versioned records and calendar reviews.

All dates in the schedule are local calendar dates. Clock input and review
selection live on the server. Never send a pending review's content or key.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

import curriculum
import engine

UNITS = {
    "rates": "The story behind the numbers",
    "sampling": "The wheel in the photo",
}
SCENES = {"video": "Videos", "coat": "Shopping", "plant": "Plants", "ads": "Ads", "wheel": "The wheel"}
WINDOW = {1: 2, 3: 2, 7: 1, 14: 6, 30: 6}
PRIORITY = {7: 0, 1: 1, 3: 1, 14: 2, 30: 2}
FIELDS = {
    "scene": {"scene"}, "hint": set(), "next": set(), "retry": set(),
    "answer": {"question_id", "choice", "confidence"},
    "restart": {"scene"}, "start": set(), "results": set(), "finish": set(),
    "review": {"id"}, "later": {"id"}, "leave": set(), "advance": {"days"},
    "clear": {"confirm"}, "zone": {"zone"}, "reinforce": set(), "resume": set(),
}


def zone(name):
    if name == "Local":
        return None
    if not isinstance(name, str) or len(name) > 80 or not name.isascii():
        raise ValueError("Use a city time zone such as Europe/London.")
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError, OSError):
        raise ValueError("Choose a valid city time zone, such as Europe/London.") from None


def day_of(s, now):
    return (now.astimezone(zone(s["zone"])).date() + timedelta(days=s["offset"])).isoformat()


def plus(day, days):
    return (date.fromisoformat(day) + timedelta(days=days)).isoformat()


def _round(n, scene="video", *, edition=2, replay=False):
    return dict(engine.fresh(), round=n, scene=scene, edition=edition,
                unit="sampling" if scene == "wheel" else "rates", replay=replay,
                rows=[], completed=None, summary=False)


def fresh(tz):
    zone(tz)
    return {"rounds": [_round(1)], "tasks": [], "review": None, "zone": tz, "offset": 0,
            "finished": False, "last_day": None}


def _order(r):
    # Choices are always saved as semantic indices. Freeze the permutation
    # with the edition, round, step and scene so reconnecting never flips it.
    if r["edition"] == 1:
        return [0, 1, 2]
    shift = (list(SCENES).index(r["scene"]) if r["step"] == 1
             else (r["round"] - 1) * (r["step"] - 1) + r["practice_index"])
    return [(i + shift) % 3 for i in range(3)]


def _sampling_key(r):
    if r["step"] < 3:
        return ("first", "compare")[r["step"] - 1]
    return r["branch"] + (str(r["practice_index"]) if r["practice_index"] else "")


def _sampling_id(r):
    return f"C01.1.{r['round']}.{r['step']}.{r['practice_index']}"


def _item_question(q, qid):
    return dict(id=qid, title=q.title, prompt=q.prompt, options=list(q.options), art=q.art)


def _item_feedback(q, choice):
    return dict(selected=choice, answer=q.answer, correct=choice == q.answer,
                headline=q.headline, explanation=q.explanation, alternate=q.alternate, demo=q.demo)


def _record(q, f, a, day):
    # Keep the exact post-submission copy, including displayed order. History
    # does not regrade a legacy response with the current lesson bank.
    return dict(q, question_id=q["id"], choice=q["options"][f["selected"]],
                solution=q["options"][f["answer"]], headline=f["headline"],
                explanation=f["explanation"], alternate=f["alternate"], date=day,
                **{k: a[k] for k in ("confidence", "hinted", "correct", "step", "practice")})


def _takeaway(r):
    if r["unit"] == "sampling":
        return ("I have readings taken at regular intervals. What could change between readings, "
                "and what could I measure to find out?")
    if r["scene"] == "ads":
        return ("I’m comparing two ads by signups per visit. Ask me for the visits and signups "
                "for each ad before you recommend one.")
    if r["branch"] == "count":
        return ("I’m deciding where to fix a problem. Ask how many cases each group has, "
                "how many are affected and whether I want to reduce risk or prevent the most cases.")
    return ("I’m comparing two groups. Can you help me check how many opportunities each group "
            "had before we decide which outcome was more likely?")


def _weakest(r):
    def rank(a):
        if not a["correct"]:
            return 0 if a["confidence"] == "sure" else 1
        if a["hinted"]:
            return 2
        return 3 if a["confidence"] == "unsure" else 4
    focus = min(r["attempts"][:3], key=rank)
    return focus, rank(focus)


def _insight(r):
    a, rank = _weakest(r)
    row = r["rows"][a["step"] - 1]
    label = f"“{row['choice']}”"
    if rank == 0:
        return f"You marked {label} as Sure and missed it. Try the same decision in a new setting."
    if rank == 1:
        return f"You picked {label}. Try that step again in a different setting."
    if rank == 2:
        return f"You used a hint on question {a['step']}. Try a new case on your own."
    if rank == 3:
        return f"You got question {a['step']} right but felt unsure. Try it in a new setting."
    return "You solved all three without a hint. Next, test whether the same rule still works."


def _complete(s, r, day):
    r.update(completed=day, takeaway=_takeaway(r), insight=_insight(r), zone=s["zone"])
    if r["replay"]:
        return
    a, rank = _weakest(r)
    for n in (1 if rank < 4 else 3, 7, 14, 30):
        due = plus(day, n)
        s["tasks"].append(dict(id=len(s["tasks"]) + 1, unit=r["unit"], round=r["round"],
                               focus=a["objective"], due=due, until=plus(due, WINDOW[n]), delay=n,
                               later=None, shown=None, hinted=False, result=None))


def migrate(old, tz):
    """Reconstruct v1 rounds from typed attempts, retaining the unfinished step."""
    engine.view(old)
    s = fresh(tz)
    s["rounds"] = []
    previous = 0
    for a in old["attempts"]:
        n = a["round"]
        if n != previous:
            if n != previous + 1:
                raise ValueError("Incomplete lesson history.")
            r = _round(n, a["scene"], edition=1, replay=n > 1)
            s["rounds"].append(r)
            previous = n
        r.update(step=a["step"], practice_index=a["practice_index"], hinted=a["hinted"])
        if a["step"] == 3:
            r["branch"] = a["objective"]
        r["attempts"].append(a)
        v = engine.view(r)
        f = v["feedback"]
        if not f or (f["selected"] == f["answer"]) != a["correct"]:
            raise ValueError("This record does not match its original question.")
        stamp = datetime.fromisoformat(a["at"])
        day = day_of(s, stamp)
        r["rows"].append(dict(_record(v["question"], f, a, day), coach=True))
        if a["step"] == 3 and not a["practice"]:
            _complete(s, r, day)
    if previous != old["round"]:
        if old["round"] != previous + 1:
            raise ValueError("Missing round.")
        s["rounds"].append(_round(old["round"], old["scene"], edition=1, replay=bool(previous)))
    r = s["rounds"][-1]
    for key in ("step", "practice_index", "hinted", "branch"):
        if key in old:
            r[key] = old[key]
    return s


def _pending(s, day):
    done = sum(t["result"] is not None and t["result"]["date"] == day for t in s["tasks"])
    available = [t for t in s["tasks"] if not t["result"] and t["due"] <= day <= t["until"]
                 and t["later"] != day]
    available.sort(key=lambda t: (PRIORITY[t["delay"]], t["due"], t["delay"], t["round"]))
    return available[:max(0, 2 - done)]


def _task(s, day):
    if s["review"] is not None and s["last_day"] == day:
        task = s["tasks"][s["review"] - 1]
        if task["result"] or task in _pending(s, day):
            return task
    return None


def _next(s, day, unit=None):
    dates = []
    for t in s["tasks"]:
        if t["result"] or (unit and t["unit"] != unit):
            continue
        earliest = max(t["due"], plus(day, 1) if t["later"] == day else day)
        if earliest <= t["until"]:
            dates.append(earliest)
    return min(dates, default=None)


def _plan(s, day, preview):
    r = s["rounds"][-1]
    done = [c for c in s["rounds"] if c["completed"] and not c["replay"]]
    first = done[0]["completed"] if done else None
    new_day = plus(first, 1) if first and len(done) == 1 else None
    review = _task(s, day)
    due = _pending(s, day)
    return dict(
        date=day, zone=s["zone"], preview=preview, offset=s["offset"],
        due=[dict(id=t["id"], resumed=bool(t["shown"])) for t in due],
        done_today=sum(1 for t in s["tasks"] if t["result"] and t["result"]["date"] == day),
        next_date=_next(s, day), later=sum(t["later"] == day and not t["result"] for t in s["tasks"]),
        new_date=new_day, completed=len(done), total=len(UNITS),
        can_start=bool(new_day and day >= new_day and (r["completed"] or r["replay"])),
        next_title=UNITS["sampling"] if new_day else None, current=r["unit"],
        current_title=UNITS[r["unit"]], step=r["step"], complete=bool(r["completed"]),
        in_practice=bool(r["practice_index"] and not r["summary"]),
        current_round=r["round"], replay=r["replay"], active_review=review and review["id"],
        has_history=any(c["rows"] for c in s["rounds"]),
        start_home=s["finished"] or bool(s["last_day"] and s["last_day"] != day),
    )


def _review_item(t):
    unit = t["unit"]
    if t.get("guided") and t["delay"] == 14:
        return curriculum.GUIDED_BOUNDARY[unit]
    if t["delay"] == 1:
        focus = curriculum.EARLY_FOCUS[unit].get(t["focus"])
        if focus:
            return focus
    return curriculum.REVIEWS[unit][t["delay"]]


def _review_view(s, t):
    extra = bool(s.get("reinforcing"))
    q = curriculum.REINFORCEMENT[t["unit"]] if extra else _review_item(t)
    record = t["practice"] if extra else t
    question = _item_question(q, ("Practice." if extra else "Review.") + str(t["id"]))
    feedback = None
    if record["result"]:
        row = record["result"]
        feedback = _item_feedback(q, row["selected"])
        feedback["context"] = ("This example leaves your review result and dates unchanged." if extra
                               else _connection(s, t))
        feedback["reinforce"] = (not extra and t["delay"] == 7 and not t.get("practice", {}).get("result") and
                                 (row["hinted"] or not row["correct"]))
    return dict(review=True, step=1, question=question, round=t["round"], feedback=feedback,
                practice=extra, results=[], can_retry=False, hint=q.hint if record["hinted"] else None,
                scene="review", unit="review", coach=False)


def _connection(s, t):
    r = s["rounds"][t["round"] - 1]
    topic = {
        "video": "the viral videos", "coat": "the returned coats", "plant": "the seedlings",
        "ads": "the ads", "wheel": "the wheel in the photos",
    }[r["scene"]]
    link = ("Ask what happened between observations." if r["unit"] == "sampling" else
            "Check whether the decision calls for a count or a share.")
    if not t["result"]["correct"]:
        outcome = "Keep this step for another look."
    elif t["result"]["hinted"]:
        outcome = "You solved this case with a hint."
    else:
        outcome = "You applied it in a new setting without a hint."
    return f"Remember {topic}? {link} {outcome}"


def _round_view(r):
    if r["unit"] == "rates":
        v = engine.view(r)
        # Older rounds are available only through the consented History UI.
        v.pop("previous_rounds")
        v["coach"] = r["scene"] != "ads" or r["step"] == 3
    else:
        q = curriculum.SAMPLING[_sampling_key(r)]
        qid = _sampling_id(r)
        a = r["attempts"][-1] if r["attempts"] and r["attempts"][-1]["question_id"] == qid else None
        v = dict(scene="wheel", step=r["step"], round=r["round"], practice=bool(r["practice_index"]),
                 question=_item_question(q, qid), hint=q.hint if r["hinted"] else None, coach=False,
                 feedback=_item_feedback(q, a["selected"]) if a else None,
                 results=[{k: x[k] for k in ("step", "practice", "confidence", "hinted", "correct")}
                          for x in r["attempts"]], can_retry=False)
    v.update(unit=r["unit"], replay=r["replay"], review=False, edition=r["edition"])
    q, f, order = v["question"], v["feedback"], _order(r)
    q["options"] = [q["options"][i] for i in order]
    if f:
        f.update(selected=order.index(f["selected"]), answer=order.index(f["answer"]))
    if r["completed"] and (f or r["summary"]):
        if r["summary"]:
            # An unfinished optional exercise stays parked, including its hint.
            third = r["rows"][2]
            v["feedback"] = f = dict(headline=third["headline"], explanation=third["explanation"],
                                     alternate=third["alternate"], correct=third["correct"],
                                     selected=third["options"].index(third["choice"]),
                                     answer=third["options"].index(third["solution"]))
            v["question"] = third
            v.update(practice=False, hint=None, coach=r["unit"] == "rates")
        f.update(reviews=r["rows"], takeaway=r["takeaway"], insight=r["insight"])
        v["can_retry"] = len(r["attempts"]) < 5
    return v


def session(s, now, preview=False):
    day = day_of(s, now)
    t = _task(s, day)
    v = _review_view(s, t) if t else _round_view(s["rounds"][-1])
    if not t and v["feedback"] and v["feedback"].get("takeaway"):
        v["feedback"]["next_date"] = _next(s, day, v["unit"])
    return {"view": v, "today": _plan(s, day, preview)}


def history(s, now):
    """No pending prompts, keys, credentials, or hidden question IDs."""
    day = day_of(s, now)
    rounds = []
    for r in reversed(s["rounds"]):
        if not r["rows"]:
            continue
        checks = []
        for t in s["tasks"]:
            if t["round"] == r["round"]:
                row = t["result"]
                status = ("checked" if row else "missed" if day > t["until"] else
                          "later" if t["later"] == day else "ready" if t["due"] <= day else "scheduled")
                checks.append(dict(delay=t["delay"], due=t["due"], status=status, row=row,
                                   practice=t.get("practice", {}).get("result")))
        rounds.append(dict(round=r["round"], unit=r["unit"], scene=SCENES[r["scene"]],
                           completed=r["completed"], replay=r["replay"], rows=r["rows"], checks=checks,
                           title=UNITS[r["unit"]], takeaway=r.get("takeaway"), insight=r.get("insight"),
                           focus=_weakest(r)[0]["step"] if not r["replay"] else None,
                           source=curriculum.SOURCES[r["unit"]] if r["completed"] else None))
    return rounds


def mistake(s, qid, now):
    r = s["rounds"][-1]
    if _task(s, day_of(s, now)) or r["unit"] != "rates":
        return None
    # A parked exercise must not obscure the original three mistakes.
    if r["summary"]:
        r = dict(r, practice_index=len(r["attempts"]) - 3)
    entry = engine.mistake(r, qid)
    if entry and entry[0].event != "Signups":
        return entry
    return None


def _sampling_action(r, action):
    kind = action["type"]
    qid = _sampling_id(r)
    current = r["attempts"][-1] if r["attempts"] and r["attempts"][-1]["question_id"] == qid else None
    if kind == "hint" and not current:
        r["hinted"] = True
    elif kind == "answer" and not current:
        key = _sampling_key(r)
        q = curriculum.SAMPLING[key]
        r["attempts"].append(dict(question_id=qid, round=r["round"], scene=r["scene"],
                                  step=r["step"], practice_index=r["practice_index"],
                                  practice=bool(r["practice_index"]), objective=key,
                                  selected=action["choice"], correct=q.answer == action["choice"],
                                  confidence=action["confidence"], hinted=r["hinted"]))
    elif kind == "next" and current and r["step"] < 3:
        if r["step"] == 2:
            direct = current["correct"] and not current["hinted"] and current["confidence"] != "unsure"
            r["branch"] = "advanced" if direct else "basic"
        r.update(step=r["step"] + 1, hinted=False)
    elif kind == "retry" and current and r["step"] == 3 and r["practice_index"] < 2:
        r.update(practice_index=r["practice_index"] + 1, hinted=False)
    else:
        raise ValueError("This step has already changed.")


def _study(s, r, action, day, now):
    kind = action["type"]
    if r["summary"]:
        if kind != "retry" or len(r["attempts"]) >= 5:
            raise ValueError("That exercise is unavailable.")
        r["summary"] = False
        if len(r["attempts"]) < r["practice_index"] + 3:
            return  # Resume a parked exercise, keeping the hint.
    if kind == "answer":
        v = _round_view(r)
        if v["feedback"] or v["question"]["id"] != action["question_id"]:
            raise ValueError("Check the current question before answering.")
        action = dict(action, choice=_order(r)[action["choice"]])
    if r["unit"] == "rates":
        engine.apply(r, action)
    else:
        _sampling_action(r, action)
    if kind == "answer":
        a = r["attempts"][-1]
        a.update(at=now.isoformat(), order=_order(r), zone=s["zone"])
        checked = _round_view(r)
        row = _record(checked["question"], checked["feedback"], a, day)
        row["coach"] = checked["coach"]
        r["rows"].append(row)
        if a["step"] == 3 and not a["practice"]:
            _complete(s, r, day)


def _review_action(s, t, action, day):
    extra = bool(s.get("reinforcing"))
    if extra and action["type"] == "results":
        s.pop("reinforcing")
        return
    if action["type"] == "reinforce" and not extra and t["result"] and t["delay"] == 7 and (
            not t["result"]["correct"] or t["result"]["hinted"]) and not t.get("practice", {}).get("result"):
        t.setdefault("practice", {"result": None, "hinted": False})
        s["reinforcing"] = True
        return
    record = t["practice"] if extra else t
    if record["result"]:
        raise ValueError("This check is complete.")
    if action["type"] == "hint":
        record["hinted"] = True
        return
    qid = ("Practice." if extra else "Review.") + str(t["id"])
    if action["type"] != "answer" or action["question_id"] != qid:
        raise ValueError("Check the current question before answering.")
    q = curriculum.REINFORCEMENT[t["unit"]] if extra else _review_item(t)
    f = _item_feedback(q, action["choice"])
    a = dict(confidence=action["confidence"], hinted=record["hinted"], step=1, practice=extra,
             correct=f["correct"])
    row = _record(_item_question(q, qid), f, a, day)
    row.update(selected=action["choice"], late=not extra and t["due"] != day,
               first_shown=day if extra else t["shown"], zone=s["zone"])
    record["result"] = row
    if not extra and t["delay"] == 7 and (row["hinted"] or not row["correct"]):
        for later in s["tasks"]:
            if later["round"] == t["round"] and later["delay"] == 14 and not later["shown"]:
                later["guided"] = True


def apply(s, action, now, preview=False):
    """Only called on a private transaction copy. Invalid actions roll back."""
    kind = action.get("type") if isinstance(action, dict) else None
    if kind == "hint" and set(action) == {"type", "question_id"}:
        if action["question_id"] != session(s, now, preview)["view"]["question"]["id"]:
            raise ValueError("That question has changed. Check Today to continue.")
        action = {"type": "hint"}
    elif kind == "hint" and s["review"] and not _task(s, day_of(s, now)):
        raise ValueError("That review has ended. Check Today to continue.")
    if not isinstance(kind, str) or kind not in FIELDS or set(action) != FIELDS[kind] | {"type"}:
        raise ValueError("That action is unavailable.")
    if kind == "answer" and (type(action["choice"]) is not int or action["choice"] not in range(3)
                             or action["confidence"] not in ("unknown", "sure", "unsure")):
        raise ValueError("Choose one answer and an optional confidence rating.")
    day = day_of(s, now)
    r = s["rounds"][-1]
    t = _task(s, day)
    if not t:
        s["review"] = None
    if not t or kind in ("leave", "finish", "review", "later", "zone", "advance"):
        s.pop("reinforcing", None)
    s["finished"] = False
    s["last_day"] = day
    if kind == "clear":
        if action["confirm"] != "clear-this-installation":
            raise ValueError("Please confirm before clearing this history.")
        tz = s["zone"]
        s.clear()
        s.update(fresh(tz))
    elif kind == "zone":
        zone(action["zone"])
        s.update(zone=action["zone"], review=None, finished=True)
    elif kind == "advance" and preview and type(action["days"]) is int and 1 <= action["days"] <= 31:
        if s["offset"] + action["days"] > 90:
            raise ValueError("The preview ends at 90 days. Clear it to start over.")
        s.update(offset=s["offset"] + action["days"], finished=True, review=None)
    elif kind in ("later", "review"):
        if type(action["id"]) is not int:
            raise ValueError("Choose an available review.")
        task = next((x for x in _pending(s, day) if x["id"] == action["id"]), None)
        if not task:
            raise ValueError("This review is no longer due.")
        if kind == "later":
            task["later"] = day
            s.update(finished=True, review=None)
        else:
            s["review"] = task["id"]
            task["shown"] = task["shown"] or day
    elif kind == "leave":
        s.update(review=None, finished=True)
    elif kind == "finish" and (t and t["result"] or not t and r["completed"]):
        s.update(review=None, finished=True)
    elif t:
        _review_action(s, t, action, day)
    elif kind == "resume":
        return
    elif kind == "results" and r["completed"]:
        r["summary"] = True
    elif kind == "start" and _plan(s, day, preview)["can_start"]:
        s["rounds"].append(_round(len(s["rounds"]) + 1, "wheel"))
    elif kind == "restart" and r["completed"]:
        scene = action["scene"]
        if not isinstance(scene, str) or scene not in SCENES or (
                scene == "wheel" and not any(c["unit"] == "sampling" and c["completed"] for c in s["rounds"])):
            raise ValueError("Choose a lesson you have already completed.")
        s["rounds"].append(_round(len(s["rounds"]) + 1, scene, replay=True))
    elif kind in ("answer", "hint", "next", "scene", "retry"):
        _study(s, r, action, day, now)
    else:
        raise ValueError("That action is unavailable.")
