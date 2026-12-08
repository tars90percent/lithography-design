#!/usr/bin/env python3
"""Generic grader of the EUV task set.

    python3 grader.py --expected /tests/expected.json --answer /workspace/answer.json --out /logs/verifier

The agent writes one JSON object to the answer file.  expected.json says how that object is
scored.  The reward is a number in [0, 1]; it is written to reward.json (labelled metrics)
and reward.txt in the output directory, the per-key detail to details.json.

Answer types of a key
    number    {"value": 5.5, "rel_tol": 0.01, "abs_tol": 0.0, "units": "sr"}   0.7 number + 0.3 units
    range     {"lo": 20, "hi": 30, "units": "um"}                             inside the interval
    exact     {"value": "ASML"}                                               normalised string equality
    choice    {"value": "B", "options": {"A": "...", "B": "..."}}             the letter or the text
    set       {"value": ["a", "b"]}                                           |given and expected| / |given or expected|
    ordered   {"value": ["a", "b", "c"]}                                      longest common subsequence / length
    text      {"must_include": [...], "must_not_include": [...]}              share of the concepts found
    map       {"value": {"k": <key spec>}}                                    mean of the keys
    band      {"lo": 0, "hi": 1, "falloff": 1.5}                              1 inside, linear decay outside
    value     {}                                                              the number itself, clipped to [0, 1]

Top-level answer types
    keys      the default: a dict of key specs, scored with the weights
    judge     a rubric; an external judge (EUVDS_JUDGE_CMD) or the concept proxy scores it
    rig       the configuration is sent to a rig (EUVDS_RIG_CMD) or to the emulator

An "engine" block replaces the expected keys by values the workspace's own code recomputes
from the case (budget engine, plant, review generator, optics geometry, formulas), so that a
task whose answer depends on code is never graded against a stale number.
"""
import argparse
import json
import math
import os
import re
import subprocess
import sys
import unicodedata

_PRESUB = (("\u00b5", "u"), ("\u03bc", "u"), ("\u00b0", " deg "), ("\u2103", " degc "),
           ("\u2013", "-"), ("\u2014", "-"), ("\u00d7", "x"), ("\u03a9", "ohm"))
_UNIT_ALIAS = {
    "percent": "%", "pct": "%", "hertz": "hz", "s 1": "hz", "1 s": "hz", "1/s": "hz", "1s": "hz", "s1": "hz",
    "nanometer": "nm", "nanometre": "nm", "nanometers": "nm", "nanometres": "nm",
    "micrometer": "um", "micrometre": "um", "micrometers": "um", "micrometres": "um", "micron": "um", "microns": "um",
    "millimeter": "mm", "millimetre": "mm", "millimeters": "mm", "millimetres": "mm",
    "centimeter": "cm", "centimetre": "cm", "meter": "m", "metre": "m", "meters": "m", "metres": "m",
    "degree": "deg", "degrees": "deg", "radian": "rad", "radians": "rad", "steradian": "sr", "steradians": "sr",
    "watt": "w", "watts": "w", "joule": "j", "joules": "j", "kelvin": "k", "pascal": "pa", "second": "s",
    "seconds": "s", "minute": "min", "minutes": "min", "hour": "h", "hours": "h", "gram": "g", "grams": "g",
    "wafer per hour": "wph", "wafers per hour": "wph", "wafers/hour": "wph", "wafer/hour": "wph",
    "photon": "photons", "pulses": "pulse", "1": "1", "dimensionless": "1", "none": "1", "": "1",
}


def normalise(s):
    """Lower-case text without punctuation, with a few symbols spelled out."""
    s = str(s)
    for a, b in _PRESUB:
        s = s.replace(a, b)
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch)).lower()
    s = re.sub(r"(?<=\d)\.(?=\d)", "\u0000", s)             # a decimal point between digits is kept
    s = re.sub(r"[^a-z0-9%\u0000]+", " ", s)
    s = re.sub(r"\s+", " ", s).strip().replace("\u0000", ".")
    return re.sub(r"^(the|a|an) ", "", s)


