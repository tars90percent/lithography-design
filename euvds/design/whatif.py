"""What would close the budgets of the delivered design point, and how robust is the result?

    python3 euvds/design/whatif.py [--mc 20000] [--seed 7] [--seeds 12] [--quick]

Two read-only analyses; nothing is written.

1. Closure.  The machine-level package menu of the gym (euvds/gym/tasks_budget.py) is applied
   to the delivered budgets and re-evaluated with the budget engine's Monte Carlo: every
   calibration (the delivered point already contains them) plus the four tolerance tightenings
   (sigma x 0.5) that the gym's oracle chose at machine level.  Each tightening is then left
   out once, to show which requirement depends on it.
2. Robustness.  The delivered point and the closed point are evaluated with the gym's
   first-order surrogate on seed 0 (the delivered budget) and on N further seeds; every other
   seed perturbs each prior by a log-normal factor (sigma 0.20).

Nothing here is ASML data: the priors, the limits and the package costs are the hypothetical
ones of euvds/budgets/ and euvds/gym/.
"""
import argparse
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)

from euvds.budgets import error_budget as EB            # noqa: E402
from euvds.design import verify_design as VD            # noqa: E402
from euvds.gym import tasks_budget as TB                # noqa: E402

RESULTS = os.path.join(PROJECT, "euvds", "budgets", "results")
ORDER = ("REQ-ILL-ANGLE", "REQ-ILL-SPOT", "REQ-ILL-INCIDENCE", "REQ-SRC-ACCEPT",
         "REQ-OVL-3SIGMA", "REQ-FOCUS-3SIGMA")
ORACLE = ("TIGHT_PLASMA", "TIGHT_WAFER_ALIGN", "TIGHT_RET_STAGE", "TIGHT_WAFER_FLAT")


def delivered():
    """Monte Carlo value, limit and verdict of every requirement, from the delivered results."""
    out = {}
    for name in ("optical_path", "overlay", "focus"):
        with open(os.path.join(RESULTS, name + ".json"), encoding="utf-8") as f:
            for r in json.load(f)["requirements"]:
                out[r["id"]] = r
    return out


def row(budget_of, m):
    """One requirement as the design gate shows it."""
    unit, factor = VD.metric_meta(budget_of[m["id"]], m["metric"])
    mg = VD.margin(m)
    return {"id": m["id"], "value": EB.fmt(m["mc_value"] * factor, unit) + " " + unit,
            "limit": EB.fmt(m["limit"] * factor, unit) + " " + unit,
            "margin": "-" if mg is None else "%+.1f %%" % (100.0 * mg), "passed": bool(m["pass_mc"])}


def show(rows):
    print("  %-17s %-12s %-12s %-9s %s" % ("id", "value", "limit", "margin", "verdict"))
    for r in rows:
        print("  %-17s %-12s %-12s %-9s %s" % (r["id"], r["value"], r["limit"], r["margin"],
                                              "PASS" if r["passed"] else "FAIL"))


def main(argv=None):
    ap = argparse.ArgumentParser(description="What would close the budgets of the delivered design point, "
                                             "and how robust is the result?")
    ap.add_argument("--mc", type=int, default=20000, help="Monte Carlo samples of the closure analysis")
    ap.add_argument("--seed", type=int, default=7, help="seed of the Monte Carlo")
    ap.add_argument("--seeds", type=int, default=12, help="perturbed prior draws after seed 0")
    ap.add_argument("--quick", action="store_true", help="skip the Monte Carlo, print the robustness analysis only")
    a = ap.parse_args(argv)

    L = TB.get_level("machine")
    inst = TB.Instance(L, 0)
    budget_of = {r.id: r.budget for r in L.reqs}
    cal = [p["name"] for p in L.packages if p["kind"] == "calibrate"]
    cost = {p["name"]: p["cost"] for p in L.packages}
    d = delivered()

    print("what-if on the delivered design point (read-only)")
    print("\ndelivered point, from euvds/budgets/results")
    show([row(budget_of, d[i]) for i in ORDER])

    if not a.quick:
        print("\nclosure: delivered point + the four tightenings the gym's oracle chose (sigma x 0.5)")
        print("  %s" % ", ".join(ORACLE))
        print("  package cost %d in the gym's units; the calibrations are already in the delivered point;"
              " engine Monte Carlo, %d samples, seed %d" % (sum(cost[n] for n in ORACLE), a.mc, a.seed))
        by = {m["id"]: m for m in L.monte_carlo(inst, L.mask(cal + list(ORACLE)), n=a.mc, seed=a.seed)}
        rows = [row(budget_of, by[i]) for i in ORDER]
        show(rows)
        failed = [r["id"] for r in rows if not r["passed"]]
        print("  %s" % ("all six requirements met" if not failed else "not met: " + ", ".join(failed)))
        for t in ORACLE:
            x = L.mask(cal + [n for n in ORACLE if n != t])
            by = {m["id"]: m for m in L.monte_carlo(inst, x, n=a.mc, seed=a.seed)}
            failed = [i for i in ORDER if not by[i]["pass_mc"]]
            print("  without %-18s %s" % (t, "still all met" if not failed else "not met: " + ", ".join(failed)))

    print("\nrobustness: gym surrogate on seed 0 (the delivered budget) and %d perturbed draws"
          " (every prior, log-normal sigma %.2f)" % (a.seeds, TB.PERTURB))
    for tag, names in (("delivered point", cal), ("delivered point + oracle tightenings", cal + list(ORACLE))):
        x = L.mask(names)
        passed, fails = 0, {}
        for seed in range(a.seeds + 1):
            m = L.margins(L.values(TB.Instance(L, seed), x[None, :]))[0]
            ok = bool(np.all(m >= 0.0))
            passed += ok
            if not ok and seed:
                for r, mm in zip(L.reqs, m):
                    if mm < 0.0:
                        fails[r.id] = fails.get(r.id, 0) + 1
        print("  %-38s passes on %d of %d draws%s" % (
            tag, passed, a.seeds + 1,
            "" if not fails else "; fails " + ", ".join("%s on %d" % (k, v) for k, v in sorted(fails.items()))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
