"""Agents: random, greedy, ideal observer, oracle, and the learners.

Baselines
  Random          guesses
  Greedy          the obvious heuristic of each task: the nominal fault dictionary over the
                  known classes, every scan, greedy package selection, one knob at a time,
                  the rule-based review checklist
  IdealObserver   Bayesian observer with the nominal physics (diagnosis, experiment design)
  Oracle          reads the hidden state
Learners (trained in curriculum.py, all from post-mortems or from the reward alone)
  Diagnoser           learns the fault dictionary from the post-mortem of each episode
  ScanPolicy          cross-entropy method over the experiment features
  BudgetPolicy        cross-entropy method over the package features
  ProductionController  identifies the machine's response from its own probes, then controls it
  ReviewClassifier    one binary logistic detector per defect type on the document features

Every agent implements bind(task) and the act_* / observe methods of the five task families.
"""
import math

import numpy as np

from euvds.gym import plant as PL
from euvds.gym.plant import CHANNELS, CH_INDEX, CLASS, KNOWN_CLASSES, SCANS, SIGNATURE_N
from euvds.gym.tasks_diagnose import difference, noise_level
from euvds.gym.tasks_experiment import ACTIONS, N_FEATURES as EXP_FEATURES, features
from euvds.gym.tasks_production import ACTUATORS, JAC, NOMINAL_DOSE, POWER_RANGE, SPEC
from euvds.gym.tasks_review import DEFECTS, N_FEATURES, check_document, row_features

N_CH = len(CHANNELS)


def softmax(x):
    x = x - np.max(x)
    e = np.exp(x)
    return e / np.sum(e)


def softmax_rows(x):
    x = x - x.max(axis=1, keepdims=True)
    e = np.exp(x)
    return e / e.sum(axis=1, keepdims=True)


def clip_magnitude(cls, m):
    """Bring an estimated magnitude into the range of the fault class."""
    if cls.one_sided:
        return float(np.clip(m, cls.lo, cls.hi))
    a = abs(float(m))
    return float(math.copysign(min(max(a, cls.lo), cls.hi), m if a > 0 else 1.0))


def pair_fit(D, y, classes):
    """Joint least squares for every pair of classes on different elements.
    D (K, k) signature rows, y (k,).  Returns the arrays (ia, ib, ma, mb, residual^2)."""
    G, g, yy = D @ D.T, D @ y, float(y @ y)
    ia, ib = np.triu_indices(len(classes), 1)
    elem = np.array([CLASS[c].element for c in classes])
    ok = elem[ia] != elem[ib]
    det = G[ia, ia] * G[ib, ib] - G[ia, ib] ** 2
    ok &= det > 1e-12 * np.maximum(G[ia, ia] * G[ib, ib], 1e-300)
    ia, ib, det = ia[ok], ib[ok], det[ok]
    ma = (G[ib, ib] * g[ia] - G[ia, ib] * g[ib]) / det
    mb = (G[ia, ia] * g[ib] - G[ia, ib] * g[ia]) / det
    return ia, ib, ma, mb, yy - (ma * g[ia] + mb * g[ib])


def fit_pair(D, y, classes):
    """The best pair: (residual^2, class a, class b, m a, m b)."""
    ia, ib, ma, mb, r2 = pair_fit(D, y, classes)
    if not len(r2):
        return None
    j = int(np.argmin(r2))
    return float(r2[j]), classes[ia[j]], classes[ib[j]], float(ma[j]), float(mb[j])


