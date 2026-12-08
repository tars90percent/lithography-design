"""The curriculum: eight stages from one mirror to the whole machine.

Each stage is a task at a level.  The learner is trained on training seeds and every agent is
then evaluated on held-out seeds.  The Diagnoser's dictionary is carried across the stages.

    diagnose/component   one fault on one illuminator mirror (18 classes)
    experiment/subsystem which scan to buy before diagnosing (30 classes, 3 scans)
    diagnose/machine     one or two faults anywhere, 10 % false alarms (30 classes)
    budget/subsystem     close the optical path budget from the raw priors (16 packages)
    budget/machine       close optical path + overlay + focus (23 packages)
    production/machine   hold 64 machines in spec under drift, schedule maintenance
    review/component     find the planted defect in one budget document
    review/machine       find three defects in three documents
"""
import time

import numpy as np

from euvds.gym import tasks_budget as TB
from euvds.gym import tasks_diagnose as TD
from euvds.gym import tasks_experiment as TE
from euvds.gym import tasks_production as TP
from euvds.gym import tasks_review as TR
from euvds.gym.agents import GreedyAgent, IdealObserver, Learner, OracleAgent, RandomAgent
from euvds.gym.tasks_budget import budget_features

STAGES = (("diagnose", "component"), ("experiment", "subsystem"), ("diagnose", "machine"),
          ("budget", "subsystem"), ("budget", "machine"), ("production", "machine"),
          ("review", "component"), ("review", "machine"))
TASKS = {"diagnose": TD.DiagnoseTask, "experiment": TE.ExperimentTask, "budget": TB.BudgetTask,
         "production": TP.ProductionTask, "review": TR.ReviewTask}
RUN = {"diagnose": TD.run_episode, "experiment": TE.run_episode, "budget": TB.run_episode,
       "production": TP.run_episode, "review": TR.run_episode}
AGENTS = {"random": RandomAgent, "greedy": GreedyAgent, "ideal": IdealObserver, "oracle": OracleAgent}
IDEAL_STAGES = (("diagnose", "component"), ("diagnose", "machine"), ("experiment", "subsystem"))
N_PROD = 64                 # machines per production batch
THETAS = np.arange(1.02, 1.31, 0.02)
GAINS = (0.02, 0.05, 0.10, 0.20)   # scan-gain thresholds of the ideal observer


def stage_key(name, level):
    return "%s/%s" % (name, level)


def make_task(name, level):
    return TP.ProductionTask(level, n_episodes=N_PROD) if name == "production" else TASKS[name](level)


def evaluate(task, agent, seeds):
    rs = np.array([run(task, agent, s)[0] for s in seeds], dtype=float)
    return {"mean": float(rs.mean()), "sem": float(rs.std(ddof=1) / np.sqrt(len(rs))) if len(rs) > 1 else 0.0,
            "min": float(rs.min()), "max": float(rs.max()), "n": int(len(rs))}


def task_name(task):
    return type(task).__name__.replace("Task", "").lower()


def run(task, agent, seed):
    return RUN[task_name(task)](task, agent, seed)


def eval_seeds(name, level, quick=False):
    if name == "budget":
        n = 4 if quick else (100 if level == "subsystem" else 12)
    elif name == "production":
        n = 2 if quick else 4
    else:
        n = 40 if quick else 300
    return list(range(1, n + 1))


# ----------------------------------------------------------------------------- training
def train_diagnose(learner, level, episodes, seed0=1000):
    task = TD.DiagnoseTask(level)
    return [TD.run_episode(task, learner, seed0 + i)[0] for i in range(episodes)]


def train_experiment(learner, warmup, n_train, seed0=2000):
    """The Diagnoser first sees every class (the scan policy is still random), then it is
    frozen and the scan policy is trained by the cross-entropy method."""
    task = TE.ExperimentTask()
    curve = [TE.run_episode(task, learner, seed0 + i)[0] for i in range(warmup)]
    learner.diagnoser.frozen = True
    cem = learner.scan
    cem.pop, cem.elite, cem.iters = 32, 6, 12
    seeds = [seed0 + 5000 + i for i in range(n_train)]
    for _ in range(cem.iters):
        W = cem.sample()
        scores = []
        for w in W:
            learner.scan.mean = w
            scores.append(float(np.mean([TE.run_episode(task, learner, s)[0] for s in seeds])))
        cem.update(W, scores)
    learner.diagnoser.frozen = False
    return curve, list(cem.history)


