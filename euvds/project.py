"""The single entry point of the project (behind run_all.py and python3 -m euvds).

    python3 run_all.py                  # everything below, then write STATUS.md
    python3 run_all.py integrity        # every file of the project against SHA256SUMS
    python3 run_all.py imports          # every pure-Python module imports; no stale paths or bare imports
    python3 run_all.py budgets          # self-checks of the error budgets
    python3 run_all.py gym              # self-checks of the training environment
    python3 run_all.py knowledge        # validate the knowledge base; rendered files up to date
    python3 run_all.py tasks            # self-checks of the task generator and of the corpus
    python3 run_all.py design           # the design gate: delivered budgets against the requirements
    python3 run_all.py whatif           # what would close the budgets, and how robust the result is
    python3 run_all.py rebuild          # regenerate the budgets and the gym results in rebuild/ and compare
    python3 run_all.py model [--render] # rebuild the Blender model in rebuild/ and compare (needs Blender)
    python3 run_all.py update-sums      # rewrite SHA256SUMS after an intended change

The verification commands read the delivered files and write nothing but STATUS.md.
"rebuild" and "model" write only into rebuild/, which is not part of the project.

The default command exits 1 while the design point has open requirements or inconsistent
references: that is the state of the design, not a failure of the checks.
"""
import argparse
import datetime
import hashlib
import json
import os
import platform
import re
import shutil
import struct
import subprocess
import sys
import time

PROJECT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SUMS = os.path.join(PROJECT, "SHA256SUMS")
STATUS = os.path.join(PROJECT, "STATUS.md")
BUILD = "rebuild"                       # scratch output of "rebuild" and "model", relative to the project
SKIP_DIRS = {"__pycache__", "build", "rebuild", ".git", ".mypy_cache", ".pytest_cache"}
SKIP_FILES = {"SHA256SUMS", "STATUS.md"}
RUNS_ON_IMPORT = {"euvds.model.build_euv", "euvds.model.render_euv", "euvds.model.export_gltf",
                  "euvds.model.build_test", "euvds.model.preview", "euvds.model.verify_outputs",
                  "euvds.model.check_glb", "euvds.model.finish_notes"}
BARE_IMPORT = re.compile(r"^\s*(?:from gym\b|import gym\b|import (?:error_budget|budget_models|budget_fidelity|"
                         r"budget_plots|params|euvlib|mats|views)\b)", re.M)
# written in parts so that this file does not match its own pattern
# the old layout and the old absolute paths into it; "/workspace/answer.json" and the like are current
STALE_PATH = re.compile("|".join(("euv_" + "model", "budget_" + "results", "/work" + "space/(?:euv_|budget_)")))
BARE_PART = re.compile(r'importlib\.import_module\("part_')
NEEDS_BLENDER = re.compile(r"^\s*(?:import bpy\b|import bmesh\b|from bpy\b|from mathutils\b)", re.M)
FIGURES = ("learning_curves.png", "baselines.png", "production.png", "budget_closure.png", "separability.png")
VIEWS = ("exterior", "cutaway_side", "optics_side", "cutaway_34", "confidence", "subfab")


# ----------------------------------------------------------------------------- files
def project_files():
    """Every file of the project, relative to its root, sorted (caches and build output excluded)."""
    out = []
    for d, dirs, files in os.walk(PROJECT):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and not x.startswith(".") and not x.endswith(".egg-info"))
        for name in files:
            if name in SKIP_FILES or name.endswith(".pyc"):
                continue
            out.append(os.path.relpath(os.path.join(d, name), PROJECT).replace(os.sep, "/"))
    return sorted(out)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_sums():
    rows = {}
    if os.path.exists(SUMS):
        with open(SUMS, encoding="utf-8") as f:
            for line in f:
                line = line.rstrip("\n")
                if line:
                    h, rel = line.split("  ", 1)
                    rows[rel] = h
    return rows


