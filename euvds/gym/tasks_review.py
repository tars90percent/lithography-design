"""Design review: find the planted defects in a budget document.

A document is one requirement of one budget: a header (limit, total, claim) and a table of
contributors (prior, sensitivity, contribution, share of variance, evidence, correlation,
requirement).  The numbers come from the budget files; the wording and the evidence are
synthetic.  Defects are planted and the agent flags (row, type) pairs:

PRIOR_UNIT    the prior is given in a unit of the wrong dimension
SENSITIVITY   the share of variance does not follow from the contribution
DUPLICATE     the same contributor is listed twice (shares and total are recomputed, so the
              only thing wrong is the double count)
LIMIT         the limit in the header is not the limit of the requirement it cites
CLAIM         the stated total is not the root-sum-square of the table, or the closure
              statement contradicts the stated numbers
CALIBRATION   the text claims evidence the row does not have
CORRELATION   a row declares a correlation although the budget assumes independence
LINK          the row cites a requirement that is not in the document

reward = (hits - false alarms) / number of planted defects; a hit on the right row with the
wrong type counts a half; clipped to [-1, 1].

component level: one document (overlay or focus), 6 to 8 rows, one defect.
machine level:   three documents (optical path, overlay, focus), one defect in each.
"""
import math

import numpy as np

from euvds.budgets import error_budget as EB

DEFECTS = ("PRIOR_UNIT", "SENSITIVITY", "DUPLICATE", "LIMIT", "CLAIM", "CALIBRATION", "CORRELATION", "LINK")
HEADER_DEFECTS = ("LIMIT", "CLAIM")
EVIDENCE = ("measured", "vendor", "inferred", "assumed")
UNITS = dict(EB.UNITS, ppm=1e6)
DIM = {"m": "length", "mm": "length", "um": "length", "nm": "length", "rad": "angle", "mrad": "angle",
       "urad": "angle", "deg": "angle", "frac": "fraction", "%": "fraction", "ppm": "fraction",
       "sr": "solid angle", "": "none"}
OTHER_UNIT = {"length": ("urad", "ppm"), "angle": ("nm", "ppm"), "fraction": ("nm", "urad")}
INPUT_UNIT = {"m": "nm", "rad": "urad", "frac": "ppm"}
N_FEATURES = 14
SOURCES = {}


def _sig(x):
    return float("%.3g" % x)


def to_units(v, u, t):
    return v * UNITS[u] / UNITS[t]


def evidence_word(text):
    return text.rsplit(" ", 1)[-1]


def _source(name, metric):
    key = (name, metric)
    if key not in SOURCES:
        b = EB.load_budget(name)
        b._nominal = b.nominal_values()
        S = b.sensitivities([metric])
        req = next(r for r in b.requirements if r.metric == metric)
        meta = b.metrics[metric]
        terms = sorted(((c, S[metric].get(c.param, 0.0), S[metric].get(c.param, 0.0) * c.effective().sigma())
                        for c in b.contributors), key=lambda t: -abs(t[2]))
        SOURCES[key] = (req, meta.get("display", meta.get("units", "")), meta.get("factor", 1), terms)
    return SOURCES[key]


def make_document(name, metric, n_rows, rng):
    req, disp, factor, terms = _source(name, metric)
    k = UNITS[disp]
    keep, rest = terms[:n_rows - 1], terms[n_rows - 1:]
    rows = []
    for c, s, t in keep:
        iu = INPUT_UNIT.get(c.units, c.units)
        ev = EVIDENCE[int(rng.choice(4, p=(0.3, 0.2, 0.2, 0.3)))]
        rows.append({"id": c.id, "kind": c.kind, "quantity": DIM.get(c.units, "none"),
                     "description": "%s (%s)" % (c.id, c.kind),
                     "sigma": _sig(c.effective().sigma() * UNITS[iu]), "sigma_units": iu,
                     "sensitivity": _sig(s * k / UNITS[iu]), "sens_units": "%s/%s" % (disp, iu),
                     "contribution": _sig(t * k), "share": 0.0, "evidence": ev,
                     "claim": "%s; prior %s" % (c.id, ev),
                     "correlation": {"with": None, "rho": 0.0}, "requirement": req.id})
    tail = float(np.sqrt(sum(t * t for _, _, t in rest))) * k
    rows.append({"id": "REST", "kind": "aggregate", "quantity": "none",
                 "description": "%d smaller contributors, root-sum-square" % len(rest),
                 "sigma": None, "sigma_units": "", "sensitivity": None, "sens_units": "",
                 "contribution": _sig(tail), "share": 0.0, "evidence": "assumed",
                 "claim": "smaller contributors; prior assumed",
                 "correlation": {"with": None, "rho": 0.0}, "requirement": req.id})
    doc = {"budget": name, "metric": metric, "display_units": disp, "factor": factor,
           "requirements": [{"id": req.id, "stat": req.stat, "limit": _sig(req.limit * k), "units": disp,
                             "text": req.note}],
           "header": {"limit": _sig(req.limit * k), "limit_units": disp, "total": 0.0, "total_units": disp,
                      "claim": "", "assumption": "independent"},
           "rows": rows}
    _recompute(doc)
    return doc


