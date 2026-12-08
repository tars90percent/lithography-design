"""Self-checks of the training environment (no Blender).  Run: python3 euvds/gym/verify_gym.py

Every design rule of the knowledge base that names this file is checked here, together with
the scoring, the determinism, the bounds, the absence of leaks and the budget surrogate.
The last section reads euvds/gym/results/results.json (if it exists) and checks that the learner
beats the random agent on every stage.
"""
import json
import math
import os
import sys

import numpy as np
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                 # the euvds package directory
PROJECT = os.path.dirname(ROOT)
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)

from euvds.budgets import budget_models as BM                    # noqa: E402
from euvds.budgets import error_budget as EB                     # noqa: E402
from euvds.model import params as P                              # noqa: E402
from euvds.gym import analysis as AN                             # noqa: E402
from euvds.gym import curriculum as C                            # noqa: E402
from euvds.gym import plant as PL                                # noqa: E402
from euvds.gym import tasks_budget as TB                         # noqa: E402
from euvds.gym import tasks_diagnose as TD                       # noqa: E402
from euvds.gym import tasks_experiment as TE                     # noqa: E402
from euvds.gym import tasks_production as TP                     # noqa: E402
from euvds.gym import tasks_review as TR                         # noqa: E402
from euvds.gym.agents import GreedyAgent, OracleAgent, RandomAgent  # noqa: E402

CH = PL.CH_INDEX
BEAM = [CH[c] for c in ("spot", "angle", "lat2", "lat3", "lat4", "lat5", "lat6", "ret")]
NAMES = []
fails = []


def check(name, ok, detail=""):
    print("  %-4s %-68s %s" % ("ok" if ok else "FAIL", name, detail))
    NAMES.append(name)
    if not ok:
        fails.append(name)


def dev(off):
    """Noise-free sensor deviations from the nominal layout."""
    return PL.channel_values(off)[:, 0] - PL.NOMINAL_CH


def fingerprint(name, level, seed):
    """A few numbers that identify one episode of a task (the hidden part included)."""
    task = C.make_task(name, level)
    if name == "review":
        docs = task.reset(seed)
        return tuple((d["header"]["limit"], d["header"]["total"], tuple(r["id"] for r in d["rows"])) for d in docs)
    obs = task.reset(seed)
    if name == "experiment":
        return tuple(obs["reading"].values()) + tuple(c for c, _ in task.faults)
    if name == "budget":
        return tuple(r["value"] for r in obs["requirements"])
    if name == "production":
        return tuple(obs["spot"][:8]) + tuple(obs["dose"][:8])
    return tuple(obs["reading"]) + tuple(c for c, _ in task.faults)


def scaled(R, s):
    """All six mirrors scaled by s about the point R: an expansion about any fixed point."""
    off = {}
    for m in BM.ILS:
        px, pz = getattr(P, m)
        off["dx_" + m] = s * (px - R[0])
        off["dz_" + m] = s * (pz - R[1])
    return off


