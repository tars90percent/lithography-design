"""Validate materialised Harbor task directories on the host, without containers.

    python3 euvds/tasks/validate_sample.py [DIR] [--limit N] [--jobs N] [-v]

For every task directory of DIR (default: harbor_sample in the project root):

  layout      instruction.md, task.toml, solution/solve.sh, tests/{Dockerfile,test.sh,expected.json}
  task.toml   schema version, artifacts before the sections, task name, verifier mode, network
              mode, agent image, verifier image in tests/Dockerfile, metadata id
  scripts     solve.sh and test.sh pass "bash -n"
  run         both scripts are run with the container paths rewritten to a temporary directory
              and EUVDS_PROJECT set to this project: solve.sh must write the answer, test.sh must
              grade it 1.0, and with no answer file it must grade 0.0

A rig task without a connected rig is graded by the emulator named in its card, and the run is
labelled "emulated"; that is the designed fallback, not a failure.  Prints the failed tasks and
a summary; exit code 1 when a task fails.
"""
import argparse
import concurrent.futures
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

from euvds.tasks import harbor  # noqa: E402

NAME = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]*/[a-zA-Z0-9][a-zA-Z0-9._-]*$")
WANT = ("instruction.md", "task.toml", "solution/solve.sh", "tests/Dockerfile", "tests/test.sh",
        "tests/expected.json")


def rewrite(text, d, tmp):
    """The container paths of a script, pointed at this host."""
    return (text.replace(harbor.ANSWER_FILE, os.path.join(tmp, "answer.json"))
                .replace("/tests/expected.json", os.path.join(d, "tests", "expected.json"))
                .replace("/logs/verifier", os.path.join(tmp, "logs")))


def _run(cmd, env, cwd):
    return subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, cwd=cwd)


def check_task(d, tmp_root):
    """(task id, ok, problems, info) for one task directory."""
    problems = []
    tid = os.path.basename(d)
    for f in WANT:
        if not os.path.isfile(os.path.join(d, f)):
            problems.append("missing " + f)
    if problems:
        return tid, False, problems, {}
    with open(os.path.join(d, "task.toml"), "rb") as f:
        toml = tomllib.load(f)
    text = open(os.path.join(d, "task.toml"), encoding="utf-8").read()
    first = min((text.find(s) for s in ("[task]", "[metadata]", "[verifier]", "[environment]")
                 if text.find(s) >= 0), default=-1)
    tests = open(os.path.join(d, "tests", "Dockerfile"), encoding="utf-8").read()
    meta = toml.get("metadata") or {}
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
    if not (0 <= first and text.find("artifacts") < first):
        problems.append("artifacts before the sections")
    if harbor.IMAGES["verifier"] not in tests:
        problems.append("tests/Dockerfile")
    if meta.get("id") != tid:
        problems.append("metadata id %r" % meta.get("id"))
    info = {"verification": meta.get("verification"), "book": meta.get("book"), "mode": "-"}
    tmp = tempfile.mkdtemp(prefix="task-", dir=tmp_root)
    env = dict(os.environ, EUVDS_PROJECT=PROJECT)
    scripts = {}
    for rel in ("solution/solve.sh", "tests/test.sh"):
        p = _run(["bash", "-n", os.path.abspath(os.path.join(d, rel))], env, tmp)
        if p.returncode != 0:
            problems.append("%s: %s" % (rel, p.stdout.strip()[:100]))
        with open(os.path.join(d, rel), encoding="utf-8") as f:
            src = f.read()
        scripts[rel] = os.path.join(tmp, os.path.basename(rel))
        with open(scripts[rel], "w", encoding="utf-8") as f:
            f.write(rewrite(src, d, tmp))
    if problems:
        return tid, False, problems, info
    ans = os.path.join(tmp, "answer.json")
    p = _run(["bash", scripts["solution/solve.sh"]], env, tmp)
    if p.returncode != 0 or not os.path.isfile(ans):
        problems.append("solve.sh failed: " + p.stdout.strip()[:150])
        return tid, False, problems, info

    def reward():
        p = _run(["bash", scripts["tests/test.sh"]], env, tmp)
        try:
            with open(os.path.join(tmp, "logs", "reward.txt"), encoding="utf-8") as f:
                r = float(f.read().strip())
            with open(os.path.join(tmp, "logs", "details.json"), encoding="utf-8") as f:
                det = json.load(f)
        except Exception as exc:                               # the verifier wrote no reward
            return p.returncode, -1.0, {"error": "%s: %s" % (type(exc).__name__, exc), "out": p.stdout[-200:]}
        return p.returncode, r, det

    code, r, det = reward()
    info["mode"] = str(det.get("mode", "-"))
    if code != 0 or r < 0.999:
        problems.append("the reference answer scored %.4f (%s)" % (r, det.get("error") or det.get("mode")))
    os.remove(ans)
    code, r0, det0 = reward()
    if r0 > 1e-9:
        problems.append("a missing answer scored %.4f" % r0)
    return tid, not problems, problems, info


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dir", nargs="?", default=os.path.join(PROJECT, "harbor_sample"))
    ap.add_argument("--limit", type=int, default=0, help="check every k-th task instead of all of them")
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args(argv)
    if not os.path.isdir(a.dir):
        print("no such directory: %s" % a.dir)
        return 2
    a.dir = os.path.abspath(a.dir)
    tasks = sorted(os.path.join(a.dir, x) for x in os.listdir(a.dir)
                   if os.path.isfile(os.path.join(a.dir, x, "task.toml")))
    if a.limit and len(tasks) > a.limit:
        tasks = tasks[::max(1, len(tasks) // a.limit)][:a.limit]
    rows = []
    with tempfile.TemporaryDirectory() as tmp_root:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, a.jobs)) as ex:
            for row in ex.map(lambda d: check_task(d, tmp_root), tasks):
                rows.append(row)
                if a.verbose:
                    print("%s %s" % ("ok  " if row[1] else "FAIL", row[0]))
    failed = [r for r in rows if not r[1]]
    for tid, ok, problems, info in failed[:40]:
        print("FAIL %s: %s" % (tid, "; ".join(problems)))
    by = {}
    for tid, ok, problems, info in rows:
        key = (str(info.get("verification")), str(info.get("book")), str(info.get("mode")))
        by[key] = by.get(key, 0) + 1
    print("%d tasks in %s: %d passed, %d failed" % (len(rows), a.dir, len(rows) - len(failed), len(failed)))
    for key in sorted(by):
        print("    %-14s %-7s %-14s %d" % (key[0], key[1], key[2], by[key]))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
