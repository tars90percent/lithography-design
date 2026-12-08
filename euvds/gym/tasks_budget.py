"""Budget closure: which design changes make the error budgets close.

The machine starts from the RAW priors of the budgets (the tolerances before any alignment).
A menu of design changes is on the table: calibrations (raw tolerance -> calibrated residual),
tighter tolerances (sigma x 0.5) and two layout changes (condenser closer to the intermediate
focus, larger collector).  Each has a cost.  The agent picks a subset; the budgets are
re-evaluated and the reward is

    +1                      every requirement passes
    +0.5 x min margin       capped at 0.25    margin = distance to the limit / limit
    +0.25 x mean margin     capped at 0.30
    -0.02 x cost

The re-evaluation uses a first-order surrogate: the linearised sensitivities of the budget
engine (the same ones it uses for its contributor ranking) and normal quantiles for the
percentile requirements.  verify_gym.py checks the surrogate against the engine's Monte Carlo.
Nothing here is ASML data; the priors and the limits are the illustrative ones of euvds/budgets/.

subsystem level: the optical path budget, 4 requirements, 16 packages.
machine level:   optical path + overlay + focus, 6 requirements, 23 packages; the overlay
                 budget takes the illumination telecentricity from the optical path budget.
"""
import math

import numpy as np

from euvds.budgets import error_budget as EB

MOVE_C0 = -0.010            # m, condenser closer to the intermediate focus
BIGGER_COLLECTOR = -0.005   # m of rim radius: a 5 mm deeper collector cap (RULE-010)
TIGHTEN = 0.5
Z975 = 1.959964
PERTURB = 0.20              # log-normal spread of the priors from one design point to the next
LEVEL_BUDGETS = {"subsystem": ("optical_path",), "machine": ("optical_path", "overlay", "focus")}


def _p(name, cost, kind, text, **targets):
    return {"name": name, "cost": cost, "kind": kind, "text": text, "targets": targets}


_TILTS = ["C0_TILT", "FFM_TILT", "PFM_TILT", "R1_TILT", "R2_TILT", "R3_TILT"]
_POS = ["C0_DX", "C0_DZ", "FFM_DX", "FFM_DZ", "PFM_DX", "PFM_DZ", "R1_DX", "R1_DZ", "R2_DX", "R2_DZ",
        "R3_DX", "R3_DZ"]
