"""Production: hold the machine in spec under drift, schedule maintenance.

N machines are simulated in parallel for 40 steps (one step = one lot of wafers).  Each
machine drifts: mirror tilts, mirror positions and the vessel (thermal), the plasma position
(source), the collector (erosion: the usable cap shrinks, the accepted solid angle falls and the
drive laser power has to go up to hold the dose).  The agent sees the three production sensors (spot, angle, dose)
with the plant's sensor noise and moves three actuators and the power, or calls for
maintenance (the collector is replaced: as good as new, power back to 1).

per step   +1      spot, angle and dose are all in spec (true state, no sensor noise)
           -0.002  per actuator moved
           -2.0    x (power - 1)^2
           -2.0    for a maintenance call

The physics is the plant's: budget_models.optical_path with the budget's effective priors as
the machine's own residual errors.  The drift model and the spec limits are hypothetical.
"""
import numpy as np

from euvds.gym import plant as PL

HORIZON = 40
SPEC = {"spot": 60e-6, "angle": 15e-6, "dose": 0.02}           # m, rad, relative dose error
ACTUATORS = ("tilt_IL1", "tilt_IL6", "PLASMA_DZ")
ACT_RANGE = {"tilt_IL1": 500e-6, "tilt_IL6": 500e-6, "PLASMA_DZ": 50e-6}
POWER_RANGE = (1.0, 1.3)
MOVE_COST = 0.002
POWER_COST = 2.0
MAINT_COST = 2.0
SCENARIOS = ("thermal", "plasma", "collector", "thermal+plasma", "plasma+collector",
             "thermal+collector", "all")
NOMINAL_DOSE = float(PL.NOMINAL_CH[PL.CH_INDEX["dose"]])
_I = PL.CH_INDEX


def jacobian():
    """d(spot, angle)/d(actuator) at the nominal layout, shape (2, 3)."""
    J = np.zeros((2, 3))
    for k, p in enumerate(ACTUATORS):
        h = 10e-6 if p.startswith("tilt") else 1e-6
        y = PL.channel_values({p: h})[:, 0] - PL.NOMINAL_CH
        J[0, k], J[1, k] = y[_I["spot"]] / h, y[_I["angle"]] / h
    return J


JAC = jacobian()