# ----------------------------------------------------------------------------- physics
def physics():
    print("plant: physics (design rules of the knowledge base)")
    h = 1e-4
    y = dev({"PLASMA_DZ": h})
    check("plasma shift is magnified by M_SC at the intermediate focus",
          abs(y[CH["ifz"]] / h - PL.M_SC) < 1e-9
          and abs(PL.M_SC - (P.COL_A + P.COL_C) / (P.COL_A - P.COL_C)) < 1e-12,
          "%.3f x" % (y[CH["ifz"]] / h))
    y = dev({"IF_ALIGN_DX": h})
    other = np.delete(y, CH["ifx"])
    check("axial shift of the intermediate focus is silent in the beam channels",
          float(np.max(np.abs(other))) < 1e-12 and abs(y[CH["ifx"]] - h) < 1e-15,
          "max %.1e, ifx %.3e m" % (float(np.max(np.abs(other))), y[CH["ifx"]]))
    a = 100e-6
    L1 = math.hypot(P.IL1[0] - P.X_IF, P.IL1[1] - P.SRC_Z)
    y1, y2 = dev({"tilt_IL1": a}), dev({"IF_ALIGN_DZ": 2.0 * L1 * a})
    rel = float(np.max(np.abs(y1[BEAM] - y2[BEAM]) / np.maximum(np.abs(y1[BEAM]), 1e-30)))
    check("condenser tilt and vertical focus shift have the same beam signature",
          rel < 1e-6 and abs(y2[CH["ifz"]] - 2.0 * L1 * a) < 1e-15,
          "max rel. diff %.1e, L = %.3f m" % (rel, L1))
    worst = 0.0
    for c in PL.FAULT_CLASSES:
        if c.kind == "sensor":
            continue
        for m in (c.lo, c.typical(), c.hi):
            worst = max(worst, float(np.max(np.abs(PL.model(PL.expand({c.param: m}))["lat_IL1"]))))
    worst = max(worst, float(np.max(np.abs(PL.model(PL._BUDGET.sample(11, 256))["lat_IL1"]))))
    check("lateral channel of the first mirror is zero for every fault", worst < 1e-12,
          "max %.1e m" % worst)
    y = dev({"RETICLE_TILT": 300e-6})
    other = np.delete(y, CH["ret"])
    check("reticle tilt is silent in the beam channels",
          float(np.max(np.abs(other))) < 1e-12 and abs(y[CH["ret"]] / 300e-6 + 1.0) < 1e-9,
          "max %.1e, incidence %.1f urad" % (float(np.max(np.abs(other))), y[CH["ret"]] * 1e6))
    out = PL.model({})
    col, frac, acc = (float(out["collector_sr"][0]), float(out["accepted_fraction"][0]),
                      float(out["accepted_sr"][0]))
    check("accepted solid angle equals collector times acceptance fraction",
          abs(col * frac - acc) < 1e-12 and abs(acc - 1.89154) < 1e-4,
          "%.4f sr x %.4f = %.4f sr" % (col, frac, acc))

    def sens(p, key, d=1e-3):
        return float(PL.model({p: d})[key][0] - PL.model({p: -d})[key][0]) / (2.0 * d)
    s_c0, s_r = sens("C0_DISTANCE", "accepted_sr"), sens("dr_IL1", "accepted_sr")
    s_col, s_src = sens("COL_R", "accepted_sr"), sens("COL_R", "collector_sr")
    check("sensitivities of the accepted solid angle",
          abs(s_c0 + 3.51) < 0.05 and abs(s_r - 18.4) < 0.3 and abs(s_col + 31.0) < 0.5
          and abs(s_src + 22.3) < 0.3,
          "C0 distance %+.2f, C0 radius %+.1f, collector radius %+.1f (collector %+.1f) sr/m"
          % (s_c0, s_r, s_col, s_src))
    dof = 0.5 * 13.5e-9 / 0.33 ** 2
    lim = next(r.limit for r in EB.load_budget("focus").requirements)
    check("Rayleigh depth of focus", abs(dof - 62.0e-9) < 0.1e-9 and lim <= dof,
          "%.1f nm, budget limit %.0f nm" % (dof * 1e9, lim * 1e9))
    F, IF, s = (P.MASK_FIELD[0], P.MASK_FIELD[2]), (P.X_IF, P.SRC_Z), 15e-6
    y1, y2 = dev(scaled(F, s)), dev({"tilt_IL1": 10e-6})
    rel = float(np.max(np.abs(y1 - y2)) / np.max(np.abs(y1)))
    y3, y4 = dev(scaled(IF, s)), dev({"RETICLE_DX": -1.69415 * s})
    rel2 = float(np.max(np.abs(y3 - y4)) / np.max(np.abs(y3)))
    check("expansion about the reticle end equals a condenser tilt", rel < 1e-3 and rel2 < 1e-3,
          "15 ppm = 10.0001 urad (max rel. diff %.1e); about the focus = a reticle shift (%.1e)" % (rel, rel2))
    y = dev({"VESSEL_EXPANSION": s})
    a = y[CH["angle"]] / 2.0
    k = y[CH["spot"]] - 9.686376 * a
    check("expansion about the vessel centre (the model's own) = tilt + spot shift",
          abs(a / s - 0.2278) < 0.001 and abs(k / s - 0.5128) < 0.001
          and abs(y[CH["ret"]] - y[CH["angle"]]) < 1e-12,
          "tilt %.4f g, shift %.4f g" % (a / s, k / s))


