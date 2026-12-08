"""The linear production policy that was tried first and abandoned.

A policy tanh(W x) over the twelve features of production_features, trained by the
cross-entropy method on the reward alone, does not learn the production task: with 30
iterations, 48 samples per iteration and four training seeds it reaches a held-out return
of about 2.8, against 11.4 for the greedy heuristic and 37.4 for the oracle.  A linear
policy can represent a good controller - the least-squares control law written in these
features reaches about 33 without maintenance - so the failure is the search, not the
policy class: sixty weights, a noisy objective and a narrow elite.

    python3 euvds/gym/linear_policy_experiment.py            # about four minutes
    python3 euvds/gym/linear_policy_experiment.py wider      # 40 iterations, 64 samples

The controller that replaced it is ProductionController in euvds/gym/agents.py.
"""
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)

from euvds.gym import tasks_production as TP          # noqa: E402
from euvds.gym.agents import CEM, production_action   # noqa: E402

CONFIGS = {"wide": (30, 48, 8, 4, 1.0), "wider": (40, 64, 8, 4, 1.5)}
N_TRAIN_MACHINES = 48


def rollout(task, W, seed):
    obs = task.reset(seed)
    total = np.zeros(task.n)
    for _ in range(task.horizon):
        r, done, info = task.step(production_action(obs, W))
        total += r
        obs = task.obs()
    return float(total.mean())


def main(argv):
    names = argv or ["wide"]
    train = TP.ProductionTask(n_episodes=N_TRAIN_MACHINES)
    test = TP.ProductionTask(n_episodes=64)
    for name in names:
        iters, pop, elite, n_train, std = CONFIGS[name]
        t0 = time.time()
        cem = CEM((12, 5), seed=0, pop=pop, elite=elite, iters=iters)
        cem.std = np.full(cem.shape, std)
        seeds = [4000 + i for i in range(n_train)]
        for _ in range(iters):
            W = cem.sample()
            cem.update(W, [float(np.mean([rollout(train, w, s) for s in seeds])) for w in W])
        per = [rollout(test, cem.mean, s) for s in (1, 2, 3, 4)]
        print("%-6s %d iterations, %d samples, %d seeds, initial std %.1f: elite %.2f, held-out %.2f %s (%.0f s)"
              % (name, iters, pop, n_train, std, cem.history[-1], float(np.mean(per)), np.round(per, 2),
                 time.time() - t0), flush=True)
        print("   history", np.round(cem.history, 2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