OPTICAL = [
    _p("CAL_TILT", 6, "calibrate", "align the six mirror tilts: raw tolerance -> calibrated residual",
       optical_path=_TILTS),
    _p("CAL_POS", 6, "calibrate", "align the six mirror positions: raw tolerance -> calibrated residual",
       optical_path=_POS),
    _p("CAL_IF", 2, "calibrate", "align the source vessel to the illuminator (intermediate focus)",
       optical_path=["IF_ALIGN_DX", "IF_ALIGN_DZ"]),
    _p("CAL_PLASMA", 2, "calibrate", "steer the plasma position (droplet generator alignment)",
       optical_path=["PLASMA_DX", "PLASMA_DZ"]),
    _p("CAL_RETICLE", 2, "calibrate", "align the reticle stage (position and tilt)",
       optical_path=["RETICLE_DX", "RETICLE_DZ", "RETICLE_TILT"]),
    _p("CAL_C0DIST", 1, "calibrate", "set the condenser distance", optical_path=["C0_DIST"]),
    _p("TIGHT_PLASMA", 2, "tighten", "plasma position stability x 0.5", optical_path=["PLASMA_DX", "PLASMA_DZ"]),
    _p("TIGHT_TILT", 3, "tighten", "mirror tilt stability x 0.5", optical_path=_TILTS),
    _p("TIGHT_POS", 3, "tighten", "mirror position stability x 0.5", optical_path=_POS),
    _p("TIGHT_VESSEL", 3, "tighten", "vessel thermal expansion x 0.5", optical_path=["VESSEL_EXPANSION"]),
    _p("TIGHT_COLLECTOR", 4, "tighten", "collector radius tolerance x 0.5", optical_path=["COL_R_TOL"]),
    _p("TIGHT_APERTURE", 4, "tighten", "condenser clear radius tolerance x 0.5", optical_path=["C0_DR"]),
    _p("TIGHT_C0DIST", 1, "tighten", "condenser distance stability x 0.5", optical_path=["C0_DIST"]),
    _p("TIGHT_RETICLE", 3, "tighten", "reticle stage stability x 0.5",
       optical_path=["RETICLE_DX", "RETICLE_DZ", "RETICLE_TILT"]),
    _p("MOVE_C0", 2, "layout", "condenser %.0f mm closer to the intermediate focus" % (-MOVE_C0 * 1e3),
       optical_path=["C0_DIST"]),
    _p("BIGGER_COLLECTOR", 5, "layout", "collector cap polished %.0f mm deeper (rim radius %.0f mm)"
       % (-BIGGER_COLLECTOR * 1e3, BIGGER_COLLECTOR * 1e3), optical_path=["COL_R_TOL"]),
]
MACHINE = [
    _p("TIGHT_WAFER_STAGE", 3, "tighten", "wafer stage position (x, y, z) x 0.5",
       overlay=["WST_XY_POS", "WST_Z_POS"], focus=["WST_Z_POS"]),
    _p("TIGHT_WAFER_ALIGN", 2, "tighten", "wafer alignment x 0.5", overlay=["WAFER_ALIGN"]),
    _p("TIGHT_RET_STAGE", 3, "tighten", "reticle stage position (x, y, z) x 0.5",
       overlay=["RET_XY_POS", "RET_Z_POS"], focus=["RET_Z_POS"]),
    _p("TIGHT_LENS", 4, "tighten", "projection lens distortion and telecentricity x 0.5",
       overlay=["LENS_DISTORTION", "LENS_TELECENTRICITY"]),
    _p("TIGHT_WAFER_Z", 3, "tighten", "wafer levelling and z servo x 0.5",
       focus=["LEVEL_SENSOR", "STAGE_Z_BROADBAND"]),
    _p("TIGHT_WAFER_FLAT", 3, "tighten", "wafer flatness x 0.5",
       overlay=["WAFER_FLATNESS"], focus=["WAFER_FLATNESS"]),
    _p("TIGHT_LENS_FOCUS", 4, "tighten", "lens focus drift, lens heating and frame thermal drift x 0.5",
       focus=["LENS_FOCUS_DRIFT", "LENS_HEATING", "FRAME_THERMAL"]),
]
PACKAGES = {"subsystem": OPTICAL, "machine": OPTICAL + MACHINE}


class _Req:
    def __init__(self, budget, r, display, factor, cols):
        self.id, self.budget, self.metric, self.stat = r.id, budget, r.metric, r.stat
        self.limit, self.display, self.factor, self.cols = r.limit, display, factor, cols
        self.note, self.source = r.note, r.source


class Instance:
    """One design point: the priors of the budgets, perturbed unless the seed is 0 (the
    delivered budget)."""

    def __init__(self, level, seed):
        self.level, self.seed = level, int(seed)
        self.factors = {}
        for i, (name, nc) in enumerate(level.sizes.items()):
            rng = np.random.default_rng(self.seed * 1009 + 7919 * (i + 1))
            self.factors[name] = np.ones(nc) if self.seed == 0 else np.exp(rng.normal(0.0, PERTURB, nc))


