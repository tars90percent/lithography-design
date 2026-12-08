"""Merge research drafts into the knowledge base.

    python3 -m euvds.knowledge.merge_drafts --all /workspace/research [--dry-run]
    python3 -m euvds.knowledge.merge_drafts --draft /workspace/research/<area>.yaml [--dry-run]
    python3 -m euvds.knowledge.merge_drafts --draft <file> --as <area>_2      # a second draft of an area
    python3 -m euvds.knowledge.merge_drafts --report

A draft is one YAML document with "sources" and "entries" (docs/KNOWLEDGE_SCHEMA.md).  The
merge

  * gives every cited draft source a register id: a URL the register already has keeps its
    id, a new URL gets the next free S number;
  * gives every entry the next free id of its kind and rewrites what refers to other entries
    (related, failure_modes) and to sources;
  * rewrites a draft equation written as "name = expression" into the register's form: the
    expression over the input variables, the left-hand name as the result;
  * drops an entry that repeats one the base already has (the same statement, or the same
    fact from the same source) and an entry that cannot be made valid, and says which and why;
  * appends what it keeps to the YAML files of the base without touching what is there;
  * records everything in docs/KNOWLEDGE_MERGE_REPORT.md and docs/KNOWLEDGE_MERGE_LOG.json and
    remembers the drafts it merged in merge_state.json, so that a second run skips them.

Nothing is written with --dry-run.
"""
import argparse
import hashlib
import json
import math
import os
import re
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)

from euvds.knowledge import equations, render_knowledge, taxonomy  # noqa: E402

STATE = os.path.join(HERE, "merge_state.json")
LOG = os.path.join(PROJECT, "docs", "KNOWLEDGE_MERGE_LOG.json")
REPORT = os.path.join(PROJECT, "docs", "KNOWLEDGE_MERGE_REPORT.md")
BACKUP = os.path.join(PROJECT, "rebuild", "kb_backup")        # scratch, not part of the project
LEVEL_RANK = {"page-opened": 3, "search-index-text": 2, "snippet-only": 1, "inference": 0}
USED_BY = set(render_knowledge.USED_BY)
BLOCK_LISTS = {"steps"}
NONE_KEY = "draft:NONE"      # stands for "no source" while the draft's own ids are namespaced
ORDER = ("id", "subsystem", "lifecycle", "subject", "name", "statement", "value", "units", "conditions",
         "expression", "relation", "result", "result_units", "result_description", "variables", "constraint",
         "steps", "inputs", "outputs", "tools", "acceptance",
         "function", "interfaces", "materials", "failure_modes",
         "cause", "symptom", "detection", "mitigation", "check",
         "source", "source_type", "verification", "confidence", "objects", "classes",
         "used_by", "quote", "note", "related")
STOP = frozenset("""a an the of to in on at by for with from into over under and or but not no nor
is are was were be been being as than then so such that this these those it its their his her
which who whom whose when while where how what why can may must shall should will would do does
did has have had each every other another same more most less least very much many few both
either neither per via within without between among about after before during until since""".split())
EQ_LHS = re.compile(r"^\s*([A-Za-z_][A-Za-z_0-9]*)\s*=\s*(?!=)(.+)$", re.S)
EQ_SIDES = re.compile(r"(?<![<>!=])=(?!=)")
SI = {"Y": 1e24, "Z": 1e21, "E": 1e18, "P": 1e15, "T": 1e12, "G": 1e9, "M": 1e6, "k": 1e3, "h": 1e2,
      "da": 1e1, "d": 1e-1, "c": 1e-2, "m": 1e-3, "u": 1e-6, "n": 1e-9, "p": 1e-12, "f": 1e-15,
      "a": 1e-18}
NUM = r"[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?"
QTY = re.compile(r"^\s*(" + NUM + r")\s*(.*?)\s*$")
RNG = re.compile(r"^\s*(" + NUM + r")\s+to\s+(" + NUM + r")\s*(.*?)\s*$")
WORDS = re.compile(r"\b(for|to|or|of|at|in|with|the|and|when|than|depending|normalised|normalized|set|less|more|larger|smaller|order|about|around|least|most)\b", re.I)


class MergeError(Exception):
    pass


# ----------------------------------------------------------------------------- reading

def read_yaml(path):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_base():
    """(sources, entries) of the knowledge base; every entry carries its kind and file."""
    sources = read_yaml(os.path.join(HERE, "sources.yaml"))["sources"]
    entries = []
    for kind, (_prefix, fname, _desc) in taxonomy.KINDS.items():
        path = os.path.join(HERE, fname)
        if not os.path.exists(path):
            continue
        for e in read_yaml(path)["entries"]:
            e = dict(e)
            e["kind"] = kind
            e["_file"] = fname
            for k in render_knowledge.LIST_FIELDS:        # a single value may be written without brackets
                if isinstance(e.get(k), str):
                    e[k] = [e[k]]
            entries.append(e)
    return sources, entries