class ProductionTask:
    def __init__(self, level="machine", n_episodes=64, horizon=HORIZON, scenarios=SCENARIOS):
        self.level, self.n, self.horizon, self.scenarios = level, int(n_episodes), int(horizon), tuple(scenarios)
        self.reset(0)

    # -- state
    def reset(self, seed):
        rng = np.random.default_rng(int(seed))
        N = self.n
        draws = PL._BUDGET.sample(int(rng.integers(0, 2 ** 31 - 1)), N)
        self.res = {p: np.array(draws[p], dtype=float) for p in PL.PARAMS}
        self.drift = {p: np.zeros(N) for p in PL.PARAMS}
        self.act = {p: np.zeros(N) for p in PL.PARAMS}
        self.power = np.ones(N)
        self.scenario = np.array(self.scenarios)[rng.integers(0, len(self.scenarios), N)]
        self.th = np.array([("thermal" in s or s == "all") for s in self.scenario], dtype=float)
        self.pl = np.array([("plasma" in s or s == "all") for s in self.scenario], dtype=float)
        self.co = np.array([("collector" in s or s == "all") for s in self.scenario], dtype=float)
        self.vessel_rate = rng.uniform(0.2e-6, 0.6e-6, N) * self.th          # per step
        self.col_rate = rng.uniform(0.15e-3, 0.45e-3, N) * self.co           # m of rim radius per step
        # the collector since the last replacement: a larger rim radius is a shallower cap, less light
        self.drift["COL_R"] = rng.uniform(2e-3, 10e-3, N) * self.co
        self.rng = rng
        self.t = 0
        self.n_maint = np.zeros(N)
        self.moves = np.zeros(N)
        self._eval()
        return self.obs()

    def offsets(self):
        return {p: self.res[p] + self.drift[p] + self.act[p] for p in PL.PARAMS}

    def _eval(self):
        y = PL.channel_values(self.offsets()) - PL.NOMINAL_CH[:, None]
        self.spot, self.angle = y[_I["spot"]], y[_I["angle"]]
        self.accepted = y[_I["dose"]] + NOMINAL_DOSE
        self.dose_err = self.power * self.accepted / NOMINAL_DOSE - 1.0

    def obs(self):
        r = self.rng.normal(0.0, 1.0, (3, self.n))
        return {"spot": self.spot + r[0] * PL.SIGMA[_I["spot"]],
                "angle": self.angle + r[1] * PL.SIGMA[_I["angle"]],
                "dose": self.dose_err + r[2] * PL.SIGMA[_I["dose"]] / NOMINAL_DOSE,
                "power": self.power.copy(), "step": self.t, "horizon": self.horizon,
                "act": {p: self.act[p].copy() for p in ACTUATORS}, "spec": dict(SPEC), "n": self.n}

    def hidden(self):
        """What an oracle may read: the true state and the deterministic part of the next drift."""
        nxt = {"VESSEL_EXPANSION": self.th * self.vessel_rate, "COL_R": self.co * self.col_rate}
        return {"offsets": self.offsets(), "next": nxt, "power": self.power, "spot": self.spot,
                "angle": self.angle, "dose_err": self.dose_err, "accepted": self.accepted}

    # -- dynamics
    def _drift(self):
        rng, N = self.rng, self.n
        for i, m in enumerate(PL.BM.ILS):
            s = 1.2e-6 if i == 0 else 0.8e-6
            self.drift["tilt_" + m] += self.th * rng.normal(0.0, s, N)
            self.drift["dx_" + m] += self.th * rng.normal(0.0, 0.5e-6, N)
            self.drift["dz_" + m] += self.th * rng.normal(0.0, 0.5e-6, N)
        self.drift["VESSEL_EXPANSION"] += self.th * (self.vessel_rate + rng.normal(0.0, 0.1e-6, N))
        jump = (rng.random(N) < 0.06) * rng.choice((-1.0, 1.0), N) * rng.uniform(0.3e-6, 1.2e-6, N)
        self.drift["PLASMA_DZ"] += self.pl * (rng.normal(0.0, 0.05e-6, N) + jump)
        self.drift["PLASMA_DX"] += self.pl * rng.normal(0.0, 0.05e-6, N)
        self.drift["COL_R"] += self.co * self.col_rate

    def step(self, action):
        """action: (N, 5) = d tilt_IL1 [rad], d tilt_IL6 [rad], d PLASMA_DZ [m], d power, maintain (0/1)."""
        a = np.asarray(action, dtype=float).reshape(self.n, 5)
        moved = np.any(np.abs(a[:, :3]) > 0.0, axis=1)
        for k, p in enumerate(ACTUATORS):
            self.act[p] = np.clip(self.act[p] + a[:, k], -ACT_RANGE[p], ACT_RANGE[p])
        maint = a[:, 4] > 0.5
        self.power = np.where(maint, 1.0, np.clip(self.power + a[:, 3], *POWER_RANGE))
        self.drift["COL_R"] = np.where(maint, 0.0, self.drift["COL_R"])
        self.n_maint += maint
        self.moves += moved
        self._drift()
        self._eval()
        ok = ((np.abs(self.spot) <= SPEC["spot"]) & (np.abs(self.angle) <= SPEC["angle"])
              & (np.abs(self.dose_err) <= SPEC["dose"]))
        r = (ok - MOVE_COST * moved - POWER_COST * (self.power - 1.0) ** 2 - MAINT_COST * maint)
        self.t += 1
        info = {"in_spec": ok, "maintained": maint, "moved": moved, "power": self.power.copy()}
        return r, self.t >= self.horizon, info


def run_episode(task, agent, seed):
    """One batch of N machines.  Returns the mean return per machine and the per-machine returns."""
    obs = task.reset(seed)
    agent.bind(task)
    total = np.zeros(task.n)
    ok = np.zeros(task.n)
    for _ in range(task.horizon):
        action = agent.act_production(obs)
        r, done, info = task.step(action)
        total += r
        ok += info["in_spec"]
        obs = task.obs()
    agent.observe(None, None, float(total.mean()), None)
    return float(total.mean()), {"returns": total, "in_spec": float(ok.mean() / task.horizon),
                                 "maint": int(task.n_maint.sum()), "moves": int(task.moves.sum()),
                                 "scenario": task.scenario}
