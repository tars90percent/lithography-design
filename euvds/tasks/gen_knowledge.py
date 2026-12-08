"""Task forms over the knowledge base.

Every entry of euvds/knowledge gives rise to a set of tasks.  Which forms apply depends on
the kind of the entry and on the fields it has, so that the ground truth of a task is always
something the entry actually states.  Each form names the depth of reasoning it asks for
(recall, comprehension, application, analysis, synthesis) and whether the task is closed book
(answered from memory) or open book (the workspace's code and data are in the image).
"""
import math
import random
import re

from euvds.knowledge import equations as EQ
from euvds.knowledge import render_knowledge as RK
from euvds.knowledge import taxonomy
from euvds.tasks import grader as G
from euvds.tasks import schema as S

LEVEL_RANK = {"page-opened": 3, "search-index-text": 2, "snippet-only": 1, "inference": 0}
CONF_RANK = {"high": 2, "medium": 1, "low": 0}
LEVELS = ("page-opened", "search-index-text", "snippet-only", "inference")
CONVERT = {
    "m": ("length", 1.0), "cm": ("length", 1e-2), "mm": ("length", 1e-3), "um": ("length", 1e-6),
    "nm": ("length", 1e-9), "km": ("length", 1e3),
    "rad": ("angle", 1.0), "mrad": ("angle", 1e-3), "urad": ("angle", 1e-6), "deg": ("angle", math.pi / 180.0),
    "s": ("time", 1.0), "ms": ("time", 1e-3), "us": ("time", 1e-6), "ns": ("time", 1e-9), "ps": ("time", 1e-12),
    "min": ("time", 60.0), "h": ("time", 3600.0),
    "Hz": ("frequency", 1.0), "kHz": ("frequency", 1e3), "MHz": ("frequency", 1e6), "1/s": ("frequency", 1.0),
    "W": ("power", 1.0), "kW": ("power", 1e3), "mW": ("power", 1e-3),
    "J": ("energy", 1.0), "mJ": ("energy", 1e-3), "eV": ("energy", 1.602176634e-19), "keV": ("energy", 1.602176634e-16),
    "Pa": ("pressure", 1.0), "mbar": ("pressure", 100.0), "bar": ("pressure", 1e5), "Torr": ("pressure", 133.322368),
    "kg": ("mass", 1.0), "t": ("mass", 1e3),
    "m/s": ("speed", 1.0), "m/s2": ("acceleration", 1.0), "sr": ("solid angle", 1.0),
    "%": ("fraction", 0.01), "ppm": ("fraction", 1e-6), "frac": ("fraction", 1.0), "1": ("fraction", 1.0),
}
FACTORS = (0.5, 2.0, 0.1, 10.0, 0.25, 4.0, 0.01, 100.0)
LEVEL_TEXT = {
    "page-opened": "page-opened: the page was fetched and read",
    "search-index-text": "search-index-text: the text of the page as returned by a search tool",
    "snippet-only": "snippet-only: only a search snippet was seen",
    "inference": "inference: no source",
}


def is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def num_span(e):
    """(low, high) of a numeric value or range; None for anything else."""
    v = e.get("value")
    if is_num(v):
        return float(v), float(v)
    if isinstance(v, (list, tuple)) and len(v) == 2 and all(is_num(x) for x in v):
        return float(v[0]), float(v[1])
    return None


def value_text(e):
    v = e.get("value")
    if isinstance(v, (list, tuple)):
        return "%s to %s" % (S.fmt_number(v[0]), S.fmt_number(v[1]))
    if is_num(v):
        return S.fmt_number(v)
    return str(v)


def publisher_concepts(src):
    """One or two concepts that name the publisher of a source."""
    p = str(src.get("publisher", "")).strip()
    if "et al." in p:
        p = p.split("et al.")[0].strip().split()[-1]
    elif re.match(r"^[\w.-]+\.[A-Za-z]{2,}([ (]|$)", p):
        p = p.split(" ")[0].split("(")[0].split(".")[0]
    else:
        p = re.split(r"[\s(]+", p)[0]
    p = p.strip(" ,.").lower()
    c = S.word_concept(p) if len(p) >= 4 else None
    return [c] if c else []