def no_source_id(sources):
    for s in sources:
        if not s.get("url"):
            return s["id"]
    raise MergeError("sources.yaml has no entry without a url for inferences")


def load_state():
    if os.path.exists(STATE):
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    return {"drafts": {}}


def load_log():
    if os.path.exists(LOG):
        with open(LOG, encoding="utf-8") as f:
            return json.load(f)
    return {"areas": {}}


# ----------------------------------------------------------------------------- text helpers

def norm_url(url):
    """A URL without its scheme, fragment and trailing slash, the host in lower case."""
    if not url:
        return ""
    m = re.match(r"^(?:https?)://([^/?#]+)(.*)$", str(url).strip(), flags=re.I)
    if not m:
        return str(url).strip().lower()
    rest = m.group(2).split("#", 1)[0]
    if rest.endswith("/"):
        rest = rest[:-1]
    return m.group(1).lower() + rest


def norm_text(text):
    return " ".join(str(text or "").lower().split())


def tokens(text):
    return {w for w in re.findall(r"[a-z0-9]+", str(text or "").lower()) if len(w) > 1 and w not in STOP}


def jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / float(len(a | b))


def same_value(a, b):
    num = (int, float)
    if isinstance(a, num) and isinstance(b, num) and not isinstance(a, bool) and not isinstance(b, bool):
        return abs(float(a) - float(b)) <= 1e-9 * max(1.0, abs(float(a)), abs(float(b)))
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)) and len(a) == len(b):
        return all(same_value(x, y) for x, y in zip(a, b))
    return norm_text(a) == norm_text(b)


def scalar(v, flow=False):
    """A YAML scalar: plain when that reads back as the same string, double-quoted otherwise.

    (yaml.safe_dump cannot be used for this: it writes a document-end marker after a plain
    scalar that it emits at the root.)
    """
    if isinstance(v, bool):
        return "true" if v else "false"
    if v is None:
        return "null"
    if isinstance(v, int):
        return str(v)
    if isinstance(v, float):
        s = repr(v)
        if "." not in s and "e" in s:
            s = s.replace("e", ".0e", 1)
        if s.startswith("."):
            s = "0" + s
        elif s.startswith("-."):
            s = "-0" + s[1:]
        return s
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(scalar(x, True) for x in v) + "]"
    if isinstance(v, dict):
        return "{" + ", ".join("%s: %s" % (scalar(k, True), scalar(x, True)) for k, x in v.items()) + "}"
    s = str(v)
    if s and "\n" not in s and s == s.strip() and not (flow and (set(s) & set(",[]{}") or s.endswith(":"))):
        try:
            got = yaml.safe_load("a: " + s)
            if isinstance(got, dict) and isinstance(got.get("a"), str) and got.get("a") == s:
                return s
        except yaml.YAMLError:
            pass
    return json.dumps(s, ensure_ascii=False)


def render_entry(e):
    """The entry as the YAML block that is appended to the file of its kind."""
    keys = [k for k in ORDER if k in e] + sorted(k for k in e if k not in ORDER and not k.startswith("_"))
    lines = []
    for n, k in enumerate(keys):
        v = e[k]
        head = "  - " if n == 0 else "    "
        if k in BLOCK_LISTS and isinstance(v, (list, tuple)) and v:
            lines.append("%s%s:" % (head, k))
            lines += ["      - %s" % scalar(x) for x in v]
        elif k == "variables" and isinstance(v, (list, tuple)) and v:
            lines.append("%s%s:" % (head, k))
            lines += ["      - %s" % scalar(dict(x)) for x in v]
        else:
            lines.append("%s%s: %s" % (head, k, scalar(list(v) if isinstance(v, tuple) else v)))
    return "\n".join(lines) + "\n"


def render_source(s):
    lines = ["  - id: %s" % s["id"]]
    for k in ("title", "publisher", "url", "type", "verification", "note"):
        if s.get(k) is not None and str(s.get(k)) != "":
            lines.append("    %s: %s" % (k, scalar(str(s[k]))))
    return "\n".join(lines) + "\n"


def patch_source(text, rec):
    """The text of sources.yaml with the block of rec replaced."""
    lines = text.split("\n")
    start = None
    for n, line in enumerate(lines):
        if line.startswith("  - id: ") and line[7:].strip() == rec["id"]:
            start = n
            break
    if start is None:
        raise MergeError("source %s not found in sources.yaml" % rec["id"])
    end = len(lines)
    for n in range(start + 1, len(lines)):
        if lines[n].startswith("  - id: ") or (lines[n] and not lines[n].startswith("    ")):
            end = n
            break
    return "\n".join(lines[:start] + render_source(rec).rstrip("\n").split("\n") + lines[end:])