# ----------------------------------------------------------------------------- noise, signatures
def signatures():
    print("plant: noise and signatures")
    task = TD.DiagnoseTask("machine", p_none=1.0)
    D = np.array([(lambda o: (o["reading"] - o["baseline"]) / PL.DIFF_SIGMA)(task.reset(s))
                  for s in range(400)])
    sd, mu = D.std(axis=0, ddof=1), D.mean(axis=0)
    check("a reading after the fault minus one before has the difference noise",
          float(np.max(np.abs(sd - 1.0))) < 0.12 and float(np.max(np.abs(mu))) < 0.15,
          "std %.2f..%.2f, mean %+.2f..%+.2f" % (sd.min(), sd.max(), mu.min(), mu.max()))
    worst, wid = 0.0, ""
    for c in PL.FAULT_CLASSES:
        if c.kind == "sensor":
            continue
        y = dev(PL.expand({c.param: c.lo})) / PL.DIFF_SIGMA
        e = float(np.linalg.norm(y - PL.SIGNATURE_N[c.id] * c.lo) / np.linalg.norm(y))
        if e > worst:
            worst, wid = e, c.id
    check("signatures are first order at the smallest magnitude", worst < 0.03,
          "max rel. error %.1f%% (%s)" % (100.0 * worst, wid))
    check("30 fault classes, 18 on the mirrors, 25 in the engineer's nominal model",
          len(PL.FAULT_CLASSES) == 30 and len(PL.MIRROR_CLASSES) == 18 and len(PL.KNOWN_CLASSES) == 25,
          "%d / %d / %d" % (len(PL.FAULT_CLASSES), len(PL.MIRROR_CLASSES), len(PL.KNOWN_CLASSES)))
    rng = np.random.default_rng(3)
    bad = []
    for c in PL.FAULT_CLASSES:
        ms = np.array([c.sample(rng) for _ in range(400)])
        lo, hi = min(abs(c.lo), abs(c.hi)), max(abs(c.lo), abs(c.hi))
        if np.any(np.abs(ms) < lo) or np.any(np.abs(ms) > hi):
            bad.append(c.id)
        if c.one_sided and np.any(np.sign(ms) != np.sign(c.lo)):
            bad.append(c.id)
    check("fault magnitudes stay inside their class, one-sided classes keep their sign", not bad,
          str(bad) if bad else "COL_R is one-sided (loss of light)")
    d = AN.pairwise_separability()
    dt = AN.pairwise_separability(typical=True)
    w = AN.weakest_pairs(1)[0]
    check("every fault class is separable from every other at its smallest magnitude",
          float(np.min(d)) >= 2.0 and float(np.min(dt)) >= 5.0,
          "weakest %.2f sigma (%s / %s), %.2f sigma at typical magnitudes"
          % (w[0], w[1], w[2], float(np.min(dt))))


