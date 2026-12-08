"""The task corpus: a deterministic build artefact.

The corpus is one gzip-compressed JSON Lines file (one task record per line) and a manifest.
Records are materialised into Harbor task directories on demand (harbor.py), so that a corpus of
tens of thousands of tasks does not need tens of thousands of directories.
"""
import gzip
import hashlib
import json
import os
import re

from euvds.tasks import schema as S

HERE = os.path.dirname(os.path.abspath(__file__))
CORPUS_DIR = os.path.join(HERE, "corpus")
TASKS = os.path.join(CORPUS_DIR, "tasks.jsonl.gz")
MANIFEST = os.path.join(CORPUS_DIR, "manifest.json")
KINDS = ("knowledge", "engine", "rig")


def kind_of(rec):
    """knowledge | engine | rig.

    An equation task is a knowledge task: it comes from an equation of the knowledge base and is
    verified by recomputing the formula, not by running a model of the machine.
    """
    if rec.verification == "rig":
        return "rig"
    if rec.verification in ("engine", "simulation"):
        return "knowledge" if rec.form.startswith("equation.") else "engine"
    return "knowledge"


# forms whose records are one drawn case of a question the corpus also asks with other numbers
DRAWN = {"equation.apply": 1, "equation.solve": 1000, "plant.predict": 1, "plant.channels": 1}


def is_instance(rec):
    """True when the record is a parameterised instance rather than a question of its own.

    equation.apply     .v<k>           k > 0 is a draw, .v0 uses the typical values
    equation.solve     .v<n*1000+k>    k > 0 is a draw, k = 0 uses the typical values
    plant.predict      .v<k>           k > 0 is a draw, .v0 uses the typical magnitude
    plant.channels     .v<k>           k > 0 is a draw
    plant.diagnose     .s<seed>        every seed is another machine state of the same question
    review.defects     .s<seed>        every seed is another set of documents of the same question
    budget.metric      .s<seed>        seed 11 repeats seed 7 with another random stream
    """
    if rec.form in DRAWN:
        m = re.search(r"\.v(\d+)$", rec.id)
        if not m:
            return False
        v = int(m.group(1))
        # equation.solve numbers its variants <variable> * 1000 + <draw>; the others number the draw
        # (until 2026-12-05 the modulus was applied to every form, so that % 1 made every draw of
        # equation.apply, plant.predict and plant.channels count as a question of its own)
        return v % DRAWN[rec.form] > 0 if rec.form == "equation.solve" else v > 0
    if rec.form in ("plant.diagnose", "review.defects"):
        return True
    return rec.form == "budget.metric" and rec.id.endswith(".s11")


def build(scale=1.0, instances=None, kinds=KINDS):
    """Every task record of the chosen kinds.

    Returns (records, report); the report lists duplicate ids and records that do not validate.
    """
    recs, leak_drops, unverifiable = [], 0, 0
    if "knowledge" in kinds:
        from euvds.tasks.gen_knowledge import Knowledge
        K = Knowledge()
        recs += K.generate(scale, instances)
        leak_drops = len(K.leak_drops)
        unverifiable = len(K.unverifiable)
    if "engine" in kinds:
        from euvds.tasks.gen_engine import Engine
        recs += Engine().generate(scale)
    if "rig" in kinds:
        from euvds.tasks.gen_rig import Rigs
        recs += Rigs().generate(scale)
    seen, out, dups = set(), [], []
    for r in recs:
        if r.id in seen:
            dups.append(r.id)
            continue
        seen.add(r.id)
        out.append(r)
    invalid = [(r.id, S.validate(r)) for r in out if S.validate(r)]
    return out, {"duplicates": dups, "invalid": invalid, "leak_drops": leak_drops,
                  "unverifiable": unverifiable}


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _label(k):
    if isinstance(k, str):
        return k
    if isinstance(k, (tuple, list)):
        return "+".join(str(x) for x in k)
    return str(k)


def _count(records, key):
    out = {}
    for r in records:
        k = _label(key(r))
        out[k] = out.get(k, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: (-kv[1], kv[0])))


def _tags(records):
    out = {}
    for r in records:
        for t in r.tags:
            out[t] = out.get(t, 0) + 1
    return dict(sorted(out.items(), key=lambda kv: (-kv[1], kv[0])))


def manifest(records, params=None):
    from euvds.knowledge import render_knowledge as RK
    index = os.path.join(os.path.dirname(RK.__file__), "index.json")
    entries = set()
    for r in records:
        entries.update((r.evidence or {}).get("entries", ()))
    return {
        "generator": "euvds.tasks",
        "params": params or {},
        "records": len(records),
        "questions": sum(1 for r in records if not is_instance(r)),
        "parameterised_instances": sum(1 for r in records if is_instance(r)),
        "cross_entry_tasks": sum(1 for r in records if "cross" in r.tags),
        "judge_tasks": sum(1 for r in records if r.verification == "judge"),
        "rig_tasks": sum(1 for r in records if r.verification == "rig"),
        "by_kind": _count(records, kind_of),
        "by_tag": _tags(records),
        "by_form": _count(records, lambda r: r.form),
        "by_verification": _count(records, lambda r: r.verification),
        "by_book": _count(records, lambda r: r.book),
        "by_depth": _count(records, lambda r: r.depth),
        "by_difficulty": _count(records, lambda r: r.difficulty),
        "by_subsystem": _count(records, lambda r: r.subsystem),
        "by_lifecycle": _count(records, lambda r: tuple(r.lifecycle)),
        "by_evidence_verification": _count(records, lambda r: (r.evidence or {}).get("verification", "-")),
        "by_evidence_confidence": _count(records, lambda r: (r.evidence or {}).get("confidence", "-")),
        "knowledge_entries_referenced": len(entries),
        "knowledge_index_sha256": sha256(index) if os.path.exists(index) else None,
    }


def write(records, params=None, out_dir=CORPUS_DIR):
    """Write tasks.jsonl.gz and manifest.json; returns (path of the tasks, manifest)."""
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "tasks.jsonl.gz")
    with open(path, "wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
            for r in records:
                gz.write((r.to_json() + "\n").encode("utf-8"))
    man = manifest(records, params)
    man["sha256"] = sha256(path)
    man["bytes"] = os.path.getsize(path)
    tmp = os.path.join(out_dir, "manifest.json.tmp")          # written beside the target, then renamed
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(man, f, indent=1, sort_keys=True)
        f.write("\n")
    os.replace(tmp, os.path.join(out_dir, "manifest.json"))
    return path, man


def load(path=TASKS):
    """Iterate over the records of a corpus file."""
    with gzip.open(path, "rt", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield S.TaskRecord.from_dict(json.loads(line))


def read_manifest(path=MANIFEST):
    with open(path, encoding="utf-8") as f:
        return json.load(f)
