"""Command line: train the learner through the curriculum, evaluate every agent, write the
results and the figures.

    python3 euvds/gym/run_gym.py              # full run, a few minutes
    python3 euvds/gym/run_gym.py --quick      # smoke test, about a minute

Writes results/results.json, results/RESULTS.md and five figures into euvds/gym/results/
(or into --out).
"""
import argparse
import json
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)

import euvds.gym.curriculum as C                                # noqa: E402
from euvds.budgets import error_budget as EB                    # noqa: E402
from euvds.gym import analysis as AN                            # noqa: E402
from euvds.gym import tasks_budget as TB                        # noqa: E402
from euvds.gym.agents import GreedyAgent, OracleAgent           # noqa: E402
from euvds.gym.plant import FAULT_CLASSES                       # noqa: E402

EPISODE_STAGES = ("diagnose/component", "diagnose/machine", "review/component", "review/machine")
CEM_STAGES = ("experiment/subsystem", "budget/subsystem", "budget/machine")
COLOURS = {"random": "#b0b0b0", "greedy": "#4c78a8", "ideal": "#72b7b2", "learner": "#f58518", "oracle": "#54a24b"}


class NoControl:
    """A production policy that never touches the machine."""
    name = "no control"

    def bind(self, task):
        pass

    def act_production(self, obs):
        return np.zeros((obs["n"], 5))


def jsonable(o):
    """json.dump default: numpy scalars and arrays."""
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (np.floating, np.integer, np.bool_)):
        return o.item()
    return float(o)


def running_mean(x, w=25):
    x = np.asarray(x, dtype=float)
    return np.convolve(x, np.ones(w) / w, mode="valid") if len(x) >= w else x