def _recompute(doc):
    """Shares and total from the contributions; the claim word from the stated numbers."""
    var = sum(r["contribution"] ** 2 for r in doc["rows"])
    for r in doc["rows"]:
        r["share"] = round(r["contribution"] ** 2 / var, 5)
    h = doc["header"]
    h["total"] = _sig(var ** 0.5)
    h["claim"] = "closes" if h["total"] <= to_units(h["limit"], h["limit_units"], doc["display_units"]) else "does not close"


def check_document(doc):
    """The rule-based review: every (row, type) that a careful reviewer should flag."""
    flags = []
    req = doc["requirements"][0]
    h = doc["header"]
    rows = doc["rows"]
    var = sum(r["contribution"] ** 2 for r in rows)
    lim = to_units(h["limit"], h["limit_units"], req["units"])
    if abs(lim - req["limit"]) > 0.01 * req["limit"]:
        flags.append((0, "LIMIT"))
    if abs(h["total"] - var ** 0.5) > 0.01 * var ** 0.5 or (h["claim"] == "closes") != (h["total"] <= lim):
        flags.append((0, "CLAIM"))
    ids, reqs = set(), {q["id"] for q in doc["requirements"]}
    for i, r in enumerate(rows, start=1):
        if DIM.get(r["sigma_units"]) != r["quantity"]:
            flags.append((i, "PRIOR_UNIT"))
        share = r["contribution"] ** 2 / var
        if abs(share - r["share"]) > 0.02 * share + 5e-5:
            flags.append((i, "SENSITIVITY"))
        if r["id"] in ids:
            flags.append((i, "DUPLICATE"))
        ids.add(r["id"])
        if evidence_word(r["claim"]) != r["evidence"]:
            flags.append((i, "CALIBRATION"))
        if r["correlation"]["rho"] != 0.0 and h["assumption"] == "independent":
            flags.append((i, "CORRELATION"))
        if r["requirement"] not in reqs:
            flags.append((i, "LINK"))
    return flags


def plant(doc, kind, rng):
    """Plant one defect; returns (row, kind).  Row 0 is the header."""
    rows, h, req = doc["rows"], doc["header"], doc["requirements"][0]
    if kind == "LIMIT":
        if rng.random() < 0.5:
            h["limit"] = _sig(h["limit"] * float(rng.choice((1.5, 2.0, 0.5, 0.67))))
        else:
            h["limit_units"] = {"nm": "um", "um": "nm", "urad": "mrad"}[h["limit_units"]]
        h["claim"] = ("closes" if h["total"] <= to_units(h["limit"], h["limit_units"], req["units"])
                      else "does not close")
        return (0, kind)
    if kind == "CLAIM":
        h["total"] = _sig(h["total"] * float(rng.choice((0.6, 0.75, 0.85, 1.2, 1.4))))
        h["claim"] = "closes" if h["total"] <= h["limit"] else "does not close"
        return (0, kind)
    pool = [i for i, r in enumerate(rows) if r["id"] != "REST" or kind not in ("PRIOR_UNIT", "SENSITIVITY")]
    i = pool[int(rng.integers(len(pool)))]
    r = rows[i]
    if kind == "PRIOR_UNIT":
        r["sigma_units"] = OTHER_UNIT[r["quantity"]][int(rng.integers(2))]
    elif kind == "SENSITIVITY":
        r["share"] = round(r["share"] * float(rng.choice((0.4, 0.6, 1.6, 2.5))), 5)
    elif kind == "DUPLICATE":
        rows.insert(i + 1, dict(r, correlation={"with": None, "rho": 0.0}))
        _recompute(doc)
        return (i + 2, kind)
    elif kind == "CALIBRATION":
        other = "measured" if r["evidence"] != "measured" else "vendor"
        r["claim"] = "%s; prior %s" % (r["id"], other)
    elif kind == "CORRELATION":
        others = [q["id"] for q in rows if q["id"] != r["id"]]
        r["correlation"] = {"with": others[int(rng.integers(len(others)))],
                            "rho": float(rng.choice((0.3, 0.5, 0.8, -0.6)))}
    elif kind == "LINK":
        r["requirement"] = req["id"][:-1] + ("X" if req["id"][-1] != "X" else "Y")
    return (i + 1, kind)


SQUASH = 0.05       # a deviation of 5 % or more in a ratio counts as a full signal


def _squash(x):
    return math.tanh(x / SQUASH)


