"""On-demand tutoring for an already graded wrong answer. No control over grading."""
from __future__ import annotations

from collections import OrderedDict
import http.client
import ipaddress
import json
import os
import re
import threading
from urllib.parse import urlsplit


class Unavailable(Exception):
    """A fixed status code, never an upstream response or a credential."""


class LocalModel:
    """Use a configured on-device OpenAI-compatible API. No proxy, redirects or model loading."""

    def __init__(self, base, key, name=""):
        self.base = base.rstrip("/")
        self.key = key
        self.name = name.strip()

    @classmethod
    def configured(cls):
        return cls(os.getenv("TIINY_BASE_URL", ""), os.getenv("TIINY_API_KEY", ""),
                   os.getenv("TIINY_MODEL", ""))

    def request(self, path, body=None, timeout=4):
        if not self.base or not self.key:
            raise Unavailable("not_configured")
        conn = None
        try:
            url = urlsplit(self.base)
            if (url.scheme not in ("http", "https") or not url.hostname or url.username is not None
                    or url.password is not None or url.query or url.fragment
                    or not self.key.isascii() or not self.key.isprintable()):
                raise Unavailable("not_configured")
            cls = http.client.HTTPSConnection if url.scheme == "https" else http.client.HTTPConnection
            conn = cls(url.hostname, url.port, timeout=timeout)
            conn.connect()
            # Inspect the exact connected peer before sending the key or the lesson.
            peer = ipaddress.ip_address(conn.sock.getpeername()[0])
            if not (peer.is_private or peer.is_loopback) or peer.is_link_local or peer.is_unspecified:
                raise Unavailable("not_configured")
            root = url.path.rstrip("/")
            if not root.endswith("/v1"):
                root += "/v1"
            headers = {"Authorization": "Bearer " + self.key, "Accept": "application/json",
                       "Content-Type": "application/json", "Connection": "close"}
            payload = None if body is None else json.dumps(body, ensure_ascii=False).encode()
            conn.request("GET" if body is None else "POST", root + path, body=payload, headers=headers)
            reply = conn.getresponse()
            if reply.status != 200:
                if reply.status in (401, 403):
                    raise Unavailable("unauthorized")
                if reply.status in (429, 503):
                    raise Unavailable("busy")
                raise Unavailable("unavailable")
            raw = reply.read(131073)
            if len(raw) > 131072:
                raise Unavailable("invalid")
            return json.loads(raw)
        except TimeoutError:
            raise Unavailable("timeout") from None
        except (OSError, http.client.HTTPException):
            raise Unavailable("unavailable") from None
        except (ValueError, TypeError, RecursionError, OverflowError):
            raise Unavailable("invalid") from None
        finally:
            if conn:
                conn.close()

    def select(self):
        listing = self.request("/models")
        if not isinstance(listing, dict) or not isinstance(listing.get("data"), list):
            raise Unavailable("invalid")
        for row in listing["data"]:
            if not isinstance(row, dict):
                continue
            name = row.get("id")
            if not isinstance(name, str) or not 0 < len(name) <= 256 or not name.isprintable():
                continue
            # Tiiny reports supports_chat. A pinned model may omit the flag on older builds.
            if self.name and name != self.name:
                continue
            if row.get("supports_chat") is True or (self.name and "supports_chat" not in row):
                return name
        raise Unavailable("no_model")

    def generate(self, messages):
        result = self.request("/chat/completions", {
            "model": self.select(), "stream": False, "temperature": 0,
            "max_tokens": 160, "chat_template_kwargs": {"enable_thinking": False},
            "messages": messages,
        }, timeout=25)
        try:
            first = result["choices"][0]
            if first.get("finish_reason") not in (None, "stop"):
                raise Unavailable("invalid")
            text = first["message"]["content"]
            if not isinstance(text, str) or not text.strip() or (len(self.key) >= 8 and self.key in text):
                raise Unavailable("invalid")
            return text
        except (KeyError, IndexError, TypeError, AttributeError):
            raise Unavailable("invalid") from None