# ----------------------------------------------------------------------------- scoring
def scoring():
    print("plant: scoring")
    p = PL.Plant(seed=1, residual=False)
    r0, r1 = p.score([])["reward"], p.score([("IL3_TILT", 50e-6)])["reward"]
    check("no fault: an empty answer scores 1, any answer 0", r0 == 1.0 and r1 == 0.0,
          "%.1f / %.1f" % (r0, r1))
    p = PL.Plant(seed=1, residual=False)
    p.add_fault(PL.CLASS["IL3_TILT"], 60e-6)
    a = p.score([("IL3_TILT", 60e-6)])["reward"]
    b = p.score([("IL3_TILT", 30e-6)])
    c = p.score([("IL4_TILT", 60e-6)])
    check("right class and magnitude 1.0, half the magnitude 0.7, another mirror 0.0",
          abs(a - 1.0) < 1e-9 and abs(b["reward"] - 0.7) < 0.01 and c["root"] == 0.0 and c["outcome"] < 0.2,
          "%.3f / %.3f / %.3f" % (a, b["reward"], c["reward"]))
    p = PL.Plant(seed=1, residual=False)
    p.add_fault(PL.CLASS["IF_DZ"], 100e-6)
    r = p.score([("IL1_TILT", 100e-6 / 2.1)])
    check("an equivalent repair gets most of the outcome but not the root cause",
          r["outcome"] > 0.8 and r["root"] == 0.0,
          "outcome %.3f, root %.1f, reward %.3f" % (r["outcome"], r["root"], r["reward"]))
    p = PL.Plant(seed=1, residual=False)
    p.add_fault(PL.CLASS["SENSOR_LAT4"], 50e-6)
    r = p.score([("SENSOR_LAT4", 50e-6)])
    check("a sensor bias is repaired by recalibration", abs(r["reward"] - 1.0) < 1e-9,
          "%.3f" % r["reward"])
    p = PL.Plant(seed=1, residual=False)
    p.add_fault(PL.CLASS["COL_R"], 2e-3)
    r = p.score([("COL_R", 2e-3)])
    check("a collector fault is repaired by replacement", abs(r["reward"] - 1.0) < 1e-9,
          "%.3f" % r["reward"])


# ----------------------------------------------------------------------------- tasks
def tasks():
    print("tasks: determinism, bounds, no leaks")
    for name, level in C.STAGES:
        task = C.make_task(name, level)
        r1 = C.run(task, RandomAgent(0), 5)[0]
        r2 = C.run(task, RandomAgent(0), 5)[0]
        f1, f2, f3 = (fingerprint(name, level, s) for s in (5, 5, 6))
        check("%s/%s: same seed, same episode and reward; another seed, another episode" % (name, level),
              r1 == r2 and f1 == f2 and f1 != f3, "reward %.4f / %.4f" % (r1, r2))

    lo, hi = 1e9, -1e9
    for level in ("component", "machine"):
        task = TD.DiagnoseTask(level)
        for agent in (RandomAgent(0), OracleAgent(0)):
            for s in range(1, 101):
                r = TD.run_episode(task, agent, s)[0]
                lo, hi = min(lo, r), max(hi, r)
    check("diagnosis: the reward lies in [0, 1]", lo >= 0.0 and hi <= 1.0, "%.3f .. %.3f" % (lo, hi))

    task = TE.ExperimentTask()
    lo, hi, scans = 1e9, -1e9, 0
    for agent in (RandomAgent(0), OracleAgent(0)):
        for s in range(1, 101):
            r, info = TE.run_episode(task, agent, s)
            lo, hi, scans = min(lo, r), max(hi, r), max(scans, info["cost"])
    check("experiment: the reward lies in [-0.24, 1] and at most three scans are bought",
          lo >= -0.08 * 3 - 1e-9 and hi <= 1.0 and scans <= 3.0, "%.3f .. %.3f, %d scans" % (lo, hi, scans))

    for level in ("subsystem", "machine"):
        L = TB.get_level(level)
        lo = -0.75 - 0.02 * float(L.cost.sum())
        task = TB.BudgetTask(level)
        rs = [TB.run_episode(task, RandomAgent(0), s)[0] for s in range(1, 41)]
        check("budget/%s: the reward lies in [%.2f, 1]" % (level, lo),
              min(rs) >= lo - 1e-9 and max(rs) <= 1.0, "%.3f .. %.3f" % (min(rs), max(rs)))

    task = TP.ProductionTask(n_episodes=16)
    obs = task.reset(3)
    h = task.hidden()
    check("production: the observation carries no hidden state",
          not ({"offsets", "drift", "residual", "next"} & set(obs)) and not np.allclose(obs["spot"], h["spot"]),
          "keys %s" % sorted(obs))
    r, done, info = task.step(np.zeros((16, 5)))
    check("production: a step without action costs nothing", bool(np.allclose(r, info["in_spec"].astype(float))),
          "mean %.3f" % float(r.mean()))
    a = np.zeros((16, 5))
    a[:, 3], a[:, 4] = 0.2, 1.0
    r, done, info = task.step(a)
    check("production: maintenance resets the power and the collector for 2.0",
          bool(np.allclose(task.power, 1.0)) and float(task.drift["COL_R"].max()) < 0.45e-3 + 1e-12
          and bool(np.allclose(r, info["in_spec"].astype(float) - 2.0)),
          "power %.2f, collector drift <= %.2f mm" % (float(task.power.max()), task.drift["COL_R"].max() * 1e3))

    for level in ("component", "machine"):
        task = TR.ReviewTask(level)
        lo, hi = 1e9, -1e9
        for s in range(1, 61):
            for agent in (RandomAgent(0), OracleAgent(0)):
                r = TR.run_episode(task, agent, s)[0]
                lo, hi = min(lo, r), max(hi, r)
        check("review/%s: the reward lies in [-1, 1]" % level, lo >= -1.0 and hi <= 1.0,
              "%.3f .. %.3f" % (lo, hi))

    task = TD.DiagnoseTask("machine")
    o = task.reset(4)
    clean = task.plant.readout(noise=False)
    check("diagnosis: the observation carries no hidden state",
          not ({"faults", "plant", "residual", "offsets"} & set(o)) and not np.allclose(o["reading"], clean),
          "keys %s" % sorted(o))
    task = TE.ExperimentTask()
    o = task.reset(4)
    GreedyAgent(0).bind(task)
    task.step(("scan", "lat"))
    o2 = task.obs()
    check("experiment: a scan is paid for and shows in the next observation",
          len(o2["reading"]) == 8 and abs(o2["cost"] - 1.0) < 1e-12 and "lat2" in o2["reading"],
          "%d channels, cost %.1f" % (len(o2["reading"]), o2["cost"]))
    task = TB.BudgetTask("machine")
    st = task.reset(0)
    raw = min(r["margin"] for r in st["requirements"])
    check("budget: seed 0 uses the tolerances of the delivered budget files, nothing calibrated",
          all(np.allclose(f, 1.0) for f in task.inst.factors.values()) and raw < 0.0,
          "worst raw margin %.2f" % raw)
    failed = []
    for name in ("optical_path", "overlay", "focus"):
        for r in EB.run(EB.load_budget(name), 20000, 7, None, plots=False)["requirements"]:
            if not r["pass_mc"]:
                failed.append(r["id"])
    check("the delivered budgets (after the factory calibration) fail three requirements",
          sorted(failed) == ["REQ-FOCUS-3SIGMA", "REQ-ILL-SPOT", "REQ-OVL-3SIGMA"], ", ".join(sorted(failed)))