class Knowledge(object):
    """The knowledge base as the generator sees it."""

    def __init__(self):
        self.sources, self.entries = RK.load()
        self.by_id = {e["id"]: e for e in self.entries}
        self.by_kind = {}
        for e in self.entries:
            self.by_kind.setdefault(e["kind"], []).append(e)
        self.idf = S.idf_of([str(e.get("statement", "")) for e in self.entries])
        self.leak_drops, self.unverifiable = [], []

    # -- helpers
    def ev(self, *entries):
        return {"verification": min((e["verification"] for e in entries), key=lambda v: LEVEL_RANK[v]),
                "confidence": min((e["confidence"] for e in entries), key=lambda v: CONF_RANK[v]),
                "entries": [e["id"] for e in entries], "sources": sorted({e["source"] for e in entries})}

    def mk(self, form, e, title, body, answer, oracle, depth, difficulty, variant=None, evidence=None, **kw):
        if answer.get("type") == "keys":
            for k, spec in (answer.get("keys") or {}).items():
                if spec.get("type") != "text":
                    continue
                toks = S.normalise_tokens(str(oracle.get(k, "")))
                if not spec.get("must_include"):
                    # nothing was extracted from the reference: its own words are the concepts
                    spec["must_include"] = [c for c in (S.word_concept(w) for w in dict.fromkeys(toks)
                                                        if w not in S.STOP) if c]
                if spec.get("min_words"):           # the word floor must never be above the reference itself
                    spec["min_words"] = min(spec["min_words"], len(toks))
        tid = "euv.%s.%s%s" % (form, e["id"], "" if variant is None else ".v%d" % variant)
        return S.TaskRecord(
            id=tid, title=title, form=form, instruction=S.instruction(title, body, answer, kw.pop("extra", ())),
            oracle=oracle, answer=answer, subsystem=e.get("subsystem", "machine"),
            lifecycle=taxonomy.normalise_lifecycle(e.get("lifecycle")), depth=depth, difficulty=difficulty,
            evidence=evidence or self.ev(e), **kw)

    def c(self, text_value, n=5):
        return S.concepts(text_value, n, self.idf)

    def options(self, tid, correct, distractors):
        """Four options A to D in a deterministic order; returns (options, letter)."""
        items = [("correct", correct)] + [("d%d" % i, d) for i, d in enumerate(distractors[:3])]
        random.Random(S.seed_of(tid)).shuffle(items)
        letters = "ABCD"
        opts = {letters[i]: str(t) for i, (_, t) in enumerate(items)}
        return opts, letters[[k for k, _ in items].index("correct")]

    def others(self, e, pool, n=3, key=None):
        """Up to n entries of a pool that differ from e in subject (and in key(e) when given)."""
        out = []
        for o in sorted(pool, key=lambda o: S.seed_of(e["id"], o["id"])):
            if o["id"] == e["id"] or o.get("subject") == e.get("subject"):
                continue
            if key is not None and key(o) == key(e):
                continue
            out.append(o)
            if len(out) >= n:
                break
        return out

    def _without_leaks(self, recs):
        """Drop the records that cannot be graded or whose instruction gives the answer away.

        A text key without a concept accepts any answer of the right length; a text key whose
        reference answer is a phrase of the instruction is a copy task; a rubric criterion whose
        concepts are all in the instruction is met before the agent writes anything.  Such
        criteria are removed, and a record without criteria is dropped.  The ids of the dropped
        records are left in self.leak_drops (given away) and self.unverifiable (no concept).
        """
        kept = []
        self.leak_drops, self.unverifiable = [], []
        for r in recs:
            ans = r.answer or {}
            if ans.get("type") == "judge":
                rubric = list(ans.get("rubric") or [])
                keep = [c for c in rubric
                        if G._text_score({"must_include": c.get("concepts", [])}, r.instruction) < 0.999]
                if not keep:
                    self.unverifiable.append(r.id)
                    continue
                if len(keep) != len(rubric):
                    ans["rubric"] = keep
                    r.rubric = keep
                ref = G.normalise(ans.get("reference", ""))
                if len(ref.split()) >= 4 and ref in G.normalise(r.instruction):
                    self.leak_drops.append(r.id)
                else:
                    kept.append(r)
                continue
            low = G.normalise(r.instruction)
            leak = blind = False
            for k, spec in (ans.get("keys") or {}).items():
                if spec.get("type") != "text":
                    continue
                if not spec.get("must_include"):
                    blind = True
                    break
                text = G.normalise(r.oracle.get(k, ""))
                if len(text.split()) >= 4 and text in low:
                    leak = True
                    break
            if blind:
                self.unverifiable.append(r.id)
            elif leak:
                self.leak_drops.append(r.id)
            else:
                kept.append(r)
        return kept

    def entry_forms(self, e, scale):
        """Forms that every entry supports: where it belongs, what backs it, what it relates to."""
        out = []
        kind = e["kind"]
        if kind != "component":
            body = ("To which subsystem of an EUV lithography machine does the following entry belong?  Choose from: %s."
                    "\n\n> %s" % (", ".join(taxonomy.SUBSYSTEMS), e["statement"]))
            out.append(self.mk("entry.subsystem", e, "Subsystem of an entry", body,
                               S.keys({"subsystem": S.exact(e["subsystem"])}), {"subsystem": e["subsystem"]},
                               "comprehension", 1))
        if kind != "process":
            life = taxonomy.normalise_lifecycle(e.get("lifecycle"))
            body = ("At which stage or stages of the machine's lifecycle does the following apply?  Choose from: %s."
                    "\n\n> %s" % (", ".join(taxonomy.LIFECYCLE), e["statement"]))
            out.append(self.mk("entry.lifecycle", e, "Lifecycle stage of an entry", body,
                               S.keys({"stages": S.set_key(life)}), {"stages": life}, "comprehension", 2))
        types = ("primary", "paper", "secondary", "third-party", "inference")
        confs = ("high", "medium", "low")
        st = str(e.get("source_type", "inference"))
        cf = str(e.get("confidence", "low"))
        st = st if st in types else "inference"
        cf = cf if cf in confs else "low"
        body = ("The knowledge base records what kind of source backs each entry and how confident it is in the "
                "entry.  For the entry below, what kind of source is it, and how confident is the knowledge base?"
                "\n\n> %s" % e["statement"])
        out.append(self.mk("entry.provenance", e, "Provenance of an entry", body,
                           S.keys({"source_type": S.choice("ABCDE"[types.index(st)], dict(zip("ABCDE", types))),
                                   "confidence": S.choice("ABC"[confs.index(cf)], dict(zip("ABC", confs)))}),
                           {"source_type": "ABCDE"[types.index(st)], "confidence": "ABC"[confs.index(cf)]},
                           "comprehension", 2))
        q = str(e.get("quote") or "").strip()
        if len(q.split()) >= 8:
            body = ("What does the source of the following entry say, in its own words, about %s?  Quote the sentence "
                    "or paraphrase it closely.\n\n> %s" % (e["subject"], e["statement"]))
            out.append(self.mk("entry.quote", e, "The source's own words: %s" % e["subject"], body,
                               S.keys({"answer": S.text(self.c(q, 6), min_words=6)}), {"answer": q}, "recall", 3))
            # the other direction: which statement of the base does a quotation support
            qt = set(S.normalise_tokens(q)) - S.STOP
            subj_t = set(S.normalise_tokens(str(e.get("subject", "")))) - S.STOP
            st = G.normalise(e["statement"])
            if qt and len(st.split()) >= 4 and st not in G.normalise(q):
                cands = []
                # distractors: other facts about the same subject first, then the same subsystem;
                # a statement that shares too much of the quotation would be supported by it too
                for o in sorted(self.by_kind.get(kind, []),
                                key=lambda o: (o.get("subject") != e.get("subject"),
                                               o.get("subsystem") != e.get("subsystem"),
                                               S.seed_of("quote", e["id"], o["id"]))):
                    if o["id"] == e["id"]:
                        continue
                    # the words of the subject are in the quotation and in every statement about it
                    ot = set(S.normalise_tokens(o.get("statement", ""))) - S.STOP - subj_t
                    if not ot or len(ot & (qt - subj_t)) / len(ot) > 0.3:   # the quotation would support this one too
                        continue
                    cands.append(o)
                    if len(cands) >= 3:
                        break
                if len(cands) >= 3:
                    tid = "euv.entry.quote_statement.%s" % e["id"]
                    opts, letter = self.options(tid, e["statement"], [o["statement"] for o in cands])
                    body = ("Which statement of the knowledge base does the following quotation from a source "
                            "support?\n\n> %s\n\n" % q
                            + "\n".join("- %s. %s" % (k, v) for k, v in sorted(opts.items())))
                    hard = any(o.get("subject") == e.get("subject") for o in cands)
                    out.append(self.mk("entry.quote_statement", e, "What this quotation supports: %s" % e["subject"],
                                       body, S.keys({"choice": S.choice(letter, opts)}), {"choice": letter},
                                       "comprehension", 3 if hard else 2, evidence=self.ev(e, *cands)))
        note = str(e.get("note") or "").strip()
        if len(note.split()) >= 8:
            body = ("The knowledge base carries a note on the following entry: what its source does not say, or the "
                    "reasoning behind the entry.  State that note in your own words.\n\n> %s" % e["statement"])
            # a cross-reference such as REQ-005 is not knowledge the answer has to repeat
            plain = re.sub(r"\b[A-Z]{2,6}-\d{1,5}\b", " ", note)
            out.append(self.mk("entry.note", e, "Note on: %s" % e["subject"], body,
                               S.keys({"answer": S.text(self.c(plain, 6), min_words=6)}), {"answer": note},
                               "comprehension", 3))
        rel = [str(r) for r in (e.get("related") or []) if str(r) in self.by_id]
        if rel:
            body = ("Which other entries of the knowledge base does the following entry relate to?  Give their ids "
                    "(for example PAR-001).\n\n> %s" % e["statement"])
            out.append(self.mk("entry.related", e, "Related entries of: %s" % e["subject"], body,
                               S.keys({"ids": S.set_key(rel)}), {"ids": rel}, "analysis", 3))
        used = e.get("used_by")
        used = [used] if isinstance(used, str) else [str(u) for u in (used or [])]
        used = [u for u in used if u and u != "none"]
        if used and kind != "sim_to_real":
            body = ("Which part of the workspace uses the entry below?  Name the budget, the training environment or "
                    "the check.\n\n> %s" % e["statement"])
            out.append(self.mk("entry.used_by", e, "Where an entry is used: %s" % e["subject"], body,
                               S.keys({"used_by": S.set_key(used)}), {"used_by": used}, "recall", 2))
        return out

    # -- entry point
    def generate(self, scale=1.0, instances=None):
        """Every task of the entry forms.

        instances is the number of drawn numeric instances of each equation and each unknown; the
        typical values are always the first instance.  None means 40 times the scale.
        Records that cannot be graded or whose instruction gives the answer away are dropped
        (self.unverifiable, self.leak_drops).
        """
        inst = max(1, int(round(40 * scale))) if instances is None else max(0, int(instances))
        out = []
        forms = (("parameter", self.parameter_forms),
                 ("equation", lambda e, s: self.equation_forms(e, s, inst)),
                 ("process", self.process_forms), ("component", self.component_forms),
                 ("requirement", self.requirement_forms), ("failure_mode", self.failure_forms),
                 ("sim_to_real", self.sim_forms), ("design_rule", self.rule_forms),
                 ("model_fault", self.fault_forms))
        for kind, fn in forms:
            for e in self.by_kind.get(kind, ()):
                out.extend(fn(e, scale))
        for e in self.entries:
            out.extend(self.entry_forms(e, scale))
        out.extend(self.cross_parameter_forms(scale))
        out.extend(self.requirement_compare())
        out.extend(self.process_sequence())
        return self._without_leaks(out)

    def process_sequence(self, cap=600):
        """Pairs of procedures whose lifecycle stages do not overlap: which of the two comes first.

        A pair is used only when every stage of one procedure lies before every stage of the
        other, so that the answer follows from the lifecycle of the two entries alone.
        """
        order = {s: i for i, s in enumerate(taxonomy.LIFECYCLE)}
        procs = []
        for e in self.by_kind.get("process", ()):
            life = [order[s] for s in taxonomy.normalise_lifecycle(e.get("lifecycle")) if s in order]
            if life:
                procs.append((e, min(life), max(life)))
        pairs = [(a[0], b[0]) for a in procs for b in procs
                 if a[0]["id"] != b[0]["id"] and a[0].get("subject") != b[0].get("subject") and a[2] < b[1]]
        pairs.sort(key=lambda p: S.seed_of(p[0]["id"], p[1]["id"]))
        out = []
        for a, b in pairs[:cap]:
            tid = "euv.process.sequence.%s.%s" % (a["id"], b["id"])
            # a is the earlier procedure by construction; which slot it gets is decided by the seed
            if S.seed_of(tid, "order") % 2 == 0:
                opts, letter = {"A": a["subject"], "B": b["subject"]}, "A"
            else:
                opts, letter = {"A": b["subject"], "B": a["subject"]}, "B"
            body = ("Two procedures of an EUV lithography project are carried out at different, non-overlapping "
                    "stages of the machine's lifecycle.  Which of them comes first?\n\n- %s\n- %s"
                    % (opts["A"], opts["B"]))
            num = re.search(r"(\d+)$", b["id"])
            out.append(self.mk("process.sequence", a, "Which comes first: %s or %s" % (a["subject"], b["subject"]),
                               body, S.keys({"choice": S.choice(letter, opts)}), {"choice": letter}, "analysis", 3,
                               variant=int(num.group(1)) if num else None, evidence=self.ev(a, b)))
        return out

    # -- shared forms for entries with a value
    def _value_forms(self, e, kind, scale):
        out = []
        span = num_span(e)
        name = e.get("name") or e.get("subject")
        cond = (" The value applies under these conditions: %s." % e["conditions"]) if e.get("conditions") else ""
        title = "%s of %s" % (name[0].upper() + name[1:], e["subject"])
        if span:
            lo, hi = span
            if lo == hi:
                ans = S.keys({"value": S.number(lo), "units": S.exact(e.get("units", "1"))}, {"value": 0.7, "units": 0.3})
                orc = {"value": lo, "units": e.get("units", "1")}
            else:
                ans = S.keys({"value": S.rng(lo, hi), "units": S.exact(e.get("units", "1"))}, {"value": 0.7, "units": 0.3})
                orc = {"value": 0.5 * (lo + hi), "units": e.get("units", "1")}
            body = ("What is the %s of %s, as the knowledge base of an EUV lithography project records it?%s"
                    % (name, e["subject"], cond))
            out.append(self.mk(kind + ".value", e, title, body, ans, orc, "recall", 1))
            units = e.get("units", "1")
            if units not in ("1", ""):
                body = "In which units is the %s of %s expressed?%s" % (name, e["subject"], cond)
                out.append(self.mk(kind + ".units", e, "Units of the " + name, body,
                                   S.keys({"units": S.exact(units)}), {"units": units}, "recall", 1))
            if e["source"] != "S20" and publisher_concepts(self.sources[e["source"]]):
                body = ("Who publishes the figure %s %s for the %s of %s? Name the organisation, the authors or the website.%s"
                        % (value_text(e), units, name, e["subject"], cond))
                out.append(self.mk(kind + ".source", e, "Source of the " + name, body,
                                   S.keys({"answer": S.text(publisher_concepts(self.sources[e["source"]]), min_words=1)}),
                                   {"answer": self.sources[e["source"]]["publisher"]}, "recall", 2))
            tid = "euv.%s.choice.%s" % (kind, e["id"])
            shown = "%s %s" % (value_text(e), units)
            distract = []
            for f in FACTORS:
                if len(distract) >= 3:
                    break
                if lo == hi:
                    d = "%s %s" % (S.fmt_number(lo * f), units)
                else:
                    d = "%s to %s %s" % (S.fmt_number(lo * f), S.fmt_number(hi * f), units)
                if all(abs(float(d.split()[0].replace(",", "")) / (lo or 1.0)
                           - float(x.split()[0].replace(",", "")) / (lo or 1.0)) > 0.2 for x in distract + [shown]):
                    distract.append(d)
            opts, letter = self.options(tid, shown, distract)
            body = ("Which value is reported for the %s of %s?%s\n\n" % (name, e["subject"], cond)
                    + "\n".join("- %s. %s" % (k, v) for k, v in sorted(opts.items())))
            out.append(self.mk(kind + ".choice", e, "Reported value of the " + name, body,
                               S.keys({"choice": S.choice(letter, opts)}), {"choice": letter}, "recall", 2))
        else:
            v = str(e.get("value", "")).strip()
            if v:
                body = "What does the knowledge base record for the %s of %s?%s" % (name, e["subject"], cond)
                out.append(self.mk(kind + ".value", e, title, body,
                                   S.keys({"answer": S.text(self.c(v, 5), min_words=2)}),
                                   {"answer": v}, "recall", 2))
        if e.get("conditions"):
            body = "Under what conditions does the following hold?\n\n> %s" % e["statement"]
            out.append(self.mk(kind + ".conditions", e, "Conditions for the " + name, body,
                               S.keys({"answer": S.text(self.c(e["conditions"], 4), min_words=3)}),
                               {"answer": e["conditions"]}, "comprehension", 2))
        opts = dict(zip("ABCD", (LEVEL_TEXT[k] for k in LEVELS)))
        letter = "ABCD"[LEVELS.index(e["verification"])]
        body = ("A knowledge base records how far the source of each entry was verified.  How far was the source "
                "of this entry verified?\n\n> %s\n\n" % e["statement"]
                + "\n".join("- %s. %s" % (k, v) for k, v in sorted(opts.items())))
        out.append(self.mk(kind + ".evidence", e, "Evidence behind a statement", body,
                           S.keys({"choice": S.choice(letter, opts)}), {"choice": letter}, "comprehension", 2))
        return out

    def _restate(self, e, kind):
        """A judge task: say what the entry says, and nothing more."""
        ref = e["statement"] + ("  " + e["conditions"] if e.get("conditions") else "")
        rubric = [{"criterion": "states the fact with its value and units",
                   "concepts": self.c(e["statement"], 5), "weight": 2.0},
                  {"criterion": "states the conditions under which it holds",
                   "concepts": self.c(e.get("conditions") or e["statement"], 3), "weight": 1.0}]
        title = "Restate: %s" % e["subject"]
        what = ("what is known about the %s of %s" % (e["name"], e["subject"]) if e.get("name")
                else "the requirement that the knowledge base records for %s" % e["subject"])
        body = ("In one or two sentences, state %s: the value, its units and the conditions under which it "
                "holds.  Do not add anything that the source does not say." % what)
        ans = {"type": "judge", "rubric": rubric, "reference": ref}
        return self.mk(kind + ".restate", e, title, body, ans, {"answer": ref}, "synthesis", 3,
                       verification="judge", rubric=rubric)

    def object_forms(self, e, form):
        """The parts of the model an entry concerns, as the uncertainty register names them."""
        objs = [str(o) for o in (e.get("objects") or [])]
        if not objs:
            return []
        body = ("Which part of the machine does the following concern?  Give the object name or names as they "
                "appear in the uncertainty register of the model.\n\n> %s" % e["statement"])
        return [self.mk(form, e, "Affected part: %s" % e["subject"], body,
                        S.keys({"objects": S.set_key(objs)}), {"objects": objs}, "recall", 2)]

    # -- parameter
    def parameter_forms(self, e, scale):
        out = self._value_forms(e, "parameter", scale)
        out.append(self._restate(e, "parameter"))
        span = num_span(e)
        units = e.get("units", "1")
        if span and units in CONVERT:
            dim, f0 = CONVERT[units]
            cands = sorted(((abs(math.log10(f / f0)), u, f) for u, (d, f) in CONVERT.items()
                            if d == dim and u != units and abs(math.log10(f / f0)) > 1e-9))
            up = [c for c in cands if c[2] > f0][:1]
            dn = [c for c in cands if c[2] < f0][:1]
            for n, (_, u, f) in enumerate(up + dn, 1):
                k = f0 / f
                body = ("The %s of %s is %s %s.  Express it in %s." % (e["name"], e["subject"], value_text(e), units, u))
                if span[0] == span[1]:
                    ans = S.keys({"value": S.number(span[0] * k, 1e-3), "units": S.exact(u)}, {"value": 0.7, "units": 0.3})
                    orc = {"value": span[0] * k, "units": u}
                else:
                    ans = S.keys({"lo": S.number(span[0] * k, 1e-3), "hi": S.number(span[1] * k, 1e-3), "units": S.exact(u)},
                                 {"lo": 0.35, "hi": 0.35, "units": 0.3})
                    orc = {"lo": span[0] * k, "hi": span[1] * k, "units": u}
                out.append(self.mk("parameter.convert", e, "Convert the %s to %s" % (e["name"], u), body, ans, orc,
                                   "application", 2, variant=n))
        return out

    def cross_parameter_forms(self, scale):
        """Ratio and order tasks over parameters that share a unit.

        The budget of cross-entry tasks (4000 ratio and 6000 order tasks at scale 1) is shared
        between the unit groups in proportion to their size, and the pairs and the groups inside
        a unit are taken in a seeded order, so that the cap does not fall on the first units and
        the first ids alone.
        """
        out = []
        groups = {}
        for e in self.by_kind.get("parameter", ()):
            span = num_span(e)
            u = e.get("units", "1")
            if span and u not in ("1", "") and all(x > 0 for x in span):
                groups.setdefault(u, []).append(e)
        total = sum(len(v) for v in groups.values()) or 1
        for u, rows in sorted(groups.items()):
            rows.sort(key=lambda e: e["id"])
            share = len(rows) / total
            cap_ratio = max(1, int(round(4000 * scale * share)))
            cap_order = max(1, int(round(6000 * scale * share)))
            mid = {e["id"]: 0.5 * sum(num_span(e)) for e in rows}
            pairs = [(a, b) for i, a in enumerate(rows) for b in rows[i + 1:]]
            pairs.sort(key=lambda ab: S.seed_of("ratio", ab[0]["id"], ab[1]["id"]))
            made = 0
            for a, b in pairs:
                if made >= cap_ratio:
                    break
                va, vb = mid[a["id"]], mid[b["id"]]
                if abs(math.log10(va / vb)) < 0.3:
                    continue
                hi, lo = (a, b) if va > vb else (b, a)
                ratio = mid[hi["id"]] / mid[lo["id"]]
                body = ("By what factor is the %s of %s larger than the %s of %s?  Both are given in %s; use the "
                        "midpoint of a range." % (hi["name"], hi["subject"], lo["name"], lo["subject"], u))
                rec = self.mk("parameter.ratio", hi, "Compare two parameters in %s" % u, body,
                              S.keys({"factor": S.number(ratio, 0.02)}), {"factor": ratio}, "application", 3,
                              evidence=self.ev(hi, lo), tags=["cross"])
                rec.id = "euv.parameter.ratio.%s.%s" % (hi["id"], lo["id"])
                out.append(rec)
                made += 1
            # windows of three and four parameters in a seeded order of the unit group
            perm = sorted(range(len(rows)), key=lambda k: S.seed_of("order", u, rows[k]["id"]))
            made = 0
            for i in range(len(perm)):
                for j in range(i + 2, min(len(perm), i + 4)):
                    if made >= cap_order:
                        break
                    grp = [rows[perm[k]] for k in range(i, j + 1)]
                    tid = "euv.parameter.order.%s.%s" % (grp[0]["id"], grp[-1]["id"])
                    order = sorted(grp, key=lambda e: (mid[e["id"]], e["id"]))
                    shown = sorted(grp, key=lambda e: S.seed_of(tid, e["id"]))
                    pos = {e["id"]: str(k + 1) for k, e in enumerate(shown)}
                    body = ("Order the following quantities from the smallest to the largest.  All are in %s; use the "
                            "midpoint of a range.  Answer with the numbers in that order.\n\n" % u
                            + "\n".join("%d. %s of %s" % (k + 1, e["name"], e["subject"]) for k, e in enumerate(shown)))
                    ans = S.keys({"order": S.ordered([pos[e["id"]] for e in order])})
                    rec = self.mk("parameter.order", grp[0], "Order parameters in %s" % u, body, ans,
                                  {"order": [pos[e["id"]] for e in order]}, "analysis", 3,
                                  evidence=self.ev(*grp), tags=["cross"])
                    rec.id = tid
                    out.append(rec)
                    made += 1
        return out

    # -- equation
    def _draw(self, e, target, k, vs, typ):
        """Values of the variables for instance k: the typical values for k = 0, otherwise a draw
        from the plausible range of every variable (the target included)."""
        rnd = random.Random(S.seed_of(e["id"], target, k))
        env = {}
        for o in vs:
            name = o["name"]
            r = o.get("range")
            if k == 0 or o.get("constant"):
                x = float(typ[name])
            elif r:
                lo, hi = float(r[0]), float(r[1])
                x = math.exp(rnd.uniform(math.log(lo), math.log(hi))) if lo > 0 and hi > 0 else rnd.uniform(lo, hi)
            else:
                x = float(typ[name]) * rnd.choice((0.5, 0.8, 1.25, 2.0))
            if o.get("integer"):
                x = float(max(1, int(round(x))))
            env[name] = x
        return env

    def _constraint_ok(self, e, env):
        c = e.get("constraint")
        if not c:
            return True
        try:
            return EQ.evaluate(c, env) > 0.0
        except (ValueError, ArithmeticError, OverflowError):
            return False

    def _value_ok(self, expr, env, e):
        try:
            v = EQ.evaluate(expr, env)
        except (ValueError, ArithmeticError, OverflowError):
            return None
        if not math.isfinite(v) or abs(v) < 1e-12 or not self._constraint_ok(e, env):
            return None
        return v

    def equation_forms(self, e, scale, instances=40):
        out = []
        expr = e.get("expression")
        vs = e.get("variables") or []
        typ = {v["name"]: v.get("typical") for v in vs}
        lhs = e.get("result", "the result")
        res_units = e.get("result_units")
        rel = e.get("relation")
        shown = "%s = %s" % (rel[0], rel[1]) if rel else "%s = %s" % (lhs, expr)
        what = "%s (%s)" % (lhs, e["result_description"]) if e.get("result_description") else lhs
        numeric = bool(expr) and all(is_num(typ.get(v["name"])) for v in vs)
        if rel:
            # a relation between two sides: only "solve for one variable" has a single answer
            if numeric:
                for n, v in enumerate(vs, 1):
                    target = v["name"]
                    domain = v.get("domain")
                    for k in range(instances + 1):
                        env = self._draw(e, target, k, vs, typ)
                        if not self._constraint_ok(e, env):
                            continue
                        # without a declared domain the answer is the root with the sign of the drawn value
                        dom = domain or ("positive" if env[target] > 0 else "negative" if env[target] < 0 else None)
                        if dom is None:
                            continue
                        rest = {a: b for a, b in env.items() if a != target}
                        got = EQ.solve_unique(expr, rest, target, 0.0, env[target], domain=dom)
                        if got is None or not math.isfinite(got) or abs(got) < 1e-12:
                            continue
                        if not self._constraint_ok(e, dict(env, **{target: got})):
                            continue
                        given = ", ".join("%s = %s %s" % (o["name"], S.fmt_number(env[o["name"]]), o.get("units", ""))
                                          for o in vs if o["name"] != target)
                        where = "  %s." % EQ.domain_text(dom)[0].upper() + EQ.domain_text(dom)[1:]
                        body = ("The relation for %s is `%s`.  With %s, what is %s?  The units of the result "
                                "follow from the formula.%s" % (e["subject"], shown, given, target, where))
                        case = {"expression": expr, "env": rest, "target": target, "value": 0.0,
                                "guess": env[target], "domain": dom}
                        out.append(self.mk("equation.solve", e, "Solve for %s" % target, body,
                                           S.keys({"value": S.number(got, 0.01)}), {"value": got}, "application", 3,
                                           variant=n * 1000 + k, verification="engine", book="closed",
                                           engine={"kind": "equation.solve", "case": case}))
        elif numeric:
            base = {v["name"]: float(typ[v["name"]]) for v in vs}
            for k in range(instances + 1):
                env = self._draw(e, "result", k, vs, typ)
                val = self._value_ok(expr, env, e)
                if val is None:
                    continue
                given = ", ".join("%s = %s %s" % (v["name"], S.fmt_number(env[v["name"]]), v.get("units", ""))
                                  for v in vs)
                body = ("The relation for %s is `%s`.  With %s, what is %s?"
                        % (e["subject"], shown, given, what))
                if res_units:
                    spec = S.number(val, 0.01)
                    spec["units"] = res_units
                    ans = S.keys({"value": spec, "units": S.exact(res_units)}, {"value": 0.7, "units": 0.3})
                    orc = {"value": val, "units": res_units}
                else:
                    ans = S.keys({"value": S.number(val, 0.01)})
                    orc = {"value": val}
                out.append(self.mk("equation.apply", e, "Apply the formula for %s" % e["subject"], body, ans, orc,
                                   "application", 2, variant=k, verification="engine", book="closed",
                                   engine={"kind": "equation.solve", "case": {"expression": expr, "env": env}}))
            for n, v in enumerate(vs, 1):
                target = v["name"]
                domain = v.get("domain")
                for k in range(instances + 1):
                    env = self._draw(e, target, k, vs, typ)
                    want = self._value_ok(expr, env, e)
                    if want is None:
                        continue
                    # without a declared domain the answer is the root with the sign of the drawn value
                    dom = domain or ("positive" if env[target] > 0 else "negative" if env[target] < 0 else None)
                    if dom is None:
                        continue
                    rest = {a: b for a, b in env.items() if a != target}
                    given = ", ".join("%s = %s %s" % (o["name"], S.fmt_number(env[o["name"]]), o.get("units", ""))
                                      for o in vs if o["name"] != target)
                    tail = "%s = %s%s" % (lhs, S.fmt_number(want), (" " + res_units) if res_units else "")
                    given = ("%s, and %s" % (given, tail)) if given else tail
                    got = EQ.solve_unique(expr, rest, target, want, env[target], domain=dom)
                    if got is None or not math.isfinite(got) or abs(got) < 1e-12:
                        continue
                    if not self._constraint_ok(e, dict(env, **{target: got})):
                        continue
                    where = "  %s." % EQ.domain_text(dom)[0].upper() + EQ.domain_text(dom)[1:]
                    body = ("The relation for %s is `%s`.  With %s, what is %s?  The units of the result "
                            "follow from the formula.%s" % (e["subject"], shown, given, target, where))
                    case = {"expression": expr, "env": rest, "target": target, "value": want,
                            "guess": env[target], "domain": dom}
                    out.append(self.mk("equation.solve", e, "Solve for %s" % target, body,
                                       S.keys({"value": S.number(got, 0.01)}), {"value": got}, "application", 3,
                                       variant=n * 1000 + k, verification="engine", book="closed",
                                       engine={"kind": "equation.solve", "case": case}))
            for n, v in enumerate(vs, 1):
                env = dict(base)
                env[v["name"]] = 2.0 * base[v["name"]]
                a, b = self._value_ok(expr, base, e), self._value_ok(expr, env, e)
                if a is None or b is None or b / a <= 0:
                    continue
                body = ("In the relation for %s, `%s`, every variable has its typical value.  By what factor "
                        "does %s change when %s is doubled and the others stay the same?"
                        % (e["subject"], shown, what, v["name"]))
                out.append(self.mk("equation.scaling", e, "Scaling with %s" % v["name"], body,
                                   S.keys({"factor": S.number(b / a, 0.01)}), {"factor": b / a}, "analysis", 3,
                                   variant=n))
        if res_units:
            body = ("In the relation for %s, `%s`: in which units is %s expressed?"
                    % (e["subject"], shown, what))
            out.append(self.mk("equation.result_units", e, "Units of %s" % lhs, body,
                               S.keys({"units": S.exact(res_units)}), {"units": res_units}, "recall", 2))
        # the subject often names the result, so the question shows the relation alone
        desc = str(e.get("result_description") or "").strip()
        if desc and not rel and G.normalise(desc) not in G.normalise(shown):
            body = ("In the relation `%s`: what does %s stand for?" % (shown, lhs))
            out.append(self.mk("equation.result", e, "Meaning of %s" % lhs, body,
                               S.keys({"answer": S.text(self.c(desc, 3), min_words=1)}),
                               {"answer": desc}, "comprehension", 2))
        for n, v in enumerate(vs, 1):
            u = v.get("units", "1")
            if u not in ("1", ""):
                body = ("In the relation for %s, `%s`: in which units is %s expressed?"
                        % (e["subject"], shown, v["name"]))
                out.append(self.mk("equation.units", e, "Units of %s" % v["name"], body,
                                   S.keys({"units": S.exact(u)}), {"units": u}, "recall", 2, variant=n))
            body = ("In the relation for %s, `%s`: what does %s stand for?"
                    % (e["subject"], shown, v["name"]))
            out.append(self.mk("equation.variable", e, "Meaning of %s" % v["name"], body,
                               S.keys({"answer": S.text(self.c(v["description"], 3), min_words=1)}),
                               {"answer": v["description"]}, "comprehension", 2, variant=n))
            typ_v = v.get("typical")
            if is_num(typ_v):
                if u in ("1", ""):
                    ans = S.keys({"value": S.number(float(typ_v), 0.01)})
                    orc = {"value": float(typ_v)}
                else:
                    ans = S.keys({"value": S.number(float(typ_v), 0.01), "units": S.exact(u)},
                                 {"value": 0.7, "units": 0.3})
                    orc = {"value": float(typ_v), "units": u}
                body = ("In the relation for %s, `%s`: what typical value does the knowledge base use for %s%s?"
                        % (e["subject"], shown, v["name"], "" if u in ("1", "") else ", and in which units"))
                out.append(self.mk("equation.typical", e, "Typical value of %s" % v["name"], body, ans, orc,
                                   "recall", 1, variant=n))
            rg = v.get("range")
            if (isinstance(rg, (list, tuple)) and len(rg) == 2 and all(is_num(x) for x in rg)
                    and float(rg[0]) != float(rg[1])):
                body = ("In the relation for %s, `%s`: over what range does the knowledge base draw %s?  Give the "
                        "low end, the high end and the units." % (e["subject"], shown, v["name"]))
                ans = S.keys({"lo": S.number(float(rg[0]), 0.01), "hi": S.number(float(rg[1]), 0.01),
                              "units": S.exact(u)}, {"lo": 0.35, "hi": 0.35, "units": 0.3})
                out.append(self.mk("equation.range", e, "Range of %s" % v["name"], body, ans,
                                   {"lo": float(rg[0]), "hi": float(rg[1]), "units": u}, "recall", 2, variant=n))
        pool = [o for o in self.by_kind.get("equation", ()) if o.get("expression")]
        others = self.others(e, pool, 3, key=lambda o: (o.get("result"), o.get("expression")))
        if len(others) >= 3 and expr:
            tid = "euv.equation.choice.%s" % e["id"]
            opts, letter = self.options(tid, shown,
                                        [("%s = %s" % (o["relation"][0], o["relation"][1])) if o.get("relation")
                                         else ("%s = %s" % (o.get("result", "y"), o["expression"])) for o in others])
            body = ("Which relation gives %s?\n\n" % e["subject"]
                    + "\n".join("- %s. %s" % (k, v) for k, v in sorted(opts.items())))
            out.append(self.mk("equation.choice", e, "Choose the relation for %s" % e["subject"], body,
                               S.keys({"choice": S.choice(letter, opts)}), {"choice": letter}, "comprehension", 3,
                               evidence=self.ev(e, *others)))
        return out

    # -- process
    def process_forms(self, e, scale):
        out = []
        steps = [s for s in (e.get("steps") or []) if isinstance(s, str)]
        if len(steps) < 2:
            return out
        tid = "euv.process.order.%s" % e["id"]
        shown = list(steps)
        random.Random(S.seed_of(tid)).shuffle(shown)
        if shown == steps:
            shown = steps[1:] + steps[:1]
        pos = {s: str(k + 1) for k, s in enumerate(shown)}
        body = ("The steps of the procedure '%s' are listed below in a scrambled order.  Put them in the order in which "
                "they are done and answer with the numbers in that order.\n\n" % e["subject"]
                + "\n".join("%d. %s" % (k + 1, s) for k, s in enumerate(shown)))
        ans = S.keys({"order": S.ordered([pos[s] for s in steps])})
        out.append(self.mk("process.order", e, "Order the steps: %s" % e["subject"], body, ans,
                           {"order": [pos[s] for s in steps]}, "comprehension", 3))
        for n in range(len(steps) - 1):
            body = ("In the procedure '%s', this step comes at position %d of %d:\n\n> %s\n\nWhat is the next step?"
                    % (e["subject"], n + 1, len(steps), steps[n]))
            out.append(self.mk("process.next", e, "Next step in: %s" % e["subject"], body,
                               S.keys({"answer": S.text(self.c(steps[n + 1], 4), min_words=4)}),
                               {"answer": steps[n + 1]}, "recall", 2, variant=n + 1))
        for n in range(1, len(steps)):
            body = ("In the procedure '%s', this step comes at position %d of %d:\n\n> %s\n\nWhat is the step "
                    "immediately before it?" % (e["subject"], n + 1, len(steps), steps[n]))
            out.append(self.mk("process.previous", e, "Previous step in: %s" % e["subject"], body,
                               S.keys({"answer": S.text(self.c(steps[n - 1], 4), min_words=4)}),
                               {"answer": steps[n - 1]}, "recall", 2, variant=n + 1))
        pool = [o for o in self.by_kind.get("process", ()) if o.get("steps") and o["id"] != e["id"]]
        others = self.others(e, pool, 3)
        if len(others) >= 3:
            for tag, idx in (("first", 0), ("last", len(steps) - 1)):
                seen = {steps[idx].strip().lower()}
                distract = []
                for o in sorted(others, key=lambda o: S.seed_of(e["id"], tag, o["id"])):
                    for s in o["steps"]:
                        if s.strip().lower() not in seen:
                            seen.add(s.strip().lower())
                            distract.append(s)
                            break
                    if len(distract) >= 3:
                        break
                if len(distract) < 3:
                    continue
                tid = "euv.process.%s.%s" % (tag, e["id"])
                opts, letter = self.options(tid, steps[idx], distract)
                body = ("Which of the options is the %s step of the procedure '%s'?\n\n" % (tag, e["subject"])
                        + "\n".join("- %s. %s" % (k, v) for k, v in sorted(opts.items())))
                out.append(self.mk("process." + tag, e, "%s step of: %s" % (tag.capitalize(), e["subject"]), body,
                                   S.keys({"choice": S.choice(letter, opts)}), {"choice": letter},
                                   "comprehension", 2, evidence=self.ev(e, *others)))
            rnd = random.Random(S.seed_of(e["id"], "missing"))
            miss = rnd.randrange(len(steps))
            tid = "euv.process.missing.%s" % e["id"]
            distract = [rnd.choice(o["steps"]) for o in others]
            opts, letter = self.options(tid, steps[miss], distract)
            body = ("The steps of the procedure '%s' are listed below, but one step is missing.  Which of the options "
                    "is the missing step?\n\n" % e["subject"]
                    + "\n".join("%d. %s" % (k + 1, s) for k, s in enumerate(steps) if k != miss) + "\n\n"
                    + "\n".join("- %s. %s" % (k, v) for k, v in sorted(opts.items())))
            out.append(self.mk("process.missing", e, "Missing step in: %s" % e["subject"], body,
                               S.keys({"choice": S.choice(letter, opts)}), {"choice": letter}, "analysis", 3,
                               evidence=self.ev(e, *others)))
        for field in ("inputs", "outputs", "tools"):
            vals = [str(x) for x in (e.get(field) or [])]
            if not vals:
                continue
            body = "In the procedure '%s', what are the %s?  List them." % (e["subject"], field)
            out.append(self.mk("process." + field, e, "%s of: %s" % (field.capitalize(), e["subject"]), body,
                               S.keys({"items": S.set_key(vals)}), {"items": vals}, "recall", 2))
        if e.get("acceptance"):
            body = ("How do you know that the procedure '%s' was done right?  State the acceptance criterion."
                    % e["subject"])
            out.append(self.mk("process.acceptance", e, "Acceptance of: %s" % e["subject"], body,
                               S.keys({"answer": S.text(self.c(e["acceptance"], 5), min_words=5)}),
                               {"answer": e["acceptance"]}, "comprehension", 3))
        life = taxonomy.normalise_lifecycle(e.get("lifecycle"))
        body = ("At which stage or stages of the machine's lifecycle is the procedure '%s' carried out?  Choose from: %s."
                % (e["subject"], ", ".join(taxonomy.LIFECYCLE)))
        out.append(self.mk("process.stage", e, "Lifecycle stage of: %s" % e["subject"], body,
                           S.keys({"stages": S.set_key(life)}), {"stages": life}, "recall", 2))
        rubric = [{"criterion": "step %d" % (k + 1), "concepts": self.c(s, 3), "weight": 1.0}
                  for k, s in enumerate(steps[:12])]
        extra = []
        for field, weight in (("inputs", 1.0), ("outputs", 1.0), ("acceptance", 2.0)):
            v = e.get(field)
            if not v:
                continue
            text = " ".join(str(x) for x in v) if isinstance(v, list) else str(v)
            rubric.append({"criterion": field, "concepts": self.c(text, 4 if field == "acceptance" else 3),
                           "weight": weight})
            extra.append("%s: %s" % (field.capitalize(), "; ".join(str(x) for x in v) if isinstance(v, list) else v))
        body = ("Write the procedure '%s' as a numbered checklist for a technician who has never done it: the steps in "
                "order, what goes in, what comes out, and how to know that it was done right." % e["subject"])
        ref = "\n".join(["%d. %s" % (k + 1, s) for k, s in enumerate(steps)] + extra)
        out.append(self.mk("process.judge", e, "Write the procedure: %s" % e["subject"], body,
                           {"type": "judge", "rubric": rubric, "reference": ref}, {"answer": ref},
                           "synthesis", 4, verification="judge", rubric=rubric))
        return out

    # -- component
    def component_forms(self, e, scale):
        out = []
        body = "What is the function of the %s in an EUV lithography machine?" % e["subject"]
        out.append(self.mk("component.function", e, "Function of the %s" % e["subject"], body,
                           S.keys({"answer": S.text(self.c(e.get("function", e["statement"]), 4), min_words=4)}),
                           {"answer": e.get("function", e["statement"])}, "recall", 2))
        body = "To which subsystem of an EUV lithography machine does the %s belong?  Choose from: %s." % (
            e["subject"], ", ".join(taxonomy.SUBSYSTEMS))
        out.append(self.mk("component.subsystem", e, "Subsystem of the %s" % e["subject"], body,
                           S.keys({"subsystem": S.exact(e["subsystem"])}), {"subsystem": e["subsystem"]}, "recall", 1))
        for field in ("interfaces", "materials"):
            vals = [str(x) for x in (e.get(field) or [])]
            if vals:
                body = "What are the %s of the %s?  List them." % (field, e["subject"])
                out.append(self.mk("component." + field, e, "%s of the %s" % (field.capitalize(), e["subject"]), body,
                                   S.keys({"items": S.set_key(vals)}), {"items": vals}, "recall", 2))
        fms = [str(x) for x in (e.get("failure_modes") or []) if str(x) in self.by_id]
        if fms:
            body = ("Which failure modes of the knowledge base are recorded for the %s?  Give their ids (for example "
                    "FM-001)." % e["subject"])
            out.append(self.mk("component.failures", e, "Failure modes of the %s" % e["subject"], body,
                               S.keys({"ids": S.set_key(fms)}), {"ids": fms}, "recall", 2))
        pool = self.by_kind.get("component", [])

        def sig(o):
            return set(S.normalise_tokens(o.get("function", "")))
        others = [o for o in self.others(e, pool, 6, key=sig)
                  if len(sig(o) & sig(e)) <= 0.5 * max(1, len(sig(e)))][:3]
        if len(others) >= 3:
            tid = "euv.component.choice.%s" % e["id"]
            opts, letter = self.options(tid, e["subject"], [o["subject"] for o in others])
            body = ("Which component has the following function?\n\n> %s\n\n" % e.get("function", e["statement"])
                    + "\n".join("- %s. %s" % (k, v) for k, v in sorted(opts.items())))
            out.append(self.mk("component.choice", e, "Which component does this?", body,
                               S.keys({"choice": S.choice(letter, opts)}), {"choice": letter}, "comprehension", 2,
                               evidence=self.ev(e, *others)))
        vals = [str(x) for x in (e.get("interfaces") or [])]
        mats = [str(x) for x in (e.get("materials") or [])]
        rubric = [{"criterion": "states what the component does",
                   "concepts": self.c(e.get("function", e["statement"]), 4), "weight": 2.0}]
        if vals:
            rubric.append({"criterion": "names what it interfaces with",
                           "concepts": self.c("; ".join(vals), 4), "weight": 1.0})
        if mats:
            rubric.append({"criterion": "names what it is made of",
                           "concepts": self.c("; ".join(mats), 4), "weight": 1.0})
        ref = "function: %s\ninterfaces: %s\nmaterials: %s" % (e.get("function", e["statement"]),
                                                             "; ".join(vals) or "not stated",
                                                             "; ".join(mats) or "not stated")
        body = ("Describe the %s of an EUV lithography machine: what it does, what it interfaces with and what it "
                "is made of.  Do not add anything that the knowledge base does not state." % e["subject"])
        out.append(self.mk("component.judge", e, "Describe: %s" % e["subject"], body,
                           {"type": "judge", "rubric": rubric, "reference": ref}, {"answer": ref}, "synthesis", 3,
                           verification="judge", rubric=rubric))
        return out

    # -- requirement
    def requirement_forms(self, e, scale):
        out = self._value_forms(e, "requirement", scale)
        if num_span(e):
            out.append(self._restate(e, "requirement"))
        out.extend(self.object_forms(e, "requirement.objects"))
        pool = self.by_kind.get("requirement", [])
        others = self.others(e, pool, 3)
        if len(others) >= 3:
            tid = "euv.requirement.statement.%s" % e["id"]
            opts, letter = self.options(tid, e["statement"], [o["statement"] for o in others])
            body = ("Which of the following is a requirement or published figure concerning %s?\n\n" % e["subject"]
                    + "\n".join("- %s. %s" % (k, v) for k, v in sorted(opts.items())))
            out.append(self.mk("requirement.statement", e, "Which statement about %s?" % e["subject"], body,
                               S.keys({"choice": S.choice(letter, opts)}), {"choice": letter}, "comprehension", 3,
                               evidence=self.ev(e, *others)))
        return out

    def requirement_compare(self):
        out = []
        # only positive figures take part, as in the ratio form: whether two figures are told apart
        # is decided by their ratio, and a figure of zero or less (a limit in dB below zero) has none
        rows = [e for e in self.by_kind.get("requirement", ())
                if num_span(e) and e.get("units", "1") not in ("1", "") and all(x > 0 for x in num_span(e))]
        ordered_rows = sorted(rows, key=lambda e: e["id"])
        for i, a in enumerate(ordered_rows):
            for b in ordered_rows[i + 1:]:
                if a["units"] != b["units"] or a.get("subject") == b.get("subject"):
                    continue
                va, vb = 0.5 * sum(num_span(a)), 0.5 * sum(num_span(b))
                if abs(math.log10(va / vb)) < 0.08:
                    continue
                tight, loose = (a, b) if va < vb else (b, a)
                opts = {"A": tight["statement"], "B": loose["statement"]}
                body = ("Which of the two figures is the tighter one (the smaller value)?\n\n- A. %s\n- B. %s"
                        % (opts["A"], opts["B"]))
                rec = self.mk("requirement.compare", tight, "Tighter of two figures in %s" % a["units"], body,
                              S.keys({"choice": S.choice("A", opts)}), {"choice": "A"}, "analysis", 3,
                              evidence=self.ev(a, b), tags=["cross"])
                rec.id = "euv.requirement.compare.%s.%s" % (a["id"], b["id"])
                out.append(rec)
        return out

    # -- failure mode
    def failure_forms(self, e, scale):
        out = []
        objs = [str(o) for o in (e.get("objects") or [])]
        if objs:
            body = ("Which part of the machine does the following concern?  Give the object name or names as they "
                    "appear in the uncertainty register of the model.\n\n> %s" % e["statement"])
            out.append(self.mk("failure.object", e, "Affected part: %s" % e["subject"], body,
                               S.keys({"objects": S.set_key(objs)}), {"objects": objs}, "recall", 2))
        pool = self.by_kind.get("failure_mode", [])
        others = self.others(e, pool, 3)
        if len(others) >= 3:
            tid = "euv.failure.choice.%s" % e["id"]
            opts, letter = self.options(tid, e["statement"], [o["statement"] for o in others])
            body = ("Which of the following describes a failure mode or degradation of %s?\n\n" % e["subject"]
                    + "\n".join("- %s. %s" % (k, v) for k, v in sorted(opts.items())))
            out.append(self.mk("failure.choice", e, "Which failure mode of %s?" % e["subject"], body,
                               S.keys({"choice": S.choice(letter, opts)}), {"choice": letter}, "comprehension", 3,
                               evidence=self.ev(e, *others)))
        for field, q in (("cause", "What causes it?"), ("symptom", "How does it show?"),
                         ("detection", "How is it detected?"), ("mitigation", "What limits or repairs it?")):
            v = e.get(field)
            if not v:
                continue
            body = "Failure mode: %s - %s\n\n%s" % (e["subject"], e["statement"], q)
            out.append(self.mk("failure." + field, e, "%s of a failure mode" % field.capitalize(), body,
                               S.keys({"answer": S.text(self.c(str(v), 4), min_words=3)}), {"answer": str(v)},
                               "comprehension", 3))
        if e.get("symptom") and e.get("detection"):
            cause = str(e.get("cause") or e["statement"])
            detection = str(e["detection"])
            mitigation = str(e.get("mitigation") or e["statement"])
            rubric = [{"criterion": "names the cause", "concepts": self.c(cause, 4), "weight": 2.0},
                      {"criterion": "says how to detect it", "concepts": self.c(detection, 4), "weight": 1.5},
                      {"criterion": "says what limits or repairs it", "concepts": self.c(mitigation, 4), "weight": 1.5}]
            body = ("A machine shows the following: %s\n\nWhat is the likely cause, how would you confirm it, and what "
                    "limits or repairs it?" % e["symptom"])
            ref = "cause: %s\ndetection: %s\nmitigation: %s" % (cause, detection, mitigation)
            out.append(self.mk("failure.judge", e, "Diagnose: %s" % e["subject"], body,
                               {"type": "judge", "rubric": rubric, "reference": ref}, {"answer": ref}, "synthesis", 4,
                               verification="judge", rubric=rubric))
        return out

    # -- simulation to reality
    def sim_forms(self, e, scale):
        out = []
        body = ("The workspace model of an EUV scanner has a limitation concerning %s.  What does the model leave out, "
                "and what is the consequence?" % e["subject"])
        out.append(self.mk("sim.limitation", e, "What the model leaves out: %s" % e["subject"], body,
                           S.keys({"answer": S.text(self.c(e["statement"], 5), min_words=6)}),
                           {"answer": e["statement"]}, "comprehension", 3))
        if e.get("note"):
            body = "What follows from this limitation of the workspace model?\n\n> %s" % e["statement"]
            out.append(self.mk("sim.consequence", e, "Consequence of a model limitation: %s" % e["subject"], body,
                               S.keys({"answer": S.text(self.c(e["note"], 4), min_words=5)}), {"answer": e["note"]},
                               "analysis", 3))
        used = [str(u) for u in (e.get("used_by") or []) if u != "none"]
        if used:
            body = ("Which part of the workspace uses the entry below?  Name the budget, the training environment or "
                    "the check.\n\n> %s" % e["statement"])
            out.append(self.mk("sim.used_by", e, "Where a model limitation matters: %s" % e["subject"], body,
                               S.keys({"used_by": S.set_key(used)}), {"used_by": used}, "recall", 2))
        out.extend(self.object_forms(e, "sim.objects"))
        pool = self.by_kind.get("sim_to_real", [])
        others = self.others(e, pool, 3)
        if len(others) >= 3:
            tid = "euv.sim.choice.%s" % e["id"]
            opts, letter = self.options(tid, e["statement"], [o["statement"] for o in others])
            body = ("Which of the following is a limitation of the workspace model concerning %s?\n\n" % e["subject"]
                    + "\n".join("- %s. %s" % (k, v) for k, v in sorted(opts.items())))
            out.append(self.mk("sim.choice", e, "Which model limitation of %s?" % e["subject"], body,
                               S.keys({"choice": S.choice(letter, opts)}), {"choice": letter}, "comprehension", 3,
                               evidence=self.ev(e, *others)))
        return out

    # -- design rule
    def rule_forms(self, e, scale):
        out = []
        body = "State the design rule for %s in an EUV illuminator, and say what it implies." % e["subject"]
        out.append(self.mk("rule.statement", e, "Design rule: %s" % e["subject"], body,
                           S.keys({"answer": S.text(self.c(e["statement"], 5), min_words=6)}),
                           {"answer": e["statement"]}, "comprehension", 3))
        if e.get("check"):
            body = ("The design rule below is checked numerically somewhere in the workspace.  Which check, and what "
                    "does it confirm?\n\n> %s" % e["statement"])
            out.append(self.mk("rule.check", e, "Where a design rule is checked: %s" % e["subject"], body,
                               S.keys({"answer": S.text(self.c(e["check"], 3), min_words=3)}), {"answer": e["check"]},
                               "recall", 3))
        out.extend(self.object_forms(e, "rule.objects"))
        pool = self.by_kind.get("design_rule", [])
        others = self.others(e, pool, 3)
        if len(others) >= 3:
            tid = "euv.rule.choice.%s" % e["id"]
            opts, letter = self.options(tid, e["statement"], [o["statement"] for o in others])
            body = ("Which design rule explains the following observation?\n\n> %s\n\n" % e["subject"]
                    + "\n".join("- %s. %s" % (k, v) for k, v in sorted(opts.items())))
            out.append(self.mk("rule.choice", e, "Which rule explains this?", body,
                               S.keys({"choice": S.choice(letter, opts)}), {"choice": letter}, "analysis", 4,
                               evidence=self.ev(e, *others)))
        return out

    # -- model fault
    def fault_forms(self, e, scale):
        from euvds.gym import plant as PL
        out = []
        classes = [str(c) for c in (e.get("classes") or []) if str(c) in PL.CLASS]
        if classes:
            body = ("The training environment has fault classes for '%s'.  Which classes are they?  Give the class ids "
                    "(for example IL3_TILT)." % e["subject"])
            out.append(self.mk("fault.classes", e, "Fault classes of: %s" % e["subject"], body,
                               S.keys({"classes": S.set_key(classes)}), {"classes": classes}, "recall", 2))
        for n, cid in enumerate(classes, 1):
            cls = PL.CLASS[cid]
            body = ("The fault class %s of the training environment moves %s.  Over what range of magnitudes does the "
                    "class draw it?  Give the lower and the upper bound in %s." % (cid, cls.param or cls.channel, cls.units))
            ans = S.keys({"lo": S.number(cls.lo, 0.01), "hi": S.number(cls.hi, 0.01)})
            out.append(self.mk("fault.range", e, "Magnitude range of %s" % cid, body, ans, {"lo": cls.lo, "hi": cls.hi},
                               "recall", 2, variant=n, book="open"))
            body = ("Which repair does the model apply when the fault class %s is diagnosed: actuate, recalibrate, "
                    "reset or replace?" % cid)
            out.append(self.mk("fault.repair", e, "Repair of %s" % cid, body,
                               S.keys({"repair": S.exact(cls.repair)}), {"repair": cls.repair}, "recall", 2,
                               variant=100 + n, book="open"))
        if e.get("evidence"):
            body = ("How well is the magnitude of the fault '%s' evidenced: measured, vendor, inferred or assumed?"
                    % e["subject"])
            out.append(self.mk("fault.evidence", e, "Evidence for a fault magnitude: %s" % e["subject"], body,
                               S.keys({"evidence": S.exact(e["evidence"])}), {"evidence": e["evidence"]}, "recall", 2))
        rel = [str(r) for r in (e.get("related") or [])]
        if rel:
            body = "Which other entries of the knowledge base does the fault '%s' relate to?  Give their ids." % e["subject"]
            out.append(self.mk("fault.related", e, "Related entries of: %s" % e["subject"], body,
                               S.keys({"ids": S.set_key(rel)}), {"ids": rel}, "recall", 2))
        return out
