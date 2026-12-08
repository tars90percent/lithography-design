"""Programmatic error budgets for the EUV lithography scanner model.

Pure Python + numpy (no Blender).  A budget is a forward model plus a prior on each of its
inputs; the result is the distribution of the output compared with a requirement.

    python3 euvds/budgets/error_budget.py                 # every budget, 20000 samples, seed 7
    python3 euvds/budgets/error_budget.py optical_path    # one budget
    python3 euvds/budgets/error_budget.py --mc 50000 --seed 3 --no-plots

optical_path, overlay and focus are defined in the *.yaml files next to this module;
model_fidelity is built in budget_fidelity.py from the uncertainty register and the object
bounding boxes.
"""
import argparse
import csv
import importlib
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)
PACKAGE = __package__ or "euvds.budgets"      # a budget definition names a forward model of this package
ALL_BUDGETS = ("optical_path", "overlay", "focus", "model_fidelity")
UNITS = {"": 1.0, "m": 1.0, "mm": 1e3, "um": 1e6, "nm": 1e9, "rad": 1.0, "mrad": 1e3,
         "urad": 1e6, "deg": 180.0 / math.pi, "sr": 1.0, "frac": 1.0, "%": 100.0, "prob": 1.0}


# ----------------------------------------------------------------------------- distributions
class Dist:
    """A prior on one input: normal, uniform, triangular or fixed."""

    def __init__(self, family, **p):
        self.family = family
        self.p = dict(p)
        if family == "normal":
            if p["sigma"] < 0:
                raise ValueError("normal sigma must be >= 0")
            self._mu, self._sd = float(p.get("mu", 0.0)), float(p["sigma"])
        elif family == "uniform":
            lo, hi = float(p["lo"]), float(p["hi"])
            if not hi > lo:
                raise ValueError("uniform needs lo < hi")
            self._mu, self._sd = 0.5 * (lo + hi), (hi - lo) / math.sqrt(12.0)
        elif family == "triangular":
            lo, mode, hi = float(p["lo"]), float(p["mode"]), float(p["hi"])
            if not (lo <= mode <= hi) or hi <= lo:
                raise ValueError("triangular needs lo <= mode <= hi and lo < hi")
            self._mu = (lo + mode + hi) / 3.0
            self._sd = math.sqrt((lo * lo + mode * mode + hi * hi - lo * mode - lo * hi - mode * hi) / 18.0)
        elif family == "fixed":
            self._mu, self._sd = float(p["value"]), 0.0
        else:
            raise ValueError("unknown distribution family: %s" % family)

    @classmethod
    def from_dict(cls, d):
        return cls(d["family"], **{k: v for k, v in d.items() if k != "family"})

    def sample(self, rng, n):
        if self.family == "normal":
            return rng.normal(self._mu, self._sd, n)
        if self.family == "uniform":
            return rng.uniform(float(self.p["lo"]), float(self.p["hi"]), n)
        if self.family == "triangular":
            return rng.triangular(float(self.p["lo"]), float(self.p["mode"]), float(self.p["hi"]), n)
        return np.full(n, self._mu)

    def mean(self):
        return self._mu

    def sigma(self):
        return self._sd

    def describe(self):
        if self.family == "normal":
            return "normal(mu=%g, sigma=%g)" % (self._mu, self._sd)
        if self.family == "uniform":
            return "uniform(%g, %g)" % (self.p["lo"], self.p["hi"])
        if self.family == "triangular":
            return "triangular(%g, %g, %g)" % (self.p["lo"], self.p["mode"], self.p["hi"])
        return "fixed(%g)" % self._mu

    def short(self):
        if self.family == "normal":
            return "N(%g, %g)" % (self._mu, self._sd)
        if self.family == "uniform":
            return "U(%g, %g)" % (self.p["lo"], self.p["hi"])
        if self.family == "triangular":
            return "T(%g, %g, %g)" % (self.p["lo"], self.p["mode"], self.p["hi"])
        return "=%g" % self._mu