class _Level:
    """Everything that does not depend on the design point: the menu, the priors and the
    linearisation of every requirement (once per layout variant).

    Contributors of all budgets are laid out in one vector; a package is a multiplier vector
    over that vector, so sigma(x) = raw * factors * product of the multipliers of the chosen
    packages and a table for all subsets of k packages is built by doubling."""

    def __init__(self, level):
        self.level = level
        self.names = LEVEL_BUDGETS[level]
        self.packages = PACKAGES[level]
        self.index = {p["name"]: i for i, p in enumerate(self.packages)}
        self.cost = np.array([p["cost"] for p in self.packages], dtype=float)
        self.n = len(self.packages)
        self.i_move, self.i_big = self.index["MOVE_C0"], self.index["BIGGER_COLLECTOR"]
        self.budgets = {n: EB.load_budget(n) for n in self.names}
        self.ids = {n: [c.id for c in self.budgets[n].contributors] for n in self.names}
        self.pos = {n: {cid: i for i, cid in enumerate(self.ids[n])} for n in self.names}
        self.sizes = {n: len(self.ids[n]) for n in self.names}
        self.sl, a = {}, 0
        for n in self.names:
            self.sl[n] = slice(a, a + self.sizes[n])
            a += self.sizes[n]
        self.nc = a
        self.raw = np.concatenate([np.array([c.dist.sigma() for c in self.budgets[n].contributors])
                                   for n in self.names])
        self.res = np.concatenate([np.array([c.residual.sigma() if c.residual is not None else 0.0
                                             for c in self.budgets[n].contributors]) for n in self.names])
        self.mult = np.ones((self.n, self.nc))
        self.cal = np.full(self.nc, -1)
        self.tight = np.ones((self.nc, self.n))
        for i, p in enumerate(self.packages):
            for name, cids in p["targets"].items():
                for cid in cids:
                    j = self.pos[name][cid] + self.sl[name].start
                    if p["kind"] == "calibrate":
                        self.cal[j] = i
                        self.mult[i, j] = self.res[j] / self.raw[j] if self.raw[j] > 0 else 1.0
                    elif p["kind"] == "tighten":
                        self.tight[j, i] = TIGHTEN
                        self.mult[i, j] = TIGHTEN
        self.reqs, self.S2, self.nom = [], [], []
        for v in range(4):
            lin = self._linearise(v)
            if v == 0:
                for name, r, s, nom in lin:
                    meta = self.budgets[name].metrics[r.metric]
                    self.reqs.append(_Req(name, r, meta.get("display", meta.get("units", "")),
                                          meta.get("factor", 1), self.sl[name]))
                self.col = {n: np.array([k for k, r in enumerate(self.reqs) if r.budget == n]) for n in self.names}
                self.angle = next(i for i, r in enumerate(self.reqs) if r.id == "REQ-ILL-ANGLE")
                self.k_src = next(i for i, r in enumerate(self.reqs) if r.id == "REQ-SRC-ACCEPT")
                self.S2all = np.zeros((self.nc, len(self.reqs)))
                for k, (name, _, s, _) in enumerate(lin):
                    self.S2all[self.sl[name], k] = s ** 2
                self.coupled = (self.pos["overlay"]["ILL_TELECENTRICITY"] + self.sl["overlay"].start
                                if level == "machine" else None)
            self.S2.append([s ** 2 for _, _, s, _ in lin])
            self.nom.append(np.array([nom for _, _, _, nom in lin]))
        self.S2src = [self.S2[v][self.k_src] for v in range(4)]       # only this one moves with the layout

    # -- budgets with the layout variants
    def _shift(self, v):
        shift = {}
        if v & 1:
            shift["C0_DIST"] = MOVE_C0
        if v & 2:
            shift["COL_R_TOL"] = BIGGER_COLLECTOR
        return shift

    def variant_budget(self, name, v):
        """The layout change is a constant offset of the input, so it sits in the mean of the
        prior (the model's own nominal layout is fixed in params.py)."""
        b = self.budgets[name]
        if name != "optical_path" or v == 0:
            return b
        shift = self._shift(v)
        cs = []
        for c in b.contributors:
            d = shift.get(c.id)
            if d is None:
                cs.append(c)
                continue
            res = EB.Dist("normal", mu=d, sigma=c.residual.sigma()) if c.residual is not None else None
            cs.append(EB.Contributor(c.id, c.param, EB.Dist("normal", mu=d, sigma=c.dist.sigma()), 0.0,
                                     c.sensitivity, c.kind, c.subsystem, c.objects, c.group, c.calibratable,
                                     res, c.confidence, c.basis, c.note, c.units))
        return EB.Budget(b.name, b.title, b.description, cs, b.metrics, b.model, b.requirements, b.references,
                         b.prior_status, b.notes, b.linearize, b.model_takes_only, b.top, b.plot)

    def _linearise(self, v):
        out = []
        for name in self.names:
            b = self.variant_budget(name, v)
            nom = b.nominal_values()
            if name == "optical_path" and v:                 # the nominal value of the moved layout
                shift = self._shift(v)
                moved = b.model({c.param: np.array([shift.get(c.id, 0.0)]) for c in b.contributors}, b._nom)
                nom["accepted_sr"] = float(moved["accepted_sr"][0])
            S = b.sensitivities(sorted({r.metric for r in b.requirements}))
            for r in b.requirements:
                out.append((name, r, np.array([S[r.metric].get(c.param, 0.0) for c in b.contributors]),
                            nom[r.metric]))
        return out

    # -- the surrogate
    def mask(self, packages):
        x = np.zeros(self.n, dtype=bool)
        for p in packages:
            x[self.index[p]] = True
        return x

    def names_of(self, x):
        return [p["name"] for p, on in zip(self.packages, x) if on]

    def base(self, inst):
        return self.raw * np.concatenate([inst.factors[n] for n in self.names])

    def sigma(self, inst, X):
        """Prior sigma of every contributor (n, nc) for the package sets X (n, n_packages)."""
        X = np.atleast_2d(np.asarray(X, dtype=bool))
        G = np.ones((X.shape[0], self.nc))
        for p in range(self.n):
            G *= np.where(X[:, p][:, None], self.mult[p][None, :], 1.0)
        return G * self.base(inst)[None, :]

    def _values_from_var(self, var, variant=None):
        """Requirement values from the variances; variant (n,) gives the layout per row."""
        sd = np.sqrt(var)
        val = np.empty_like(var)
        for k, r in enumerate(self.reqs):
            if r.stat == "rms":
                val[:, k] = sd[:, k]
            else:
                nom = self.nom[0][k]                      # only the accepted solid angle moves with the layout
                if variant is not None and k == self.k_src:
                    nom = np.choose(variant, [self.nom[v][k] for v in range(4)])
                val[:, k] = nom + (Z975 if r.stat == "value_p975" else -Z975) * sd[:, k]
        return val

    def _var(self, sig2, variant=None):
        """Variances of the requirements from the squared sigmas (n, nc)."""
        var = sig2 @ self.S2all
        ks = self.k_src
        vo = sig2[:, self.sl["optical_path"]]
        if variant is None:
            var[:, ks] = vo @ self.S2src[0]
        else:
            for v in range(4):
                sel = variant == v
                if sel.any():
                    var[sel, ks] = vo[sel] @ self.S2src[v]
        if self.coupled is not None:                  # overlay takes the illumination telecentricity
            sig2 = sig2.copy()
            sig2[:, self.coupled] = var[:, self.angle]
            var[:, self.col["overlay"]] = sig2[:, self.sl["overlay"]] @ self.S2all[self.sl["overlay"]][:, self.col["overlay"]]
        return var

    def values(self, inst, X):
        X = np.atleast_2d(np.asarray(X, dtype=bool))
        variant = X[:, self.i_move].astype(int) + 2 * X[:, self.i_big].astype(int)
        return self._values_from_var(self._var(self.sigma(inst, X) ** 2, variant), variant)

    def margins(self, val):
        m = np.empty_like(val)
        for k, r in enumerate(self.reqs):
            d = (val[:, k] - r.limit) / r.limit
            m[:, k] = -d if r.stat != "value_p025" else d
        return m

    def reward(self, margins, cost):
        mc = np.clip(margins, -1.0, None)
        return (np.all(margins >= 0.0, axis=1) + 0.5 * np.minimum(mc.min(axis=1), 0.25)
                + 0.25 * np.minimum(mc, 0.30).mean(axis=1) - 0.02 * cost)

    def score(self, inst, x):
        x = np.asarray(x, dtype=bool)
        m = self.margins(self.values(inst, x[None, :]))
        cost = float(self.cost[x].sum())
        return float(self.reward(m, cost)[0]), m[0], cost

    # -- reference solutions
    def _table(self, idx):
        G = np.ones((1, self.nc))
        for p in idx:
            G = np.concatenate([G, G * self.mult[p][None, :]], axis=0)
        return G

    def _cost_table(self, idx):
        c = np.zeros(1)
        for p in idx:
            c = np.concatenate([c, c + self.cost[p]])
        return c

    def best(self, inst, low=12):
        """Exhaustive search over every subset of the menu.  The subsets of the first low
        packages are tabulated once; the rest is walked row by row (2^(n-low) chunks)."""
        n = self.n
        low = min(low, n, self.i_move)
        base2 = self.base(inst) ** 2
        Gl, Gh = self._table(range(low)) ** 2, self._table(range(low, n)) ** 2
        cl, ch = self._cost_table(range(low)), self._cost_table(range(low, n))
        lo = np.arange(1 << low)
        best_r, best_j, best_h = -1e9, 0, 0
        for h in range(1 << (n - low)):
            sig2 = Gl * (Gh[h] * base2)[None, :]
            v = ((h >> (self.i_move - low)) & 1) + 2 * ((h >> (self.i_big - low)) & 1)
            vv = np.full(1 << low, v)
            val = self._values_from_var(self._var(sig2, vv), vv)
            r = self.reward(self.margins(val), cl + ch[h])
            j = int(np.argmax(r))
            if r[j] > best_r:
                best_r, best_j, best_h = float(r[j]), int(lo[j]), h
        x = np.zeros(n, dtype=bool)
        x[:low] = (best_j >> np.arange(low)) & 1
        x[low:] = (best_h >> np.arange(n - low)) & 1
        return x.astype(bool), best_r

    def greedy(self, inst):
        """Add the package that removes the most violation per unit cost until the budgets
        close, then drop the packages that turned out to be unnecessary, dearest first.
        violation = sum over the requirements of the shortfall below the limit, in limits."""
        def viol(x):
            return float(np.maximum(-self.margins(self.values(inst, x[None, :]))[0], 0.0).sum())
        x = np.zeros(self.n, dtype=bool)
        while True:
            cur = viol(x)
            if cur <= 0.0:
                break
            cand = np.flatnonzero(~x)
            X = np.tile(x, (len(cand), 1))
            X[np.arange(len(cand)), cand] = True
            mm = self.margins(self.values(inst, X))
            gain = (cur - np.maximum(-mm, 0.0).sum(axis=1)) / self.cost[cand]
            j = int(np.argmax(gain))
            if gain[j] <= 1e-9:
                break
            x[cand[j]] = True
        for j in np.argsort(-self.cost):
            if not x[j]:
                continue
            y = x.copy()
            y[j] = False
            if np.all(self.margins(self.values(inst, y[None, :]))[0] >= 0.0):
                x = y
        return x

    # -- the same package set through the budget engine's Monte Carlo
    def monte_carlo(self, inst, x, n=20000, seed=7):
        x = np.asarray(x, dtype=bool)
        v = int(x[self.i_move]) + 2 * int(x[self.i_big])
        out, angle = [], None
        for name in self.names:
            b = self.variant_budget(name, v)
            cs = []
            for j, c in enumerate(b.contributors):
                g = self.sl[name].start + j
                f = float(inst.factors[name][j]) * float(np.prod(self.tight[g, x]))
                cal = self.cal[g]
                sig = (self.res[g] if (cal >= 0 and x[cal]) else self.raw[g]) * f
                if self.coupled is not None and g == self.coupled:
                    sig = angle
                mu = c.dist.mean() if name == "optical_path" else c.nominal
                dist = EB.Dist("normal", mu=mu, sigma=sig)
                res = EB.Dist("normal", mu=mu, sigma=self.res[g] * f) if c.residual is not None else None
                # the sigma already carries the choice of packages: the engine would otherwise take the
                # residual of every calibratable contributor, calibrated or not
                cs.append(EB.Contributor(c.id, c.param, dist, 0.0 if name == "optical_path" else c.nominal,
                                         c.sensitivity, c.kind, c.subsystem,
                                         c.objects, c.group, False, None, c.confidence, c.basis,
                                         c.note, c.units))
            b2 = EB.Budget(b.name, b.title, b.description, cs, b.metrics, b.model, b.requirements, b.references,
                           b.prior_status, b.notes, b.linearize, b.model_takes_only, b.top, b.plot)
            nom = b2.nominal_values()
            b2._nominal = nom
            mc, samples = b2.monte_carlo(seed, n, ())
            if name == "optical_path":
                angle = mc["beam_angle_to_pob"]["dev_sigma"]
            for r in b2.requirements:
                out.append(EB.check_requirement(r, nom, None, mc, samples))
        return out


