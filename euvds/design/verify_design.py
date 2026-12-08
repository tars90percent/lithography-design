"""The design gate: do the delivered error budgets meet the requirements of the design point?

    python3 euvds/design/verify_design.py [--design FILE]

For every requirement of the design point the gate reads the delivered result of the budget
that defines it (euvds/budgets/results/<budget>.json) and reports the Monte Carlo value, the
limit, the margin and the verdict the budget engine recorded.  For every published reference
it reports the engine's verdict.  It also checks that the design point lists exactly the
requirements and the references its budgets define, so that a requirement cannot leave the
gate by being left out of the design file, and a requirement added to a budget is not gated
until it is listed.

Nothing is recomputed here: the gate is a roll-up of the verdicts of the budget engine.

Exit code 0 if every requirement is met and every reference is consistent, 1 otherwise.
"""
import argparse
import json
import os
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)

from euvds.budgets import error_budget as EB            # noqa: E402
from euvds.design.requirements import load_design       # noqa: E402

BUDGETS = os.path.join(PROJECT, "euvds", "budgets")
RESULTS = os.path.join(BUDGETS, "results")
LOWER = ("value_p025",)          # a requirement on this statistic is a lower bound on the value


def metric_meta(budget, metric):
    """Display unit and sigma factor of a metric, from the budget definition (the results do not carry them)."""
    path = os.path.join(BUDGETS, budget + ".yaml")
    if not os.path.exists(path):
        return "", 1
    with open(path, encoding="utf-8") as f:
        meta = (yaml.safe_load(f).get("metrics") or {}).get(metric, {})
    return meta.get("display", meta.get("units", "")) or "", meta.get("factor", 1)


def margin(r):
    """Distance to the limit in units of the limit; positive when the requirement is met."""
    if r["stat"] == "prob" or not r["limit"]:
        return None
    return ((r["mc_value"] - r["limit"]) if r["stat"] in LOWER else (r["limit"] - r["mc_value"])) / r["limit"]


def evaluate(design):
    """Roll the verdicts of the delivered budgets up for one design point."""
    problems, reqs, refs = [], [], []
    defined_req, defined_ref = {}, {}
    if not os.path.exists(os.path.join(PROJECT, design["parameters"])):
        problems.append("the parameters module %s does not exist" % design["parameters"])
    for budget in design["budgets"]:
        path = os.path.join(RESULTS, budget + ".json")
        if not os.path.exists(path):
            problems.append("no delivered result for budget %s (%s)" % (budget, os.path.relpath(path, PROJECT)))
            continue
        with open(path, encoding="utf-8") as f:
            res = json.load(f)
        for r in res["requirements"]:
            defined_req[r["id"]] = budget
            unit, factor = metric_meta(budget, r["metric"])
            reqs.append({"id": r["id"], "budget": budget, "metric": r["metric"], "stat": r["stat"],
                         "limit": r["limit"], "value": r["mc_value"], "unit": unit, "factor": factor,
                         "margin": margin(r), "passed": bool(r["pass_mc"]), "source": r.get("source", "")})
        for r in res["references"]:
            defined_ref[r["id"]] = budget
            refs.append({"id": r["id"], "budget": budget, "quantity": r["quantity"], "units": r["units"],
                         "published": r["published"], "model": r["model"], "deviation": r["deviation"],
                         "z": r["z"], "verdict": r["verdict"], "consistent": r["verdict"] == "consistent"})
    order = {b: i for i, b in enumerate(design["budgets"])}
    reqs.sort(key=lambda r: (order[r["budget"]], r["id"]))
    refs.sort(key=lambda r: (order[r["budget"]], r["id"]))
    for i in sorted(set(defined_req) - set(design["requirements"])):
        problems.append("requirement %s of budget %s is not listed by the design point" % (i, defined_req[i]))
    for i in sorted(set(design["requirements"]) - set(defined_req)):
        problems.append("requirement %s is listed by the design point but none of its budgets defines it" % i)
    for i in sorted(set(defined_ref) - set(design["references"])):
        problems.append("reference %s of budget %s is not listed by the design point" % (i, defined_ref[i]))
    for i in sorted(set(design["references"]) - set(defined_ref)):
        problems.append("reference %s is listed by the design point but none of its budgets defines it" % i)
    met = sum(r["passed"] for r in reqs)
    consistent = sum(r["consistent"] for r in refs)
    return {"design": design, "requirements": reqs, "references": refs, "problems": problems,
            "met": met, "consistent": consistent,
            "passed": not problems and met == len(reqs) and consistent == len(refs)}


def report(ev):
    """The gate as text."""
    d = ev["design"]
    L = ["design point %s - %s" % (d["design"], d["title"]),
         "  parameters: %s" % d["parameters"],
         "  budgets:    %s" % ", ".join(d["budgets"]), "",
         "requirements: %d of %d met" % (ev["met"], len(ev["requirements"])),
         "  %-16s %-13s %-33s %-13s %-13s %-8s %s" % ("id", "budget", "metric (statistic)", "value", "limit",
                                                    "margin", "verdict")]
    for r in ev["requirements"]:
        stat = "%dsigma" % r["factor"] if r["factor"] != 1 else r["stat"]
        L.append("  %-16s %-13s %-33s %-13s %-13s %-8s %s" % (
            r["id"], r["budget"], "%s (%s)" % (r["metric"], stat),
            EB.fmt(r["value"] * r["factor"], r["unit"]) + " " + r["unit"],
            EB.fmt(r["limit"] * r["factor"], r["unit"]) + " " + r["unit"],
            "-" if r["margin"] is None else "%+.1f %%" % (100.0 * r["margin"]),
            "PASS" if r["passed"] else "FAIL"))
    L += ["", "  margin: distance to the limit in units of the limit."]
    if ev["references"]:
        L += ["", "references: %d of %d consistent" % (ev["consistent"], len(ev["references"])),
              "  %-15s %-28s %-13s %-13s %-13s %-7s %s" % ("id", "quantity", "published", "model", "deviation",
                                                         "z", "verdict")]
        for r in ev["references"]:
            u = r["units"]
            du = "mm" if (u == "m" and 0 < abs(r["deviation"]) < 0.1) else u
            L.append("  %-15s %-28s %-13s %-13s %-13s %-7s %s" % (
                r["id"], r["quantity"][:28], EB._ref_fmt(r["published"], u) + " " + u,
                EB._ref_fmt(r["model"], u) + " " + u, EB.fmt(r["deviation"], du) + " " + du,
                "-" if r["z"] is None else "%+.1f" % r["z"], r["verdict"]))
    L += ["", "%s: %d of %d requirements met, %d of %d references consistent%s" % (
        d["design"], ev["met"], len(ev["requirements"]), ev["consistent"], len(ev["references"]),
        "" if ev["passed"] else " - OPEN")]
    L += ["  problem: " + p for p in ev["problems"]]
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Check the delivered error budgets against the requirements of a design point.")
    ap.add_argument("--design", default=None, help="design point file (default: designs/scanner_v1.yaml)")
    a = ap.parse_args(argv)
    ev = evaluate(load_design(a.design))
    print(report(ev))
    return 0 if ev["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