# ----------------------------------------------------------------------------- duplicates

class Fingerprint(object):
    """What the duplicate test needs to know about an entry."""

    def __init__(self, e, url):
        self.id = e["id"]
        self.kind = e["kind"]
        self.key = (e["kind"], norm_text(e.get("statement")))
        self.tok = tokens(e.get("statement"))
        self.subject = norm_text(e.get("subject"))
        self.name = norm_text(e.get("name"))
        self.expr = norm_text(e.get("expression"))
        self.url = url
        self.value = e.get("value")
        self.units = norm_text(e.get("units"))
        self.cond = tokens(e.get("conditions"))


def duplicate_of(fp, others):
    """(id, reason) of the entry that fp repeats, or None."""
    for o in others:
        if o.kind != fp.kind:
            continue
        if o.key == fp.key:
            return o.id, "the same statement"
        j = jaccard(o.tok, fp.tok)
        if j >= 0.9:
            return o.id, "statement overlap %.2f" % j
        if fp.kind == "parameter" and fp.name and fp.name == o.name and fp.url and fp.url == o.url \
                and same_value(fp.value, o.value) and fp.units == o.units and jaccard(fp.cond, o.cond) >= 0.8:
            return o.id, "the same parameter, value, source and conditions"
        if fp.kind == "equation" and fp.expr and fp.expr == o.expr:
            return o.id, "the same expression"
        if fp.kind in ("process", "component", "failure_mode", "requirement", "design_rule") \
                and fp.subject and fp.subject == o.subject and fp.url and fp.url == o.url and j >= 0.7:
            return o.id, "the same subject and source, statement overlap %.2f" % j
    return None


# ----------------------------------------------------------------------------- normalising

def scale_unit(text, units):
    """The factor that turns a value written in the unit <text> into the declared <units>."""
    t = str(text).strip().replace("\u00b5", "u").replace(" ", "")
    u = str(units).strip().replace("\u00b5", "u").replace(" ", "")
    if not t or t == u:
        return 1.0
    if u and t.endswith(u) and t[:-len(u)] in SI:
        return SI[t[:-len(u)]]
    return None


def parse_typical(text, units):
    """(value, range, how) read from a typical value written as text, or None.

    "1e-8" is a number; "30 um" with the declared unit m is 3e-5; "0.5 to 0.8 for EUV systems"
    is the range [0.5, 0.8] with the midpoint as the typical value; "0.70 for a coated surface"
    is 0.70.  A text that this parser cannot read as a quantity is left alone.
    """
    t = str(text).strip()
    m = RNG.match(t)
    if m:
        lo, hi = float(m.group(1)), float(m.group(2))
        rest = m.group(3)
        f = scale_unit(rest, units) if rest else 1.0
        if f is None and (len(rest) > 14 or WORDS.search(rest)):
            f = 1.0                                    # a range followed by words, not by a unit
        if f is not None and lo < hi:
            return (lo + hi) / 2.0 * f, [lo * f, hi * f], "a range"
        return None
    m = re.match(r"^\s*(?:pi|\u03c0)\s*(.*?)\s*$", t, re.I)
    if m:
        f = scale_unit(m.group(1), units) if m.group(1) else 1.0
        return (math.pi * f, None, "pi") if f is not None else None
    m = re.match(r"^\s*(?:normalised|normalized)\s+to\s+(" + NUM + r")\s*(.*?)\s*$", t, re.I)
    if m and not m.group(2):
        return float(m.group(1)), None, "a normalised value"
    m = QTY.match(t)
    if not m:
        return None
    val, rest = float(m.group(1)), m.group(2)
    if not rest:
        return val, None, None
    f = scale_unit(rest, units)
    if f is not None:
        return val * f, None, "a unit"
    if len(rest) <= 14 and re.match(r"^[A-Za-z\u00b5\u00b0%()/\.\s^0-9-]+$", rest) and not WORDS.search(rest):
        return None                                    # looks like a unit this parser does not know
    return val, None, "a number followed by words"