def write_sums():
    files = project_files()
    with open(SUMS, "w", encoding="utf-8") as f:
        for rel in files:
            f.write("%s  %s\n" % (sha256(os.path.join(PROJECT, rel)), rel))
    return len(files)


def integrity(a):
    """Every file of the project against SHA256SUMS."""
    listed, present = read_sums(), set(project_files())
    missing = sorted(set(listed) - present)
    unlisted = sorted(present - set(listed))
    changed = sorted(rel for rel in present & set(listed) if sha256(os.path.join(PROJECT, rel)) != listed[rel])
    for what, rows in (("missing", missing), ("changed", changed), ("not in SHA256SUMS", unlisted)):
        for rel in rows[:20]:
            print("    %s: %s" % (what, rel))
        if len(rows) > 20:
            print("    %s: ... and %d more" % (what, len(rows) - 20))
    if not listed:
        print("    SHA256SUMS does not exist - run: python3 run_all.py update-sums")
    elif missing or changed or unlisted:
        print("    after an intended change, run: python3 run_all.py update-sums")
    ok = not (missing or changed or unlisted)
    return ok, "%d files listed, %d changed, %d missing, %d unlisted" % (
        len(listed), len(changed), len(missing), len(unlisted))


# ----------------------------------------------------------------------------- imports
def module_name(rel):
    parts = rel[:-3].split("/")
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def imports(a):
    """Every pure-Python module imports, and no file carries a path or an import of the old layout."""
    files = project_files()
    bad, pure, blender, scripts = [], [], [], []
    for rel in files:
        if not rel.endswith((".py", ".md")) or rel == "docs/MIGRATION.md":
            continue
        if rel.endswith(".py") and not rel.startswith("euvds/"):
            continue
        with open(os.path.join(PROJECT, rel), encoding="utf-8") as f:
            src = f.read()
        for rx, what in ((BARE_IMPORT, "bare import"), (STALE_PATH, "stale path"), (BARE_PART, "bare part import")):
            for m in rx.finditer(src):
                bad.append("%s:%d %s: %s" % (rel, src.count("\n", 0, m.start()) + 1, what,
                                             src[m.start():src.find("\n", m.start())].strip()))
        if rel.endswith(".py"):
            name = module_name(rel)
            if NEEDS_BLENDER.search(src):
                blender.append(name)
            elif name in RUNS_ON_IMPORT:
                scripts.append(name)
            else:
                pure.append(name)
    driver = ("import importlib\n"
              "for m in %r:\n"
              "    try:\n"
              "        importlib.import_module(m)\n"
              "    except Exception as e:\n"
              "        print('IMPORT_FAIL', m, repr(e))\n") % pure
    code, out, _ = run([sys.executable, "-c", driver])
    failed = [l for l in out.splitlines() if l.startswith("IMPORT_FAIL")]
    if a.verbose:
        print("\n".join("    " + l for l in out.splitlines()))
    for l in bad + failed:
        print("    " + l)
    ok = code == 0 and not bad and not failed
    return ok, "%d modules import, %d need Blender, %d run as commands, %d stale references" % (
        len(pure) - len(failed), len(blender), len(scripts), len(bad))