# ----------------------------------------------------------------------------- baselines
class RandomAgent:
    name = "random"

    def __init__(self, seed=0):
        self.rng = np.random.default_rng(seed)

    def bind(self, task):
        self.task = task

    def diagnose(self, obs):
        classes = list(obs["classes"])
        k = 0 if (obs.get("level") == "machine" and self.rng.random() < 0.1) else 1
        pick = self.rng.choice(len(classes), k, replace=False)
        return [(classes[i], clip_magnitude(CLASS[classes[i]], CLASS[classes[i]].sample(self.rng))) for i in pick]

    def act_experiment(self, obs):
        options = [s for s in SCANS if s not in obs["done"] and len(obs["done"]) < 3]
        if options and self.rng.random() < 0.6:
            return ("scan", options[int(self.rng.integers(len(options)))])
        return ("submit", self.diagnose(obs))

    def act_budget(self, state):
        return [p["name"] for p in state["packages"] if self.rng.random() < 0.3]

    def act_production(self, obs):
        n = obs["n"]
        a = np.zeros((n, 5))
        a[:, :3] = self.rng.normal(0.0, 1.0, (n, 3)) * np.array([20e-6, 20e-6, 1e-6])
        a[:, 3] = self.rng.normal(0.0, 0.01, n)
        a[:, 4] = (self.rng.random(n) < 0.02)
        return a

    def act_review(self, docs):
        flags = []
        for d, doc in enumerate(docs):
            for _ in range(int(self.rng.integers(0, 3))):
                flags.append((d, int(self.rng.integers(len(doc["rows"]) + 1)),
                              DEFECTS[int(self.rng.integers(len(DEFECTS)))]))
        return flags

    def observe(self, *args):
        pass


class GreedyAgent:
    """The heuristic an engineer would try first.  It knows the nominal fault dictionary of the
    known classes, buys every scan, adds packages greedily, moves one actuator at a time and
    reviews with a checklist."""
    name = "greedy"

    def __init__(self, seed=0):
        self.rng = np.random.default_rng(seed)

    def bind(self, task):
        self.task = task

    def diagnose(self, obs):
        y, mask = difference(obs)
        res = PL.matched_filter(y, [c for c in KNOWN_CLASSES if c in obs["classes"]], mask)
        cid, m, _ = res[0]
        return [(cid, clip_magnitude(CLASS[cid], m))]

    def act_experiment(self, obs):
        for s in ("lat", "if", "src", "ret"):
            if s not in obs["done"] and len(obs["done"]) < 3:
                return ("scan", s)
        return ("submit", self.diagnose(obs))

    def act_budget(self, state):
        L = self.task.L
        return L.names_of(L.greedy(self.task.inst))

    def act_production(self, obs):
        n = obs["n"]
        a = np.zeros((n, 5))
        e = np.stack([obs["spot"] / SPEC["spot"], obs["angle"] / SPEC["angle"]])
        d = obs["dose"] / SPEC["dose"]
        need = obs["power"] / np.clip(1.0 + obs["dose"], 0.5, 1.5)
        md = np.abs(d) > 1.0                                  # dose: the power knob, or a new collector
        a[md, 4] = (need[md] > 1.2)
        mp = md & (need <= 1.2)
        a[mp, 3] = np.clip(-0.8 * obs["dose"][mp], -0.05, 0.05)
        ms = (np.abs(e[0]) > 1.0) | (np.abs(e[1]) > 1.0)      # spot, angle: the single best actuator
        best_gain, best_step, best_k = np.zeros(n), np.zeros(n), np.zeros(n, dtype=int)
        for k in range(3):
            j = JAC[:, k] * np.array([SPEC["spot"], SPEC["angle"]])
            step = -(j[0] * e[0] + j[1] * e[1]) / float(j @ j)
            gain = float(e[0] @ e[0] + e[1] @ e[1]) - ((e[0] + j[0] * step) ** 2 + (e[1] + j[1] * step) ** 2)
            better = gain > best_gain
            best_gain, best_step, best_k = (np.where(better, gain, best_gain), np.where(better, step, best_step),
                                            np.where(better, k, best_k))
        for k in range(3):
            m = ms & (best_k == k)
            a[m, k] = best_step[m]
        return a

    def act_review(self, docs):
        return [(d, r, t) for d, doc in enumerate(docs) for r, t in check_document(doc)]

    def observe(self, *args):
        pass


