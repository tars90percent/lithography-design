"""Local check of a task sample, without containers.

For every record the reference answer must score 1, a missing answer 0, and a wrong answer
less than 1.  The grader is the one the materialised task uses (euvds/tasks/grader.py); the
project path is taken from EUVDS_PROJECT, as in the verifier image.
"""
import json
import os
import random
import subprocess
import sys
import tempfile

from euvds.tasks import grader as G
from euvds.tasks import oracle

WRONG = -12345.678


def wrong_answer(rec):
    """An answer that is wrong in every key."""
    if rec.verification == "judge":
        return {"answer": "This is not known."}
    if rec.verification == "rig":
        return {"config": {k: 0.0 for k in rec.answer.get("config_keys", [])}}
    out = {}
    for k, spec in (rec.answer.get("keys") or {}).items():
        t = spec.get("type")
        if t in ("number", "range", "band", "value"):
            out[k] = WRONG
        elif t == "choice":
            out[k] = next((o for o in sorted(spec.get("options", {})) if o != spec.get("value")), "Z")
        elif t in ("set", "ordered"):
            out[k] = ["zzz"]
        elif t == "map":
            out[k] = {kk: WRONG for kk in spec.get("value", {})}
        elif t == "faults":
            from euvds.gym import plant as PL
            out[k] = [{"class": PL.FAULT_CLASSES[0].id, "magnitude": 0.0}]
        elif t == "flags":
            out[k] = [[0, 0, "NOPE"]]
        else:
            out[k] = "zzz"
    return out


def _score(expected, got):
    try:
        return float(G.grade(expected, got)[0])
    except Exception:
        return 0.0


def check(records):
    """(summary, failures) for the records."""
    per_form, failures = {}, []
    for r in records:
        expected = r.expected()
        try:
            ref = oracle.answer(r)
        except Exception as exc:
            failures.append((r.id, "reference answer failed: %s: %s" % (type(exc).__name__, exc)))
            continue
        s_ref = _score(expected, ref)
        s_blank = _score(expected, None)
        s_wrong = _score(expected, wrong_answer(r))
        d = per_form.setdefault(r.form, {"n": 0, "reference_ok": 0, "blank_zero": 0, "wrong_below_one": 0,
                                         "wrong_mean": 0.0})
        d["n"] += 1
        d["wrong_mean"] += s_wrong
        if s_ref >= 0.999:
            d["reference_ok"] += 1
        else:
            failures.append((r.id, "reference answer scored %.4f" % s_ref))
        if s_blank <= 1e-9:
            d["blank_zero"] += 1
        else:
            failures.append((r.id, "a missing answer scored %.4f" % s_blank))
        if s_wrong < 0.999:
            d["wrong_below_one"] += 1
        else:
            failures.append((r.id, "a wrong answer scored %.4f" % s_wrong))
    for d in per_form.values():
        d["wrong_mean"] = round(d["wrong_mean"] / max(d["n"], 1), 4)
    return per_form, failures


def sample(records, n, seed=1):
    """Up to n records, spread over the forms."""
    by_form = {}
    for r in records:
        by_form.setdefault(r.form, []).append(r)
    rnd = random.Random(seed)
    out = []
    forms = sorted(by_form)
    while len(out) < n and forms:
        for f in list(forms):
            pool = by_form[f]
            if not pool:
                forms.remove(f)
                continue
            out.append(pool.pop(rnd.randrange(len(pool))))
            if len(out) >= n:
                break
    return out


def cli_check(records, project=None):
    """Run the grader as the verifier script does, on files; returns (ok, rows)."""
    project = project or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    env = dict(os.environ, EUVDS_PROJECT=project)
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for r in records:
            exp = os.path.join(tmp, "expected.json")
            with open(exp, "w", encoding="utf-8") as f:
                json.dump(r.expected(), f)
            ans = os.path.join(tmp, "answer.json")
            with open(ans, "w", encoding="utf-8") as f:
                json.dump(oracle.answer(r), f)
            out = os.path.join(tmp, "verifier")
            p = subprocess.run([sys.executable, os.path.join(project, "euvds", "tasks", "grader.py"),
                                "--expected", exp, "--answer", ans, "--out", out],
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
            with open(os.path.join(out, "reward.json"), encoding="utf-8") as f:
                reward = json.load(f)
            rows.append((r.id, p.returncode, reward["reward"]))
    return all(code == 0 and reward >= 0.999 for _, code, reward in rows), rows