_LEVELS = {}


def get_level(level):
    if level not in _LEVELS:
        _LEVELS[level] = _Level(level)
    return _LEVELS[level]


class BudgetTask:
    """One decision per episode: pick a subset of the menu."""

    def __init__(self, level="subsystem"):
        if level not in LEVEL_BUDGETS:
            raise ValueError("level must be subsystem or machine")
        self.level = level
        self.L = get_level(level)

    def reset(self, seed):
        self.inst = Instance(self.L, seed)
        self.state = self.describe()
        return self.state

    def describe(self):
        L = self.L
        x0 = np.zeros(L.n, dtype=bool)
        val = L.values(self.inst, x0[None, :])[0]
        m = L.margins(val[None, :])[0]
        reqs = [{"id": r.id, "budget": r.budget, "metric": r.metric, "stat": r.stat, "limit": r.limit,
                 "value": float(val[k]), "margin": float(m[k]), "pass": bool(m[k] >= 0.0),
                 "display": r.display, "factor": r.factor, "note": r.note} for k, r in enumerate(L.reqs)]
        contribs = []
        for name in L.names:
            sig = L.sigma(self.inst, x0[None, :])[0][L.sl[name]]
            for k, r in enumerate(L.reqs):
                if r.budget != name:
                    continue
                t2 = (L.S2[0][k] * sig ** 2)
                share = t2 / max(float(t2.sum()), 1e-300)
                for j, c in enumerate(L.budgets[name].contributors):
                    contribs.append({"budget": name, "id": c.id, "requirement": r.id, "kind": c.kind,
                                     "sigma": float(sig[j]), "raw_sigma": float(L.raw[L.sl[name].start + j]),
                                     "calibratable": bool(c.calibratable), "sensitivity": float(L.S2[0][k][j] ** 0.5),
                                     "share": float(share[j]), "units": c.units})
        return {"level": self.level, "seed": self.inst.seed, "requirements": reqs, "contributors": contribs,
                "packages": [{"name": p["name"], "cost": p["cost"], "kind": p["kind"], "text": p["text"],
                              "targets": {k: list(v) for k, v in p["targets"].items()}} for p in L.packages],
                "reward": "1 if all pass + 0.5 x min(margin, 0.25) + 0.25 x mean(min(margin, 0.30)) - 0.02 x cost"}

    def step(self, packages):
        x = self.L.mask(packages)
        reward, m, cost = self.L.score(self.inst, x)
        info = {"packages": self.L.names_of(x), "cost": cost, "pass": bool(np.all(m >= 0.0)),
                "margins": {r.id: float(m[k]) for k, r in enumerate(self.L.reqs)}}
        return reward, True, info