class IdealObserver:
    """Bayes observer with the nominal physics.

    Hypotheses: no fault, one fault (class x 9-point magnitude grid), and at machine level
    two faults on different elements.  The answer is the maximum a posteriori hypothesis; the
    magnitudes are then re-estimated by least squares.  In the experiment task it buys the
    scan that reduces the Bhattacharyya bound on the pairwise error the most, if the
    reduction is larger than the gain threshold."""
    name = "ideal"

    def __init__(self, seed=0, n_grid=9, gain=0.10):
        self.n_grid, self.gain = n_grid, gain
        self._spaces = {}

    def bind(self, task):
        self.task = task

    # -- hypothesis spaces
    def _grid(self, cls):
        n = self.n_grid
        if cls.one_sided:
            g = np.geomspace(abs(cls.lo), abs(cls.hi), n)
            return g if cls.lo > 0 else -g
        k = (n + 1) // 2
        return np.concatenate([np.geomspace(cls.lo, cls.hi, k), -np.geomspace(cls.lo, cls.hi, n - k)])

    def _singles(self, classes, p_none):
        ids, mus, mags, ks = [], [], [], []
        for k, cid in enumerate(classes):
            for m in self._grid(CLASS[cid]):
                ids.append(cid)
                mus.append(m * SIGNATURE_N[cid])
                mags.append(m)
                ks.append(k)
        K = len(ids)
        prior = np.full(K + 1, (1.0 - p_none) / K)
        prior[0] = p_none
        return {"mu": np.vstack([np.zeros((1, N_CH)), np.array(mus)]), "prior": prior,
                "k1": np.concatenate([[-1], np.array(ks)]), "k2": np.full(K + 1, -1),
                "m1": np.concatenate([[0.0], np.array(mags)]), "m2": np.zeros(K + 1),
                "ids": list(classes), "dd": None,
                "p0": p_none, "p1": (1.0 - p_none) / len(classes), "p2": 0.0}

    def _pairs(self, classes, p_none, p_double):
        sp = self._singles(classes, 0.0)
        K, mu1 = len(sp["k1"]) - 1, sp["mu"][1:]            # single-fault hypotheses, without "no fault"
        i, j = np.triu_indices(K, 1)
        elem = np.array([CLASS[c].element for c in classes])
        ok = elem[sp["k1"][i + 1]] != elem[sp["k1"][j + 1]]
        i, j = i[ok], j[ok]
        n1, n2 = K, len(i)
        prior = np.concatenate([[p_none], np.full(n1, (1.0 - p_none) * (1.0 - p_double) / n1),
                                np.full(n2, (1.0 - p_none) * p_double / n2)])
        return {"mu": np.vstack([np.zeros((1, N_CH)), mu1, mu1[i] + mu1[j]]), "prior": prior,
                "k1": np.concatenate([[-1], sp["k1"][1:], sp["k1"][i + 1]]),
                "k2": np.concatenate([[-1], np.full(n1, -1), sp["k1"][j + 1]]),
                "m1": np.concatenate([[0.0], sp["m1"][1:], sp["m1"][i + 1]]),
                "m2": np.concatenate([[0.0], np.zeros(n1), sp["m1"][j + 1]]),
                "ids": list(classes), "dd": None,
                "p0": p_none, "p1": (1.0 - p_none) * (1.0 - p_double) / len(classes),
                "p2": (1.0 - p_none) * p_double / n2}

    def space(self, obs):
        level = obs.get("level", "component")
        if level not in self._spaces:
            if level == "machine":
                self._spaces[level] = self._pairs(list(obs["classes"]), 0.1, 0.4)
            else:
                sp = self._singles(list(obs["classes"]), 0.1 if level == "subsystem" else 0.0)
                mu = sp["mu"]
                sp["dd"] = (mu.T[:, :, None] - mu.T[:, None, :]) ** 2          # (12, n, n)
                self._spaces[level] = sp
        return self._spaces[level]

    def posterior(self, sp, y, mask):
        logp = np.log(np.maximum(sp["prior"], 1e-300)) - 0.5 * np.sum((y[None, mask] - sp["mu"][:, mask]) ** 2, axis=1)
        return softmax(logp)

    def diagnose(self, obs):
        """Maximum a posteriori over no fault / one class / two classes.  The magnitude of
        every class is profiled out (least squares), so the class decision does not depend on
        the grid that the experiment design uses."""
        y, mask = difference(obs)
        sp = self.space(obs)
        ym = y[mask]
        yy = float(ym @ ym)
        ids = sp["ids"]
        S = np.array([SIGNATURE_N[c][mask] for c in ids])
        den = np.einsum("ij,ij->i", S, S)
        proj = S @ ym
        ok = den > 1e-12
        r1 = np.where(ok, yy - proj ** 2 / np.where(ok, den, 1.0), np.inf)
        lp0 = math.log(max(sp["p0"], 1e-300)) - 0.5 * yy
        lp1 = math.log(sp["p1"]) - 0.5 * r1
        i1 = int(np.argmax(lp1))
        v1 = float(lp1[i1])
        v2, fit = -np.inf, None
        if sp["p2"] > 0.0:
            fit = pair_fit(S, ym, ids)
            lp2 = math.log(sp["p2"]) - 0.5 * fit[4]
            i2 = int(np.argmax(lp2))
            v2 = float(lp2[i2])
        if lp0 >= max(v1, v2):
            return []
        if v1 >= v2:
            return [(ids[i1], clip_magnitude(CLASS[ids[i1]], proj[i1] / den[i1]))]
        ia, ib, ma, mb, _ = fit
        return [(ids[ia[i2]], clip_magnitude(CLASS[ids[ia[i2]]], ma[i2])),
                (ids[ib[i2]], clip_magnitude(CLASS[ids[ib[i2]]], mb[i2]))]

    def act_experiment(self, obs):
        y, mask = difference(obs)
        sp = self.space(obs)
        post = self.posterior(sp, y, mask)
        W = np.outer(post, post)

        def bound(channels):
            D = sum(sp["dd"][i] for i in channels)
            return 0.5 * float(np.sum(np.triu(W * np.exp(-D / 8.0), 1)))
        cur = bound(np.flatnonzero(mask))
        best, best_gain = None, self.gain
        for name, chans in SCANS.items():
            if name in obs["done"] or len(obs["done"]) >= 3:
                continue
            g = cur - bound(np.flatnonzero(mask).tolist() + [CH_INDEX[c] for c in chans])
            if g > best_gain:
                best, best_gain = name, g
        if best is not None:
            return ("scan", best)
        return ("submit", self.diagnose(obs))

    def act_budget(self, state):
        return GreedyAgent.act_budget(self, state)

    def act_production(self, obs):
        return GreedyAgent.act_production(self, obs)

    def act_review(self, docs):
        return GreedyAgent.act_review(self, docs)

    def observe(self, *args):
        pass