# ----------------------------------------------------------------------------- budget objects
class Contributor:
    """One error source.  The draw is the VALUE of the input; the offset from the model is
    draw - nominal.  If the input is calibratable, the residual replaces the raw prior."""

    def __init__(self, cid, param, dist, nominal=0.0, sensitivity=None, kind="random", subsystem="",
                 objects=(), group=None, calibratable=False, residual=None, confidence="", basis="",
                 note="", units=""):
        self.id = cid
        self.param = param or cid
        self.dist = dist
        self.nominal = float(nominal)
        self.sensitivity = sensitivity
        self.kind = kind
        self.subsystem = subsystem
        self.objects = list(objects)
        self.group = group
        self.calibratable = bool(calibratable)
        self.residual = residual
        self.confidence = confidence
        self.basis = basis
        self.note = note
        self.units = units

    def effective(self):
        return self.residual if (self.calibratable and self.residual is not None) else self.dist


class Requirement:
    """stat: rms | p95 | prob | value_p975 | value_p025 (the last two act on the value itself)."""

    def __init__(self, rid, metric, stat, limit, level=None, source="", note=""):
        self.id = rid
        self.metric = metric
        self.stat = stat
        self.limit = float(limit)
        self.level = level
        self.source = source
        self.note = note


class Budget:
    def __init__(self, name, title, description, contributors, metrics, model=None, requirements=(),
                 references=(), prior_status="", notes=(), linearize=None, model_takes_only=False,
                 top=10, plot=None):
        self.name = name
        self.title = title
        self.description = description
        self.contributors = list(contributors)
        self.metrics = dict(metrics)
        self.model = model
        self.requirements = list(requirements)
        self.references = list(references)
        self.prior_status = prior_status
        self.notes = list(notes)
        self.linearize = linearize              # None = all needed metrics, otherwise a set
        self.model_takes_only = model_takes_only
        self.top = top
        self.plot = plot or {}
        self._nom = {c.param: c.nominal for c in self.contributors}
        self._nominal = {}

    # -- evaluation
    def evaluate(self, draws, only=None):
        if self.model is not None:
            return self.model(draws, self._nom, only) if self.model_takes_only else self.model(draws, self._nom)
        n = len(next(iter(draws.values())))
        out = {}
        for m, meta in self.metrics.items():
            y = np.full(n, float(meta.get("nominal", 0.0)))
            for c in self.contributors:
                s = (c.sensitivity or {}).get(m)
                if s:
                    y = y + s * (draws[c.param] - c.nominal)
            out[m] = y
        return out

    def nominal_values(self):
        draws = {c.param: np.array([c.nominal]) for c in self.contributors}
        out = {}
        for k, v in self.evaluate(draws).items():
            x = float(v[0])
            out[k] = 0.0 if abs(x) < 1e-13 else x
        return out

    def sample(self, seed, n):
        rng = np.random.default_rng(seed)
        return {c.param: c.effective().sample(rng, n) for c in self.contributors}

    # -- what needs a contributor ranking or a linearisation
    def pareto_metrics(self):
        return [m for m, meta in self.metrics.items() if meta.get("pareto")]

    def needed_metrics(self):
        need = set(self.pareto_metrics()) | {r.metric for r in self.requirements} | {r["metric"] for r in self.references}
        return [m for m in self.metrics if m in need]

    def sensitivities(self, need=None):
        """d(metric)/d(input): explicit where the contributor gives one, otherwise central
        finite differences on the forward model with a step of one sigma."""
        need = set(need or self.metrics)
        S = {m: {} for m in self.metrics if m in need}
        fd = []
        for c in self.contributors:
            if c.sensitivity is None:
                fd.append(c)
            else:
                for m, s in c.sensitivity.items():
                    if m in S:
                        S[m][c.param] = float(s)
        if self.model is None or self.linearize is not None and not self.linearize:
            return S
        fdm = need if self.linearize is None else (need & set(self.linearize))
        only = fdm if (self.model_takes_only and fdm) else None
        base = {c.param: np.array([c.nominal]) for c in self.contributors}
        for c in fd:
            h = c.effective().sigma()
            if h <= 0.0:
                for m in fdm:
                    S[m][c.param] = 0.0
                continue
            up = dict(base)
            up[c.param] = np.array([c.nominal + h])
            dn = dict(base)
            dn[c.param] = np.array([c.nominal - h])
            fu, fd_ = self.evaluate(up, only), self.evaluate(dn, only)
            for m in fdm:
                if m in fu:
                    S[m][c.param] = float((fu[m][0] - fd_[m][0]) / (2.0 * h))
        return S

    def linear(self, S, nom):
        """First-order result per metric: mean shift, sigma, and the contributor breakdown.
        Contributors in the same correlation group are treated as fully correlated."""
        res = {}
        for m, sm in S.items():
            if m not in nom or not sm:
                continue
            shift, indep, groups = 0.0, [], {}
            for c in self.contributors:
                s = sm.get(c.param, 0.0)
                d = c.effective()
                shift += s * (d.mean() - c.nominal)
                term = s * d.sigma()
                (groups.setdefault(c.group, []) if c.group else indep).append((c, term))
            var = sum(t * t for _, t in indep) + sum(sum(t for _, t in g) ** 2 for g in groups.values())
            rows = [(c, t, (t * t) / var if var > 0 else 0.0) for c, t in indep]
            classes = {}
            for c, t in indep:
                classes[c.kind] = classes.get(c.kind, 0.0) + t * t
            for g in groups.values():
                share = (sum(t for _, t in g) ** 2) / var if var > 0 else 0.0
                rows += [(c, t, share) for c, t in g]
                classes[g[0][0].kind] = classes.get(g[0][0].kind, 0.0) + sum(t for _, t in g) ** 2
            res[m] = {"nominal": nom[m], "mean": nom[m] + shift, "shift": shift,
                      "sigma": math.sqrt(var), "rows": rows,
                      "classes": {k: math.sqrt(v) for k, v in classes.items()}}
        return res

    def monte_carlo(self, seed, n, corr_metrics=()):
        draws = self.sample(seed, n)
        out = self.evaluate(draws)
        stats = {}
        for m, y in out.items():
            nom = self._nominal.get(m, float(np.mean(y)))
            dev = y - nom
            stats[m] = {"nominal": nom, "mean": float(np.mean(y)), "sigma": float(np.std(y, ddof=1)),
                        "dev_mean": float(np.mean(dev)), "dev_sigma": float(np.std(dev, ddof=1)),
                        "dev_p95": float(np.percentile(np.abs(dev), 95.0)),
                        "p025": float(np.percentile(y, 2.5)), "p50": float(np.percentile(y, 50.0)),
                        "p975": float(np.percentile(y, 97.5)), "min": float(np.min(y)), "max": float(np.max(y))}
        yz = {}
        for m in corr_metrics:
            if m in out:
                y = out[m] - stats[m]["nominal"]
                sd = float(np.std(y))
                if sd > 0:
                    yz[m] = (y - float(np.mean(y))) / sd
        for m in yz:
            stats[m]["corr"] = {}
        for c in self.contributors:
            x = draws[c.param]
            sx = float(np.std(x))
            if sx <= 0:
                for m in yz:
                    stats[m]["corr"][c.param] = 0.0
                continue
            xz = (x - float(np.mean(x))) / sx
            for m in yz:
                stats[m]["corr"][c.param] = float(np.dot(xz, yz[m]) / (len(x) - 1))
        return stats, out


