"""The reference answer of a task record.

A record whose ground truth is a literal JSON object stores it in oracle.  A record whose ground
truth depends on the workspace's own code stores the recipe {"recipe": "engine"}; the answer is
then computed here with the same engine the grader uses, so that the reference answer and the
expected answer cannot drift apart.
"""
from euvds.tasks import grader as G


def _from_spec(spec):
    t = spec.get("type")
    if t in ("number", "exact", "choice"):
        return spec["value"]
    if t in ("set", "ordered"):
        return list(spec["value"])
    raise ValueError("no reference answer for a key of type %r" % t)


def engine_answer(engine):
    """The answer an engine task is graded against."""
    kind, case = engine["kind"], engine["case"]
    if kind == "plant.diagnose":
        from euvds.gym import tasks_diagnose as TD
        task = TD.DiagnoseTask(level=case["level"])
        task.reset(case["seed"])
        return {"faults": [{"class": c, "magnitude": m} for c, m in task.faults]}
    if kind == "review.defects":
        from euvds.gym import tasks_review as TR
        task = TR.ReviewTask(level=case["level"])
        task.reset(case["seed"])
        return {"flags": [[int(d), int(r), str(t)] for d, r, t in task.defects]}
    keys = G.ENGINES[kind](case, None)
    return {k: _from_spec(v) for k, v in keys.items() if k != "__reward__"}


def answer(rec):
    """The JSON object the reference solution writes to the answer file."""
    if rec.oracle.get("recipe") == "engine":
        return engine_answer(rec.engine)
    return rec.oracle
