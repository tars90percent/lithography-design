"""The machine the training environment runs on.

A Plant is a hidden state - the machine's own residual errors, the faults, the actuator
positions and the sensor biases - plus the nonlinear forward model of the optical path
(budget_models.optical_path) and a set of noisy sensors.  Nothing in here is ASML data.

    from euvds.gym.plant import Plant, FAULT_CLASSES, CHANNELS
    p = Plant(seed=1); p.reset(); p.add_fault(CLASS["IL3_TILT"], 60e-6)
    base = p.readout(); p.add_fault(...); y = p.readout()
    print(p.score([("IL3_TILT", 55e-6)]))
"""
import json
import math
import os

import numpy as np

from euvds.budgets import budget_models as BM
from euvds.budgets import error_budget as EB
from euvds.model import params as P

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                 # the euvds package directory

M_SC = BM.M_SC
VESSEL_REF = BM.VESSEL_REF                          # a rotation of the vessel is about its centre
_BUDGET = EB.load_budget("optical_path")
PARAMS = [c.param for c in _BUDGET.contributors]
NOMINAL = {p: 0.0 for p in PARAMS}
ACTUATOR_RANGE = {}
for _p in PARAMS:
    if _p.startswith("tilt_") or _p == "RETICLE_TILT":
        ACTUATOR_RANGE[_p] = 1000e-6 if _p == "RETICLE_TILT" else 500e-6
    elif _p.startswith("PLASMA"):
        ACTUATOR_RANGE[_p] = 50e-6
    elif _p.startswith("RETICLE"):
        ACTUATOR_RANGE[_p] = 100e-6
    elif _p == "C0_DISTANCE":
        ACTUATOR_RANGE[_p] = 5e-3
    else:
        ACTUATOR_RANGE[_p] = 500e-6


class Channel:
    def __init__(self, name, out, noise, units, scan):
        self.name, self.out, self.noise, self.units, self.scan = name, out, noise, units, scan


CHANNELS = (
    Channel("spot", "spot_rel", 0.5e-6, "m", None),            # position of the spot along the reticle
    Channel("angle", "beam_angle_to_pob", 0.5e-6, "rad", None),  # beam angle to the projection optics axis
    Channel("dose", "accepted_sr", 0.003, "sr", None),          # accepted source solid angle
    Channel("lat2", "lat_IL2", 1e-6, "m", "lat"),               # beam landing position on mirrors 2 to 6
    Channel("lat3", "lat_IL3", 1e-6, "m", "lat"),
    Channel("lat4", "lat_IL4", 1e-6, "m", "lat"),
    Channel("lat5", "lat_IL5", 1e-6, "m", "lat"),
    Channel("lat6", "lat_IL6", 1e-6, "m", "lat"),
    Channel("ifx", "if_x", 0.5e-6, "m", "if"),                  # intermediate focus position, along the beam
    Channel("ifz", "if_z", 0.5e-6, "m", "if"),                  # intermediate focus position, across the beam
    Channel("src", "collector_sr", 0.003, "sr", "src"),         # collector solid angle
    Channel("ret", "incidence_on_reticle", 20e-6, "rad", "ret"),  # incidence angle on the reticle
)
CH_NAMES = [c.name for c in CHANNELS]
CH_INDEX = {c.name: i for i, c in enumerate(CHANNELS)}
SIGMA = np.array([c.noise for c in CHANNELS])
FREE = ("spot", "angle", "dose")
SCANS = {"lat": ("lat2", "lat3", "lat4", "lat5", "lat6"), "if": ("ifx", "ifz"), "src": ("src",), "ret": ("ret",)}
SCAN_COST = {"lat": 1.0, "if": 1.0, "src": 1.0, "ret": 1.0}
DIFF_SIGMA = SIGMA * math.sqrt(2.0)        # a reading after the fault minus a reading before it


def expand(off):
    """Offsets of the 29 model parameters.  A rigid rotation of the vessel (off["ROTATION"], rad)
    moves every mirror along its arc about the vessel centre and tilts it by the same angle."""
    out = {p: off.get(p, 0.0) for p in PARAMS}
    rot = off.get("ROTATION", 0.0)
    if np.any(np.asarray(rot) != 0.0):
        for m in BM.ILS:
            px, pz = getattr(P, m)
            out["dx_" + m] = out["dx_" + m] - rot * (pz - VESSEL_REF[1])
            out["dz_" + m] = out["dz_" + m] + rot * (px - VESSEL_REF[0])
            out["tilt_" + m] = out["tilt_" + m] + rot
    return out


def model(off):
    """Forward model for offsets off (scalars or arrays of equal length)."""
    vals = {p: np.atleast_1d(np.asarray(off.get(p, 0.0), dtype=float)) for p in PARAMS}
    n = max(v.shape[0] for v in vals.values())
    return BM.optical_path({p: np.broadcast_to(v, (n,)) for p, v in vals.items()}, NOMINAL)