# ----------------------------------------------------------------------------- checks
def check_requirement(req, nom, lin, mc, out):
    m = req.metric
    st = mc[m]
    L = lin.get(m) if lin else None
    r = {"id": req.id, "metric": m, "stat": req.stat, "limit": req.limit, "level": req.level,
         "source": req.source, "note": req.note, "linear_value": None, "pass_linear": None}
    if req.stat == "rms":
        r["mc_value"] = st["dev_sigma"]
        r["pass_mc"] = st["dev_sigma"] <= req.limit
        if L:
            r["linear_value"] = L["sigma"]
            r["pass_linear"] = L["sigma"] <= req.limit
    elif req.stat == "p95":
        r["mc_value"] = st["dev_p95"]
        r["pass_mc"] = st["dev_p95"] <= req.limit
    elif req.stat == "prob":
        r["mc_value"] = float(np.mean(np.abs(out[m] - nom[m]) <= req.limit))
        r["pass_mc"] = r["mc_value"] >= req.level
    elif req.stat == "value_p975":
        r["mc_value"] = st["p975"]
        r["pass_mc"] = st["p975"] <= req.limit
    elif req.stat == "value_p025":
        r["mc_value"] = st["p025"]
        r["pass_mc"] = st["p025"] >= req.limit
    else:
        raise ValueError("unknown requirement stat: %s" % req.stat)
    return r


