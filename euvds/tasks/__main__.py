"""Command line of the task generator.

    python3 -m euvds.tasks build [--scale S] [--instances N] [--kinds knowledge,engine,rig]
    python3 -m euvds.tasks stats
    python3 -m euvds.tasks coverage
    python3 -m euvds.tasks harness [--sample N] [--seed S] [--scale S] [--full]
    python3 -m euvds.tasks materialise [--ids ID,ID] [--sample N] [--seed S] [--out DIR]
    python3 -m euvds.tasks show ID

build writes euvds/tasks/corpus/tasks.jsonl.gz and manifest.json.  The other commands read the
corpus, except harness and materialise, which generate at a small scale unless --full is given.
"""
import argparse
import json
import os
import time

from euvds.tasks import corpus as C
from euvds.tasks import coverage as CV
from euvds.tasks import harness as H
from euvds.tasks import harbor
from euvds.tasks import oracle


def _records(args):
    if getattr(args, "full", False) or not os.path.exists(C.TASKS):
        return C.build(scale=args.scale, instances=args.instances)
    return list(C.load()), {"duplicates": [], "invalid": []}


def _write_coverage(recs):
    cov = CV.coverage(recs)
    with open(os.path.join(C.CORPUS_DIR, "coverage.json"), "w", encoding="utf-8") as f:
        json.dump(cov, f, indent=1, sort_keys=True)
        f.write("\n")
    with open(os.path.join(C.CORPUS_DIR, "coverage.md"), "w", encoding="utf-8") as f:
        f.write(CV.markdown(cov))
    return cov


def cmd_build(a):
    t0 = time.time()
    kinds = tuple(x for x in a.kinds.split(",") if x)
    recs, report = C.build(scale=a.scale, instances=a.instances, kinds=kinds)
    params = {"scale": a.scale, "instances": a.instances, "kinds": sorted(kinds),
              "leak_drops": report.get("leak_drops", 0),
              "unverifiable": report.get("unverifiable", 0)}
    path, man = C.write(recs, params)
    cov = _write_coverage(recs)
    print("records %d in %.1f s -> %s (%.1f MB)" % (len(recs), time.time() - t0, path, man["bytes"] / 1e6))
    print("by kind: %s" % json.dumps(man["by_kind"]))
    print("duplicates: %d, invalid: %d, dropped as ungradable: %d, dropped because the instruction gave "
          "the answer away: %d" % (len(report["duplicates"]), len(report["invalid"]),
                                    report.get("unverifiable", 0), report.get("leak_drops", 0)))
    for tid, bad in report["invalid"][:10]:
        print("    %s: %s" % (tid, "; ".join(bad)))
    print("knowledge entries with a task: %d of %d" % (cov["entries_with_tasks"], cov["entries"]))
    return 0 if not report["invalid"] else 1


def cmd_stats(a):
    man = C.read_manifest()
    for k in ("records", "questions", "parameterised_instances", "cross_entry_tasks", "judge_tasks",
              "rig_tasks", "bytes", "sha256", "params", "by_kind", "by_tag", "by_verification", "by_book",
              "by_depth", "by_subsystem", "by_evidence_verification", "knowledge_entries_referenced"):
        print("%-28s %s" % (k, json.dumps(man.get(k))))
    print("%-28s %s" % ("forms", len(man["by_form"])))
    for f, n in list(man["by_form"].items()):
        print("    %-28s %6d" % (f, n))
    return 0


def cmd_coverage(a):
    print(CV.markdown(_write_coverage(list(C.load()))))
    return 0