class OracleAgent:
    """Reads the hidden state: the true faults, the exhaustive budget search, least-squares
    control with a tuned maintenance threshold, the planted defects."""
    name = "oracle"

    def __init__(self, seed=0, theta=1.25):
        self.theta = theta
        self.rng = np.random.default_rng(seed)

    def bind(self, task):
        self.task = task

    def diagnose(self, obs):
        return [(c, float(m)) for c, m in self.task.faults]

    def act_experiment(self, obs):
        return ("submit", self.diagnose(obs))

    def act_budget(self, state):
        L = self.task.L
        x, _ = L.best(self.task.inst)
        return L.names_of(x)

    def act_production(self, obs):
        task = self.task
        h = task.hidden()
        off = {p: h["offsets"][p] + h["next"].get(p, 0.0) for p in PL.PARAMS}
        y = PL.channel_values(off) - PL.NOMINAL_CH[:, None]
        da = -np.linalg.pinv(JAC) @ np.stack([y[CH_INDEX["spot"]], y[CH_INDEX["angle"]]])
        need = NOMINAL_DOSE / (y[CH_INDEX["dose"]] + NOMINAL_DOSE)
        a = np.zeros((task.n, 5))
        a[:, :3] = da.T
        a[:, 3] = need - h["power"]
        a[:, 4] = (need > self.theta)
        return a

    def act_review(self, docs):
        return list(self.task.defects)

    def observe(self, *args):
        pass


# ----------------------------------------------------------------------------- learners
class CEM:
    """Cross-entropy method over a linear policy: sample weights around the mean, keep the elite."""

    def __init__(self, shape, seed=0, pop=48, elite=8, iters=20, init_std=1.0):
        self.shape = (shape,) if isinstance(shape, int) else tuple(shape)
        self.mean = np.zeros(self.shape)
        self.std = np.full(self.shape, float(init_std))
        self.pop, self.elite, self.iters = pop, elite, iters
        self.rng = np.random.default_rng(seed)
        self.history = []

    def sample(self):
        return self.mean[None] + self.std[None] * self.rng.normal(size=(self.pop,) + self.shape)

    def update(self, weights, scores):
        idx = np.argsort(-np.asarray(scores))[:self.elite]
        self.mean = weights[idx].mean(axis=0)
        self.std = weights[idx].std(axis=0) + 0.02
        self.history.append(float(np.mean(np.asarray(scores)[idx])))
        return self.history[-1]