# ----------------------------------------------------------------------------- check suites
def run(cmd):
    """Run a command in the project root; return (exit code, output, seconds)."""
    t0 = time.time()
    p = subprocess.run(cmd, cwd=PROJECT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return p.returncode, p.stdout, time.time() - t0


def show(out, verbose):
    if verbose:
        print("\n".join("    " + l for l in out.splitlines()))
    else:
        for l in out.splitlines():
            if "FAIL" in l or "Traceback" in l or "Error" in l:
                print("    " + l)


def suite(cmd, verbose):
    code, out, sec = run(cmd)
    show(out, verbose)
    m = re.search(r"(\d+) check\(s\) failed", out)
    n_ok = sum(1 for l in out.splitlines() if l.startswith("  ok"))
    if not m:
        return False, "no summary line, exit code %d (%.1f s)" % (code, sec)
    failed = int(m.group(1))
    detail = "%d of %d checks passed (%.1f s)" % (n_ok, n_ok + failed, sec)
    if code != 0 and not failed:
        detail += ", exit code %d" % code
    return code == 0 and failed == 0, detail


def budgets(a):
    """Self-checks of the error budgets."""
    return suite([sys.executable, "euvds/budgets/verify_budgets.py"], a.verbose)


def gym(a):
    """Self-checks of the training environment."""
    return suite([sys.executable, "euvds/gym/verify_gym.py"], a.verbose)


def knowledge(a):
    """Validate the knowledge base and compare the rendered files with the YAML sources."""
    code, out, sec = run([sys.executable, "euvds/knowledge/render_knowledge.py", "--check"])
    show(out, a.verbose)
    m = re.search(r"^(\d+) entries, (\d+) sources, .*; (\d+) check\(s\) failed$", out, re.M)
    up = "rendered files are up to date" in out
    if not m:
        return False, "no summary line, exit code %d (%.1f s)" % (code, sec)
    return code == 0 and up, "%s entries, %s sources, %s failed, rendered files %s (%.1f s)" % (
        m.group(1), m.group(2), m.group(3), "up to date" if up else "OUT OF DATE", sec)


def tasks(a):
    """Self-checks of the task generator and of the corpus on disk."""
    return suite([sys.executable, "euvds/tasks/verify_tasks.py"], a.verbose)


def design_eval():
    """The design gate; returns (passed, detail, report text)."""
    from euvds.design import verify_design as VD
    from euvds.design.requirements import load_design
    try:
        ev = VD.evaluate(load_design())
    except Exception as exc:                                  # a design point that cannot be read is a failure
        return False, "design point not readable: %s" % exc, "design point not readable: %s" % exc
    d = ev["design"]
    detail = "%s: %d of %d requirements met, %d of %d references consistent" % (
        d["design"], ev["met"], len(ev["requirements"]), ev["consistent"], len(ev["references"]))
    return ev["passed"], detail, VD.report(ev)


# ----------------------------------------------------------------------------- verify
STEPS = (("integrity", integrity, "python3 run_all.py integrity"),
         ("imports", imports, "python3 run_all.py imports"),
         ("budgets", budgets, "python3 euvds/budgets/verify_budgets.py"),
         ("gym", gym, "python3 euvds/gym/verify_gym.py"),
         ("knowledge", knowledge, "python3 euvds/knowledge/render_knowledge.py --check"),
         ("tasks", tasks, "python3 euvds/tasks/verify_tasks.py"))


def write_status(rows, design_text):
    env = "Python %s" % platform.python_version()
    try:
        import numpy
        import yaml
        env += ", numpy %s, PyYAML %s" % (numpy.__version__, yaml.__version__)
    except Exception:
        pass
    blender = shutil.which("blender")
    if blender:
        code, out, _ = run([blender, "--version"])
        if code == 0 and out.strip():
            env += ", " + out.strip().splitlines()[0]
    tick = chr(96)
    L = ["# Status and verification register", "",
         "Generated by " + tick + "python3 run_all.py" + tick + " on %s." % datetime.datetime.now().isoformat(timespec="seconds"), "",
         "Environment: %s." % env, "",
         "| check | command | result | detail |", "| --- | --- | --- | --- |"]
    for name, cmd, ok, detail in rows:
        L.append("| %s | %s | %s | %s |" % (name, tick + cmd + tick, verdict(name, ok), detail))
    L += ["", "PASS: the check succeeded.  FAIL: the check itself did not succeed.  OPEN: the check ran and found "
              "the design point short of its requirements or inconsistent with a published value.", "",
          "## Design point", "", tick * 3, design_text, tick * 3, ""]
    with open(STATUS, "w", encoding="utf-8") as f:
        f.write("\n".join(L))


def verdict(name, ok):
    return "PASS" if ok else ("OPEN" if name == "design" else "FAIL")


def verify(a):
    rows = []
    for name, fn, cmd in STEPS:
        print(name)
        ok, detail = fn(a)
        rows.append((name, cmd, ok, detail))
        print("    %s  %s" % (verdict(name, ok), detail))
    print("design")
    ok, detail, text = design_eval()
    rows.append(("design", "python3 euvds/design/verify_design.py", ok, detail))
    write_status(rows, text)
    checks_ok = all(r[2] for r in rows[:-1])
    print()
    for name, cmd, ok, detail in rows:
        print("%-10s %-4s %s" % (name, verdict(name, ok), detail))
    print("project checks: %s; design point: %s" % ("PASS" if checks_ok else "FAIL", "MET" if ok else "OPEN"))
    print("wrote STATUS.md")
    if not ok:
        print("exit code 1: the design point does not meet all of its requirements (docs/ROADMAP.md, item 1)")
    return 0 if checks_ok and ok else 1


# ----------------------------------------------------------------------------- rebuild
def first_difference(a, b):
    with open(a, encoding="utf-8") as f:
        la = f.read().splitlines()
    with open(b, encoding="utf-8") as f:
        lb = f.read().splitlines()
    for i, (x, y) in enumerate(zip(la, lb), 1):
        if x != y:
            return "line %d: %r != %r" % (i, x[:60], y[:60])
    return "length %d != %d" % (len(la), len(lb))


def compare(label, new, old, rows):
    """Record whether a regenerated file is identical to the delivered one."""
    if not os.path.exists(new):
        note, same = "not produced", False
    elif not os.path.exists(old):
        note, same = "delivered file missing", False
    elif sha256(new) == sha256(old):
        note, same = "identical", True
    else:
        note, same = first_difference(new, old), False
    rows.append((label, same, note))
    print("    %-46s %s" % (label, note))


def rebuild(a):
    """Regenerate the budgets and the gym results in rebuild/ and compare them with the delivered files."""
    rows = []
    out = os.path.join(BUILD, "budgets")
    print("budgets: 20000 samples, seed 7 -> %s" % out)
    code, text, _ = run([sys.executable, "euvds/budgets/error_budget.py", "--out", out, "--quiet", "--no-plots"])
    if code != 0:
        print(text[-4000:])
        return 1
    for name in ("optical_path", "overlay", "focus", "model_fidelity"):
        for suffix in (".txt", ".json", "_contributors.csv"):
            compare("budgets/" + name + suffix, os.path.join(PROJECT, out, name + suffix),
                    os.path.join(PROJECT, "euvds", "budgets", "results", name + suffix), rows)
    out = os.path.join(BUILD, "gym")
    print("gym: full run -> %s" % out)
    code, text, _ = run([sys.executable, "euvds/gym/run_gym.py", "--out", out])
    if code != 0:
        print(text[-4000:])
        return 1
    with open(os.path.join(PROJECT, out, "results.json"), encoding="utf-8") as f:
        new = json.load(f)
    with open(os.path.join(PROJECT, "euvds", "gym", "results", "results.json"), encoding="utf-8") as f:
        old = json.load(f)
    for d in (new, old):
        d.pop("seconds", None)
        d.pop("train_seconds", None)
    if new == old:
        rows.append(("gym/results.json", True, "identical apart from the run time"))
    else:
        keys = sorted(k for k in set(new) | set(old) if new.get(k) != old.get(k))
        rows.append(("gym/results.json", False, "differs in: " + ", ".join(keys)))
    print("    %-46s %s" % (rows[-1][0], rows[-1][2]))
    with open(os.path.join(PROJECT, out, "RESULTS.md"), encoding="utf-8") as f:
        new_md = re.sub(r" in \d+ s\.", " in N s.", f.read())
    with open(os.path.join(PROJECT, "euvds", "gym", "results", "RESULTS.md"), encoding="utf-8") as f:
        old_md = re.sub(r" in \d+ s\.", " in N s.", f.read())
    rows.append(("gym/RESULTS.md", new_md == old_md, "identical apart from the run time" if new_md == old_md
                 else "differs"))
    print("    %-46s %s" % (rows[-1][0], rows[-1][2]))
    for fig in FIGURES:
        compare("gym/" + fig, os.path.join(PROJECT, out, fig),
                os.path.join(PROJECT, "euvds", "gym", "results", fig), rows)
    same = sum(r[1] for r in rows)
    print("rebuild: %d of %d regenerated files are identical to the delivered ones" % (same, len(rows)))
    return 0 if same == len(rows) else 1


# ----------------------------------------------------------------------------- model
def glb_scene(path):
    """The JSON chunk of a .glb: the scene description without the vertex data."""
    with open(path, "rb") as f:
        f.read(12)
        clen, _ = struct.unpack("<I4s", f.read(8))
        return f.read(clen)


# A scratch render is a quarter of the delivered size.  When the delivered height is not
# divisible by four (subfab: 1350 -> 337 instead of 337.5 px) the camera frame of the scratch
# image is that much taller, and world_to_camera_view() moves every label away from the centre
# line by (y - 0.5) * (H / int(H) - 1), with H the exact scratch height.  For subfab that is
# 337.5 / 337, which is below 1 px at delivered size; x is not affected.  Tolerance: 1 px.
ANCHOR_TOL_PX = 1.0


def compare_anchors(view, new, old, scaled, rows):
    label = "renders/%s_anchors.json" % view
    if not os.path.exists(new):
        rows.append((label, False, "not produced"))
    elif not scaled:
        compare(label, new, old, rows)
        return
    else:
        with open(new, encoding="utf-8") as f:
            a = json.load(f)["anchors"]
        with open(old, encoding="utf-8") as f:
            b = json.load(f)
        c = b["anchors"]
        same = len(a) == len(c) and all(x["text"] == y["text"] for x, y in zip(a, c))
        worst = max([max(abs(x["x"] - y["x"]) * b["width"], abs(x["y"] - y["y"]) * b["height"])
                     for x, y in zip(a, c)] or [0.0])
        if not same:
            note = "labels differ"
        elif worst <= ANCHOR_TOL_PX:
            note = "labels within %.2f px at %dx%d" % (worst, b["width"], b["height"])
        else:
            same = False
            note = "labels differ by %.2f px at %dx%d" % (worst, b["width"], b["height"])
        rows.append((label, same, note))
    print("    %-46s %s" % (label, rows[-1][2]))


def model(a):
    """Rebuild the Blender model in rebuild/ and compare it with the delivered one."""
    blender = shutil.which("blender")
    if not blender:
        print("blender not found on PATH")
        return 2
    out = os.path.join(BUILD, "model")
    blend = os.path.join(out, "euv_lithography_scanner.blend")
    renders = os.path.join(out, "renders")
    steps = [("build", [blender, "-b", "--python-exit-code", "1", "-P", "euvds/model/build_euv.py", "--", "--out", out]),
             ("export", [blender, "-b", blend, "-P", "euvds/model/export_gltf.py", "--", "--out", out]),
             ("boxes", [sys.executable, "euvds/budgets/build_fidelity.py", "--model", out,
                       "--out", os.path.join(out, "fidelity_boxes.csv")])]
    if a.render:
        steps.append(("render", [blender, "-b", blend, "-P", "euvds/model/render_euv.py", "--", "--scale", "0.25",
                                 "--samples", "4", "--outdir", renders]))
        steps.append(("annotate", [sys.executable, "euvds/model/annotate.py", "--dir", renders]))
    else:
        steps.append(("anchors", [blender, "-b", blend, "-P", "euvds/model/render_euv.py", "--", "--anchors-only",
                                  "--outdir", renders]))
    for name, cmd in steps:
        print("%s ..." % name, end=" ", flush=True)
        code, text, sec = run(cmd)
        print("ok, %.0f s" % sec if code == 0 else "FAILED")
        if code != 0:
            print(text[-4000:])
            return 1
    rows = []
    M = os.path.join(PROJECT, "euvds", "model")
    compare("model/uncertainty_register.csv", os.path.join(PROJECT, out, "uncertainty_register.csv"),
            os.path.join(M, "uncertainty_register.csv"), rows)
    compare("model/register_summary.json", os.path.join(PROJECT, out, "register_summary.json"),
            os.path.join(M, "register_summary.json"), rows)
    compare("budgets/fidelity_boxes.csv", os.path.join(PROJECT, out, "fidelity_boxes.csv"),
            os.path.join(PROJECT, "euvds", "budgets", "fidelity_boxes.csv"), rows)
    new_glb = os.path.join(PROJECT, out, "euv_lithography_scanner.glb")
    old_glb = os.path.join(M, "euv_lithography_scanner.glb")
    if not os.path.exists(new_glb):
        rows.append(("model/euv_lithography_scanner.glb", False, "not produced"))
    elif sha256(new_glb) == sha256(old_glb):
        rows.append(("model/euv_lithography_scanner.glb", True, "identical"))
    elif glb_scene(new_glb) == glb_scene(old_glb):
        rows.append(("model/euv_lithography_scanner.glb", True, "same scene, different bytes"))
    else:
        rows.append(("model/euv_lithography_scanner.glb", False, "scene differs"))
    print("    %-46s %s" % (rows[-1][0], rows[-1][2]))
    for view in VIEWS:
        compare_anchors(view, os.path.join(PROJECT, renders, view + "_anchors.json"),
                        os.path.join(M, "renders", view + "_anchors.json"), a.render, rows)
    if a.render:
        for view in VIEWS:
            for suffix in (".png", "_annotated.png"):
                p = os.path.join(PROJECT, renders, view + suffix)
                print("    %-46s %s" % ("renders/" + view + suffix,
                                        "%d bytes" % os.path.getsize(p) if os.path.exists(p) else "not produced"))
    same = sum(r[1] for r in rows)
    if a.render:
        print("model: %d of %d regenerated files match the delivered ones "
              "(the quarter-size renders are listed, not compared)" % (same, len(rows)))
    else:
        print("model: %d of %d regenerated files are identical to the delivered ones" % (same, len(rows)))
    return 0 if same == len(rows) else 1


# ----------------------------------------------------------------------------- command line
def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="run_all.py", description="Verify the EUV design system and evaluate its design point.",
        epilog=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", nargs="?", default="verify",
                    choices=("verify", "integrity", "imports", "budgets", "gym", "knowledge", "tasks",
                             "design", "whatif", "rebuild", "model", "update-sums"))
    ap.add_argument("-v", "--verbose", action="store_true", help="print the full output of every check")
    ap.add_argument("--render", action="store_true", help="model: also render the six views at quarter size and 4 samples")
    a = ap.parse_args(argv)
    if a.command == "update-sums":
        print("wrote SHA256SUMS: %d files" % write_sums())
        return 0
    if a.command == "rebuild":
        return rebuild(a)
    if a.command == "model":
        return model(a)
    if a.command == "verify":
        return verify(a)
    if a.command == "design":
        ok, detail, text = design_eval()
        print(text)
        return 0 if ok else 1
    if a.command == "whatif":
        code, text, _ = run([sys.executable, "euvds/design/whatif.py"])
        print(text.rstrip())
        return code
    ok, detail = dict((n, f) for n, f, _ in STEPS)[a.command](a)
    print("%s: %s  %s" % (a.command, "PASS" if ok else "FAIL", detail))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