def cmd_harness(a):
    t0 = time.time()
    recs, _ = _records(a)
    if a.all_knowledge:
        pick = [r for r in recs if C.kind_of(r) == "knowledge"]
    else:
        pick = H.sample(recs, a.sample, a.seed)
    per_form, failures = H.check(pick)
    print("harness: %d records in %.1f s" % (len(pick), time.time() - t0))
    print("%-28s %6s %8s %8s %10s %10s" % ("form", "n", "ref=1", "blank=0", "wrong<1", "wrong mean"))
    for f in sorted(per_form):
        d = per_form[f]
        print("%-28s %6d %8d %8d %10d %10.3f" % (f, d["n"], d["reference_ok"], d["blank_zero"],
                                                 d["wrong_below_one"], d["wrong_mean"]))
    ok, rows = H.cli_check(pick[:a.cli])
    print("verifier script on %d records: %s" % (len(rows), "ok" if ok else "FAILED"))
    for tid, code, reward in rows:
        if code != 0 or reward < 0.999:
            print("    %s exit %d reward %.4f" % (tid, code, reward))
    for tid, why in failures[:40]:
        print("    FAIL %s: %s" % (tid, why))
    print("failures: %d" % len(failures))
    return 0 if not failures and ok else 1


def cmd_materialise(a):
    recs, _ = _records(a)
    want = [x for x in (a.ids or "").split(",") if x]
    if want:
        by_id = {r.id: r for r in recs}
        pick = [by_id[i] for i in want if i in by_id]
        missing = [i for i in want if i not in by_id]
    else:
        pick, missing = H.sample(recs, a.sample, a.seed), []
    out = os.path.abspath(a.out)
    paths = harbor.materialise_many(pick, out, rig_cmd=a.rig_cmd, judge_cmd=a.judge_cmd)
    print("materialised %d tasks in %s" % (len(paths), out))
    for i in missing:
        print("    not in the corpus: %s" % i)
    for p in paths[:5]:
        print("    " + p)
    return 0 if not missing else 1


def cmd_show(a):
    for r in C.load():
        if r.id == a.id:
            print(r.instruction)
            print("--- expected (tests/expected.json) ---")
            print(json.dumps(r.expected(), indent=1, sort_keys=True, ensure_ascii=False))
            print("--- reference answer ---")
            print(json.dumps(oracle.answer(r), indent=1, sort_keys=True, ensure_ascii=False))
            return 0
    print("no such task: %s" % a.id)
    return 1


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python3 -m euvds.tasks", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command")
    b = sub.add_parser("build", help="generate the corpus")
    b.add_argument("--scale", type=float, default=1.0)
    b.add_argument("--instances", type=int, default=None)
    b.add_argument("--kinds", default="knowledge,engine,rig")
    b.set_defaults(fn=cmd_build)
    sub.add_parser("stats", help="print the manifest").set_defaults(fn=cmd_stats)
    sub.add_parser("coverage", help="coverage of the knowledge base by the corpus").set_defaults(fn=cmd_coverage)
    h = sub.add_parser("harness", help="grade reference, missing and wrong answers of a sample")
    h.add_argument("--sample", type=int, default=300)
    h.add_argument("--seed", type=int, default=1)
    h.add_argument("--scale", type=float, default=0.02)
    h.add_argument("--instances", type=int, default=3)
    h.add_argument("--full", action="store_true", help="generate at the given scale instead of reading the corpus")
    h.add_argument("--cli", type=int, default=6, help="how many records to run through the verifier script")
    h.add_argument("--all-knowledge", action="store_true",
                   help="check every knowledge record of the corpus instead of a sample")
    h.set_defaults(fn=cmd_harness)
    m = sub.add_parser("materialise", help="write Harbor task directories")
    m.add_argument("--ids", default="")
    m.add_argument("--sample", type=int, default=40)
    m.add_argument("--seed", type=int, default=1)
    m.add_argument("--scale", type=float, default=0.02)
    m.add_argument("--instances", type=int, default=3)
    m.add_argument("--full", action="store_true")
    m.add_argument("--out", default="harbor_sample")
    m.add_argument("--rig-cmd", action="store_true", help="pass EUVDS_RIG_CMD from the host to the verifier")
    m.add_argument("--judge-cmd", action="store_true", help="pass EUVDS_JUDGE_CMD from the host to the verifier")
    m.set_defaults(fn=cmd_materialise)
    s = sub.add_parser("show", help="print one task")
    s.add_argument("id")
    s.set_defaults(fn=cmd_show)
    a = ap.parse_args(argv)
    if not getattr(a, "command", None):
        ap.print_help()
        return 2
    return a.fn(a)


if __name__ == "__main__":
    raise SystemExit(main())