# ----------------------------------------------------------------------------- budget surrogate
def budget():
    print("budget: surrogate against the engine's Monte Carlo, oracle and greedy")
    for level in ("subsystem", "machine"):
        task = TB.BudgetTask(level)
        task.reset(0)
        L = task.L
        x, best = L.best(task.inst)
        rel = 0.0
        for xx in (x, L.mask([])):
            mc = L.monte_carlo(task.inst, xx, n=20000, seed=7)
            val = L.values(task.inst, xx[None, :])[0]
            rel = max(rel, max(abs(m["mc_value"] - val[k]) / max(abs(val[k]), 1e-30) for k, m in enumerate(mc)))
        check("budget/%s: the surrogate agrees with the engine's Monte Carlo" % level, rel < 0.03,
              "max rel. diff %.2f%% over %d requirements, oracle set and raw priors" % (100.0 * rel, len(mc)))
        g = L.score(task.inst, L.greedy(task.inst))[0]
        raw = L.score(task.inst, L.mask([]))[0]
        check("budget/%s: oracle >= greedy >= raw priors" % level, best >= g - 1e-12 and g > raw,
              "%.3f / %.3f / %.3f, %s (cost %d)"
              % (best, g, raw, ", ".join(L.names_of(x)), int(L.cost[x].sum())))