def train_budget(learner, level, n_train, seed0=3000):
    task = TB.BudgetTask(level)
    L = task.L
    feats = []
    for i in range(n_train):
        state = task.reset(seed0 + i)
        feats.append((budget_features(task, state), task.inst))
    cem = learner.budget[level]
    for _ in range(cem.iters):
        W = cem.sample()
        scores = []
        for w in W:
            scores.append(float(np.mean([L.score(inst, F @ w > 0.0)[0] for F, inst in feats])))
        cem.update(W, scores)
    return list(cem.history)


def production_rollout(task, agent, seed):
    obs = task.reset(seed)
    agent.bind(task)
    total = np.zeros(task.n)
    for _ in range(task.horizon):
        r, done, info = task.step(agent.act_production(obs))
        total += r
        obs = task.obs()
    return float(total.mean())


def train_production(learner, episodes, n_train=2, seed0=4000, thetas=THETAS[::2], deadbands=(0.3, 0.5, 0.7)):
    """The controller identifies the machine while it runs (probing until it knows the
    response), then its maintenance threshold and its deadband are tuned on training seeds.
    Returns the return of every training episode and the best return found so far."""
    task = TP.ProductionTask(n_episodes=48)
    ctl = learner.controller
    curve = [production_rollout(task, ctl, seed0 + i) for i in range(episodes)]
    seeds = [seed0 + 500 + i for i in range(n_train)]
    best, tuning = (-1e9, ctl.theta, ctl.deadband), []
    for th in thetas:
        for db in deadbands:
            ctl.theta, ctl.deadband = float(th), float(db)
            m = float(np.mean([production_rollout(task, ctl, s) for s in seeds]))
            if m > best[0]:
                best = (m, float(th), float(db))
            tuning.append(best[0])
    ctl.theta, ctl.deadband = best[1], best[2]
    return curve, tuning


def train_review(learner, level, episodes, seed0=5000):
    task = TR.ReviewTask(level)
    return [TR.run_episode(task, learner, seed0 + i)[0] for i in range(episodes)]


def tune_oracle(task, seeds, thetas=THETAS):
    """The maintenance threshold of the oracle: the power it would need before it calls for a
    new collector."""
    best = (-1e9, float(thetas[0]))
    for th in thetas:
        m = float(np.mean([TP.run_episode(task, OracleAgent(theta=float(th)), s)[0] for s in seeds]))
        if m > best[0]:
            best = (m, float(th))
    return best[1]


def tune_ideal(task, seeds, gains=GAINS):
    """The scan-gain threshold of the ideal observer: it buys a scan only when the bound on
    the pairwise error drops by more than this."""
    best = (-1e9, float(gains[0]))
    for g in gains:
        m = float(np.mean([run(task, IdealObserver(0, gain=g), s)[0] for s in seeds]))
        if m > best[0]:
            best = (m, float(g))
    return best[1]