def normalise_equation(e, notes):
    expr = str(e.get("expression", "")).strip()
    vs = [dict(v) for v in (e.get("variables") or []) if isinstance(v, dict)]
    m = EQ_LHS.match(expr)
    if m:
        lhs, rhs = m.group(1), m.group(2).strip()
        e["expression"] = rhs
        left = [v for v in vs if v.get("name") == lhs]
        if left:
            if "result_units" not in e and left[0].get("units") is not None:
                e["result_units"] = str(left[0]["units"])
            e["variables"] = [v for v in vs if v.get("name") != lhs]
            desc = e.get("result")
            if desc and norm_text(desc) != norm_text(lhs):
                e["result_description"] = str(desc)
            e["result"] = lhs
            notes.append("written as %s = <expression over the inputs>" % lhs)
        else:
            notes.append("left-hand side %s is not a declared variable" % lhs)
    elif "=" in expr:
        parts = EQ_SIDES.split(expr, maxsplit=1)
        if len(parts) == 2 and parts[0].strip() and parts[1].strip():
            a, b = parts[0].strip(), parts[1].strip()
            e["expression"] = "(%s) - (%s)" % (a, b)
            e["relation"] = [a, b]
            notes.append("a relation between two sides, stored as their difference")
    for v in e.get("variables") or []:
        if not isinstance(v, dict):
            continue
        if "units" in v and not isinstance(v["units"], str):
            v["units"] = str(v["units"])
        typ = v.get("typical")
        if isinstance(typ, str):
            got = parse_typical(typ, v.get("units", ""))
            if got is None:
                notes.append("variable %s: typical value %r is not read as a number" % (v.get("name"), typ))
            else:
                val, rng, how = got
                v["typical"] = val
                if rng and not v.get("range"):
                    v["range"] = rng
                if how:
                    notes.append("variable %s: typical value %r read as %s" % (v.get("name"), typ, how))
        r = v.get("range")
        if isinstance(r, (list, tuple)) and len(r) == 2 \
                and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in r):
            if r[0] == r[1]:
                v["constant"] = True
                notes.append("variable %s: a constant (its range has equal ends)" % v.get("name"))
            elif r[0] > r[1]:
                v["range"] = [r[1], r[0]]
                notes.append("variable %s: range turned around" % v.get("name"))
        t2 = v.get("typical")
        r2 = v.get("range")
        if isinstance(t2, (int, float)) and not isinstance(t2, bool) and isinstance(r2, (list, tuple)) \
                and len(r2) == 2 and all(isinstance(x, (int, float)) for x in r2) \
                and not (r2[0] <= t2 <= r2[1]):
            v.pop("range", None)
            notes.append("variable %s: the range dropped, the typical value lies outside it" % v.get("name"))


def normalise_entry(e, kind, notes):
    """The entry in the register's form; notes collects what was changed."""
    out = {}
    for k, v in e.items():
        if k == "kind" or v is None or str(k).startswith("_"):
            continue
        out[k] = v
    life = taxonomy.normalise_lifecycle(out.get("lifecycle"))
    keep = [s for s in life if s in taxonomy.LIFECYCLE]
    if len(keep) != len(life):
        notes.append("lifecycle tags not in the taxonomy dropped: %s"
                     % ", ".join(str(s) for s in life if s not in taxonomy.LIFECYCLE))
    out["lifecycle"] = keep
    ub = out.get("used_by")
    if ub is not None:
        vals = [ub] if isinstance(ub, str) else list(ub)
        good = [v for v in vals if v in USED_BY]
        if len(good) != len(vals):
            notes.append("used_by values not known to the workspace dropped")
        if good:
            out["used_by"] = good
        else:
            out.pop("used_by", None)
    for k in ("objects", "classes"):                      # only the workspace's own entries carry these
        out.pop(k, None)
    if kind == "equation":
        normalise_equation(out, notes)
    if kind in ("parameter", "requirement"):
        v = out.get("value")
        num = all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v) if isinstance(v, (list, tuple)) else False
        if isinstance(v, (list, tuple)) and len(v) != 2 and num and v:
            out["value"] = ", ".join("%g" % x for x in v)        # tested set points, not a range
            notes.append("a list of %d values written as text" % len(v))
        elif isinstance(v, (list, tuple)) and len(v) == 2 and not num:
            out["value"] = ", ".join(str(x) for x in v)
            notes.append("a range with an end that is not a number, written as text")
        elif isinstance(v, (list, tuple)) and len(v) == 2 and v[0] > v[1]:
            out["value"] = [v[1], v[0]]
            notes.append("range written high to low, turned around")
    if "units" in out and not isinstance(out["units"], str):
        out["units"] = str(out["units"])
    if isinstance(out.get("acceptance"), (list, tuple)):
        out["acceptance"] = " ".join(str(x).strip() for x in out["acceptance"])
        notes.append("acceptance written as a list of sentences, joined")
    return out


# ----------------------------------------------------------------------------- the merge