def check_references(budget, nom, mc):
    rows = []
    for ref in budget.references:
        m = ref["metric"]
        model = nom.get(m)
        if model is None:
            continue
        sigma = mc[m]["dev_sigma"] if m in mc else 0.0
        dev = model - ref["value"]
        direction = ref.get("direction", "eq")
        tol = ref.get("tolerance", 2.0 * sigma)
        z = (dev / sigma) if (sigma > 0 and direction == "eq") else None
        if direction == "le":
            ok = model <= ref["value"]
        elif direction == "ge":
            ok = model >= ref["value"]
        else:
            ok = abs(dev) <= tol
        rows.append({"id": ref["id"], "metric": m, "quantity": ref.get("quantity", m), "units": ref.get("units", ""),
                     "published": ref["value"], "model": model, "deviation": dev, "sigma": sigma, "z": z,
                     "tolerance": tol, "direction": direction, "verdict": "consistent" if ok else "INCONSISTENT",
                     "source": ref.get("source", ""), "note": ref.get("note", "")})
    return rows


# ----------------------------------------------------------------------------- run
def run(budget, n=20000, seed=7, outdir=None, plots=True):
    nom = budget.nominal_values()
    budget._nominal = nom
    need = budget.needed_metrics()
    S = budget.sensitivities(need)
    lin = budget.linear(S, nom)
    mc, out = budget.monte_carlo(seed, n, need)
    reqs = [check_requirement(r, nom, lin, mc, out) for r in budget.requirements]
    refs = check_references(budget, nom, mc)
    ranking = {}
    for m in budget.pareto_metrics():
        if m not in mc:
            continue
        rows = []
        L = lin.get(m)
        if L and L["rows"] and budget.metrics[m].get("ranking") != "mc":
            for c, term, share in L["rows"]:
                rows.append({"id": c.id, "param": c.param, "kind": c.kind, "group": c.group,
                             "dist": c.effective().describe(), "raw": c.dist.describe() if c.calibratable else "",
                             "s": S[m].get(c.param, 0.0), "s_sigma": term, "share": share,
                             "corr": mc[m].get("corr", {}).get(c.param)})
            rows.sort(key=lambda r: -abs(r["s_sigma"]))
        else:
            for c in budget.contributors:
                r = mc[m].get("corr", {}).get(c.param, 0.0)
                rows.append({"id": c.id, "param": c.param, "kind": c.kind, "group": c.group,
                             "dist": c.effective().describe(), "raw": c.dist.describe() if c.calibratable else "",
                             "s": None, "s_sigma": None, "share": r * r, "corr": r})
            rows.sort(key=lambda r: -abs(r["corr"]))
        ranking[m] = rows
    plot_metrics = list(budget.plot.get("metrics", []))
    if budget.plot.get("metric"):
        plot_metrics.append(budget.plot["metric"])
    res = {"budget": budget.name, "title": budget.title, "prior_status": budget.prior_status,
           "samples": n, "seed": seed, "metrics": {}, "requirements": reqs, "references": refs,
           "ranking": ranking, "_samples": {m: out[m] for m in plot_metrics if m in out},
           "_plot_metric": budget.plot.get("metric"),
           "contributors": [{"id": c.id, "param": c.param, "kind": c.kind, "subsystem": c.subsystem,
                             "objects": c.objects, "group": c.group, "confidence": c.confidence,
                             "basis": c.basis, "note": c.note, "units": c.units, "nominal": c.nominal,
                             "calibratable": c.calibratable, "prior": c.dist.describe(),
                             "effective": c.effective().describe()} for c in budget.contributors]}
    for m, st in mc.items():
        d = dict(st)
        if m in lin:
            d["linear"] = {k: v for k, v in lin[m].items() if k != "rows"}
        res["metrics"][m] = d
    if outdir:
        os.makedirs(outdir, exist_ok=True)
        text = text_report(budget, res)
        with open(os.path.join(outdir, budget.name + ".txt"), "w", encoding="utf-8") as f:
            f.write(text + "\n")
        with open(os.path.join(outdir, budget.name + ".json"), "w", encoding="utf-8") as f:
            json.dump({k: v for k, v in res.items() if not k.startswith("_")}, f, indent=1, sort_keys=True)
        with open(os.path.join(outdir, budget.name + "_contributors.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["metric", "contributor", "kind", "group", "effective_prior", "raw_prior", "sensitivity",
                        "s_sigma", "share_of_variance", "mc_correlation", "subsystem", "confidence", "basis", "note"])
            for m, rows in ranking.items():
                for r in rows:
                    c = next(c for c in budget.contributors if c.id == r["id"])
                    w.writerow([m, r["id"], r["kind"], r["group"] or "", r["dist"], r["raw"],
                                "" if r["s"] is None else "%.6g" % r["s"],
                                "" if r["s_sigma"] is None else "%.6g" % r["s_sigma"],
                                "%.6f" % r["share"], "" if r["corr"] is None else "%.4f" % r["corr"],
                                c.subsystem, c.confidence, c.basis, c.note])
        if plots:
            try:
                from euvds.budgets import budget_plots
                budget_plots.plot_budget(budget, res, os.path.join(outdir, budget.name + ".png"))
            except ImportError:
                pass
    return res