def run_curriculum(learner=None, quick=False, verbose=True):
    """Train the learner through all eight stages.  Returns the learner and the curves."""
    learner = learner or Learner(seed=0)
    curves = {}

    def say(msg):
        if verbose:
            print(msg, flush=True)
    t0 = time.time()
    curves["diagnose/component"] = {"kind": "episodes", "reward": train_diagnose(learner, "component", 120 if quick else 600)}
    say("diagnose/component   %d episodes, last 50: %.3f  (%.0f s)" % (
        len(curves["diagnose/component"]["reward"]), np.mean(curves["diagnose/component"]["reward"][-50:]), time.time() - t0))
    warm, hist = train_experiment(learner, 150 if quick else 600, 2 if quick else 24)
    curves["experiment/subsystem"] = {"kind": "episodes", "reward": warm, "cem": hist}
    say("experiment/subsystem warm-up %d episodes, scan policy elite %.3f  (%.0f s)" % (len(warm), hist[-1], time.time() - t0))
    curves["diagnose/machine"] = {"kind": "episodes", "reward": train_diagnose(learner, "machine", 300 if quick else 1500)}
    say("diagnose/machine     %d episodes, last 50: %.3f  (%.0f s)" % (
        len(curves["diagnose/machine"]["reward"]), np.mean(curves["diagnose/machine"]["reward"][-50:]), time.time() - t0))
    for level in ("subsystem", "machine"):
        hist = train_budget(learner, level, 6 if quick else 24)
        curves["budget/" + level] = {"kind": "cem", "cem": hist}
        say("budget/%-9s    elite %.3f  (%.0f s)" % (level, hist[-1], time.time() - t0))
    curve, tuning = train_production(learner, 3 if quick else 12)
    curves["production/machine"] = {"kind": "episodes", "reward": curve, "tuning": tuning}
    say("production/machine   %d episodes, last 5: %.2f, tuned threshold %.2f, deadband %.1f  (%.0f s)"
        % (len(curve), np.mean(curve[-5:]), learner.controller.theta, learner.controller.deadband, time.time() - t0))
    for level in ("component", "machine"):
        curve = train_review(learner, level, 80 if quick else 800)
        curves["review/" + level] = {"kind": "episodes", "reward": curve}
        say("review/%-9s     %d episodes, last 50: %.3f  (%.0f s)" % (level, len(curve), np.mean(curve[-50:]), time.time() - t0))
    return learner, curves


# ----------------------------------------------------------------------------- evaluation
def evaluate_all(learner, quick=False, verbose=True):
    """Every agent on every stage, on held-out seeds."""
    results = {}
    oracle_theta = None
    ideal_gain = None
    for name, level in STAGES:
        key = stage_key(name, level)
        task = make_task(name, level)
        seeds = eval_seeds(name, level, quick)
        agents = {"random": RandomAgent(0), "greedy": GreedyAgent(0), "oracle": OracleAgent(0)}
        if (name, level) in IDEAL_STAGES:
            if ideal_gain is None:
                ideal_gain = tune_ideal(task, [9001, 9002] if not quick else [9001])
            agents["ideal"] = IdealObserver(0, gain=ideal_gain)
        if name == "production":
            if oracle_theta is None:
                oracle_theta = tune_oracle(task, [9001, 9002] if not quick else [9001])
            agents["oracle"].theta = oracle_theta
        agents["learner"] = learner
        learner.frozen = True                             # no probing and no learning on held-out seeds
        results[key] = {label: evaluate(task, agent, seeds) for label, agent in agents.items()}
        learner.frozen = False
        if verbose:
            print("%-20s " % key + "  ".join("%s %.3f" % (k, v["mean"]) for k, v in results[key].items()), flush=True)
    results["_oracle_theta"] = oracle_theta
    results["_ideal_gain"] = ideal_gain
    return results


def production_trace(agent, seeds, n_episodes=N_PROD):
    """In-spec fraction per step and the mean return per drift scenario."""
    task = TP.ProductionTask(n_episodes=n_episodes)
    ok = np.zeros(task.horizon)
    ret, scen = [], []
    frozen = getattr(agent, "frozen", None)
    if frozen is not None:
        agent.frozen = True
    for s in seeds:
        obs = task.reset(s)
        agent.bind(task)
        total = np.zeros(task.n)
        for t in range(task.horizon):
            r, done, info = task.step(agent.act_production(obs))
            total += r
            ok[t] += float(info["in_spec"].mean())
            obs = task.obs()
        ret.append(total)
        scen.append(task.scenario)
    if frozen is not None:
        agent.frozen = frozen
    ret, scen = np.concatenate(ret), np.concatenate(scen)
    names = sorted(set(scen))
    return {"in_spec": ok / len(seeds), "scenarios": names,
            "return": [float(ret[scen == n].mean()) for n in names]}