class Context(object):
    def __init__(self):
        self.sources, self.entries = load_base()
        self.by_id = {s["id"]: s for s in self.sources}
        self.ids = {e["id"] for e in self.entries}
        self.none_id = no_source_id(self.sources)
        self.next_id = {}
        for kind, (prefix, _f, _d) in taxonomy.KINDS.items():
            nums = [int(e["id"][len(prefix):]) for e in self.entries
                    if e["kind"] == kind and str(e["id"])[len(prefix):].isdigit()]
            self.next_id[kind] = (max(nums) + 1) if nums else 1
        self.pending = {}
        self.upgraded = []
        self.state = load_state()
        self.log = load_log()


def url_of(e, sources):
    return norm_url((sources.get(str(e.get("source"))) or {}).get("url"))


def drop_invalid(cands, sources, base_entries, prov2old, prune=None):
    """The candidates the validator accepts; (kept, dropped)."""
    dropped = []
    for _ in range(8):
        fails = render_knowledge.validate(sources, base_entries + cands)
        bad = {}
        for m in fails:
            head = m.split(":", 1)[0]
            if head in prov2old:
                bad.setdefault(head, []).append(m.split(": ", 1)[1] if ": " in m else m)
            else:
                raise MergeError("the merge would break the base: " + m)
        if not bad:
            return cands, dropped
        cands = [c for c in cands if c["id"] not in bad]
        if prune:
            prune(cands, set(bad))
        for prov, msgs in bad.items():
            dropped.append({"id": prov2old[prov], "reason": "; ".join(msgs)})
    raise MergeError("validation does not settle after eight rounds")