# ----------------------------------------------------------------------------- reporting
def fmt(v, units=""):
    if v is None:
        return "-"
    x = v * UNITS.get(units, 1.0)
    if x == 0:
        return "0"
    a = abs(x)
    if a >= 1000 or a < 0.01:
        return "%.3g" % x
    if a >= 100:
        return "%.1f" % x
    if a >= 10:
        return "%.2f" % x
    return "%.3f" % x


def _ref_fmt(v, units):
    x = v * UNITS.get(units, 1.0)
    if units == "m":
        return "%.6g" % x
    if units == "deg":
        return "%.4f" % x
    return "%.4g" % x


def _req_text(meta, r):
    disp = meta.get("display", meta.get("units", ""))
    f = meta.get("factor", 1)
    tag = (" %dsigma" % f) if f != 1 else ""
    lim = fmt(r["limit"] * f, disp)
    if r["stat"] == "rms":
        s = ("%dsigma <= %s %s" % (f, lim, disp)) if f != 1 else ("rms <= %s %s" % (lim, disp))
    elif r["stat"] == "p95":
        s = "95th percentile of |error| <= %s %s" % (lim, disp)
    elif r["stat"] == "prob":
        s = "P(|error| <= %s %s) >= %s" % (lim, disp, r["level"])
    elif r["stat"] == "value_p975":
        s = "97.5th percentile of the value <= %s %s" % (lim, disp)
    else:
        s = "2.5th percentile of the value >= %s %s" % (lim, disp)
    vals = []
    lbl = "" if f == 1 else "%dsigma " % f
    if r["linear_value"] is not None:
        vals.append("linear " + lbl + fmt(r["linear_value"] * f, disp))
    if r["mc_value"] is not None:
        vals.append("MC " + ("%.1f %%" % (100.0 * r["mc_value"]) if r["stat"] == "prob" else lbl + fmt(r["mc_value"] * f, disp)))
    verdict = "PASS" if r["pass_mc"] else "FAIL"
    if r["pass_linear"] is not None and r["pass_linear"] != r["pass_mc"]:
        verdict += " (linear says %s)" % ("PASS" if r["pass_linear"] else "FAIL")
    return "%s: %s -> %s (%s)" % (r["id"], s, verdict, ", ".join(vals))