def norm_units(u):
    s = normalise(u).replace(" ", "")
    return _UNIT_ALIAS.get(s, s)


def as_number(x):
    """A float from a number or a string such as '1.2e3', '5.5 sr' or '1,234.5'; None when it is not one."""
    if isinstance(x, bool):
        return None
    if isinstance(x, (int, float)):
        return float(x) if math.isfinite(x) else None
    if not isinstance(x, str):
        return None
    s = x.strip().replace("\u00a0", " ")
    s = re.sub(r"(?<=\d),(?=\d{3}\b)", "", s)
    m = re.match(r"^[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?", s)
    if not m:
        return None
    try:
        v = float(m.group(0))
    except ValueError:
        return None
    return v if math.isfinite(v) else None


def _text_score(spec, got):
    text = got if isinstance(got, str) else json.dumps(got, ensure_ascii=False)
    low = normalise(text)
    must = spec.get("must_include") or []
    hit = 0
    for c in must:
        if str(c).startswith("re:"):
            ok = re.search(str(c)[3:], low) is not None
        else:
            ok = normalise(c) in low
        hit += 1 if ok else 0
    score = hit / len(must) if must else (1.0 if low else 0.0)
    for c in spec.get("must_not_include") or []:
        if normalise(c) in low:
            score *= 0.5
    if spec.get("min_words") and len(low.split()) < spec["min_words"]:
        score *= 0.5
    return score


def _lcs(a, b):
    n, m = len(a), len(b)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n):
        for j in range(m):
            dp[i + 1][j + 1] = dp[i][j] + 1 if a[i] == b[j] else max(dp[i][j + 1], dp[i + 1][j])
    return dp[n][m]


def _number_ok(spec, got):
    v = as_number(got)
    if v is None:
        return 0.0
    tol = max(float(spec.get("abs_tol", 0.0) or 0.0), float(spec.get("rel_tol", 0.01) or 0.0) * abs(spec["value"]))
    return 1.0 if abs(v - spec["value"]) <= tol else 0.0


def _units_of(got):
    if isinstance(got, dict):
        for k in ("units", "unit"):
            if k in got:
                return got[k]
    return ""


def score_key(spec, got):
    """Score of one key: a number in [0, 1]."""
    t = spec.get("type", "exact")
    if t == "number":
        s = _number_ok(spec, got)
        if spec.get("units") is not None:
            s = 0.7 * s + 0.3 * (1.0 if norm_units(_units_of(got)) == norm_units(spec["units"]) else 0.0)
        return s
    if t == "range":
        v = as_number(got)
        if v is None:
            return 0.0
        pad = 1e-9 * max(1.0, abs(spec["lo"]), abs(spec["hi"]))
        s = 1.0 if spec["lo"] - pad <= v <= spec["hi"] + pad else 0.0
        if spec.get("units") is not None:
            s = 0.7 * s + 0.3 * (1.0 if norm_units(_units_of(got)) == norm_units(spec["units"]) else 0.0)
        return s
    if t == "exact":
        if isinstance(got, (dict, list)):
            got = json.dumps(got, ensure_ascii=False)
        return 1.0 if normalise(got) == normalise(spec["value"]) else 0.0
    if t == "choice":
        opts = spec.get("options") or {}
        if isinstance(got, dict):
            got = got.get("choice", got.get("answer", ""))
        g = normalise(got)
        if g in {normalise(k) for k in opts}:
            return 1.0 if g == normalise(spec["value"]) else 0.0
        return 1.0 if g == normalise(opts.get(spec["value"], "\0")) else 0.0
    if t == "set":
        exp = {normalise(x) for x in spec["value"]}
        giv = {normalise(x) for x in got} if isinstance(got, (list, tuple, set)) else {normalise(got)}
        if not exp and not giv:
            return 1.0
        return len(exp & giv) / len(exp | giv)
    if t == "ordered":
        exp = [normalise(x) for x in spec["value"]]
        giv = [normalise(x) for x in got] if isinstance(got, (list, tuple)) else [normalise(got)]
        if not exp:
            return 1.0 if not giv else 0.0
        return _lcs(exp, giv) / max(len(exp), len(giv))
    if t == "text":
        return _text_score(spec, got)
    if t == "map":
        exp = spec["value"]
        giv = got if isinstance(got, dict) else {}
        if not exp:
            return 1.0
        return sum(score_key(s, giv.get(k)) for k, s in exp.items()) / len(exp)
    if t == "band":
        v = as_number(got)
        if v is None:
            return 0.0
        if spec["lo"] <= v <= spec["hi"]:
            return 1.0
        dist = spec["lo"] - v if v < spec["lo"] else v - spec["hi"]
        return max(0.0, 1.0 - dist / float(spec.get("falloff", 1.0)))
    if t == "value":
        v = as_number(got)
        return 0.0 if v is None else max(0.0, min(1.0, v))
    raise ValueError("unknown key type %r" % t)


