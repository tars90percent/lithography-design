"""Task records: one generated task, its answer and the evidence behind it.

A TaskRecord is the generator's unit of output.  harbor.py turns it into a Harbor task
directory; grader.py scores the answer file the agent writes.  The answer keys and their
types are the ones grader.py documents.
"""
import json
import math
import re
import zlib

from euvds.knowledge import taxonomy

VERIFICATION = ("deterministic", "engine", "simulation", "judge", "rig")
DEPTH = ("recall", "comprehension", "application", "analysis", "synthesis")
BOOK = ("closed", "open")
ANSWER_FILE = "/workspace/answer.json"
ID_RE = re.compile(r"^euv\.[a-z0-9_]+\.[A-Za-z0-9_.\-]+$")
STOP = set("""about above after again against all also although always among and any are because been before
being below between both can cannot could did does doing down during each either else few for from further
had has have having here how into itself just more most much must near need not now off once only other our
out over own per same should since some such than that their them then there these they this those through
thus too under until upon use used uses using very was were what when where which while who whom why will
with within without would you your onto along across toward towards""".split())


# ----------------------------------------------------------------------------- answer keys
def number(value, rel_tol=0.01, abs_tol=0.0):
    return {"type": "number", "value": float(value), "rel_tol": rel_tol, "abs_tol": abs_tol}


def rng(lo, hi):
    return {"type": "range", "lo": float(lo), "hi": float(hi)}


def exact(value):
    return {"type": "exact", "value": str(value)}


def choice(letter, options):
    return {"type": "choice", "value": letter, "options": dict(options)}


def set_key(values):
    return {"type": "set", "value": [str(v) for v in values]}


def ordered(values):
    return {"type": "ordered", "value": [str(v) for v in values]}


def text(must_include, must_not_include=(), min_words=0):
    return {"type": "text", "must_include": list(must_include), "must_not_include": list(must_not_include),
            "min_words": min_words}


def map_key(value):
    return {"type": "map", "value": dict(value)}


def band(lo, hi, falloff):
    return {"type": "band", "lo": lo, "hi": hi, "falloff": falloff}


def value_key():
    return {"type": "value"}


def keys(mapping, weights=None):
    out = {"type": "keys", "keys": dict(mapping)}
    if weights:
        out["weights"] = dict(weights)
    return out


# ----------------------------------------------------------------------------- concepts for text keys
def normalise_tokens(s):
    from euvds.tasks.grader import normalise
    return normalise(s).split()


def word_concept(w):
    """A concept that matches a word or a short phrase and its inflections, in normalised text.

    The grader compares normalised text (lower case, punctuation turned into spaces), so the
    concept is built from the normalised form: "mst-sg.com" becomes the two words "mst sg".
    None when nothing is left after normalising.
    """
    from euvds.tasks.grader import normalise
    parts = normalise(w).split()
    if not parts:
        return None
    out = []
    for p in parts:
        # the edges are "not a letter or digit" rather than "\b": a token may end or begin with a
        # character that is not a word character ("gwh14.8%"), where "\b" would ask for a word
        # character that never comes
        if len(p) >= 6 and not re.search(r"\d", p):
            out.append(r"(?<![a-z0-9])" + re.escape(p[:5]) + r"\w*")
        else:
            out.append(r"(?<![a-z0-9])" + re.escape(p) + r"(?![a-z0-9])")
    return "re:" + r"\s+".join(out)


# a number: digits with properly grouped thousands separators, an optional fraction and an optional exponent
_NUMBER = r"(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][+-]?\d+)?"


def _number_rx(n):
    """A regex for one number: tolerant of thousands separators, of a missing decimal point and of
    a missing exponent."""
    m = re.match(r"^([\d.]+)(?:[eE]([+-]?\d+))?$", n)
    body, exp = (m.group(1), m.group(2)) if m else (n, None)
    whole, frac = body.split(".", 1) if "." in body else (body, "")
    groups = []
    while len(whole) > 3:
        groups.insert(0, whole[-3:])
        whole = whole[:-3]
    groups.insert(0, whole)
    rx = r"[\s,]?".join(re.escape(g) for g in groups)
    if frac:
        rx += r"[.\s]" + re.escape(frac)                   # the separator is kept by the grader
    if n.startswith("0."):
        rx = "(?:0[.\s])?" + re.escape(frac)               # ".5" has no leading zero
    if exp:
        rx += r"(?:e[\s]*[-+]?[\s]*" + re.escape(exp.lstrip("+-")) + r")?"
    return rx


EXPONENT = r"[eE][+-]?\d+"


