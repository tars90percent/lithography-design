"""Experiment design: an alarm, three free sensors, four scans that cost time.

The three production sensors (spot, angle, dose) are read for free.  Everything else has to be
bought: the landing positions on the mirrors (lat), the position of the intermediate focus
(if), the collector solid angle (src) and the incidence angle on the reticle (ret).  The
episode ends when the agent submits a diagnosis.

reward = diagnosis reward (Plant.score) - cost_weight x number of scans
"""
import math

import numpy as np

from euvds.gym.plant import CH_INDEX, CLASS, CH_NAMES, DIFF_SIGMA, FREE, SCANS, SCAN_COST, Plant
from euvds.gym.tasks_diagnose import ALL_CLASSES, difference

ACTIONS = ("scan:lat", "scan:if", "scan:src", "scan:ret", "submit")
RBF_CENTRES = (0.75, 1.75, 2.75, 3.75, 4.75, 5.75, 6.75, 7.75)
N_FEATURES = 3 + len(RBF_CENTRES) + 4 + 2


class ExperimentTask:
    def __init__(self, level="subsystem", p_none=0.1, cost_weight=0.08, max_scans=3):
        if level != "subsystem":
            raise ValueError("the experiment task has one level: subsystem")
        self.level = level
        self.p_none, self.cost_weight, self.max_scans = p_none, cost_weight, max_scans

    def reset(self, seed):
        self.seed = int(seed)
        self.rng = np.random.default_rng(self.seed)
        self.plant = Plant(seed=self.seed)
        self.baseline = self.plant.readout()                 # last alignment scan before the alarm
        self.faults = []
        if self.rng.random() >= self.p_none:
            c = ALL_CLASSES[int(self.rng.integers(len(ALL_CLASSES)))]
            self.faults.append((c, CLASS[c].sample(self.rng)))
            self.plant.add_fault(CLASS[c], self.faults[0][1])
        self.have = set(FREE)
        self.done = set()
        self.cost = 0.0
        r = self.plant.readout()
        self.reading = {ch: float(r[CH_INDEX[ch]]) for ch in FREE}
        return self.obs()

    def obs(self):
        return {"baseline": self.baseline.copy(), "reading": dict(self.reading),
                "have": tuple(ch for ch in CH_NAMES if ch in self.have), "done": tuple(sorted(self.done)),
                "cost": self.cost, "sigma": DIFF_SIGMA, "level": "subsystem", "classes": tuple(ALL_CLASSES)}

    def step(self, action):
        if action[0] == "scan" and action[1] in SCANS and action[1] not in self.done \
                and len(self.done) < self.max_scans:
            name = action[1]
            self.done.add(name)
            self.have.update(SCANS[name])
            self.cost += SCAN_COST[name]
            r = self.plant.readout()
            for ch in FREE + SCANS[name]:
                self.reading[ch] = float(r[CH_INDEX[ch]])
            return 0.0, False, {"cost": self.cost}
        hyps = action[1] if action[0] == "submit" else []
        res = self.plant.score(hyps)
        info = dict(res)
        info.update({"cost": self.cost, "faults": list(self.faults)})
        return res["reward"] - self.cost_weight * self.cost, True, info


def features(obs):
    """What the scan policy sees: which free sensors are active, how the spot and the angle
    relate, which scans are already done, and whether everything is quiet."""
    y, _ = difference(obs)
    act = [math.tanh(abs(y[CH_INDEX[ch]]) / 6.0) for ch in FREE]
    ratio = abs(y[CH_INDEX["spot"]]) / abs(y[CH_INDEX["angle"]]) if abs(y[CH_INDEX["angle"]]) > 4.0 else 0.0
    rbf = [math.exp(-0.5 * ((ratio - c) / 0.6) ** 2) for c in RBF_CENTRES]
    done = [1.0 if s in obs["done"] else 0.0 for s in SCANS]
    quiet = 1.0 if max(act) < 0.3 else 0.0
    return np.array(act + rbf + done + [quiet, 1.0])


def run_episode(task, agent, seed, max_steps=4):
    obs = task.reset(seed)
    agent.bind(task)
    history = []
    reward, info = 0.0, {}
    for _ in range(max_steps):
        action = agent.act_experiment(obs)
        history.append((obs, action))
        reward, done, info = task.step(action)
        if done:
            break
        obs = task.obs()                 # the scan is in the reading now
    else:
        action = ("submit", agent.diagnose(obs))
        history.append((obs, action))
        reward, done, info = task.step(action)
    agent.observe(history, action[1], reward, info)
    return reward, info