def merge_draft(path, ctx, dry=False, area=None):
    with open(path, "rb") as f:
        raw = f.read()
    sha = hashlib.sha256(raw).hexdigest()
    d = yaml.safe_load(raw.decode("utf-8"))
    if not isinstance(d, dict) or "entries" not in d or "sources" not in d:
        raise MergeError("%s is not a draft (needs sources and entries)" % path)
    area = str(area or d.get("area") or os.path.splitext(os.path.basename(path))[0])
    prev = ctx.state["drafts"].get(area)
    if prev and prev.get("sha256") == sha:
        print("%s: already merged, skipped" % area)
        return None
    if prev:
        raise MergeError("%s was merged from %s; remove it from merge_state.json to merge it again"
                         % (area, prev.get("file")))
    dsrc = {str(s["id"]): s for s in (d.get("sources") or [])}
    dentries = d.get("entries") or []
    notes = {}
    prov2old = {}
    cands = []
    dropped = []
    for n, e in enumerate(dentries, 1):
        kind = e.get("kind")
        old = str(e.get("id") or "%s-draft-%d" % (kind, n))
        if kind not in taxonomy.KINDS:
            dropped.append({"id": old, "kind": kind, "reason": "kind %r is not a knowledge kind" % (kind,)})
            continue
        e2 = normalise_entry(e, kind, notes.setdefault(old, []))
        e2["id"] = "%sD%04d" % (taxonomy.KINDS[kind][0], n)
        e2["kind"] = kind
        e2["_file"] = "draft"
        prov2old[e2["id"]] = old
        cands.append(e2)
    none_ids = {e["id"] for e in cands if str(e.get("source")) == "NONE"}
    old2prov = {v: k for k, v in prov2old.items()}
    refs_dropped = []

    def remap_refs(items):
        """A reference to another entry of the draft becomes its provisional id; a reference to
        an entry of the base stays; anything else is removed and recorded."""
        for e in items:
            for key in ("related", "failure_modes"):
                if key not in e:
                    continue
                vals = e[key] if isinstance(e[key], list) else [e[key]]
                out = []
                for v in vals:
                    v = str(v)
                    if v in old2prov:
                        out.append(old2prov[v])
                    elif v in ctx.ids:
                        out.append(v)
                    else:
                        refs_dropped.append({"id": prov2old[e["id"]], "field": key, "value": v})
                if out:
                    e[key] = out
                else:
                    del e[key]

    def prune_refs(items, gone):
        """Remove the references to entries that were dropped."""
        for e in items:
            for key in ("related", "failure_modes"):
                if key not in e:
                    continue
                vals = [str(v) for v in (e[key] if isinstance(e[key], list) else [e[key]])]
                out = [v for v in vals if v not in gone]
                for v in vals:
                    if v in gone:
                        refs_dropped.append({"id": prov2old[e["id"]], "field": key,
                                             "value": prov2old.get(v, v) + " (dropped)"})
                if out:
                    e[key] = out
                else:
                    del e[key]

    remap_refs(cands)
    # 1. repeats of what the base or an earlier entry of this draft says
    fps = [Fingerprint(e, url_of(e, ctx.by_id)) for e in ctx.entries]
    kept = []
    for e in cands:
        fp = Fingerprint(e, url_of(e, dsrc))
        hit = duplicate_of(fp, fps)
        if hit:
            dropped.append({"id": prov2old[e["id"]], "kind": e["kind"], "reason": hit[1],
                            "same_as": prov2old.get(hit[0], hit[0])})
            continue
        fps.append(fp)
        kept.append(e)
    prune_refs(kept, {e["id"] for e in cands} - {e["id"] for e in kept})
    # 2. the validator
    # the local ids of the draft are namespaced while the base is validated: a draft that numbers
    # its sources S1, S2, ... would otherwise shadow the register (S20 is the "no source" entry).
    # An entry without a source gets NONE_KEY, so that it stays distinct from a local id that
    # happens to equal the register's "no source" id; a register id the draft cites is left as it is.
    tmp = dict(ctx.by_id)
    for sid, s in dsrc.items():
        tmp["draft:" + sid] = dict(s, url=s.get("url") or "")
    tmp[NONE_KEY] = dict(ctx.by_id[ctx.none_id])
    for e in kept:
        if e["id"] in none_ids:
            e["source"] = NONE_KEY
        elif str(e["source"]) in dsrc:
            e["source"] = "draft:" + str(e["source"])
    kept, bad = drop_invalid(kept, tmp, ctx.entries, prov2old, prune_refs)
    for b in bad:
        dropped.append({"id": b["id"], "reason": b["reason"]})
    # 3. register ids for the cited sources
    cited = {str(e["source"]) for e in kept} - {NONE_KEY}
    by_url = {}
    for s in ctx.sources:
        if s.get("url"):
            by_url.setdefault(norm_url(s["url"]), []).append(s["id"])
    next_n = max(int(s["id"][1:]) for s in ctx.sources if re.match(r"^S\d+$", str(s["id"]))) + 1
    smap, added, reused, upgraded = {}, [], [], []
    for s in d.get("sources") or []:
        local_id = str(s["id"])
        sid = "draft:" + local_id
        if sid not in cited:
            continue
        key = norm_url(s.get("url"))
        if not key:
            # a source without a url can support nothing but an inference: the register's
            # "no source" entry stands for it
            smap[sid] = ctx.none_id
            continue
        hit = by_url.get(key)
        if hit:
            target = max(hit, key=lambda i: LEVEL_RANK.get(ctx.by_id[i].get("verification"), 0))
            rec = ctx.by_id[target]
            if LEVEL_RANK.get(s.get("verification"), 0) > LEVEL_RANK.get(rec.get("verification"), 0):
                upgraded.append({"id": target, "from": rec.get("verification"), "to": s["verification"]})
                rec["verification"] = s["verification"]
                rec["note"] = (str(rec.get("note") or "").rstrip()
                               + "  Opened again in the %s research draft." % area).strip()
                ctx.upgraded.append(rec)
            smap[sid] = target
            reused.append({"draft": local_id, "id": target})
        else:
            new_id = "S%d" % next_n
            next_n += 1
            rec = {"id": new_id, "title": str(s.get("title") or ""), "publisher": str(s.get("publisher") or ""),
                   "url": str(s.get("url") or ""), "type": s.get("type"), "verification": s.get("verification"),
                   "note": str(s.get("note") or "")}
            ctx.sources.append(rec)
            ctx.by_id[new_id] = rec
            by_url.setdefault(key, []).append(new_id)
            smap[sid] = new_id
            added.append({"draft": local_id, "id": new_id})
    for e in kept:
        src = str(e["source"])
        e["source"] = ctx.none_id if src == NONE_KEY else smap.get(src, src)
    # 4. final ids and references
    final = {}
    for e in kept:
        kind = e["kind"]
        final[e["id"]] = "%s%04d" % (taxonomy.KINDS[kind][0], ctx.next_id[kind])
        ctx.next_id[kind] += 1
    for e in kept:
        for key in ("related", "failure_modes"):
            if key in e:
                e[key] = [final.get(str(v), str(v)) for v in (e[key] if isinstance(e[key], list) else [e[key]])]
    for e in kept:
        e["id"] = final[e["id"]]
        e["_file"] = taxonomy.KINDS[e["kind"]][1]
    fails = render_knowledge.validate(ctx.by_id, ctx.entries + kept)
    if fails:
        raise MergeError("the merged base does not validate: " + "; ".join(fails[:5]))
    # 5. into the base
    kinds = {}
    for e in kept:
        kinds[e["kind"]] = kinds.get(e["kind"], 0) + 1
        ctx.pending.setdefault(e["_file"], []).append(render_entry(e))
        ctx.entries.append(e)
        ctx.ids.add(e["id"])
    for a in added:
        ctx.pending.setdefault("sources.yaml", []).append(render_source(ctx.by_id[a["id"]]))
    record = {
        "area": area,
        "file": os.path.basename(path),
        "sha256": sha,
        "entries": len(dentries),
        "kept": len(kept),
        "kinds": kinds,
        "dropped": dropped,
        "sources_added": added,
        "sources_reused": reused,
        "sources_upgraded": upgraded,
        "references_dropped": refs_dropped,
        "notes": {k: v for k, v in notes.items() if v},
        "id_map": {prov2old[p]: final[p] for p in final},
        "source_map": {k[len("draft:"):]: v for k, v in smap.items()},
    }
    ctx.state["drafts"][area] = {k: record[k] for k in ("file", "sha256", "entries", "kept", "kinds")}
    ctx.log["areas"][area] = record
    return record