def number_concept(phrase):
    """A concept that matches a quantity written with or without the word 'to' and with any spacing.

    A digit that belongs to a unit (the 2 of cm2 and of m/s2) is not a number of its own, and a
    number of more than three digits may be written with thousands separators.
    """
    nums = [n.replace(",", "") for n in re.findall(r"(?<![A-Za-z])" + _NUMBER, phrase)]
    if not nums:
        return None
    rest = []
    plain = re.sub(EXPONENT, " ", phrase)                  # the e of 1e-10 is not a word
    for w in re.findall(r"[A-Za-z%]+(?:/[A-Za-z0-9]+)?", plain):
        rest += [t for t in re.split(r"[^a-z0-9%]+", w.lower())
                 if t and t not in ("to", "and", "or", "by", "of", "at", "per", "x", "a", "the")]
    parts = [_number_rx(n) for n in nums]
    rx = r"\D{0,8}".join(parts)
    if rest:
        rx += r"\D{0,6}" + r"\W*".join(re.escape(t) for t in rest)
    return "re:" + rx


_NUMBER_PHRASE = re.compile(
    r"(?<![A-Za-z0-9.])" + _NUMBER + r"(?:\s*(?:to|-|–)\s*" + _NUMBER + r")?\s*"
    r"(?:%|nm|um|mm|cm|m|sr|rad|urad|mrad|deg|kW|W|eV|Pa|mJ|cm2|Hz|kHz|MHz|us|ns|ps|ms|s|m/s|m/s2|g|"
    r"1/s|K|h|min|photons|pulses|kg|t|degC|keV|meV|bar|mbar|Torr|nm2|um2|mm2)?(?![a-z0-9])", re.I)


def concepts(text_value, n=5, idf=None):
    """Up to n concepts that a correct short answer to a question about text_value contains:
    the quantities first, then the rarest content words."""
    toks = normalise_tokens(text_value)
    out, used = [], set()
    for m in _NUMBER_PHRASE.finditer(text_value):
        c = number_concept(m.group(0))
        if c and c not in out and len(out) < 3:
            out.append(c)
            used.update(t for t in normalise_tokens(m.group(0)))
    words = [t for t in toks if len(t) >= 4 and t not in STOP and t not in used
             and (not re.search(r"\d", t) or re.search(r"[a-z]", t))]
    seen, uniq = set(), []
    for w in words:
        if w not in seen:
            seen.add(w)
            uniq.append(w)
    if idf:
        uniq.sort(key=lambda w: (-idf.get(w, 0.0), w))
    for w in uniq[:max(0, n - len(out))]:
        c = word_concept(w)
        if c:
            out.append(c)
    return out


def idf_of(texts):
    """Inverse document frequency of every word over a list of texts."""
    df, n = {}, 0
    for t in texts:
        n += 1
        for w in set(normalise_tokens(t)):
            df[w] = df.get(w, 0) + 1
    return {w: math.log((n + 1.0) / (c + 1.0)) for w, c in df.items()}


# ----------------------------------------------------------------------------- the record
class TaskRecord(object):
    """One generated task."""

    __slots__ = ("id", "title", "form", "instruction", "oracle", "answer", "verification", "book",
                 "subsystem", "lifecycle", "depth", "difficulty", "evidence", "files", "engine",
                 "rubric", "rig", "tags", "time_limit_s")

    def __init__(self, id, title, form, instruction, oracle, answer, verification="deterministic",
                 book="closed", subsystem="machine", lifecycle=(), depth="recall", difficulty=1,
                 evidence=None, files=None, engine=None, rubric=None, rig=None, tags=(), time_limit_s=300):
        self.id, self.title, self.form, self.instruction = id, title, form, instruction
        self.oracle, self.answer, self.verification, self.book = oracle, answer, verification, book
        self.subsystem, self.lifecycle = subsystem, list(lifecycle)
        self.depth, self.difficulty = depth, int(difficulty)
        self.evidence, self.files = evidence or {}, files or {}
        self.engine, self.rubric, self.rig = engine, rubric, rig
        self.tags, self.time_limit_s = list(tags), int(time_limit_s)

    def to_dict(self):
        return {k: getattr(self, k) for k in self.__slots__}

    def expected(self):
        """The content of tests/expected.json."""
        return {"id": self.id, "answer": self.answer, "engine": self.engine, "rubric": self.rubric,
                "rig": self.rig, "verification": self.verification}

    def to_json(self):
        return json.dumps(self.to_dict(), sort_keys=True, ensure_ascii=False)

    @classmethod
    def from_dict(cls, d):
        return cls(**{k: d[k] for k in cls.__slots__ if k in d})