def text_report(budget, res):
    w = 108
    L = ["=" * w, "%s  -  %s" % (budget.name, budget.title), "=" * w]
    if budget.description:
        L.append(budget.description.strip())
    if budget.prior_status:
        L += ["", "PRIORS: " + budget.prior_status]
    for nline in budget.notes:
        L.append("NOTE: " + nline)
    L += ["", "samples %d, seed %d, contributors %d" % (res["samples"], res["seed"], len(budget.contributors)), ""]
    groups = {}
    for m, meta in budget.metrics.items():
        if m in res["metrics"] and meta.get("show", True):
            groups.setdefault(meta.get("group", "metrics"), []).append(m)
    for g, ms in groups.items():
        L.append(g)
        L.append("-" * len(g))
        if budget.metrics[ms[0]].get("compact") == "axes":
            names = []
            for m in ms:
                nm = m.split(":")[1]
                if nm not in names:
                    names.append(nm)
            L.append("  %-26s %-25s %-25s %-25s" % ("subsystem", "x", "y", "z"))
            for nm in names:
                cells = []
                for ax in "xyz":
                    st = res["metrics"].get("ext:%s:%s" % (nm, ax))
                    cells.append("-" if st is None else "%.3f [%.3f, %.3f]" % (st["nominal"], st["p025"], st["p975"]))
                L.append("  %-26s %-25s %-25s %-25s" % (nm, cells[0], cells[1], cells[2]))
            L.append("")
            continue
        for m in ms:
            meta = budget.metrics[m]
            st = res["metrics"][m]
            disp = meta.get("display", meta.get("units", ""))
            f = meta.get("factor", 1)
            tag = (" %dsigma" % f) if f != 1 else ""
            nd = meta.get("nominal_display", disp)
            L.append("  " + meta.get("label", m))
            if disp == "prob":
                L.append("      probability %.1f %%" % (100.0 * st["mean"]))
            else:
                L.append("      nominal %s %s" % (fmt(st["nominal"], nd), nd))
                if meta.get("abs_interval"):
                    L.append("      MC     : mean %s, sigma %s, 5-95%% [%s, %s] %s" % (
                        fmt(st["mean"], disp), fmt(st["sigma"], disp), fmt(st["p025"], disp), fmt(st["p975"], disp), disp))
                else:
                    extra = (" (%dsigma %s %s)" % (f, fmt(st["dev_sigma"] * f, disp), disp)) if f != 1 else ""
                    li = st.get("linear")
                    if li:
                        L.append("      linear : shift %s, sigma %s %s%s" % (
                            fmt(li["shift"], disp), fmt(li["sigma"], disp), disp,
                            (" (%dsigma %s %s)" % (f, fmt(li["sigma"] * f, disp), disp)) if f != 1 else ""))
                        if li.get("classes"):
                            L.append("      by class (linear): " + ", ".join(
                                "%s %s" % (k, fmt(v, disp)) for k, v in sorted(li["classes"].items())))
                    L.append("      MC     : mean %s, sigma %s, 5-95%% [%s, %s] %s%s" % (
                        fmt(st["dev_mean"], disp), fmt(st["dev_sigma"], disp),
                        fmt(st["p025"] - st["nominal"], disp), fmt(st["p975"] - st["nominal"], disp), disp, extra))
            for r in res["requirements"]:
                if r["metric"] == m:
                    L.append("      " + _req_text(meta, r))
        L.append("")
    by_id = {c.id: c for c in budget.contributors}
    for m, rows in res["ranking"].items():
        if not rows:
            continue
        meta = budget.metrics[m]
        disp = meta.get("display", meta.get("units", ""))
        f = meta.get("factor", 1)
        basis = "linearised share of variance" if rows[0]["s_sigma"] is not None else "squared MC correlation"
        L.append("contributors to %s (%s)" % (meta.get("label", m), basis))
        L.append("  %-20s %-10s %-34s %-10s %-13s %6s %6s" % ("id", "class", "prior in the budget", "sens.",
                                                                 "s*sigma", "share", "mc r"))
        for r in rows[:budget.top]:
            c = by_id[r["id"]]
            prior = c.effective().short() + (" [raw %s]" % c.dist.short() if c.calibratable else "")
            L.append("  %-20s %-10s %-34s %-10s %-13s %5.1f%% %+6.2f" % (
                r["id"][:20], r["kind"][:10], prior[:34], fmt(r["s"]) if r["s"] is not None else "-",
                (fmt(r["s_sigma"], disp) + " " + disp) if r["s_sigma"] is not None else "-",
                100.0 * r["share"], r["corr"] if r["corr"] is not None else 0.0))
        L.append("")
    if res["references"]:
        L.append("Documented references: model value against the published value")
        L.append("-" * 66)
        L.append("  %-14s %-30s %-11s %-11s %-12s %-12s %6s  %s" % (
            "id", "quantity", "published", "model", "deviation", "model sigma", "z", "verdict"))
        for r in res["references"]:
            u = r["units"]
            du = "mm" if (u == "m" and 0 < abs(r["deviation"]) < 0.1) else u
            su = "mm" if (u == "m" and 0 < r["sigma"] < 0.1) else u
            L.append("  %-14s %-30s %-11s %-11s %-12s %-12s %6s  %s" % (
                r["id"][:14], r["quantity"][:30], _ref_fmt(r["published"], u), _ref_fmt(r["model"], u),
                fmt(r["deviation"], du) + " " + du, fmt(r["sigma"], su) + " " + su,
                "-" if r["z"] is None else "%+.2f" % r["z"], r["verdict"]))
        L.append("")
    return "\n".join(L)