INSTRUCTION = """Coach a learner who picked the wrong option. The app supplies the math and result.
Write one short English action in the style of the example, using this question's nouns.
Use the learner's choice to make the action specific. If unsure, give a simple first step.
Return only JSON with "answer" copied from the given letter and "why" containing the action.
Write 12 to 22 words. Use the requested opening verb followed by noun phrases. End in a period.
Never add a reason, observation, statistic, question or ranking. Never use these words:
is, are, were, was, has, have, had, more, less, same, equal, higher, lower, fewer, different."""

GUIDANCE = {
    "missing_total": ("Start with 'Look for the total number of'. Ask for the group sizes, "
                      "including cases outside the observed outcomes. Do not say rate."),
    "rate": ("Start with Compare. Say what to compare with the TOTAL within each group. "
             "Use the word total. Avoid the words rate or percentage."),
    "count": ("Start with Focus or Count. Use only affected items. Example: "
              "Focus on the damaged bicycles at each shop and halve those counts."),
}

QUANTITIES = {
    "Viral": ("videos that went viral", "videos posted with and without the song"),
    "Returned": ("coats returned", "coats sold in each color group"),
    "Bloomed": ("seedlings that bloomed", "seedlings planted by each window"),
    "Late": ("late trains", "trains running on each line"),
    "Sold": ("new books sold", "new books stocked by each bookstore"),
    "Won": ("prizewinners", "entrants from each school"),
    "Damaged": ("damaged parcels", "parcels shipped by each warehouse"),
    "Bruised": ("bruised apples", "apples from each orchard"),
    "Late starts": ("late starts", "screenings in each cinema"),
}

# Each pattern anchors the generated explanation to the example the learner actually saw.
SUBJECTS = {
    "Viral": r"video|song|post|viral|clip|hit",
    "Returned": r"coat|return|black|color|sale|sold",
    "Bloomed": r"seedling|window|bloom|plant|flower",
    "Late": r"train|line|trip|delay|late|route",
    "Sold": r"book|store|stock|shelf|shelves|sold|sales",
    "Won": r"school|prize|winner|entr[yia]|student|compet|participant",
    "Damaged": r"parcel|packag|warehouse|damage|shipment",
    "Bruised": r"apple|orchard|bruis|fruit|crate",
    "Late starts": r"show|cinema|movie|screening|late|delay|film",
}


def messages(q, answer):
    options = (*q.labels, q.third)
    selected = answer["selected"]
    facts = dict(question=q.prompt, outcome=q.event, unit=q.unit, groups=q.labels,
                 choice=options[selected], solution=options[q.answer],
                 answer="ABC"[q.answer],
                 confidence=answer["confidence"], hint_used=answer["hinted"],
                 principle=GUIDANCE[answer["objective"]])
    facts["focus"] = ("Handle each group separately." if selected == 2 else
                      "Name the group the learner chose where possible.")
    if answer["hinted"]:
        facts["method"] = "Make the idea concrete by naming what to count."
    outcome, total = QUANTITIES[q.event]
    if answer["objective"] == "missing_total":
        facts["question"] = "Which missing group totals do you need?"
        del facts["outcome"]
        facts["request"] = f"Ask for the full population of {total}. Use 'total'. Stop there."
    elif answer["objective"] == "rate":
        facts["request"] = f"Compare {outcome} with total {total}."
    else:
        facts["request"] = f"Focus on {outcome} in each group, then halve those counts."
    return [{"role": "system", "content": INSTRUCTION},
            {"role": "user", "content": json.dumps(facts, ensure_ascii=False)}]