class Diagnoser:
    """Learns the fault dictionary from post-mortems: after every episode the true faults are
    known, and the signature of a class is the regression of the measured deviation on the
    magnitude.  The level below which a machine counts as quiet is learned from the episodes
    without a fault."""

    def __init__(self, seed=0):
        self.sum_my, self.sum_mm, self.count = {}, {}, {}
        self.quiet = []
        self.frozen = False

    def dictionary(self):
        out = {}
        for c, num in self.sum_my.items():
            den = self.sum_mm[c]
            out[c] = np.where(den > 0.0, num / np.where(den > 0.0, den, 1.0), 0.0)
        return out

    def threshold(self, k):
        th = float(noise_level(k))
        return max(th, 1.25 * max(self.quiet)) if self.quiet else th

    def diagnose(self, obs):
        y, mask = difference(obs)
        k = int(mask.sum())
        d = self.dictionary()
        known = [c for c in obs["classes"] if c in d]
        if not known:
            return []
        D = np.array([d[c][mask] for c in known])
        ym = y[mask]
        den = np.einsum("ij,ij->i", D, D)
        ok = den > 1e-12
        m = np.where(ok, (D @ ym) / np.where(ok, den, 1.0), 0.0)
        r2 = np.sum((ym[None, :] - m[:, None] * D) ** 2, axis=1)
        j = int(np.argmin(r2))
        if float(ym @ ym) <= self.threshold(k) * k:
            return []
        out = [(known[j], clip_magnitude(CLASS[known[j]], m[j]))]
        if obs.get("level") == "machine" and float(r2[j]) > self.threshold(k) * k:
            pair = fit_pair(D, ym, known)
            if pair is not None and pair[0] < 0.6 * float(r2[j]):
                out = [(pair[1], clip_magnitude(CLASS[pair[1]], pair[3])),
                       (pair[2], clip_magnitude(CLASS[pair[2]], pair[4]))]
        return out

    def observe(self, obs, info):
        if self.frozen:
            return
        y, mask = difference(obs)
        faults = info.get("faults", [])
        if not faults:
            self.quiet.append(float(np.sum(y[mask] ** 2)) / max(int(mask.sum()), 1))
            return
        d = self.dictionary()
        for i, (cid, mag) in enumerate(faults):
            r = y.copy()
            for j, (other, mo) in enumerate(faults):
                if j != i and other in d:
                    r = r - mo * d[other]
            self.sum_my.setdefault(cid, np.zeros(N_CH))[mask] += mag * r[mask]
            self.sum_mm.setdefault(cid, np.zeros(N_CH))[mask] += mag * mag
            self.count[cid] = self.count.get(cid, 0) + 1


def production_features(obs):
    """What the abandoned linear production policy sees (12 features, one row per machine).

    A linear policy tanh(W x) over these features, trained by the cross-entropy method, did
    not learn the production task (gym/linear_policy_experiment.py); the controller below
    replaced it.  The functions are kept so that the experiment can be repeated.
    """
    s, a, d = obs["spot"] / SPEC["spot"], obs["angle"] / SPEC["angle"], obs["dose"] / SPEC["dose"]
    p = obs["power"]
    need = p / np.clip(1.0 + obs["dose"], 0.5, 1.5)
    one = np.ones_like(s)
    return np.stack([s, a, d, np.minimum(np.abs(s), 3.0), np.minimum(np.abs(a), 3.0), np.minimum(np.abs(d), 3.0),
                     10.0 * (p - 1.0), 10.0 * (need - 1.0), one * (obs["step"] / float(obs["horizon"])),
                     (np.maximum(np.abs(s), np.maximum(np.abs(a), np.abs(d))) > 1.0).astype(float),
                     (p > POWER_RANGE[1] - 0.01).astype(float), one], axis=1)