# ----------------------------------------------------------------------------- review generator
def review():
    print("review: the generator plants exactly one defect per document")
    for level in ("component", "machine"):
        task = TR.ReviewTask(level)
        kinds, ok, n, score = set(), True, 0, 1.0
        for s in range(1, 41):
            docs = task.reset(s)
            flags = [(d, r, k) for d, doc in enumerate(docs) for r, k in TR.check_document(doc)]
            for d, doc in enumerate(docs):
                ok &= TR.check_document(doc) == [(task.defects[d][1], task.defects[d][2])]
                kinds.add(task.defects[d][2])
                n += 1
            score = min(score, TR.score(task.defects, flags))
        check("review/%s: the checklist finds exactly the planted defect in every document" % level,
              ok and score == 1.0 and len(task.defects) == len(docs),
              "%d documents, %d kinds, score %.1f" % (n, len(kinds), score))
    check("all eight defect kinds are generated", len(kinds) == len(TR.DEFECTS),
          ", ".join(sorted(kinds)))
    doc = TR.ReviewTask("component").reset(1)[0]
    txt = TR.text(doc)
    check("a document renders as text with one line per row",
          doc["requirements"][0]["id"] in txt and len(txt.splitlines()) == len(doc["rows"]) + 3,
          "%d lines" % len(txt.splitlines()))


# ----------------------------------------------------------------------------- knowledge base
def knowledge():
    print("knowledge base: links")
    with open(os.path.join(ROOT, "knowledge", "index.json"), encoding="utf-8") as f:
        idx = json.load(f)["entries"]
    ids = {e["id"] for e in idx}
    nok = [c.id for c in PL.FAULT_CLASSES if not c.knowledge]
    check("every fault class is linked to a knowledge entry", not nok, str(nok) if nok else "30 classes")
    with open(os.path.join(ROOT, "knowledge", "model_faults.yaml"), encoding="utf-8") as f:
        mf = yaml.safe_load(f)["entries"]
    bad = sorted({r for e in mf for r in (e.get("related") or []) if r not in ids})
    check("every related id of the fault library exists in the knowledge base", not bad, str(bad))
    with open(os.path.join(ROOT, "knowledge", "design_rules.yaml"), encoding="utf-8") as f:
        rules = yaml.safe_load(f)["entries"]
    named = [e["check"].split('"')[1] for e in rules if e.get("check", "").startswith("verify_gym.py")]
    missing = [n for n in named if n not in NAMES]
    check("every rule that names verify_gym.py is checked here", not missing and len(named) >= 10,
          "%d rules%s" % (len(named), ", missing " + str(missing) if missing else ""))
    files = {"gym:plant": "gym/plant.py", "gym:production": "gym/tasks_production.py",
             "budget:optical_path": "budgets/optical_path.yaml", "budget:overlay": "budgets/overlay.yaml",
             "budget:focus": "budgets/focus.yaml"}
    used = {u for e in idx for u in (e.get("used_by") or []) if u not in ("none", "reality_check")}
    gone = sorted(u for u in used if u not in files or not os.path.exists(os.path.join(ROOT, files[u])))
    check("every module a knowledge entry is used by exists", not gone, str(gone) if gone else ", ".join(sorted(used)))


# ----------------------------------------------------------------------------- results
def results():
    path = os.path.join(HERE, "results", "results.json")
    if not os.path.exists(path):
        print("results: euvds/gym/results/results.json not found (run euvds/gym/run_gym.py) - skipped")
        return
    print("results: euvds/gym/results/results.json")
    with open(path, encoding="utf-8") as f:
        res = json.load(f)["results"]
    for name, level in C.STAGES:
        key = C.stage_key(name, level)
        r = res[key]
        fmt = "%.2f" if name == "production" else "%.3f"
        check("%s: learner > random, oracle >= learner" % key,
              r["learner"]["mean"] > r["random"]["mean"] and r["oracle"]["mean"] >= r["learner"]["mean"] - 1e-9,
              "random %s, greedy %s, learner %s, oracle %s"
              % tuple(fmt % r[a]["mean"] for a in ("random", "greedy", "learner", "oracle")))


def main():
    physics()
    signatures()
    scoring()
    tasks()
    budget()
    review()
    knowledge()
    results()
    print("%d check(s) failed" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