def figure_learning(curves, results, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(2, 4, figsize=(16, 7))
    for ax, key in zip(axes[0], EPISODE_STAGES):
        r = curves[key]["reward"]
        ax.plot(np.arange(len(r)), r, color="#f58518", alpha=0.25, lw=0.6)
        ax.plot(np.arange(24, 24 + len(running_mean(r))), running_mean(r), color="#f58518", lw=1.8, label="learner")
        for a in ("greedy", "oracle"):
            ax.axhline(results[key][a]["mean"], color=COLOURS[a], ls="--", lw=1.2, label=a)
        ax.set_title(key)
        ax.set_xlabel("training episode")
        ax.set_ylim(-0.6, 1.1)
        ax.legend(fontsize=7, loc="lower right")
    for ax, key in zip(axes[1], CEM_STAGES):
        h = curves[key]["cem"]
        ax.plot(np.arange(1, len(h) + 1), h, color="#f58518", lw=1.8, marker="o", ms=3, label="learner (elite mean)")
        for a in ("greedy", "oracle"):
            ax.axhline(results[key][a]["mean"], color=COLOURS[a], ls="--", lw=1.2, label=a)
        ax.set_title(key)
        ax.set_xlabel("cross-entropy iteration")
        ax.legend(fontsize=7, loc="lower right")
        lo = min(ax.get_ylim()[0], results[key]["random"]["mean"])
        ax.set_ylim(lo - 0.05, None)
    ax, key = axes[1][3], "production/machine"
    r, t = curves[key]["reward"], curves[key]["tuning"]
    ax.plot(np.arange(1, len(r) + 1), r, color="#f58518", lw=1.8, marker="o", ms=3, label="learner (training episode)")
    ax.plot(np.arange(len(r) + 1, len(r) + 1 + len(t)), t, color="#e4572e", lw=1.6,
            label="learner (threshold tuning, best so far)")
    for a in ("greedy", "oracle"):
        ax.axhline(results[key][a]["mean"], color=COLOURS[a], ls="--", lw=1.2, label=a)
    ax.set_title(key)
    ax.set_xlabel("training episode / tuning step")
    ax.legend(fontsize=7, loc="lower right")
    lo = min(ax.get_ylim()[0], results[key]["random"]["mean"])
    ax.set_ylim(lo - 0.5, None)
    fig.suptitle("Learning curves: the learner against the greedy heuristic and the oracle (held-out seeds)")
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def figure_baselines(results, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(15, 4.6), gridspec_kw={"width_ratios": [3.2, 1]})
    keys = [C.stage_key(n, l) for n, l in C.STAGES if n != "production"]
    agents = ["random", "greedy", "ideal", "learner", "oracle"]
    x = np.arange(len(keys))
    for k, a in enumerate(agents):
        m = [results[key].get(a, {}).get("mean", np.nan) for key in keys]
        e = [results[key].get(a, {}).get("sem", 0.0) for key in keys]
        axes[0].bar(x + (k - 2) * 0.17, m, 0.16, yerr=e, color=COLOURS[a], label=a, capsize=2)
    axes[0].axhline(0.0, color="k", lw=0.6)
    axes[0].set_xticks(x)
    axes[0].set_xticklabels(keys, rotation=20, ha="right", fontsize=8)
    axes[0].set_ylabel("reward")
    axes[0].legend(fontsize=8, ncol=5)
    axes[0].set_title("Diagnosis, experiment design, budget closure, design review")
    key = "production/machine"
    present = [a for a in agents if a in results[key]]          # no ideal observer on this task
    for k, a in enumerate(present):
        axes[1].bar(k, results[key][a]["mean"], 0.6, yerr=results[key][a]["sem"], color=COLOURS[a], capsize=2)
    axes[1].axhline(0.0, color="k", lw=0.6)
    axes[1].set_xticks(range(len(present)))
    axes[1].set_xticklabels(present, rotation=20, ha="right", fontsize=8)
    axes[1].set_title("Production (return over 40 steps)")
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def figure_production(traces, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(15, 4.6))
    colours = {"no control": "#b0b0b0", "greedy": COLOURS["greedy"], "learner": COLOURS["learner"], "oracle": COLOURS["oracle"]}
    for name, tr in traces.items():
        axes[0].plot(np.arange(1, len(tr["in_spec"]) + 1), tr["in_spec"], color=colours[name], lw=1.8, label=name)
    axes[0].set_xlabel("step (one lot of wafers)")
    axes[0].set_ylabel("fraction of machines in spec")
    axes[0].set_ylim(0.0, 1.02)
    axes[0].legend(fontsize=8)
    axes[0].set_title("Machines in spec (spot, angle and dose)")
    scen = traces["oracle"]["scenarios"]
    x = np.arange(len(scen))
    for k, (name, tr) in enumerate(traces.items()):
        axes[1].bar(x + (k - 1.5) * 0.2, tr["return"], 0.19, color=colours[name], label=name)
    axes[1].axhline(0.0, color="k", lw=0.6)
    axes[1].set_xticks(x)
    axes[1].set_xticklabels(scen, rotation=20, ha="right", fontsize=8)
    axes[1].set_ylabel("return over 40 steps")
    axes[1].legend(fontsize=8)
    axes[1].set_title("Return by drift scenario")
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def figure_budget(nominal, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(15, 4.6))
    for ax, level in zip(axes, ("subsystem", "machine")):
        d = nominal[level]
        x = np.arange(len(d["requirements"]))
        for k, (name, key) in enumerate((("raw priors", "raw"), ("learner", "learner"), ("oracle", "oracle"))):
            ax.bar(x + (k - 1) * 0.26, np.clip(d[key], -1.0, 1.0), 0.24, label=name,
                   color={"raw priors": "#b0b0b0", "learner": COLOURS["learner"], "oracle": COLOURS["oracle"]}[name])
            if key == "raw":                                   # the true margin where the bar is clipped
                for xi, m in zip(x + (k - 1) * 0.26, d[key]):
                    if abs(m) > 1.0:
                        ax.text(xi, -0.97, "%.0f" % m, ha="center", va="bottom", fontsize=7, color="#404040")
        ax.axhline(0.0, color="k", lw=0.8)
        ax.set_xticks(x)
        ax.set_xticklabels(d["requirements"], rotation=20, ha="right", fontsize=8)
        ax.set_ylabel("margin (distance to the limit / limit, clipped to +-1)")
        ax.set_title("Budget closure from the raw tolerances (%s level)" % level)
        ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def figure_separability(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    d = AN.pairwise_separability()
    m = np.minimum(d, d.T)
    ids = [c.id for c in FAULT_CLASSES]
    fig, ax = plt.subplots(figsize=(9, 7.5))
    im = ax.imshow(np.clip(m, 0.0, 30.0), cmap="magma", vmin=0.0, vmax=30.0)
    ax.set_xticks(range(len(ids)))
    ax.set_xticklabels(ids, rotation=90, fontsize=6)
    ax.set_yticks(range(len(ids)))
    ax.set_yticklabels(ids, fontsize=6)
    fig.colorbar(im, ax=ax, label="sigma between the best fits at the smallest magnitudes (clipped at 30)")
    ax.set_title("Fault separability: how far apart two classes are in sensor noise")
    fig.tight_layout()
    fig.savefig(path, dpi=110)
    plt.close(fig)


def delivered():
    """The budget files as delivered (every calibratable contributor at its residual), through
    the engine's own Monte Carlo."""
    out = []
    for name in ("optical_path", "overlay", "focus"):
        b = EB.load_budget(name)
        for r in EB.run(b, 20000, 7, None, plots=False)["requirements"]:
            meta = b.metrics[r["metric"]]
            disp = meta.get("display", meta.get("units", ""))
            k = EB.UNITS[disp] * meta.get("factor", 1)
            out.append({"id": r["id"], "stat": r["stat"], "value": r["mc_value"] * k, "units": disp,
                        "limit": r["limit"] * k, "pass": bool(r["pass_mc"])})
    return out


def budget_nominal(learner):
    """Seed 0 (the tolerances of the budget files, nothing calibrated): margins of every
    requirement for the raw priors, for the learner's package set and for the oracle's."""
    out = {}
    for level in ("subsystem", "machine"):
        task = TB.BudgetTask(level)
        state = task.reset(0)
        L = task.L
        learner.bind(task)
        sets = {"raw": [], "learner": learner.act_budget(state), "oracle": L.names_of(L.best(task.inst)[0])}
        out[level] = {"requirements": [r.id for r in L.reqs],
                      "raw": L.score(task.inst, L.mask(sets["raw"]))[1].tolist(),
                      "learner": L.score(task.inst, L.mask(sets["learner"]))[1].tolist(),
                      "oracle": L.score(task.inst, L.mask(sets["oracle"]))[1].tolist(),
                      "packages": sets, "reward": {k: L.score(task.inst, L.mask(v))[0] for k, v in sets.items()}}
    return out


def write_markdown(path, results, curves, nominal, weak, seconds, quick, delivered_rows, controller):
    L = ["# Gym results", "",
         "Produced by euvds/gym/run_gym.py%s in %.0f s.  Every number is the mean reward on held-out seeds;"
         " SEM in brackets.  Nothing here is ASML data." % (" (quick mode)" if quick else "", seconds), "",
         "| stage | random | greedy | ideal | learner | oracle |", "|---|---|---|---|---|---|"]
    for name, level in C.STAGES:
        key = C.stage_key(name, level)
        cells = []
        for a in ("random", "greedy", "ideal", "learner", "oracle"):
            v = results[key].get(a)
            fmt = "%.2f (%.2f)" if name == "production" else "%.3f (%.3f)"
            cells.append("-" if v is None else fmt % (v["mean"], v["sem"]))
        L.append("| %s | %s |" % (key, " | ".join(cells)))
    L += ["", "## Budget closure from the raw tolerances (seed 0)", "",
          "Seed 0 is the tolerances of the budget files with nothing calibrated; the other seeds perturb"
          " every prior by a log-normal factor (sigma 0.20).", "",
          "| level | package set | cost | reward |", "|---|---|---|---|"]
    for level, d in nominal.items():
        for who in ("raw", "learner", "oracle"):
            cost = sum(p["cost"] for p in TB.PACKAGES[level] if p["name"] in d["packages"][who])
            L.append("| %s | %s: %s | %d | %.3f |" % (level, who, ", ".join(d["packages"][who]) or "(none)", cost,
                                                      d["reward"][who]))
    L += ["", "The same budget files as delivered (every calibratable contributor at its residual), through"
          " the engine's Monte Carlo with 20000 samples:", "",
          "| requirement | stat | value | limit | pass |", "|---|---|---|---|---|"]
    for d in delivered_rows:
        L.append("| %s | %s | %.3g %s | %.3g %s | %s |" % (d["id"], d["stat"], d["value"], d["units"],
                                                          d["limit"], d["units"], "yes" if d["pass"] else "no"))
    L += ["", "## Fault separability", "",
          "Distance in noise sigmas of a difference reading between the best fits of two classes:", "",
          "| sigma | class | against |", "|---|---|---|"]
    for s, a, b, _, _ in weak:
        L.append("| %.2f | %s | %s |" % (s, a, b))
    L += ["", "## Training", "", "| stage | what | last |", "|---|---|---|"]
    for key in EPISODE_STAGES:
        L.append("| %s | mean reward of the last 50 training episodes | %.3f |" % (key, float(np.mean(curves[key]["reward"][-50:]))))
    for key in CEM_STAGES:
        L.append("| %s | elite mean of the last cross-entropy iteration | %.3f |" % (key, curves[key]["cem"][-1]))
    L.append("| production/machine | mean return of the last 5 training episodes | %.2f |"
             % float(np.mean(curves["production/machine"]["reward"][-5:])))
    L += ["", "Oracle maintenance threshold: power needed > %.2f before it calls for a new collector."
          % results["_oracle_theta"],
          "Ideal observer: it buys a scan when the bound on the pairwise error drops by more than %.2f."
          % results["_ideal_gain"],
          "Learner: maintenance when the power needed exceeds %.2f, deadband %.1f of the spec; the response"
          " matrix was identified from %d probes." % (controller["theta"], controller["deadband"],
                                                     controller["probes"]), "",
          "Figures: learning_curves.png, baselines.png, production.png, budget_closure.png, separability.png.", ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Train and evaluate the agents of the EUV gym.")
    ap.add_argument("--quick", action="store_true", help="fewer episodes (a smoke test)")
    ap.add_argument("--out", default=os.path.join(HERE, "results"))
    ap.add_argument("--no-figures", action="store_true")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    t0 = time.time()
    learner, curves = C.run_curriculum(quick=a.quick)
    t_train = time.time() - t0
    results = C.evaluate_all(learner, quick=a.quick)
    weak = AN.weakest_pairs(8)
    nominal = budget_nominal(learner)
    traces = {}
    if not a.no_figures:
        seeds = [7001, 7002] if a.quick else [7001, 7002, 7003, 7004]
        for name, agent in (("no control", NoControl()), ("greedy", GreedyAgent(0)), ("learner", learner),
                            ("oracle", OracleAgent(0, theta=results["_oracle_theta"]))):
            traces[name] = C.production_trace(agent, seeds)
        figure_learning(curves, results, os.path.join(a.out, "learning_curves.png"))
        figure_baselines(results, os.path.join(a.out, "baselines.png"))
        figure_production(traces, os.path.join(a.out, "production.png"))
        figure_budget(nominal, os.path.join(a.out, "budget_closure.png"))
        figure_separability(os.path.join(a.out, "separability.png"))
    seconds = time.time() - t0
    delivered_rows = delivered()
    controller = learner.controller.describe()
    payload = {"quick": a.quick, "seconds": seconds, "train_seconds": t_train, "results": results,
               "curves": curves, "budget_nominal": nominal, "weakest_pairs": weak, "production": traces,
               "delivered": delivered_rows, "controller": controller}
    with open(os.path.join(a.out, "results.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=1, default=jsonable)
    write_markdown(os.path.join(a.out, "RESULTS.md"), results, curves, nominal, weak, seconds, a.quick,
                   delivered_rows, controller)
    print("wrote %s (%.0f s)" % (a.out, seconds))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
