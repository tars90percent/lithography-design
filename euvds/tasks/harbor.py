"""Materialise task records as Harbor task directories.

A Harbor task is a directory:

    <task>/instruction.md      the question and the answer format
    <task>/task.toml           package metadata, environment, verifier and artifacts
    <task>/solution/solve.sh   the reference solution: writes the answer file
    <task>/tests/Dockerfile    the verifier image: the shared verifier image plus these tests
    <task>/tests/test.sh       runs the grader and writes the reward
    <task>/tests/expected.json what the answer is graded against

The verifier runs in its own environment (environment_mode = "separate").  The only file that
passes from the agent to the verifier is the answer file, declared as an artifact; the expected
answer is baked into the verifier image and never enters the agent's environment.  The agent
environment is a prebuilt image: the open-book image holds the project at /opt/euvds, the
closed-book image holds no project and no knowledge base.
"""
import json
import os

from euvds.tasks import oracle

D = "$"          # a dollar sign, kept out of the shell snippets below
ANSWER_FILE = "/workspace/answer.json"
IMAGES = {
    "agent_open": os.environ.get("EUVDS_AGENT_OPEN_IMAGE", "ghcr.io/tars90percent/euvds-agent-open:latest"),
    "agent_closed": os.environ.get("EUVDS_AGENT_CLOSED_IMAGE", "ghcr.io/tars90percent/euvds-agent-closed:latest"),
    "verifier": os.environ.get("EUVDS_VERIFIER_IMAGE", "ghcr.io/tars90percent/euvds-verifier:latest"),
}


def _s(v):
    """A TOML basic string (JSON string syntax is a subset of it)."""
    return json.dumps(str(v), ensure_ascii=False)


def _list(xs):
    return "[" + ", ".join(_s(x) for x in xs) + "]"


def task_name(rec):
    name = rec.id[4:] if rec.id.startswith("euv.") else rec.id
    return "euvds/" + name.replace("..", "_")


def agent_image(rec, images=IMAGES):
    return images["agent_open"] if rec.book == "open" else images["agent_closed"]


def task_toml(rec, images=IMAGES, rig_cmd=None, judge_cmd=None):
    ev = rec.evidence or {}
    L = ["schema_version = " + _s("1.4"), "",
         "artifacts = [" + _s(ANSWER_FILE) + "]", "",
         "[task]",
         "name = " + _s(task_name(rec)),
         "description = " + _s(rec.title),
         "authors = []",
         "keywords = " + _list(["euv", rec.subsystem, rec.form]), "",
         "[metadata]",
         "id = " + _s(rec.id),
         "form = " + _s(rec.form),
         "subsystem = " + _s(rec.subsystem),
         "lifecycle = " + _list(rec.lifecycle),
         "depth = " + _s(rec.depth),
         "difficulty = %d" % rec.difficulty,
         "book = " + _s(rec.book),
         "verification = " + _s(rec.verification),
         "evidence_verification = " + _s(ev.get("verification", "inference")),
         "evidence_confidence = " + _s(ev.get("confidence", "low")),
         "entries = " + _list(ev.get("entries", [])),
         "sources = " + _list(ev.get("sources", [])),
         "tags = " + _list(rec.tags)]
    if rec.engine:
        L.append("engine = " + _s(rec.engine["kind"]))
    if rec.rig:
        L.append("rig = " + _s(rec.rig.get("id", "")))
    L += ["",
          "[verifier]",
          "timeout_sec = 300.0",
          "environment_mode = " + _s("separate"), "",
          "[verifier.environment]",
          "network_mode = " + _s("no-network"),
          "build_timeout_sec = 600.0",
          "cpus = 1",
          "memory_mb = 2048",
          "storage_mb = 4096",
          "gpus = 0", "",
          "[agent]",
          "timeout_sec = %d" % rec.time_limit_s, "",
          "[environment]",
          "network_mode = " + _s("no-network"),
          "docker_image = " + _s(agent_image(rec, images)),
          "cpus = 1",
          "memory_mb = 2048",
          "storage_mb = 4096",
          "gpus = 0", ""]
    if rig_cmd or judge_cmd:
        L.append("[verifier.env]")
        if rig_cmd:
            L.append("EUVDS_RIG_CMD = " + _s(D + "{EUVDS_RIG_CMD}"))
        if judge_cmd:
            L.append("EUVDS_JUDGE_CMD = " + _s(D + "{EUVDS_JUDGE_CMD}"))
        L.append("")
    L += ["[solution.env]", ""]
    return "\n".join(L)


def solve_sh(rec):
    body = json.dumps(oracle.answer(rec), indent=2, sort_keys=True, ensure_ascii=False)
    return ("#!/bin/bash\n"
            "# Reference solution of %s: write the answer file.\n"
            "set -euo pipefail\n"
            "mkdir -p /workspace\n"
            "cat > %s <<'EUVDS_ANSWER'\n%s\nEUVDS_ANSWER\n" % (rec.id, ANSWER_FILE, body))


def test_sh():
    return ("#!/bin/bash\n"
            "# Verifier: grade the answer file against /tests/expected.json and write the reward.\n"
            "set -u\n"
            "mkdir -p /logs/verifier\n"
            "export EUVDS_PROJECT=\"" + D + "{EUVDS_PROJECT:-/opt/euvds}\"\n"
            "python3 \"" + D + "EUVDS_PROJECT/euvds/tasks/grader.py\" --expected /tests/expected.json "
            "--answer %s --out /logs/verifier\n"
            "if [ $? -ne 0 ] || [ ! -f /logs/verifier/reward.txt ]; then\n"
            "  echo 0 > /logs/verifier/reward.txt\n"
            "  echo '{\"reward\": 0.0}' > /logs/verifier/reward.json\n"
            "fi\n"
            "exit 0\n" % ANSWER_FILE)


def tests_dockerfile(images=IMAGES):
    return ("# Verifier image of one task: the shared verifier image plus the tests of this task.\n"
            "FROM %s\n\n"
            "COPY . /tests/\n"
            "RUN chmod 755 /tests/test.sh\n" % images["verifier"])


def _write(path, text, mode=None):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    if mode is not None:
        os.chmod(path, mode)


def materialise(rec, outdir, images=IMAGES, rig_cmd=None, judge_cmd=None):
    """Write one Harbor task directory; returns its path."""
    d = os.path.join(outdir, rec.id)
    for sub in ("solution", "tests"):
        os.makedirs(os.path.join(d, sub), exist_ok=True)
    _write(os.path.join(d, "instruction.md"), rec.instruction)
    _write(os.path.join(d, "task.toml"), task_toml(rec, images, rig_cmd, judge_cmd))
    _write(os.path.join(d, "solution", "solve.sh"), solve_sh(rec), 0o755)
    _write(os.path.join(d, "tests", "test.sh"), test_sh(), 0o755)
    _write(os.path.join(d, "tests", "Dockerfile"), tests_dockerfile(images))
    _write(os.path.join(d, "tests", "expected.json"),
           json.dumps(rec.expected(), indent=1, sort_keys=True, ensure_ascii=False) + "\n")
    return d


def materialise_many(records, outdir, **kw):
    return [materialise(r, outdir, **kw) for r in records]