def score_keys(keys, got, weights=None):
    """({key: score}, total).  A bare value is accepted when there is exactly one key."""
    if not isinstance(got, dict):
        got = {next(iter(keys)): got} if len(keys) == 1 else {}
    weights = weights or {}
    scores, total, wsum = {}, 0.0, 0.0
    for k, spec in keys.items():
        w = float(weights.get(k, 1.0))
        s = score_key(spec, got.get(k))
        scores[k] = s
        total += w * s
        wsum += w
    return scores, (total / wsum if wsum else 0.0)


# ----------------------------------------------------------------------------- engines
def _project():
    p = os.environ.get("EUVDS_PROJECT", "/opt/euvds")
    if p not in sys.path:
        sys.path.insert(0, p)
    return p


def _scaled(dist, k):
    from euvds.budgets import error_budget as EB
    p = dict(dist.p)
    if dist.family == "normal":
        p["sigma"] = p["sigma"] * k
    elif dist.family == "uniform":
        m, h = 0.5 * (p["lo"] + p["hi"]), 0.5 * (p["hi"] - p["lo"]) * k
        p["lo"], p["hi"] = m - h, m + h
    elif dist.family == "triangular":
        m = p["mode"]
        p["lo"], p["hi"] = m + (p["lo"] - m) * k, m + (p["hi"] - m) * k
    return EB.Dist(dist.family, **p)


def _scale_contributor(c, k):
    c.dist = _scaled(c.dist, k)
    if c.residual is not None:
        c.residual = _scaled(c.residual, k)


def _eng_budget_metric(case, got):
    _project()
    from euvds.budgets import error_budget as EB
    b = EB.load_budget(case["budget"])
    for cid, k in (case.get("scale") or {}).items():
        _scale_contributor(next(c for c in b.contributors if c.id == cid), k)
    res = EB.run(b, n=case.get("n", 20000), seed=case.get("seed", 7), outdir=None, plots=False)
    m = res["metrics"][case["metric"]]
    stat = case.get("stat", "rms")
    v = {"rms": m["dev_sigma"], "3sigma": 3.0 * m["dev_sigma"], "mean": m["mean"], "p975": m["p975"],
         "p025": m["p025"], "p95": m["dev_p95"]}[stat]
    return {"value": {"type": "number", "value": float(v), "rel_tol": case.get("rel_tol", 0.03)}}