N_BUDGET_FEATURES = 7


def budget_features(task, state):
    """What the budget policy sees, one row per package: the cost, what the package alone does
    to the worst margin, to the mean margin and to the total violation, and what the greedy
    heuristic does with it."""
    L, inst = task.L, task.inst
    x0 = np.zeros(L.n, dtype=bool)
    m0 = np.clip(L.margins(L.values(inst, x0[None, :]))[0], -1.0, None)
    X = np.tile(x0, (L.n, 1))
    X[np.arange(L.n), np.arange(L.n)] = True
    m1 = np.clip(L.margins(L.values(inst, X)), -1.0, None)
    v0, v1 = float(np.maximum(-m0, 0.0).sum()), np.maximum(-m1, 0.0).sum(axis=1)
    g = L.greedy(inst).astype(float)
    order = np.cumsum(g) * g / max(float(g.sum()), 1.0)
    return np.stack([np.ones(L.n), L.cost / 10.0, m1.min(axis=1) - m0.min(), m1.mean(axis=1) - m0.mean(),
                     (v0 - v1) / (v0 + 1e-9), g, order], axis=1)


def run_episode(task, agent, seed):
    state = task.reset(seed)
    agent.bind(task)
    packages = agent.act_budget(state)
    reward, done, info = task.step(packages)
    agent.observe(state, packages, reward, info)
    return reward, info
