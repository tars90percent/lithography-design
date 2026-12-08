"""Self-checks of the task generator.

    python3 euvds/tasks/verify_tasks.py [-v]

Prints one line per check and a summary line "<n> check(s) failed"; exit code 1 when a check
fails.  The checks generate a small sample of every kind of task, validate the records, grade
reference, missing and wrong answers, look for answers that leaked into an instruction,
materialise a few Harbor task directories and run the verifier script on them, and compare the
corpus on disk with its manifest when there is one.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)

from euvds.tasks import corpus as C  # noqa: E402
from euvds.tasks import grader as G  # noqa: E402
from euvds.tasks import harness as H  # noqa: E402
from euvds.tasks import harbor  # noqa: E402
from euvds.tasks import oracle  # noqa: E402
from euvds.tasks import schema as S  # noqa: E402

NAME = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]*/[a-zA-Z0-9][a-zA-Z0-9._-]*$")
FAILED = []


def check(name, ok, detail=""):
    print("  %s %s%s" % ("ok  " if ok else "FAIL", name, (" - " + detail) if detail and not ok else ""))
    if not ok:
        FAILED.append(name)
    return ok


def main(argv=None):
    verbose = bool(argv) and "-v" in argv
    from euvds.tasks.gen_engine import Engine
    from euvds.tasks.gen_knowledge import Knowledge
    from euvds.tasks.gen_rig import Rigs

    recs = Knowledge().generate(0.02, 2) + Engine().generate(0.004) + Rigs().generate(0.05)
    kinds = {}
    for r in recs:
        kinds[C.kind_of(r)] = kinds.get(C.kind_of(r), 0) + 1
    bad = [(r.id, S.validate(r)) for r in recs if S.validate(r)]
    ids = [r.id for r in recs]
    check("generated records validate (%s)" % ", ".join("%s %d" % kv for kv in sorted(kinds.items())),
          not bad, "; ".join("%s: %s" % (i, b[0]) for i, b in bad[:3]))
    check("task ids are unique", len(ids) == len(set(ids)), "%d duplicates" % (len(ids) - len(set(ids))))
    forms = sorted({r.form for r in recs})
    check("every form has a depth and a book", all(r.depth and r.book in ("open", "closed") for r in recs))
    def book_ok(r):
        kind = C.kind_of(r)
        if kind == "engine":
            return r.book == "open"
        if kind == "rig":
            return r.book in ("open", "closed")
        return r.book == "open" if r.form in ("fault.range", "fault.repair") else r.book == "closed"

    check("engine tasks are open book, knowledge tasks closed book (fault.range and fault.repair open), rigs either",
          all(book_ok(r) for r in recs), ", ".join(r.id for r in recs if not book_ok(r))[:200])
    check("equation tasks count as knowledge tasks",
          all(C.kind_of(r) == "knowledge" for r in recs if r.form.startswith("equation.")))

    # a figure of zero or less has no ratio to another figure: it must never reach the logarithm
    class _Probe(object):
        requirement_compare = Knowledge.requirement_compare
        mk = Knowledge.mk
        ev = Knowledge.ev

    def _figure(i, v):
        return {"id": i, "subject": i, "statement": "figure %s" % i, "value": v, "units": "dB",
                "verification": "page-opened", "confidence": "high", "source": "S1", "lifecycle": ["design"]}

    probe = _Probe()
    probe.by_kind = {"requirement": [_figure("REQ-A", 5.0), _figure("REQ-B", 50.0), _figure("REQ-C", 0.0),
                                     _figure("REQ-D", -5.0), _figure("REQ-E", [-10.0, 10.0])]}
    try:
        cmp_recs = probe.requirement_compare()
        cmp_ok = [r.id for r in cmp_recs] == ["euv.requirement.compare.REQ-A.REQ-B"]
        cmp_why = "ids %s" % [r.id for r in cmp_recs]
    except Exception as exc:
        cmp_ok, cmp_why = False, "%s: %s" % (type(exc).__name__, exc)
    check("figures of zero or less stay out of the tighter-figure comparison", cmp_ok, cmp_why)

    # the concepts of a text key or a rubric must match the record's own reference answer
    def _hit(c, low):
        return (re.search(str(c)[3:], low) is not None) if str(c).startswith("re:") else (G.normalise(c) in low)

    edge = [w for w in ("GWh14.8%", "%abc", "14.8%", "support91.8")
            if not (S.word_concept(w) and _hit(S.word_concept(w), G.normalise("the value " + w + " here")))]
    check("a word concept matches a token that begins or ends with % or a decimal point", not edge, ", ".join(edge))
    miss = []
    for r in recs:
        ans = r.answer
        if ans.get("type") == "judge":
            low = G.normalise(ans.get("reference", ""))
            for item in ans.get("rubric") or []:
                miss += ["%s: %s" % (r.id, c) for c in (item.get("concepts") or []) if not _hit(c, low)]
        elif ans.get("type") == "keys" and C.kind_of(r) == "knowledge":
            ref = oracle.answer(r)
            for k, spec in (ans.get("keys") or {}).items():
                if spec.get("type") == "text":
                    low = G.normalise(ref.get(k, ""))
                    miss += ["%s/%s: %s" % (r.id, k, c) for c in (spec.get("must_include") or []) if not _hit(c, low)]
    check("every concept of a text key or a rubric matches its own reference answer (%d records)" % len(recs),
          not miss, "; ".join(miss[:3]))

    pick = H.sample(recs, 300, 7)
    per_form, failures = H.check(pick)
    check("reference answers score 1, missing 0, wrong below 1 (%d records, %d forms)" % (len(pick), len(per_form)),
          not failures, "; ".join("%s: %s" % (i, w) for i, w in failures[:3]))
    if verbose:
        for f in sorted(per_form):
            print("       %-26s %4d" % (f, per_form[f]["n"]))

    leaks, given = [], []
    for r in pick:
        if r.answer.get("type") == "judge":
            if any(G._text_score({"must_include": c.get("concepts", [])}, r.instruction) >= 0.999
                   for c in (r.answer.get("rubric") or [])):
                given.append(r.id)
            continue
        ref = oracle.answer(r)
        low = G.normalise(r.instruction)
        for k, spec in (r.answer.get("keys") or {}).items():
            if spec.get("type") == "text":
                text = G.normalise(ref.get(k, ""))
                if len(text.split()) >= 4 and text in low:
                    leaks.append("%s/%s" % (r.id, k))
    check("no reference answer of a text key appears in its instruction", not leaks, ", ".join(leaks[:3]))
    check("no rubric criterion is already met by the instruction", not given, ", ".join(given[:3]))

    with tempfile.TemporaryDirectory() as tmp:
        chosen = list(pick[:3])
        for want in ("judge", "rig"):
            extra = next((r for r in recs if r.verification == want
                          and all(r is not c for c in chosen)), None)
            if extra is not None:
                chosen.append(extra)
        dirs = harbor.materialise_many(chosen, tmp, rig_cmd=True, judge_cmd=True)
        want = ("instruction.md", "task.toml", "solution/solve.sh", "tests/Dockerfile", "tests/test.sh",
                "tests/expected.json")
        layout = all(os.path.isfile(os.path.join(d, f)) for d in dirs for f in want)
        check("materialised task directories have the Harbor layout", layout)
        ok, why = True, ""
        for d in dirs:
            with open(os.path.join(d, "task.toml"), "rb") as f:
                toml = tomllib.load(f)
            text = open(os.path.join(d, "task.toml"), encoding="utf-8").read()
            first_section = min((text.find(s) for s in ("[task]", "[metadata]", "[verifier]", "[environment]")
                                 if text.find(s) >= 0), default=-1)
            tests = open(os.path.join(d, "tests", "Dockerfile"), encoding="utf-8").read()
            solve = open(os.path.join(d, "solution", "solve.sh"), encoding="utf-8").read()
            test = open(os.path.join(d, "tests", "test.sh"), encoding="utf-8").read()
            problems = []
            if toml.get("schema_version") != "1.4":
                problems.append("schema_version")
            if toml.get("artifacts") != [harbor.ANSWER_FILE]:
                problems.append("artifacts")
            if not NAME.match(str(toml.get("task", {}).get("name", ""))):
                problems.append("task name")
            if toml.get("verifier", {}).get("environment_mode") != "separate":
                problems.append("verifier mode")
            if toml.get("environment", {}).get("network_mode") != "no-network":
                problems.append("network mode")
            if not toml.get("environment", {}).get("docker_image"):
                problems.append("agent image")
            if not (0 <= first_section and text.find("artifacts") < first_section):
                problems.append("artifacts before the sections")
            if not tests.startswith("# Verifier image") or harbor.IMAGES["verifier"] not in tests:
                problems.append("tests/Dockerfile")
            if harbor.ANSWER_FILE not in solve or not solve.startswith("#!/bin/bash"):
                problems.append("solve.sh")
            if "EUVDS_PROJECT:-/opt/euvds}" not in test or harbor.ANSWER_FILE not in test:
                problems.append("test.sh")
            env = toml.get("verifier", {}).get("env") or {}
            if env != {"EUVDS_RIG_CMD": "$" + "{EUVDS_RIG_CMD}",
                       "EUVDS_JUDGE_CMD": "$" + "{EUVDS_JUDGE_CMD}"}:
                problems.append("verifier env")
            if problems:
                ok, why = False, "%s: %s" % (os.path.basename(d), ", ".join(problems))
                break
        check("task.toml is valid and follows the Harbor rules", ok, why)
        ok_sh, why_sh = True, ""
        for d in dirs:
            for rel in ("solution/solve.sh", "tests/test.sh"):
                p = subprocess.run(["bash", "-n", os.path.join(d, rel)], stdout=subprocess.PIPE,
                                   stderr=subprocess.STDOUT, text=True)
                if p.returncode != 0:
                    ok_sh, why_sh = False, "%s/%s: %s" % (os.path.basename(d), rel, p.stdout.strip()[:120])
                    break
            if not ok_sh:
                break
        check("solve.sh and test.sh are valid bash", ok_sh, why_sh)
        ok, rows = H.cli_check(chosen)
        check("the verifier script grades the materialised tasks (%d)" % len(rows), ok,
              ", ".join("%s exit %d" % (t, c) for t, c, _ in rows if c != 0))

    if os.path.exists(C.TASKS) and os.path.exists(C.MANIFEST):
        try:
            man = C.read_manifest()
        except Exception as exc:                               # a manifest that is not JSON
            check("the manifest is readable", False, "%s: %s" % (type(exc).__name__, exc))
            print("%d check(s) failed" % len(FAILED))
            return 1
        n = sum(1 for _ in C.load())
        check("corpus on disk matches its manifest (%d records)" % n,
              man.get("sha256") == C.sha256(C.TASKS) and man.get("records") == n
              and sum(man.get("by_kind", {}).values()) == n,
              "manifest %s records, file %d" % (man.get("records"), n))
        sample = H.sample(list(C.load()), 400, 3)
        bad = [r.id for r in sample if S.validate(r)]
        check("records read back from the corpus validate", not bad, ", ".join(bad[:3]))
    else:
        print("  --   no corpus on disk (python3 -m euvds.tasks build)")

    print("%d check(s) failed" % len(FAILED))
    return 1 if FAILED else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