def _eng_budget_close(case, got):
    _project()
    from euvds.budgets import error_budget as EB
    b = EB.load_budget(case["budget"])
    req = next(r for r in b.requirements if r.id == case["requirement"])
    k = case.get("k", 0.5)
    nom = b.nominal_values()
    S = b.sensitivities([req.metric])

    def linear():
        L = b.linear(S, nom).get(req.metric)
        return L
    base = linear()
    shares = {c.id: sh for c, _, sh in base["rows"]} if base else {}
    best, best_share = None, -1.0
    for c in b.contributors:
        saved = (c.dist, c.residual)
        _scale_contributor(c, k)
        L = linear()
        c.dist, c.residual = saved
        if L and L["sigma"] <= req.limit and shares.get(c.id, 0.0) > best_share:
            best, best_share = c.id, shares.get(c.id, 0.0)
    return {"contributor": {"type": "exact", "value": best or "none"}}


def _eng_plant_predict(case, got):
    _project()
    import numpy as np
    from euvds.gym import plant as PL
    cls = PL.CLASS[case["fault"]]
    if cls.kind == "sensor":
        y = np.zeros(len(PL.CHANNELS))
        y[PL.CH_INDEX[cls.channel]] = case["magnitude"]
    else:
        y = PL.channel_values(PL.expand({cls.param: case["magnitude"]}))[:, 0] - PL.NOMINAL_CH
    v = float(y[PL.CH_INDEX[case["channel"]]]) * case.get("scale", 1.0)
    return {"value": {"type": "number", "value": v, "rel_tol": case.get("rel_tol", 0.02),
                      "abs_tol": case.get("abs_tol", 0.0)}}


def _hyps(got):
    raw = got.get("faults", []) if isinstance(got, dict) else got
    out = []
    for h in raw or []:
        if isinstance(h, dict):
            out.append((str(h.get("class", h.get("id", ""))), float(h.get("magnitude", h.get("value", 0.0)))))
        elif isinstance(h, (list, tuple)) and len(h) >= 2:
            out.append((str(h[0]), float(h[1])))
    return out


def _eng_plant_diagnose(case, got):
    _project()
    from euvds.gym import tasks_diagnose as TD
    task = TD.DiagnoseTask(level=case["level"])
    task.reset(case["seed"])
    reward, _, _ = task.step(_hyps(got))
    return {"__reward__": float(reward)}


def _eng_plant_separability(case, got):
    _project()
    from euvds.gym import analysis as AN
    from euvds.gym import plant as PL
    d = AN.pairwise_separability(PL.FAULT_CLASSES, case.get("typical", False))
    i, j = PL.CH_INDEX.get(case["a"]), PL.CH_INDEX.get(case["b"])
    ids = [c.id for c in PL.FAULT_CLASSES]
    i, j = ids.index(case["a"]), ids.index(case["b"])
    return {"sigma": {"type": "number", "value": float(min(d[i, j], d[j, i])), "rel_tol": 0.02}}


def _eng_plant_channels(case, got):
    _project()
    import numpy as np
    from euvds.gym import plant as PL
    cls = PL.CLASS[case["fault"]]
    if cls.kind == "sensor":
        y = np.zeros(len(PL.CHANNELS))
        y[PL.CH_INDEX[cls.channel]] = case["magnitude"]
    else:
        y = PL.channel_values(PL.expand({cls.param: case["magnitude"]}))[:, 0] - PL.NOMINAL_CH
    names = [PL.CH_NAMES[k] for k in range(len(PL.CHANNELS)) if abs(y[k]) > case.get("threshold", 1.0) * PL.DIFF_SIGMA[k]]
    return {"channels": {"type": "set", "value": names}}


def _eng_review(case, got):
    _project()
    from euvds.gym import tasks_review as TR
    task = TR.ReviewTask(level=case["level"])
    task.reset(case["seed"])
    raw = got.get("flags", []) if isinstance(got, dict) else got
    flags = [(int(f[0]), int(f[1]), str(f[2])) for f in raw or [] if isinstance(f, (list, tuple)) and len(f) >= 3]
    reward, _, _ = task.step(flags)
    return {"__reward__": float(reward)}


