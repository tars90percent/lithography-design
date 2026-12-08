"""Engine tasks: the workspace's own models, with the answer recomputed by the grader.

Every task here is open book: the agent environment holds the project at /opt/euvds, and the
question is a calculation or an interpretation that the project's code answers exactly.  The
record carries the case, not the answer; tests/expected.json carries the same case and the
grader runs the engine, so a change of the model changes the expected answer with it.
"""
import math
import random

from euvds.tasks import schema as S

BUDGETS = ("optical_path", "overlay", "focus")
BUDGET_SUBSYSTEM = {"optical_path": "illuminator", "overlay": "metrology", "focus": "metrology"}
PROJECT = "/opt/euvds"
INTRO = "The project is installed at %s (package euvds); its modules are importable from there.\n\n" % PROJECT
SENSOR_TEXT = {
    "spot": "position of the spot along the reticle", "angle": "beam angle to the projection optics axis",
    "dose": "accepted source solid angle", "ifx": "intermediate focus position, along the beam",
    "ifz": "intermediate focus position, across the beam", "src": "collector solid angle",
    "ret": "incidence angle on the reticle",
}
REPORT = {"m": (1e6, "um"), "rad": (1e6, "urad"), "sr": (1.0, "sr")}
DEFECTS = (
    ("LIMIT", "the limit in the header differs from the limit of the requirement"),
    ("CLAIM", "the total in the header does not follow from the contributions, or the claim word "
              "(closes / does not close) contradicts the total and the limit"),
    ("PRIOR_UNIT", "the unit of the prior does not match the dimension of the quantity"),
    ("SENSITIVITY", "the stated share does not follow from the contribution and the total"),
    ("DUPLICATE", "a contributor id appears twice"),
    ("CALIBRATION", "the evidence word in the claim differs from the evidence column"),
    ("CORRELATION", "a row states a correlation although the header assumes independent contributors"),
    ("LINK", "a row refers to a requirement that the document does not list"),
)
STATS = (
    ("rms", "the root-mean-square deviation from the nominal value (one sigma)"),
    ("3sigma", "three times the root-mean-square deviation from the nominal value"),
    ("p95", "the 95th percentile of the absolute deviation from the nominal value"),
    ("mean", "the mean value"),
)


def _rec(tid, form, title, body, answer, engine, subsystem, lifecycle, depth, difficulty, tags=(), extra=()):
    return S.TaskRecord(id=tid, title=title, form=form, instruction=S.instruction(title, INTRO + body, answer, extra),
                        oracle={"recipe": "engine"}, answer=answer, verification="engine", book="open",
                        subsystem=subsystem, lifecycle=list(lifecycle), depth=depth, difficulty=difficulty,
                        evidence={"verification": "inference", "confidence": "high", "entries": [], "sources": [],
                                  "engine": engine["kind"], "basis": "computed by the workspace code"},
                        engine=engine, tags=list(tags), time_limit_s=900)