def channel_values(off):
    """Noise-free sensor values, shape (12, n), without bias and noise."""
    out = model(off)
    n = out["spot_rel"].shape[0]
    out["if_x"] = off.get("IF_ALIGN_DX", 0.0) + M_SC * off.get("PLASMA_DX", 0.0)
    out["if_z"] = off.get("IF_ALIGN_DZ", 0.0) + M_SC * off.get("PLASMA_DZ", 0.0)
    return np.array([np.broadcast_to(np.asarray(out[c.out], dtype=float).reshape(-1), (n,)) for c in CHANNELS])


NOMINAL_CH = channel_values({})[:, 0]


def _knowledge():
    links = {}
    path = os.path.join(ROOT, "knowledge", "index.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            for e in json.load(f)["entries"]:
                for c in e.get("classes", ()):
                    links.setdefault(c, []).append(e["id"])
    return links


class FaultClass:
    """One fault the environment can inject: which parameter moves, by how much, how it is repaired."""

    def __init__(self, cid, element, kind, param, lo, hi, units, known, repair, channel=None,
                 one_sided=None):
        self.id, self.element, self.kind, self.param = cid, element, kind, param
        self.lo, self.hi, self.units, self.known, self.repair = lo, hi, units, known, repair
        self.channel = channel
        self.one_sided = (self.lo < 0.0) if one_sided is None else bool(one_sided)
        self.knowledge = []

    def sample(self, rng):
        """Magnitude with a random sign where the class allows both signs."""
        if self.one_sided:
            return float(rng.uniform(self.lo, self.hi))
        return float(rng.choice((-1.0, 1.0)) * rng.uniform(self.lo, self.hi))

    def typical(self):
        return math.sqrt(abs(self.lo * self.hi))

    def __repr__(self):
        return "FaultClass(%s)" % self.id


def _mirror_classes():
    out = []
    for k, m in enumerate(BM.ILS):
        n = k + 1
        out.append(FaultClass("%s_TILT" % m, BM.IL_OBJECT[m], "tilt", "tilt_" + m, 20e-6, 200e-6, "rad", True, "actuate"))
        out.append(FaultClass("%s_DX" % m, BM.IL_OBJECT[m], "shift", "dx_" + m, 30e-6, 200e-6, "m", True, "actuate"))
        out.append(FaultClass("%s_DZ" % m, BM.IL_OBJECT[m], "shift", "dz_" + m, 30e-6, 200e-6, "m", True, "actuate"))
    return out


FAULT_CLASSES = _mirror_classes() + [
    FaultClass("VESSEL_EXPANSION", "IL_Vessel", "drift", "VESSEL_EXPANSION", 10e-6, 50e-6, "frac", True, "reset"),
    FaultClass("VESSEL_ROTATION", "IL_Vessel", "rotation", "ROTATION", 20e-6, 200e-6, "rad", False, "reset"),
    FaultClass("IF_DX", "SV_IF_Aperture", "shift", "IF_ALIGN_DX", 20e-6, 200e-6, "m", True, "actuate"),
    FaultClass("IF_DZ", "SV_IF_Aperture", "shift", "IF_ALIGN_DZ", 20e-6, 200e-6, "m", True, "actuate"),
    FaultClass("RET_DX", "RS_Reticle", "shift", "RETICLE_DX", 20e-6, 100e-6, "m", True, "actuate"),
    FaultClass("RET_TILT", "RS_Reticle", "tilt", "RETICLE_TILT", 100e-6, 500e-6, "rad", True, "actuate"),
    # the collector radius is the rim radius of the polished cap: a larger rim is a shallower cap
    # and less light, so a loss of light is a POSITIVE offset here (RULE-010, SIM-017)
    FaultClass("COL_R", "SV_Collector_Mirror", "radius", "COL_R", 1e-3, 4e-3, "m", True, "replace",
               one_sided=True),
    FaultClass("C0_DR", "IL_Condenser_C0", "radius", "dr_IL1", -4e-3, -1e-3, "m", True, "replace"),
    FaultClass("SENSOR_ANGLE", "SENSOR_angle", "sensor", None, 5e-6, 50e-6, "rad", False, "recalibrate", "angle"),
] + [
    FaultClass("SENSOR_LAT%d" % k, "SENSOR_lat%d" % k, "sensor", None, 10e-6, 100e-6, "m", False, "recalibrate",
               "lat%d" % k) for k in (3, 4, 5)
]
CLASS = {c.id: c for c in FAULT_CLASSES}
MIRROR_CLASSES = [c.id for c in FAULT_CLASSES if c.kind in ("tilt", "shift") and c.element in BM.IL_OBJECT.values()]
KNOWN_CLASSES = [c.id for c in FAULT_CLASSES if c.known]
for _c in FAULT_CLASSES:
    _c.knowledge = _knowledge().get(_c.id, [])


def signature(cls, step=None):
    """Change of the twelve sensor values per unit of the fault's magnitude (noise-free)."""
    if cls.kind == "sensor":
        return np.eye(len(CHANNELS))[CH_INDEX[cls.channel]]
    h = cls.typical() if step is None else step
    off = {cls.param: h}
    return (channel_values(expand(off))[:, 0] - NOMINAL_CH) / h


SIGNATURE = {c.id: signature(c) for c in FAULT_CLASSES}                  # per unit of magnitude
SIGNATURE_N = {k: v / DIFF_SIGMA for k, v in SIGNATURE.items()}         # in units of the noise of a difference


class Plant:
    """One machine: residual errors drawn from the budget's effective priors, plus faults."""

    def __init__(self, seed=0, residual=True):
        self.rng = np.random.default_rng(seed)
        self.residual_on = residual
        self.faults = []
        self.reset()

    def reset(self, machine_seed=None):
        rng = np.random.default_rng(machine_seed) if machine_seed is not None else self.rng
        draws = _BUDGET.sample(int(rng.integers(0, 2 ** 31 - 1)), 1)
        self.residual = {p: (float(draws[p][0]) if self.residual_on else 0.0) for p in PARAMS}
        self.fault = {p: 0.0 for p in PARAMS}
        self.fault["ROTATION"] = 0.0
        self.act = {p: 0.0 for p in PARAMS}
        self.bias = {c.name: 0.0 for c in CHANNELS}
        self.faults = []
        self.healthy = self._values()
        return self.healthy

    def offsets(self):
        off = {p: self.residual[p] + self.fault[p] + self.act[p] for p in PARAMS}
        off["ROTATION"] = self.fault["ROTATION"]
        return off

    def _values(self):
        y = channel_values(expand(self.offsets()))[:, 0] - NOMINAL_CH
        return y + np.array([self.bias[c.name] for c in CHANNELS])

    def readout(self, noise=True):
        """The twelve sensors as deviations from the nominal layout."""
        y = self._values()
        return y + self.rng.normal(0.0, SIGMA) if noise else y

    def add_fault(self, cls, m):
        if cls.kind == "sensor":
            self.bias[cls.channel] += m
        else:
            self.fault[cls.param] += m
        self.faults.append((cls, float(m)))
        return self._values()

    def _repair(self, hyps):
        for cls, m in hyps:
            if cls.repair == "actuate":
                r = ACTUATOR_RANGE[cls.param]
                self.act[cls.param] = float(np.clip(self.act[cls.param] - m, -r, r))
            elif cls.repair == "recalibrate":
                self.bias[cls.channel] -= m
            else:                                   # replace or thermal re-trim: as good as new
                self.fault[cls.param] = 0.0

    def score(self, hyps):
        """Reward for a diagnosis: 0.6 x share of the fault's signature removed by the implied repair
        + 0.4 x root cause (right class 1.0, right element but wrong class 0.5)."""
        hyps = [(CLASS[h[0]], float(h[1])) for h in hyps if h[0] in CLASS]
        before = self._values()
        saved = (dict(self.act), dict(self.fault), dict(self.bias))
        self._repair(hyps)
        after = self._values()
        self.act, self.fault, self.bias = saved
        if not self.faults:
            outcome = root = 1.0 if not hyps else 0.0
        else:
            d1 = (before - self.healthy) / SIGMA
            d2 = (after - self.healthy) / SIGMA
            outcome = float(np.clip(1.0 - np.linalg.norm(d2) / np.linalg.norm(d1), 0.0, 1.0))
            hits = []
            for cls, _ in self.faults:
                best = 0.0
                for hcls, _ in hyps:
                    best = max(best, 1.0 if hcls.id == cls.id else (0.5 if hcls.element == cls.element else 0.0))
                hits.append(best)
            root = float(np.mean(hits))
        return {"outcome": outcome, "root": root, "reward": 0.6 * outcome + 0.4 * root}


def matched_filter(y, classes, mask=None, dictionary=None):
    """Best single fault for a deviation vector y (in noise units) from a dictionary of signatures.

    Returns [(class id, magnitude, squared residual)] sorted by residual.  mask selects the
    channels that were measured."""
    d = dictionary if dictionary is not None else SIGNATURE_N
    idx = np.arange(len(CHANNELS)) if mask is None else np.where(mask)[0]
    out = []
    for cid in classes:
        s = d[cid][idx]
        den = float(s @ s)
        if den <= 0.0:
            continue
        m = float(s @ y[idx]) / den
        out.append((cid, m, float(np.sum((y[idx] - m * s) ** 2))))
    out.sort(key=lambda t: t[2])
    return out