def _eng_optics(case, got):
    _project()
    import math
    from euvds.model import params as P
    what = case["what"]
    if what == "incidence":
        v = P.incidence_angle(case["mirror"])
    elif what == "point":
        v = getattr(P, case["name"])[case.get("index", 0)]
    elif what == "distance":
        a, b = case["a"], case["b"]
        pts = dict(P.optical_path())
        pa = pts.get(P._PATH_KEY.get(a, a), getattr(P, a, None))
        pb = pts.get(P._PATH_KEY.get(b, b), getattr(P, b, None))
        v = math.hypot(pa[0] - pb[0], pa[1] - pb[1])
    elif what == "collector_sr":
        v = P.COLLECTOR_SR
    elif what == "half_angle":
        v = math.degrees(case["which"] == "plasma" and P.PLASMA_HALF_ANGLE or P.IF_HALF_ANGLE)
    elif what == "count":
        obj = getattr(P, case["name"])
        v = len(obj() if callable(obj) else obj)
    else:
        raise ValueError("unknown optics query %r" % what)
    return {"value": {"type": "number", "value": float(v), "rel_tol": case.get("rel_tol", 0.005),
                      "abs_tol": case.get("abs_tol", 0.0)}}


def _eng_equation(case, got):
    _project()
    from euvds.knowledge import equations as EQ
    if case.get("target"):
        v = EQ.solve_unique(case["expression"], case["env"], case["target"], case["value"], case["guess"],
                             domain=case.get("domain"))
        if v is None:
            raise ValueError("the equation has no single solution for %s" % case["target"])
    else:
        v = EQ.evaluate(case["expression"], case["env"])
    return {"value": {"type": "number", "value": float(v), "rel_tol": case.get("rel_tol", 0.01)}}


def _eng_rig_plant(case, got):
    """The plant with the case's faults, after the configuration in the answer: the largest
    ratio of a production sensor to its limit (1 or less: in spec)."""
    _project()
    import numpy as np
    from euvds.gym import plant as PL
    p = PL.Plant(seed=case["seed"])
    p.reset(case["seed"])
    for cid, m in case["faults"]:
        p.add_fault(PL.CLASS[cid], m)
    cfg = got.get("config", {}) if isinstance(got, dict) else {}
    power = float(cfg.get("power", 1.0))
    for k, v in cfg.items():
        if k in p.act:
            p.act[k] = float(np.clip(float(v), -PL.ACTUATOR_RANGE[k], PL.ACTUATOR_RANGE[k]))
    y = p.readout(noise=False)
    i = PL.CH_INDEX
    nominal_dose = float(PL.NOMINAL_CH[i["dose"]])
    dose_err = power * (y[i["dose"]] + nominal_dose) / nominal_dose - 1.0
    spec = case["spec"]
    r = max(abs(y[i["spot"]]) / spec["spot"], abs(y[i["angle"]]) / spec["angle"], abs(dose_err) / spec["dose"])
    return {"ratio": {"type": "number", "value": float(r)},
            "spot": {"type": "number", "value": float(y[i["spot"]]), "rel_tol": 0.05, "abs_tol": 1e-9},
            "angle": {"type": "number", "value": float(y[i["angle"]]), "rel_tol": 0.05, "abs_tol": 1e-9},
            "dose_error": {"type": "number", "value": float(dose_err), "rel_tol": 0.05, "abs_tol": 1e-9}}


def _linear_rows(case):
    """The first-order breakdown of one metric of a budget, after the scalings of the case."""
    _project()
    from euvds.budgets import error_budget as EB
    b = EB.load_budget(case["budget"])
    for cid, k in (case.get("scale") or {}).items():
        _scale_contributor(next(c for c in b.contributors if c.id == cid), k)
    S = b.sensitivities([case["metric"]])
    L = b.linear(S, b.nominal_values()).get(case["metric"])
    if not L or not L["rows"]:
        raise ValueError("no first-order breakdown of %s in %s" % (case["metric"], case["budget"]))
    return L