class Engine(object):
    """The engine tasks of one build."""

    def __init__(self):
        from euvds.budgets import error_budget as EB
        from euvds.gym import plant as PL
        self.EB, self.PL = EB, PL
        self.budgets = {name: EB.load_budget(name) for name in BUDGETS}
        self._rows = {}

    def rows(self, name, metric):
        key = (name, metric)
        if key not in self._rows:
            b = self.budgets[name]
            L = b.linear(b.sensitivities([metric]), b.nominal_values()).get(metric) or {"rows": []}
            self._rows[key] = sorted(L["rows"], key=lambda r: (-abs(r[2]), r[0].id))
        return self._rows[key]

    # -- budgets
    def budget_metric(self, scale):
        out = []
        seeds = (7, 11)
        for name in BUDGETS:
            b = self.budgets[name]
            for m in b.needed_metrics():
                meta = b.metrics[m]
                units = meta.get("units", "")
                top = [r[0].id for r in self.rows(name, m)][:max(3, int(round(len(b.contributors) * min(1.0, scale))))]
                variants = [(None, None)] + [(cid, k) for cid in top for k in (0.5, 2.0)]
                for stat, what in STATS:
                    for cid, k in variants:
                        for seed in seeds:
                            if cid is None:
                                change = "with every contributor at its nominal prior"
                                tag = "base"
                            else:
                                change = ("with the prior width of contributor `%s` scaled by %s (its mean is "
                                          "unchanged) and every other contributor unchanged" % (cid, k))
                                tag = "%s_x%s" % (cid, k)
                            body = ("The error-budget engine is euvds.budgets.error_budget.  Budget `%s` has %d "
                                    "contributors.  Run it with %d Monte Carlo samples and seed %d, %s.  What is %s "
                                    "of the metric `%s` (%s)?  Report it in %s."
                                    % (name, len(b.contributors), 10000, seed, change, what, m,
                                       meta.get("label", m), units or "the units of the metric"))
                            case = {"budget": name, "metric": m, "stat": stat, "seed": seed, "n": 10000,
                                    "scale": {} if cid is None else {cid: k}, "rel_tol": 0.03}
                            tid = "euv.budget.metric.%s.%s.%s.%s.s%d" % (name, m, stat, tag, seed)
                            out.append(_rec(tid, "budget.metric", "Budget metric: %s of %s" % (stat, m), body,
                                            S.keys({"value": S.number(0.0, 0.03)}),
                                            {"kind": "budget.metric", "case": case}, BUDGET_SUBSYSTEM[name],
                                            ("design", "verification"), "application", 3, tags=("budget",)))
        return out

    def budget_close(self, scale):
        from euvds.tasks import grader as G
        out = []
        for name in BUDGETS:
            b = self.budgets[name]
            for req in b.requirements:
                meta = b.metrics[req.metric]
                for k in (0.5, 0.7, 0.9):
                    case = {"budget": name, "requirement": req.id, "k": k}
                    ans = G.ENGINES["budget.close"](case, None)["contributor"]["value"]
                    if ans == "none":
                        continue
                    body = ("The error-budget engine is euvds.budgets.error_budget.  Budget `%s` carries the "
                            "requirement %s: the first-order (linear) sigma of `%s` (%s) must not exceed %s %s.  If "
                            "the prior width of exactly one contributor is scaled by %s and everything else stays "
                            "the same, which contributor brings the first-order sigma to or below the limit and has "
                            "the largest share of the variance among those that do?  Give the contributor id, or "
                            "`none` if no single contributor does."
                            % (name, req.id, req.metric, meta.get("label", req.metric), S.fmt_number(req.limit),
                               meta.get("units", ""), k))
                    tid = "euv.budget.close.%s.%s.x%s" % (name, req.id, k)
                    out.append(_rec(tid, "budget.close", "Close a requirement with one contributor", body,
                                    S.keys({"contributor": S.exact("")}), {"kind": "budget.close", "case": case},
                                    BUDGET_SUBSYSTEM[name], ("design", "verification"), "analysis", 4,
                                    tags=("budget", "closure")))
        return out

    def budget_term(self, scale):
        """The signed first-order term of every contributor of every metric."""
        out = []
        for name in BUDGETS:
            b = self.budgets[name]
            for m in b.needed_metrics():
                meta = b.metrics[m]
                for r in self.rows(name, m):
                    cid, term = r[0].id, float(r[1])
                    if term == 0.0:
                        continue
                    body = ("The error-budget engine is euvds.budgets.error_budget.  In the first-order (linear) "
                            "breakdown of the metric `%s` (%s) of budget `%s`, with every contributor at its "
                            "nominal prior, what is the term of contributor `%s`, that is its sensitivity times "
                            "the sigma of its prior?  Report it with its sign, in %s."
                            % (m, meta.get("label", m), name, cid, meta.get("units", "") or "the units of the metric"))
                    tid = "euv.budget.term.%s.%s.%s" % (name, m, cid)
                    out.append(_rec(tid, "budget.term", "First-order term of %s" % cid, body,
                                    S.keys({"term": S.number(0.0, 0.01)}),
                                    {"kind": "budget.term", "case": {"budget": name, "metric": m, "contributor": cid}},
                                    BUDGET_SUBSYSTEM[name], ("design", "verification"), "application", 3,
                                    tags=("budget",)))
        return out

    def budget_sigma(self, scale):
        """The first-order sigma of every metric, at the nominal priors and with one contributor loosened or tightened."""
        out = []
        for name in BUDGETS:
            b = self.budgets[name]
            for m in b.needed_metrics():
                meta = b.metrics[m]
                variants = [(None, None)] + [(r[0].id, k) for r in self.rows(name, m) for k in (0.5, 2.0)]
                for cid, k in variants:
                    if cid is None:
                        change = "with every contributor at its nominal prior"
                        tag = "base"
                    else:
                        change = ("with the prior width of contributor `%s` scaled by %s (its mean is unchanged) "
                                  "and every other contributor unchanged" % (cid, k))
                        tag = "%s_x%s" % (cid, k)
                    body = ("The error-budget engine is euvds.budgets.error_budget.  What is the first-order "
                            "(linear) sigma of the metric `%s` (%s) of budget `%s`, %s?  Report it in %s."
                            % (m, meta.get("label", m), name, change, meta.get("units", "") or "the units of the metric"))
                    tid = "euv.budget.sigma.%s.%s.%s" % (name, m, tag)
                    case = {"budget": name, "metric": m, "scale": {} if cid is None else {cid: k}}
                    out.append(_rec(tid, "budget.sigma", "First-order sigma of %s" % m, body,
                                    S.keys({"sigma": S.number(0.0, 0.01)}), {"kind": "budget.sigma", "case": case},
                                    BUDGET_SUBSYSTEM[name], ("design", "verification"), "application", 3,
                                    tags=("budget",)))
        return out

    def budget_rank(self, scale):
        out = []
        for name in BUDGETS:
            b = self.budgets[name]
            for m in b.needed_metrics():
                meta = b.metrics[m]
                rows = self.rows(name, m)
                for rank in (1, 2, 3):
                    if len(rows) < rank:
                        continue
                    body = ("The error-budget engine is euvds.budgets.error_budget.  In the first-order (linear) "
                            "breakdown of the metric `%s` (%s) of budget `%s`, with every contributor at its "
                            "nominal prior, which contributor has the %s share of the variance?  Give the "
                            "contributor id." % (m, meta.get("label", m), name,
                                                 {1: "largest", 2: "second-largest", 3: "third-largest"}[rank]))
                    tid = "euv.budget.rank.%s.%s.r%d" % (name, m, rank)
                    out.append(_rec(tid, "budget.rank", "Largest contributor of %s" % m, body,
                                    S.keys({"contributor": S.exact("")}),
                                    {"kind": "budget.rank", "case": {"budget": name, "metric": m, "rank": rank}},
                                    BUDGET_SUBSYSTEM[name], ("design", "verification"), "analysis", 3,
                                    tags=("budget", "pareto")))
                for r in rows[:max(3, int(round(len(rows) * min(1.0, scale))))]:
                    cid = r[0].id
                    body = ("The error-budget engine is euvds.budgets.error_budget.  In the first-order (linear) "
                            "breakdown of the metric `%s` (%s) of budget `%s`, with the prior width of "
                            "contributor `%s` scaled by 2.0 and every other contributor unchanged, which "
                            "contributor has the largest share of the variance?  Give the contributor id."
                            % (m, meta.get("label", m), name, cid))
                    tid = "euv.budget.rank.%s.%s.top.%s_x2.0" % (name, m, cid)
                    out.append(_rec(tid, "budget.rank", "Largest contributor after loosening %s" % cid, body,
                                    S.keys({"contributor": S.exact("")}),
                                    {"kind": "budget.rank", "case": {"budget": name, "metric": m, "rank": 1,
                                                                      "scale": {cid: 2.0}}},
                                    BUDGET_SUBSYSTEM[name], ("design", "verification"), "analysis", 3,
                                    tags=("budget", "pareto")))
        return out

    def budget_share(self, scale):
        out = []
        for name in BUDGETS:
            b = self.budgets[name]
            for m in b.needed_metrics():
                meta = b.metrics[m]
                for r in self.rows(name, m):
                    cid, share = r[0].id, abs(r[2])
                    if share <= 0.0:
                        continue
                    body = ("The error-budget engine is euvds.budgets.error_budget.  In the first-order (linear) "
                            "breakdown of the metric `%s` (%s) of budget `%s`, with every contributor at its "
                            "nominal prior, what share of the variance does contributor `%s` have?  Report a "
                            "number between 0 and 1." % (m, meta.get("label", m), name, cid))
                    tid = "euv.budget.share.%s.%s.%s" % (name, m, cid)
                    out.append(_rec(tid, "budget.share", "Variance share of %s" % cid, body,
                                    S.keys({"share": S.number(0.0, 0.02)}),
                                    {"kind": "budget.share", "case": {"budget": name, "metric": m, "contributor": cid}},
                                    BUDGET_SUBSYSTEM[name], ("design", "verification"), "application", 3,
                                    tags=("budget", "pareto")))
        return out

    # -- plant
    def _magnitudes(self, cls, n, key):
        out = [cls.typical()]
        for k in range(1, n + 1):
            out.append(cls.sample(random.Random(S.seed_of(cls.id, key, k))))
        return out

    def plant_predict(self, scale):
        PL = self.PL
        out = []
        n = max(1, int(round(8 * scale)))
        for cls in PL.FAULT_CLASSES:
            for ch in PL.CHANNELS:
                if cls.kind == "sensor" and cls.channel != ch.name:
                    continue
                factor, units = REPORT[ch.units]
                for k, m in enumerate(self._magnitudes(cls, n, ch.name)):
                    if cls.kind == "sensor":
                        what = ("The sensor `%s` (%s) has a calibration error of %s %s.  By how much does its "
                                "reading change relative to the nominal layout?  Report the change in %s."
                                % (ch.name, SENSOR_TEXT.get(ch.name, ch.name), S.fmt_number(m), cls.units, units))
                    else:
                        what = ("One fault is present: class `%s`, that is `%s` is offset by %s %s from its "
                                "nominal value.  Every other parameter is nominal and the sensors are noise-free.  "
                                "By how much does the sensor `%s` (%s) change relative to the nominal layout?  "
                                "Report the change in %s, with its sign."
                                % (cls.id, cls.param, S.fmt_number(m), cls.units, ch.name,
                                   SENSOR_TEXT.get(ch.name, "beam landing position on a mirror"), units))
                    body = ("The illuminator optical-path model and its twelve sensors are in euvds.gym.plant.  "
                            + what)
                    tid = "euv.plant.predict.%s.%s.v%d" % (cls.id, ch.name, k)
                    case = {"fault": cls.id, "magnitude": m, "channel": ch.name, "scale": factor, "rel_tol": 0.02,
                            "abs_tol": 1e-9}
                    out.append(_rec(tid, "plant.predict", "Sensor response to %s" % cls.id, body,
                                    S.keys({"value": S.number(0.0, 0.02)}), {"kind": "plant.predict", "case": case},
                                    "illuminator", ("design", "verification"), "application", 3, tags=("plant",)))
        return out

    def plant_channels(self, scale):
        PL = self.PL
        out = []
        n = max(1, int(round(5 * scale)))
        for cls in PL.FAULT_CLASSES:
            for k, m in enumerate(self._magnitudes(cls, n, "channels")):
                for thr in (1.0, 3.0):
                    body = ("The illuminator optical-path model and its twelve sensors are in euvds.gym.plant.  One "
                            "fault is present: class `%s` (%s of %s) with a magnitude of %s %s; every other "
                            "parameter is nominal and the sensors are noise-free.  Which of the twelve sensors change "
                            "by more than %s times the noise of a difference reading (the sensor noise times the "
                            "square root of two)?  Give the sensor names."
                            % (cls.id, cls.kind, cls.element, S.fmt_number(m), cls.units, thr))
                    tid = "euv.plant.channels.%s.t%s.v%d" % (cls.id, str(thr).replace(".", "_"), k)
                    case = {"fault": cls.id, "magnitude": m, "threshold": thr}
                    out.append(_rec(tid, "plant.channels", "Sensors that show %s" % cls.id, body,
                                    S.keys({"channels": S.set_key([])}), {"kind": "plant.channels", "case": case},
                                    "illuminator", ("design", "verification"), "analysis", 3, tags=("plant",)))
        return out

    def plant_separability(self, scale):
        PL = self.PL
        out = []
        ids = [c.id for c in PL.FAULT_CLASSES]
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                for typical in (False, True):
                    body = ("The fault classes and their sensor signatures are in euvds.gym.plant, the separability "
                            "matrix in euvds.gym.analysis.  d[A, B] is the distance, in noise sigmas of a difference "
                            "reading, between the signature of class A at its %s magnitude and the best fit by class "
                            "B (the magnitude of B is free).  What is the smaller of d[`%s`, `%s`] and "
                            "d[`%s`, `%s`]?" % ("typical" if typical else "smallest", a, b, b, a))
                    tid = "euv.plant.separability.%s.%s.%s" % (a, b, "typical" if typical else "min")
                    case = {"a": a, "b": b, "typical": typical}
                    out.append(_rec(tid, "plant.separability", "Separability of %s and %s" % (a, b), body,
                                    S.keys({"sigma": S.number(0.0, 0.02)}),
                                    {"kind": "plant.separability", "case": case}, "illuminator",
                                    ("design", "verification"), "analysis", 4, tags=("plant", "diagnostics")))
        return out

    def plant_diagnose(self, scale):
        from euvds.gym import tasks_diagnose as TD
        PL = self.PL
        out = []
        for level, count, diff in (("component", 600, 3), ("machine", 1800, 4)):
            for seed in range(int(round(count * scale))):
                task = TD.DiagnoseTask(level=level)
                obs = task.reset(seed)
                lines = ["| sensor | units | baseline | reading | noise of a difference |", "|---|---|---|---|---|"]
                for i, ch in enumerate(PL.CHANNELS):
                    lines.append("| %s | %s | %.4g | %.4g | %.3g |" % (ch.name, ch.units, obs["baseline"][i],
                                                                      obs["reading"][i], obs["sigma"][i]))
                classes = ", ".join("%s (%s of %s, %s, repair: %s)" % (PL.CLASS[c].id, PL.CLASS[c].kind,
                                                                       PL.CLASS[c].element, PL.CLASS[c].units,
                                                                       PL.CLASS[c].repair) for c in obs["classes"])
                body = ("The illuminator model, its twelve sensors and the fault classes are in euvds.gym.plant.  A "
                        "machine was measured twice: once in a healthy state (baseline) and once now (reading).  Both "
                        "are deviations from the nominal layout, in the units of the sensor.\n\n" + "\n".join(lines)
                        + "\n\nCandidate fault classes: " + classes + ".\n\nWhich faults are present, and with what "
                        "magnitude?  Give one object per fault with the class id and the magnitude in the units of "
                        "the class; an empty array means that the machine is healthy.  The diagnosis is applied as a "
                        "repair (actuate: the actuator moves by minus the magnitude; recalibrate: the sensor bias is "
                        "removed; reset or replace: the fault is removed) and scored as 0.6 x the share of the fault's "
                        "signature that the repair removes + 0.4 x the root cause (the right class 1.0, the right "
                        "element with the wrong class 0.5).")
                tid = "euv.plant.diagnose.%s.s%d" % (level, seed)
                out.append(_rec(tid, "plant.diagnose", "Diagnose a %s-level fault" % level, body,
                                S.keys({"faults": {"type": "faults"}}),
                                {"kind": "plant.diagnose", "case": {"level": level, "seed": seed}}, "illuminator",
                                ("integration", "operation"), "analysis", diff, tags=("plant", "diagnostics")))
        return out

    def review(self, scale):
        from euvds.gym import tasks_review as TR
        out = []
        for level, count, diff in (("component", 1500, 3), ("machine", 600, 4)):
            for seed in range(int(round(count * scale))):
                task = TR.ReviewTask(level=level)
                docs = task.reset(seed)
                text = "\n\n".join("Document %d:\n\n%s" % (d, TR.text(doc)) for d, doc in enumerate(docs))
                rules = "\n".join("- %s: %s." % (k, v) for k, v in DEFECTS)
                body = ("Review the error-budget document%s below.  A document has a header (row 0) and a table of "
                        "contributors (rows 1 to n).  Exactly one defect was planted in each document.  Flag every "
                        "defect as [document index, row, type]; row 0 is the header.  The types:\n\n%s\n\nA flag on a "
                        "row without a defect counts against the score, which is (hits - false alarms) divided by "
                        "the number of planted defects.\n\n%s" % ("s" if len(docs) > 1 else "", rules, text))
                tid = "euv.review.defects.%s.s%d" % (level, seed)
                out.append(_rec(tid, "review.defects", "Review an error-budget document", body,
                                S.keys({"flags": {"type": "flags"}}),
                                {"kind": "review.defects", "case": {"level": level, "seed": seed}}, "machine",
                                ("verification", "qualification"), "analysis", diff, tags=("review",)))
        return out

    # -- optics
    def optics(self, scale):
        from euvds.model import params as M
        out = []
        path = M.optical_path()
        names = [p[0] for p in path]
        for name in M.mirror_names():
            sub = "illuminator" if name.startswith("IL") else "projection_optics"
            body = ("The geometry of the drawn optical path is in euvds.model.params.  What is the angle of "
                    "incidence of the chief ray on mirror `%s`, in degrees from the surface normal?" % name)
            out.append(_rec("euv.optics.incidence.%s" % name, "optics.incidence", "Incidence angle on %s" % name, body,
                            S.keys({"value": S.number(0.0, 0.005)}),
                            {"kind": "optics.value", "case": {"what": "incidence", "mirror": name}}, sub,
                            ("design",), "application", 2, tags=("optics",)))
            pt = M.mirror_point(name)
            for axis, label in ((0, "x"), (1, "z")):
                key = M._PATH_KEY.get(name, name)
                body = ("The geometry of the drawn optical path is in euvds.model.params.  What is the %s coordinate "
                        "of the point where the chief ray meets mirror `%s`?  Report it in metres." % (label, name))
                out.append(_rec("euv.optics.point.%s.%s" % (name, label), "optics.point", "%s of %s" % (label, name),
                                body, S.keys({"value": S.number(0.0, 0.005)}),
                                {"kind": "optics.value", "case": {"what": "point", "name": key, "index": axis}}, sub,
                                ("design",), "recall", 2, tags=("optics",)))
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                sub = "machine" if {a, b} & {"IF", "WAFER", "MASK"} else (
                    "illuminator" if a.startswith("IL") or b.startswith("IL") else "projection_optics")
                body = ("The geometry of the drawn optical path is in euvds.model.params.  What is the straight-line "
                        "distance in the XZ plane between the points `%s` and `%s` of the optical path?  Report "
                        "it in metres." % (a, b))
                out.append(_rec("euv.optics.distance.%s.%s" % (a, b), "optics.distance", "Distance %s to %s" % (a, b),
                                body, S.keys({"value": S.number(0.0, 0.005)}),
                                {"kind": "optics.value", "case": {"what": "distance", "a": a, "b": b}}, sub,
                                ("design",), "application", 2, tags=("optics",)))
        extra = (
            ("collector_sr", "What solid angle does the collector subtend as seen from the plasma?  Report it in "
                             "steradians.", {"what": "collector_sr"}, "source"),
            ("plasma_half_angle", "What is the half-angle of the cone that the collector accepts, as seen from the "
                                  "plasma?  Report it in degrees.", {"what": "half_angle", "which": "plasma"}, "source"),
            ("if_half_angle", "What is the half-angle of the cone that leaves the collector rim towards the "
                              "intermediate focus?  Report it in degrees.", {"what": "half_angle", "which": "if"},
             "source"),
            ("mirror_count", "How many mirrors does the drawn optical path have?", {"what": "count", "name": "mirror_names"},
             "machine"),
        )
        for key, body, case, sub in extra:
            out.append(_rec("euv.optics.value.%s" % key, "optics.value", key.replace("_", " ").capitalize(), body,
                            S.keys({"value": S.number(0.0, 0.005)}), {"kind": "optics.value", "case": case}, sub,
                            ("design",), "recall", 2, tags=("optics",)))
        return out

    def generate(self, scale=1.0):
        out = []
        for fn in (self.budget_metric, self.budget_close, self.budget_term, self.budget_sigma, self.budget_rank,
                   self.budget_share, self.plant_predict,
                   self.plant_channels, self.plant_separability, self.plant_diagnose, self.review, self.optics):
            part = fn(scale)
            out.extend(part)
        return out