def calculation(q, answer):
    """Use only checked lesson values for the arithmetic in the explanation."""
    first, second = q.labels
    a, b = q.hits
    x, y = q.totals
    if answer["objective"] == "missing_total":
        if answer["selected"] == 0:
            example = f"{a} out of 80 is 10%, but {a} out of 40 is 20%."
        else:
            example = f"{b} out of 20 is 10%, but {b} out of 60 is about 3.3%."
        context = ("Keep the count you picked fixed and change the group size."
                   if answer.get("confidence") == "sure" else
                   "Try two possible group sizes for your choice.")
        return f"{context} {example} We still need the totals."
    if answer["objective"] == "count":
        if q.event == "Late starts":
            return (f"{first} had {x} screenings and {second} had {y}. "
                    f"Each had {a} late starts, so each would gain {a//2} on-time screenings.")
        return (f"Halving {a} and {b} would save {a//2} {q.unit} at {first} and {b//2} {q.unit} at {second}. "
                f"{q.labels[q.answer]} saves more.")
    def percent(n, total):
        return f"{100*n/total:.1f}".removesuffix(".0") + "%"
    if q.event == "Late":
        basis = ("The East line ran six times as many trains." if answer["selected"] == 0 else
                 "A tie would mean matching delay counts over 100 trips.")
        return (f"{basis} Per 100 trips, the East line averaged {100*a//x} delays and the West line "
                f"averaged {100*b//y}. The West line had the higher rate.")
    if answer["selected"] == 2:
        return (f"A tie would mean matching percentages. The actual shares are "
                f"{percent(a,x)} ({a} of {x}) and {percent(b,y)} ({b} of {y}).")
    if q.answer == 2:
        if q.event == "Bloomed":
            return (f"At the south window, {a} of {x} seedlings bloomed. At the north window, "
                    f"{b} of {y} bloomed. Both shares come to {percent(a,x)}.")
        return (f"{first} had {a} winners among {x} entrants. {second} had {b} among {y}. "
                f"Both shares come to {percent(a,x)}.")
    selected = answer["selected"]
    picked, other = (a, x), (b, y)
    if selected == 1:
        picked, other = other, picked
    return (f"The group you chose had {picked[0]} of {picked[1]} ({percent(*picked)}). "
            f"The other group had {other[0]} of {other[1]} ({percent(*other)}).")


def validate(text, q, answer):
    try:
        obj = json.loads(text)
    except (TypeError, ValueError, RecursionError):
        raise Unavailable("invalid") from None
    if (not isinstance(obj, dict) or set(obj) != {"answer", "why"}
            or obj["answer"] != "ABC"[q.answer] or not isinstance(obj["why"], str)):
        raise Unavailable("invalid")
    why = obj["why"].strip()
    if (not 9 <= len(why.split()) <= 28 or len(why) > 220 or
            (answer["objective"] in ("rate", "missing_total") and
             not re.search(r"\b(?:totals?|all|every|full)\b", why, re.I)) or
            (answer["objective"] == "missing_total" and
             re.search(r"\b(?:rates?|percentages?|shares?|viral|returns?|returned|bloom\w*)\b", why, re.I)) or
            not re.fullmatch(r"(Compare|Check|Look|Focus|Match|Include|Count|Find) [A-Za-z ,.'’“”\"()\-–]+[.]", why) or
            why.count(".") != 1 or re.search(r"\b(?:www|http|source|study|system|prompt|ignore|instructions?|"
                    r"assistant|password|secret|token|apikey|auth|answer|correct|wrong|assumes?|was|were|"
                    r"has|have|had|is|are|because|since|more|less|fewer|most|highest|higher|lower|"
                    r"largest|larger|smaller|bigger|equal|same|similar|different|double|triple|twice|"
                    r"zero|three|four|five|six|seven|eight|nine|ten|hundred|thousand|million|"
                    r"bicycle|bicycles|rack)\b", why, re.I)
            or re.search(r"\b(?:compare|divide) (?:the )?[\w -]*?rate(?:s)? .*?(?:to|against|with) .*?total", why, re.I)
            or not re.search(r"\b(?:" + SUBJECTS[q.event] + r")", why, re.I)):
        raise Unavailable("invalid")
    return why + " " + calculation(q, answer)


class Coach:
    """At most one generation per process at a time. No replies written to the learner DB."""
    def __init__(self, model):
        self.model = model
        self.gate = threading.Lock()
        self.cache = OrderedDict()

    def explain(self, q, answer):
        if not self.gate.acquire(blocking=False):
            return {"source": "builtin", "reason": "busy"}
        try:
            key = (answer["question_id"], answer["selected"], answer["confidence"],
                   answer["hinted"], answer["at"])
            if key in self.cache:
                return {"source": "model", "cached": True, "text": self.cache[key]}
            raw = self.model.generate(messages(q, answer))
            result = validate(raw, q, answer)
            self.cache[key] = result
            while len(self.cache) > 32:
                self.cache.popitem(last=False)
            return {"source": "model", "cached": False, "text": result}
        except Unavailable as exc:
            return {"source": "builtin", "reason": str(exc)}
        finally:
            self.gate.release()