def _eng_budget_term(case, got):
    L = _linear_rows(case)
    row = next((r for r in L["rows"] if r[0].id == case["contributor"]), None)
    if row is None:
        raise ValueError("contributor %s has no term in %s" % (case["contributor"], case["metric"]))
    v = float(row[1])
    return {"term": {"type": "number", "value": v, "rel_tol": 0.01, "abs_tol": 1e-12 * max(1.0, abs(v))}}


def _eng_budget_sigma(case, got):
    L = _linear_rows(case)
    return {"sigma": {"type": "number", "value": float(L["sigma"]), "rel_tol": 0.01}}


def _eng_budget_rank(case, got):
    L = _linear_rows(case)
    rows = sorted(L["rows"], key=lambda r: (-abs(r[2]), r[0].id))
    return {"contributor": {"type": "exact", "value": rows[int(case.get("rank", 1)) - 1][0].id}}


def _eng_budget_share(case, got):
    L = _linear_rows(case)
    row = next((r for r in L["rows"] if r[0].id == case["contributor"]), None)
    if row is None:
        raise ValueError("contributor %s has no term in %s" % (case["contributor"], case["metric"]))
    return {"share": {"type": "number", "value": float(row[2]), "rel_tol": 0.02, "abs_tol": 1e-6}}


# ----------------------------------------------------------------------------- rig emulators
# A rig task sends a configuration to a rig and compares the measurement with the acceptance band
# of its rig card.  Without a connected rig (EUVDS_RIG_CMD) the measurement comes from the
# emulator named in the card; the grader then labels the result as emulated.
def _cfg(got):
    return got.get("config", {}) if isinstance(got, dict) else {}


def _num(cfg, name):
    v = as_number(cfg.get(name))
    if v is None:
        raise ValueError("configuration key %r is missing or not a number" % name)
    return v


def _eng_rig_mirror_null(case, got):
    """Beam offset (um) on a detector at the given distance after a tip-tilt mirror."""
    c = _cfg(got)
    tx, ty = _num(c, "tilt_x_urad"), _num(c, "tilt_y_urad")
    if abs(tx) > case["range_urad"] or abs(ty) > case["range_urad"]:
        raise ValueError("the tilt is outside the range of the mount")
    ox = case["distance_m"] * (tx - case["target_x_urad"])
    oy = case["distance_m"] * (ty - case["target_y_urad"])
    return {"offset_um": {"type": "number", "value": math.hypot(ox, oy)}}


def _eng_rig_heater_trim(case, got):
    """Temperature error (K) of a heated block after the settling time."""
    c = _cfg(got)
    p = _num(c, "heater_W")
    if not 0.0 <= p <= case["max_W"]:
        raise ValueError("the heater power is outside its range")
    dt = p * case["thermal_resistance_K_per_W"] * (1.0 - math.exp(-case["settle_s"] / case["tau_s"]))
    return {"temperature_error_K": {"type": "number", "value": abs(case["base_C"] + dt - case["target_C"])}}


def _eng_rig_pumpdown(case, got):
    """Steady-state pressure (mbar) of a chamber with a speed-controlled pump."""
    c = _cfg(got)
    f = _num(c, "pump_fraction")
    if not 0.0 < f <= 1.0:
        raise ValueError("the pump fraction must be above 0 and at most 1")
    s_eff = case["pump_speed_L_s"] * f * case["conductance_factor"]
    q = case["outgassing_mbar_L_s"] + case["leak_mbar_L_s"]
    return {"pressure_mbar": {"type": "number", "value": q / s_eff}}