PROD_SCALE = np.array([60e-6, 60e-6, 2e-6, 0.05])
N_PROD_FEATURES = 12


def production_action(obs, W):
    z = production_features(obs) @ W
    a = np.zeros((obs["n"], 5))
    a[:, :4] = np.tanh(z[:, :4]) * PROD_SCALE[None, :]
    a[:, 4] = (z[:, 4] > 0.0).astype(float)
    return a


class ProductionController:
    """Learns the machine's response to its own moves, then controls it.

    Identification.  With probability p_probe a machine moves one actuator by a known probe
    instead of a control move; the change of the spot and of the angle is regressed on the
    change of the actuators (ordinary least squares over all machine-steps with a move, all
    machines of a batch and all episodes so far).  The probe is repeated until the standard
    error of the predicted response to it is below tol, in units of the spec; after that the
    controller only exploits what it knows.

    Control.  The least-squares move that cancels the spot and the angle (pseudo-inverse of
    the learned response), applied when either is beyond a deadband; the power is set to
    cancel the dose error; a new collector is called for when the power that would be needed
    exceeds theta.  theta and the deadband are tuned on training seeds by curriculum.py.
    """

    def __init__(self, seed=0, probe=(10e-6, 10e-6, 0.5e-6), deadband=0.5, theta=1.2, tol=0.05, p_probe=0.05):
        self.rng = np.random.default_rng(seed)
        self.probe = np.asarray(probe, dtype=float)
        self.deadband, self.theta, self.tol, self.p_probe = deadband, theta, tol, p_probe
        self.spec = np.array([SPEC["spot"], SPEC["angle"]])
        self.scale = PROD_SCALE[:3].copy()
        self.xtx, self.xty = np.zeros((3, 3)), np.zeros((3, 2))
        self.sse, self.n = np.zeros(2), 0
        self.J = np.zeros((2, 3))
        self.prev = None
        self.frozen = False
        self.probes = 0

    def bind(self, task):
        self.prev = None                       # a new episode: the last observation is gone

    def _learn(self, da, dy):
        self.xtx += da @ da.T
        self.xty += da @ dy.T
        self.n += da.shape[1]
        if self.n < 3:
            return
        try:
            J = np.linalg.solve(self.xtx, self.xty).T
        except np.linalg.LinAlgError:
            return
        self.sse += np.sum((dy - J @ da) ** 2, axis=1)
        self.J = J

    def uncertainty(self):
        """Standard error of the predicted response to a probe, in specs (large until known)."""
        if self.n < 12:
            return 1e9
        try:
            inv = np.linalg.inv(self.xtx)
        except np.linalg.LinAlgError:
            return 1e9
        s2 = float(np.max(self.sse / max(2 * self.n - 6, 1)))
        se = np.sqrt(np.maximum(np.diag(inv), 0.0)) * self.probe
        return float(np.max(se)) * math.sqrt(s2)

    def act_production(self, obs):
        n = obs["n"]
        y = np.stack([obs["spot"], obs["angle"]]) / self.spec[:, None]
        act = np.stack([obs["act"][p] for p in ACTUATORS])
        a = np.zeros((n, 5))
        if self.prev is not None and self.prev[0].shape[1] == n:
            da, dy = act - self.prev[0], y - self.prev[1]
            moved = np.any(np.abs(da) > 0.0, axis=0)
            if moved.any() and not self.frozen:
                self._learn(da[:, moved], dy[:, moved])
        self.prev = (act, y)
        if self.uncertainty() > self.tol and not self.frozen:
            m = self.rng.random(n) < self.p_probe
            k = self.rng.integers(0, 3, n)
            a[np.arange(n)[m], k[m]] = self.probe[k[m]] * self.rng.choice((-1.0, 1.0), int(m.sum()))
            self.probes += int(m.sum())
        elif self.n >= 3:
            out = (np.abs(y[0]) > self.deadband) | (np.abs(y[1]) > self.deadband)
            if out.any():
                # least squares in physical units: the learned response times the actuator
                # move cancels the measured spot and angle
                da = -(np.linalg.pinv(self.J * self.spec[:, None]) @ (y[:, out] * self.spec[:, None]))
                a[out, :3] = np.clip(da, -self.scale[:, None], self.scale[:, None]).T
        need = obs["power"] / np.clip(1.0 + obs["dose"], 0.5, 1.5)
        a[:, 3] = np.clip(need - obs["power"], -0.05, 0.05)
        a[:, 4] = (need > self.theta).astype(float)
        return a

    def describe(self):
        return {"J": self.J.tolist(), "n": int(self.n), "probes": int(self.probes),
                "uncertainty": self.uncertainty(), "theta": self.theta, "deadband": self.deadband}