def row_features(doc):
    """One feature vector per row (the header first) for the review learner: how far the
    stated numbers are from what follows from the table, which consistency checks hold, and
    whether the row's id has appeared before.  The deviations are squashed, so a clean row is
    near 0 and a defective one near 1."""
    req = doc["requirements"][0]
    h, rows = doc["header"], doc["rows"]
    var = sum(r["contribution"] ** 2 for r in rows)
    rss = var ** 0.5
    lim = to_units(h["limit"], h["limit_units"], req["units"])
    out = [np.array([1.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0,
                     _squash(abs(math.log10(max(lim / req["limit"], 1e-6)))),
                     _squash(abs(math.log10(max(h["total"] / rss, 1e-6)))),
                     float((h["claim"] == "closes") == (h["total"] <= lim)),
                     float(h["limit_units"] == req["units"])])]
    seen = set()
    for r in rows:
        share = r["contribution"] ** 2 / var
        lr = math.log10(max(r["share"] / max(share, 1e-12), 1e-6))
        out.append(np.array([1.0, 0.0, _squash(lr), _squash(abs(lr)), share, float(r["id"] in seen),
                             float(DIM.get(r["sigma_units"]) == r["quantity"]),
                             float(evidence_word(r["claim"]) == r["evidence"]),
                             abs(r["correlation"]["rho"]), float(r["requirement"] == req["id"]),
                             0.0, 0.0, 0.0, 0.0]))
        seen.add(r["id"])
    return np.array(out)


def score(defects, flags):
    """(hits - false alarms) / planted; half a hit for the right row with the wrong type."""
    flagged = set((d, r, t) for d, r, t in flags)
    rows_flagged = set((d, r) for d, r, t in flags)
    planted_rows = set((d, r) for d, r, t in defects)
    hit = 0.0
    for d, r, t in defects:
        if (d, r, t) in flagged:
            hit += 1.0
        elif (d, r) in rows_flagged:
            hit += 0.5
    bad = sum(1 for d, r, t in flags if (d, r) not in planted_rows)
    return float(np.clip((hit - bad) / max(len(defects), 1), -1.0, 1.0))


class ReviewTask:
    def __init__(self, level="component"):
        if level not in ("component", "machine"):
            raise ValueError("level must be component or machine")
        self.level = level

    def reset(self, seed):
        self.seed = int(seed)
        rng = np.random.default_rng(self.seed)
        if self.level == "component":
            name, metric = (("overlay", "overlay"), ("focus", "focus"))[int(rng.integers(2))]
            specs = [(name, metric, int(rng.integers(6, 9)))]
        else:
            specs = [("optical_path", ("spot_rel", "beam_angle_to_pob")[int(rng.integers(2))], int(rng.integers(8, 11))),
                     ("overlay", "overlay", int(rng.integers(8, 11))),
                     ("focus", "focus", int(rng.integers(8, 11)))]
        self.docs, self.defects = [], []
        for d, (name, metric, n) in enumerate(specs):
            for _ in range(50):                      # a document whose only defects are the planted ones
                doc = make_document(name, metric, n, rng)
                if check_document(doc):
                    continue
                kind = DEFECTS[int(rng.integers(len(DEFECTS)))]
                defect = plant(doc, kind, rng)
                if check_document(doc) == [defect]:
                    break
            else:
                raise RuntimeError("could not build a clean document with one defect")
            self.docs.append(doc)
            self.defects.append((d,) + defect)
        return self.docs

    def step(self, flags):
        flags = [(int(d), int(r), str(t)) for d, r, t in flags]
        reward = score(self.defects, flags)
        return reward, True, {"defects": list(self.defects), "flags": flags}


def text(doc):
    """The document as a reviewer would read it."""
    req, h = doc["requirements"][0], doc["header"]
    L = ["%s / %s   requirement %s: %s %s %s" % (doc["budget"], doc["metric"], req["id"], req["stat"], req["limit"], req["units"]),
         "header: limit %g %s, total %g %s, %s, contributors %s" % (
             h["limit"], h["limit_units"], h["total"], h["total_units"], h["claim"], h["assumption"]),
         "  %-18s %-9s %-10s %-12s %-12s %-8s %-9s %-22s %s" % ("id", "quantity", "sigma", "sens.", "contrib.",
                                                                 "share", "evidence", "correlation", "requirement")]
    for r in doc["rows"]:
        L.append("  %-18s %-9s %-10s %-12s %-12s %-8.5f %-9s %-22s %s" % (
            r["id"], r["quantity"], "-" if r["sigma"] is None else "%g %s" % (r["sigma"], r["sigma_units"]),
            "-" if r["sensitivity"] is None else "%g %s" % (r["sensitivity"], r["sens_units"]),
            "%g %s" % (r["contribution"], doc["display_units"]), r["share"], r["evidence"],
            "rho %+.1f with %s" % (r["correlation"]["rho"], r["correlation"]["with"]) if r["correlation"]["rho"] else "0",
            r["requirement"]))
    return "\n".join(L)


def run_episode(task, agent, seed):
    docs = task.reset(seed)
    agent.bind(task)
    flags = agent.act_review(docs)
    reward, done, info = task.step(flags)
    agent.observe(docs, flags, reward, info)
    return reward, info