def _eng_rig_droplet(case, got):
    """Relative diameter error (%) of a droplet from a capillary nozzle (Rayleigh breakup)."""
    c = _cfg(got)
    q, f = _num(c, "flow_mm3_s"), _num(c, "freq_kHz")
    if not 0.0 < q <= case["max_flow_mm3_s"]:
        raise ValueError("the flow is outside the range of the controller")
    if not case["min_kHz"] <= f <= case["max_kHz"]:
        raise ValueError("the drive frequency is outside the range of the amplifier")
    d_um = (6.0 * (q * 1e-9) / (math.pi * f * 1e3)) ** (1.0 / 3.0) * 1e6
    return {"diameter_error_pct": {"type": "number",
                                   "value": 100.0 * abs(d_um - case["target_um"]) / case["target_um"]}}


def _eng_rig_dose_atten(case, got):
    """Output voltage (V) of a photodiode amplifier behind a neutral-density filter."""
    c = _cfg(got)
    od = _num(c, "optical_density")
    if not 0.0 <= od <= case["max_od"]:
        raise ValueError("the optical density is outside the filter set")
    v = case["power_W"] * (10.0 ** (-od)) * case["responsivity_A_per_W"] * case["gain_V_per_A"]
    return {"output_V": {"type": "number", "value": v}}


ENGINES = {
    "budget.metric": _eng_budget_metric, "budget.close": _eng_budget_close, "plant.predict": _eng_plant_predict,
    "budget.term": _eng_budget_term, "budget.sigma": _eng_budget_sigma,
    "plant.diagnose": _eng_plant_diagnose, "plant.separability": _eng_plant_separability,
    "plant.channels": _eng_plant_channels, "review.defects": _eng_review, "optics.value": _eng_optics,
    "equation.solve": _eng_equation, "rig.plant": _eng_rig_plant,
    "budget.rank": _eng_budget_rank, "budget.share": _eng_budget_share,
    "rig.mirror_null": _eng_rig_mirror_null, "rig.heater_trim": _eng_rig_heater_trim,
    "rig.pumpdown": _eng_rig_pumpdown, "rig.droplet": _eng_rig_droplet, "rig.dose_atten": _eng_rig_dose_atten,
}


# ----------------------------------------------------------------------------- judge and rig
def judge_proxy(rubric, text):
    """Share of the weighted concepts of the rubric that the text contains."""
    total, wsum = 0.0, 0.0
    for item in rubric:
        w = float(item.get("weight", 1.0))
        total += w * _text_score({"must_include": item.get("concepts", []),
                                  "must_not_include": item.get("forbidden", [])}, text)
        wsum += w
    return total / wsum if wsum else 0.0


def judge_external(rubric, reference, text, task_id):
    cmd = os.environ.get("EUVDS_JUDGE_CMD")
    if not cmd:
        return None
    try:
        p = subprocess.run(cmd, shell=True, input=json.dumps({"task_id": task_id, "rubric": rubric,
                                                              "reference": reference, "answer": text}),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=300)
        return max(0.0, min(1.0, float(json.loads(p.stdout)["score"])))
    except Exception as exc:                                   # the proxy is the fallback
        return {"error": "%s: %s" % (type(exc).__name__, exc)}


def rig_measure(rig, got):
    """The measurement of a rig for the configuration in the answer: (metric value, mode)."""
    cfg = got.get("config", {}) if isinstance(got, dict) else {}
    cmd = os.environ.get("EUVDS_RIG_CMD")
    if cmd and rig.get("card"):
        try:
            p = subprocess.run(cmd, shell=True, input=json.dumps({"card": rig["card"], "config": cfg}),
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=600)
            out = json.loads(p.stdout)
            if out.get("rig_id") != rig["card"].get("id"):
                raise ValueError("the rig answered as %r" % out.get("rig_id"))
            return float(out["metrics"][rig["metric"]["name"]]), "rig"
        except Exception as exc:
            return None, "rig error: %s: %s" % (type(exc).__name__, exc)
    keys = ENGINES[rig["emulator"]["kind"]](rig["emulator"]["case"], got)
    return float(keys[rig["metric"]["name"]]["value"]), "emulated"