class ReviewClassifier:
    """One binary logistic detector per defect type on the row features: each detector learns
    its own evidence, and a row is flagged with the type whose detector is the most
    confident, if that confidence is above one half."""

    CLASSES = DEFECTS

    def __init__(self, seed=0, lr=1.0, epochs=8):
        self.W = np.zeros((N_FEATURES, len(DEFECTS)))
        self.lr, self.epochs = lr, epochs
        self.seen = 0

    @staticmethod
    def _probs(X, W):
        return 1.0 / (1.0 + np.exp(-np.clip(X @ W, -30.0, 30.0)))

    def act_review(self, docs):
        flags = []
        for d, doc in enumerate(docs):
            P = self._probs(row_features(doc), self.W)
            for r in range(P.shape[0]):
                k = int(np.argmax(P[r]))
                if P[r, k] > 0.5:
                    flags.append((d, r, self.CLASSES[k]))
        return flags

    def observe(self, docs, flags, reward, info):
        for d, doc in enumerate(docs):
            X = row_features(doc)
            Y = np.zeros((X.shape[0], len(DEFECTS)))
            for dd, r, t in info["defects"]:
                if dd == d:
                    Y[r, self.CLASSES.index(t)] = 1.0
            weight = 1.0 + (len(Y) - 1.0) * Y          # a document has one defect among many clean rows
            for _ in range(self.epochs):
                self.W -= self.lr * (X.T @ (weight * (self._probs(X, self.W) - Y))) / len(Y)
            self.seen += 1


class Learner:
    """The trainable agent.  diagnose() and act_experiment() use the Diagnoser and the scan
    policy; act_budget() uses one cross-entropy policy per level; act_production() uses the
    controller (probing, threshold and deadband are set by curriculum.py); act_review() uses
    the classifier."""
    name = "learner"

    def __init__(self, seed=0):
        self.seed = seed
        self.diagnoser = Diagnoser(seed)
        self.scan = CEM((EXP_FEATURES, len(ACTIONS)), seed=seed, init_std=0.5)
        self.budget = {level: CEM(7, seed=seed, init_std=0.5) for level in ("subsystem", "machine")}
        self.controller = ProductionController(seed)
        self.review = ReviewClassifier(seed)
        self.frozen = False          # True on held-out seeds: no learning at all

    def bind(self, task):
        self.task = task
        self.controller.frozen = self.frozen
        self.controller.bind(task)

    def diagnose(self, obs):
        return self.diagnoser.diagnose(obs)

    def act_experiment(self, obs):
        a = int(np.argmax(features(obs) @ self.scan.mean))
        if ACTIONS[a] == "submit":
            return ("submit", self.diagnose(obs))
        return ("scan", ACTIONS[a].split(":")[1])

    def act_budget(self, state):
        from euvds.gym.tasks_budget import budget_features
        x = budget_features(self.task, state) @ self.budget[state["level"]].mean > 0.0
        return [p["name"] for p, on in zip(state["packages"], x) if on]

    def act_production(self, obs):
        self.controller.frozen = self.frozen
        return self.controller.act_production(obs)

    def act_review(self, docs):
        return self.review.act_review(docs)

    def observe(self, first, second, reward, info):
        if self.frozen:                                     # held-out seeds: nothing is learned
            return
        if first is None:                                   # production: trained in curriculum.py
            return
        if isinstance(first, list):
            if first and isinstance(first[0], dict) and "rows" in first[0]:
                self.review.observe(first, second, reward, info)
            elif first:
                self.diagnoser.observe(first[-1][0], info)  # experiment: the observation at submission
            return
        if "packages" in first:                             # budget: trained by the CEM
            return
        self.diagnoser.observe(first, info)