# ----------------------------------------------------------------------------- loading
def resolve_dist(d, outdir=None):
    """A prior may be taken from the result of another budget: {from_budget: name:metric:dev_sigma}."""
    if "from_budget" not in d:
        return d
    name, metric, field = d["from_budget"].split(":")
    path = os.path.join(outdir or os.path.join(HERE, "results"), name + ".json")
    if not os.path.exists(path):
        raise FileNotFoundError("%s not found - run: python3 euvds/budgets/error_budget.py %s" % (path, name))
    with open(path, encoding="utf-8") as f:
        res = json.load(f)
    return {"family": "normal", "mu": 0.0, "sigma": float(res["metrics"][metric][field])}


def load_yaml_budget(path, outdir=None):
    import yaml
    with open(path, encoding="utf-8") as f:
        d = yaml.safe_load(f)
    contribs = []
    for c in d["contributors"]:
        contribs.append(Contributor(
            c["id"], c.get("param"), Dist.from_dict(resolve_dist(c["dist"], outdir)), c.get("nominal", 0.0),
            c.get("sensitivity"), c.get("kind", "random"), c.get("subsystem", ""), c.get("objects", ()),
            c.get("correlation_group"), c.get("calibratable", False),
            Dist.from_dict(resolve_dist(c["residual"], outdir)) if c.get("residual") else None,
            c.get("confidence", ""), c.get("basis", ""), c.get("note", ""), c.get("units", "")))
    model = None
    if d.get("model"):
        mod, fn = d["model"].rsplit(".", 1)
        model = getattr(importlib.import_module(mod if mod.startswith("euvds.") else "." + mod, PACKAGE), fn)
    return Budget(d["name"], d.get("title", d["name"]), d.get("description", ""), contribs, d["metrics"], model,
                  [Requirement(r["id"], r["metric"], r["stat"], r["limit"], r.get("level"), r.get("source", ""),
                              r.get("note", "")) for r in d.get("requirements", [])], d.get("references", []),
                  d.get("prior_status", ""), d.get("notes", ()), top=d.get("top", 10), plot=d.get("plot", {}))


def load_budget(name, outdir=None):
    if name == "model_fidelity":
        from euvds.budgets import budget_fidelity
        return budget_fidelity.build()
    return load_yaml_budget(os.path.join(HERE, name + ".yaml"), outdir)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run the error budgets of the EUV scanner model.")
    ap.add_argument("names", nargs="*", help="budget names (default: %s)" % ", ".join(ALL_BUDGETS))
    ap.add_argument("--mc", type=int, default=20000, help="Monte Carlo samples (default 20000)")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default=os.path.join(HERE, "results"))
    ap.add_argument("--no-plots", action="store_true")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    for name in (a.names or ALL_BUDGETS):
        b = load_budget(name, a.out)
        res = run(b, a.mc, a.seed, a.out, plots=not a.no_plots)
        if not a.quiet:
            print(text_report(b, res))
            print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