# ----------------------------------------------------------------------------- grade
def grade(expected, got):
    """(reward, details) for the answer got against expected.json."""
    ans = expected.get("answer") or {"type": "keys", "keys": {}}
    details = {"id": expected.get("id"), "mode": "deterministic"}
    if got is None:                                 # no answer file, or one that is not JSON
        details["error"] = "no answer"
        return 0.0, details
    if ans.get("type") == "judge":
        text = got.get("answer", "") if isinstance(got, dict) else got
        ext = judge_external(ans.get("rubric") or [], ans.get("reference", ""), text, expected.get("id"))
        if isinstance(ext, dict):
            details.update(mode="judge-proxy", judge_error=ext["error"])
            r = judge_proxy(ans.get("rubric") or [], text)
        elif ext is None:
            details.update(mode="judge-proxy")
            r = judge_proxy(ans.get("rubric") or [], text)
        else:
            details.update(mode="judge")
            r = ext
        return r, details
    if ans.get("type") == "rig":
        try:
            v, mode = rig_measure(ans, got)
        except Exception as exc:                               # a rejected configuration
            details.update(mode="rig-error", error="%s: %s" % (type(exc).__name__, exc))
            return 0.0, details
        details.update(mode=mode)
        if v is None:
            return 0.0, details
        m = ans["metric"]
        return score_key({"type": "band", "lo": m["lo"], "hi": m["hi"], "falloff": m.get("falloff", 1.0)}, v), details
    keys = ans.get("keys") or {}
    if expected.get("engine"):
        eng = expected["engine"]
        try:
            keys = ENGINES[eng["kind"]](eng["case"], got)
            details.update(mode="engine", engine=eng["kind"])
        except Exception as exc:
            details.update(mode="engine-error", error="%s: %s" % (type(exc).__name__, exc))
            return 0.0, details
        if "__reward__" in keys:                 # the engine scored the answer itself
            r = max(0.0, min(1.0, float(keys.pop("__reward__"))))
            details["keys"] = {k: score_key(v, got.get(k)) for k, v in keys.items()}
            return r, details
    scores, total = score_keys(keys, got, ans.get("weights"))
    details["keys"] = scores
    return total, details


def _load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f), None
    except FileNotFoundError:
        return None, "no file"
    except Exception as exc:
        return None, "%s: %s" % (type(exc).__name__, exc)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Grade the answer of one task.")
    ap.add_argument("--expected", required=True)
    ap.add_argument("--answer", required=True)
    ap.add_argument("--out", required=True, help="directory for reward.json, reward.txt and details.json")
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    expected, err = _load(a.expected)
    got, err2 = _load(a.answer)
    if expected is None:
        reward, details = 0.0, {"error": "expected.json: %s" % err}
    elif got is None:
        reward, details = 0.0, {"id": expected.get("id"), "error": "answer: %s" % err2}
    else:
        try:
            reward, details = grade(expected, got)
        except Exception as exc:
            reward, details = 0.0, {"id": expected.get("id"), "error": "%s: %s" % (type(exc).__name__, exc)}
    reward = max(0.0, min(1.0, float(reward)))
    n_ok = sum(1 for v in (details.get("keys") or {}).values() if v >= 0.999)
    with open(os.path.join(a.out, "reward.json"), "w", encoding="utf-8") as f:
        json.dump({"reward": round(reward, 6), "keys_correct": n_ok, "keys_total": len(details.get("keys") or {})}, f)
    with open(os.path.join(a.out, "reward.txt"), "w", encoding="utf-8") as f:
        f.write("%.6f\n" % reward)
    with open(os.path.join(a.out, "details.json"), "w", encoding="utf-8") as f:
        json.dump(details, f, indent=1, sort_keys=True)
    print("reward %.4f  %s" % (reward, json.dumps(details, sort_keys=True)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