def write_all(ctx):
    """Append the new blocks to the files of the base, after a backup of each file."""
    if not os.path.isdir(BACKUP):
        os.makedirs(BACKUP)
    for fname, blocks in ctx.pending.items():
        path = os.path.join(HERE, fname)
        with open(path, encoding="utf-8") as f:
            text = f.read()
        with open(os.path.join(BACKUP, fname), "w", encoding="utf-8") as f:
            f.write(text)
        if fname == "sources.yaml":
            for rec in ctx.upgraded:
                text = patch_source(text, rec)
        if not text.endswith("\n"):
            text += "\n"
        for block in blocks:
            text += "\n" + block
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    with open(STATE, "w", encoding="utf-8") as f:
        json.dump(ctx.state, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")
    with open(LOG, "w", encoding="utf-8") as f:
        json.dump(ctx.log, f, indent=1, sort_keys=True, ensure_ascii=False)
        f.write("\n")


def check_written(ctx):
    """Reload the base from disk and compare it with what the merge intended."""
    sources, entries = load_base()
    fails = render_knowledge.validate({s["id"]: s for s in sources}, entries)
    if fails:
        raise MergeError("the written base does not validate: " + "; ".join(fails[:5]))
    on_disk = {e["id"]: e for e in entries}
    for e in ctx.entries:
        if e["id"] not in on_disk:
            raise MergeError("entry %s is missing from the written files" % e["id"])
        got = on_disk[e["id"]]
        for k, v in e.items():
            if k.startswith("_") or k == "kind":
                continue
            if got.get(k) != v:
                raise MergeError("entry %s: field %s was written as %r, expected %r" % (e["id"], k, got.get(k), v))
    by_id = {s["id"]: s for s in sources}
    for s in ctx.sources:
        got = by_id.get(s["id"])
        if got is None:
            raise MergeError("source %s is missing from sources.yaml" % s["id"])
        for k in ("title", "publisher", "url", "type", "verification"):
            if str(got.get(k) or "") != str(s.get(k) or ""):
                raise MergeError("source %s: %s was written as %r, expected %r" % (s["id"], k, got.get(k), s.get(k)))
    return len(entries), len(sources)


# ----------------------------------------------------------------------------- the report

def write_report(log):
    L = ["# Research drafts merged into the knowledge base", "",
         "Generated by euvds/knowledge/merge_drafts.py from docs/KNOWLEDGE_MERGE_LOG.json; "
         "do not edit by hand.", "",
         "A draft is a research agent's YAML file with sources and entries.  The merge gives the "
         "sources register ids, renumbers the entries, rewrites references, drops what repeats the "
         "base or does not validate, and appends the rest to the YAML files of the knowledge base.  "
         "The full record, including the id map of every area, is in docs/KNOWLEDGE_MERGE_LOG.json.", "",
         "| area | draft entries | kept | dropped | sources added | sources reused |", "|---|---|---|---|---|---|"]
    areas = log.get("areas") or {}
    for area in sorted(areas):
        r = areas[area]
        L.append("| %s | %d | %d | %d | %d | %d |" % (area, r["entries"], r["kept"], len(r["dropped"]),
                                                    len(r["sources_added"]), len(r["sources_reused"])))
    L.append("| **total** | **%d** | **%d** | **%d** | **%d** | **%d** |" % (
        sum(r["entries"] for r in areas.values()), sum(r["kept"] for r in areas.values()),
        sum(len(r["dropped"]) for r in areas.values()), sum(len(r["sources_added"]) for r in areas.values()),
        sum(len(r["sources_reused"]) for r in areas.values())))
    for area in sorted(areas):
        r = areas[area]
        L += ["", "## " + area, "",
              "Draft %s, sha256 %s.  Kept %d of %d entries (%s)." % (
                  r["file"], r["sha256"][:16], r["kept"], r["entries"],
                  ", ".join("%s %d" % kv for kv in sorted(r["kinds"].items()))),
              "", "Sources: %d added, %d already in the register%s." % (
                  len(r["sources_added"]), len(r["sources_reused"]),
                  (", %d with a higher verification level" % len(r["sources_upgraded"]))
                  if r["sources_upgraded"] else "")]
        if r["dropped"]:
            L += ["", "Dropped entries (ids of the draft):", "", "| draft id | reason | same as |", "|---|---|---|"]
            for x in r["dropped"][:80]:
                L.append("| %s | %s | %s |" % (x.get("id"), str(x.get("reason")).replace("|", "/"),
                                              x.get("same_as") or ""))
            if len(r["dropped"]) > 80:
                L.append("| ... | %d more in the log | |" % (len(r["dropped"]) - 80))
        if r["references_dropped"]:
            L += ["", "References to entries that do not exist, removed: %s." % ", ".join(
                "%s %s=%s" % (x["id"], x["field"], x["value"]) for x in r["references_dropped"][:20])]
        changed = [(k, v) for k, v in sorted(r["notes"].items()) if v]
        if changed:
            L += ["", "Rewrites: %d entries (%s)." % (len(changed), "; ".join(
                "%s: %s" % (k, "; ".join(v)) for k, v in changed[:6]))]
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")


# ----------------------------------------------------------------------------- command line

def draft_files(directory, only=None):
    out = []
    for name in sorted(os.listdir(directory)):
        if not name.endswith(".yaml"):
            continue
        path = os.path.join(directory, name)
        try:
            d = read_yaml(path)
        except Exception:
            continue
        if isinstance(d, dict) and "entries" in d and "sources" in d \
                and str(d.get("area")) == name[:-5] and (not only or str(d.get("area")) in only):
            out.append(path)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Merge research drafts into the knowledge base.")
    ap.add_argument("--all", metavar="DIR", help="merge every draft in the directory")
    ap.add_argument("--draft", action="append", default=[], metavar="FILE", help="merge one draft")
    ap.add_argument("--only", default="", help="with --all: comma-separated areas")
    ap.add_argument("--as", dest="as_", default="", metavar="NAME",
                    help="with exactly one --draft: record it under this area name (a further draft "
                         "of an area that was merged before)")
    ap.add_argument("--dry-run", action="store_true", help="decide everything, write nothing")
    ap.add_argument("--report", action="store_true", help="only rewrite docs/KNOWLEDGE_MERGE_REPORT.md")
    a = ap.parse_args(argv)
    if a.report:
        write_report(load_log())
        print("wrote " + REPORT)
        return 0
    paths = list(a.draft)
    if a.all:
        paths += draft_files(a.all, set(x for x in a.only.split(",") if x))
    if not paths:
        ap.error("give --all DIR, --draft FILE or --report")
    if a.as_ and (a.all or len(a.draft) != 1):
        ap.error("--as goes with exactly one --draft")
    ctx = Context()
    merged = []
    for path in paths:
        rec = merge_draft(path, ctx, a.dry_run, a.as_ or None)
        if rec is None:
            continue
        merged.append((rec["area"], rec))
        print("%-32s %4d entries, %4d kept, %3d dropped, %3d sources added, %3d reused" % (
            merged[-1][0], rec["entries"], rec["kept"], len(rec["dropped"]),
            len(rec["sources_added"]), len(rec["sources_reused"])))
        if a.dry_run:
            for x in rec["dropped"]:
                print("      drop %-10s %s%s" % (x.get("id"), x.get("reason"),
                                               (" (same as %s)" % x["same_as"]) if x.get("same_as") else ""))
            for x in rec["references_dropped"]:
                print("      ref  %-10s %s=%s does not exist" % (x["id"], x["field"], x["value"]))
            odd = [(k, v) for k, v in rec["notes"].items() if any("not a declared" in s for s in v)]
            for k, v in odd:
                print("      note %-10s %s" % (k, "; ".join(v)))
    if not merged:
        return 0
    if a.dry_run:
        kinds = {}
        for _area, rec in merged:
            for k, v in rec["kinds"].items():
                kinds[k] = kinds.get(k, 0) + v
        print("dry run: would keep %d entries (%s); the base would hold %d entries and %d sources" % (
            sum(r["kept"] for _a, r in merged), ", ".join("%s %d" % kv for kv in sorted(kinds.items())),
            len(ctx.entries), len(ctx.sources)))
        return 0
    write_all(ctx)
    n_entries, n_sources = check_written(ctx)
    write_report(ctx.log)
    print("knowledge base: %d entries, %d sources" % (n_entries, n_sources))
    return render_knowledge.main([])


if __name__ == "__main__":
    raise SystemExit(main())
