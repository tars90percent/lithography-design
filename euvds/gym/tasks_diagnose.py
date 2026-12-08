"""Diagnosis and repair: one set of measurements, one answer.

component level: one fault on one illuminator mirror (18 classes), no false alarms.
machine level:   one or two faults from all 30 classes, 10 % false alarms.

The reward comes from the plant.  The repair implied by the diagnosis is applied to the hidden
state, and the share of the fault's signature that it removes is measured (Plant.score):
0.6 x outcome + 0.4 x root cause.  A wrong class with an equivalent repair (a tilt of the
condenser for a shift of the focus) gets the outcome but not the root cause.
"""
import numpy as np

from euvds.gym.plant import CLASS, CH_NAMES, DIFF_SIGMA, FAULT_CLASSES, MIRROR_CLASSES, Plant

ALL_CLASSES = [c.id for c in FAULT_CLASSES]


def difference(obs):
    """(reading - baseline) in sigmas of the difference; also the mask of measured channels."""
    base = np.asarray(obs["baseline"], dtype=float)
    reading = obs["reading"]
    if isinstance(reading, dict):
        y = np.zeros(len(CH_NAMES))
        mask = np.zeros(len(CH_NAMES), dtype=bool)
        for i, ch in enumerate(CH_NAMES):
            if ch in reading:
                y[i] = (reading[ch] - base[i]) / DIFF_SIGMA[i]
                mask[i] = True
        return y, mask
    return (np.asarray(reading, dtype=float) - base) / DIFF_SIGMA, np.ones(len(CH_NAMES), dtype=bool)


def noise_level(k):
    """Per-channel level, in units of the difference variance, that pure noise exceeds
    with about 3e-5 probability for k measured channels."""
    return 1.0 + 4.0 * np.sqrt(2.0 / max(k, 1))


class DiagnoseTask:
    def __init__(self, level="component", p_none=0.1, p_double=0.4):
        if level not in ("component", "machine"):
            raise ValueError("level must be component or machine")
        self.level = level
        self.p_none = 0.0 if level == "component" else p_none
        self.p_double = p_double if level == "machine" else 0.0
        self.classes = tuple(MIRROR_CLASSES if level == "component" else ALL_CLASSES)

    def reset(self, seed):
        self.seed = int(seed)
        self.rng = np.random.default_rng(self.seed)
        self.plant = Plant(seed=self.seed)
        self.baseline = self.plant.readout()                 # the machine before the fault
        self.faults = []
        if self.rng.random() >= self.p_none:
            n = 2 if self.rng.random() < self.p_double else 1
            chosen = []
            for _ in range(n):                                # at most one fault per element
                pool = [c for c in self.classes if all(CLASS[c].element != CLASS[k].element for k in chosen)]
                chosen.append(pool[int(self.rng.integers(len(pool)))])
            for c in chosen:
                self.faults.append((c, CLASS[c].sample(self.rng)))
            for c, m in self.faults:
                self.plant.add_fault(CLASS[c], m)
        self.reading = self.plant.readout()
        return self.obs()

    def obs(self):
        return {"baseline": self.baseline.copy(), "reading": self.reading.copy(), "classes": self.classes,
                "level": self.level, "sigma": DIFF_SIGMA}

    def step(self, hyps):
        res = self.plant.score(hyps)
        info = dict(res)
        info["faults"] = list(self.faults)
        return res["reward"], True, info


def run_episode(task, agent, seed):
    obs = task.reset(seed)
    agent.bind(task)
    hyps = agent.diagnose(obs)
    reward, done, info = task.step(hyps)
    agent.observe(obs, hyps, reward, info)
    return reward, info