def validate(rec):
    """Problems with a record (empty list: fine)."""
    bad = []
    if not ID_RE.match(rec.id or ""):
        bad.append("id %r does not match euv.<form>.<source>[.<variant>]" % rec.id)
    for k in ("title", "form", "instruction"):
        if not getattr(rec, k):
            bad.append("no %s" % k)
    if ANSWER_FILE not in rec.instruction:
        bad.append("the instruction does not name the answer file")
    if rec.verification not in VERIFICATION:
        bad.append("verification %r" % rec.verification)
    if rec.book not in BOOK:
        bad.append("book %r" % rec.book)
    if rec.depth not in DEPTH:
        bad.append("depth %r" % rec.depth)
    if not 1 <= rec.difficulty <= 5:
        bad.append("difficulty %r" % rec.difficulty)
    if rec.subsystem not in taxonomy.SUBSYSTEMS:
        bad.append("subsystem %r" % rec.subsystem)
    if not rec.lifecycle or any(s not in taxonomy.LIFECYCLE for s in rec.lifecycle):
        bad.append("lifecycle %r" % (rec.lifecycle,))
    if not isinstance(rec.oracle, dict):
        bad.append("the oracle is not a JSON object")
    a = rec.answer or {}
    if a.get("type") not in ("keys", "judge", "rig"):
        bad.append("answer type %r" % a.get("type"))
    if rec.verification in ("engine", "simulation") and not rec.engine:
        bad.append("an engine task without an engine block")
    if rec.verification == "judge" and not rec.rubric:
        bad.append("a judge task without a rubric")
    if rec.verification == "rig" and not rec.rig:
        bad.append("a rig task without a rig block")
    for name, path in (rec.files or {}).items():
        if name.startswith("/") or ".." in name.split("/"):
            bad.append("file name %r leaves the workspace" % name)
    for k in ("verification", "confidence"):
        if k not in (rec.evidence or {}):
            bad.append("evidence without %s" % k)
    return bad


# ----------------------------------------------------------------------------- instruction
def fmt_number(v):
    if v is None or not math.isfinite(v):
        return "?"
    if v == 0:
        return "0"
    a = abs(v)
    if a >= 1e5 or a < 1e-3:
        return "%.4g" % v
    return ("%.6f" % v).rstrip("0").rstrip(".")


def placeholder(spec):
    t = spec.get("type")
    if t in ("number", "range", "band", "value"):
        return "<number>"
    if t == "choice":
        return "<" + "|".join(sorted(spec.get("options", {}))) + ">"
    if t in ("set", "ordered"):
        return ["<string>", "..."]
    if t == "map":
        return {k: placeholder(v) for k, v in spec["value"].items()}
    if t == "faults":
        return [{"class": "<string>", "magnitude": "<number>"}]
    if t == "flags":
        return [[0, 0, "<string>"], "..."]
    return "<string>"


def skeleton(answer):
    """The JSON object the agent is asked to write, with placeholders."""
    t = answer.get("type")
    if t == "judge":
        return {"answer": "<text>"}
    if t == "rig":
        return {"config": {k: "<number>" for k in (answer.get("config_keys") or ["<name>"])}}
    return {k: placeholder(v) for k, v in (answer.get("keys") or {}).items()}


def notes_for(answer):
    tick = chr(96)
    out = []
    if answer.get("type") == "judge":
        return ["Write the answer in your own words; it is scored against a rubric of points that a correct answer makes."]
    if answer.get("type") == "rig":
        return ["The configuration is sent to the rig named in the rig card; the measurement named in the card is compared with its acceptance band.",
                "A setting outside the range stated in the card is rejected and scores 0."]
    for k, spec in (answer.get("keys") or {}).items():
        t = spec.get("type")
        if t == "number":
            out.append(tick + k + tick + " is a number, graded with a relative tolerance of %g %%." % (100.0 * spec.get("rel_tol", 0.01)))
        elif t == "range":
            out.append(tick + k + tick + " is a number inside the published range.")
        elif t == "choice":
            out.append(tick + k + tick + " is the letter of the option you choose.")
        elif t in ("set", "ordered"):
            out.append(tick + k + tick + " is a JSON array of strings.")
        elif t == "text":
            out.append(tick + k + tick + " is free text; it is scored on the points it makes, not on wording.")
        elif t == "faults":
            out.append(tick + k + tick + " is a JSON array of objects with " + tick + "class" + tick + " and "
                       + tick + "magnitude" + tick + "; an empty array means no fault.")
        elif t == "flags":
            out.append(tick + k + tick + " is a JSON array of [document, row, type] triples.")
    return out


def instruction(title, body, answer, extra=()):
    """The instruction.md of a task: the question, then the answer format."""
    tick = chr(96)
    L = ["# " + title, "", body.rstrip(), "", "## Answer format", "",
         "Write your answer as a JSON object to " + tick + ANSWER_FILE + tick + ":", "", tick * 3 + "json",
         json.dumps(skeleton(answer), indent=2, ensure_ascii=False), tick * 3, ""]
    for n in list(notes_for(answer)) + list(extra):
        L.append("- " + n)
    L += ["", "The file must contain that object and nothing else.  A missing or unreadable file scores 0."]
    return "\n".join(L) + "\n"


def seed_of(*parts):
    """A deterministic 32-bit seed for a task id."""
    return zlib.crc32("|".join(str(p) for p in parts).encode("utf-8"))
