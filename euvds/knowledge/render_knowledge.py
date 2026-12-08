"""Validate the knowledge base and render it as Markdown and JSON.

    python3 euvds/knowledge/render_knowledge.py           # validate and re-render
    python3 euvds/knowledge/render_knowledge.py --check   # validate; say whether the rendered files are current

Checks: unique ids whose prefix matches the kind, known sources, allowed verification levels,
objects that exist in the uncertainty register, related entries that exist, fault classes that
match gym/plant.py, subsystem and lifecycle tags from taxonomy.py, the fields each kind needs
(a value and units for a parameter, a safe expression with declared variables for an equation,
ordered steps with inputs, outputs and acceptance for a process, function, interfaces and
materials for a component), a supporting quote for every sourced entry of the four new kinds,
and no two entries of one kind with the same statement.
Writes KNOWLEDGE_BASE.md and index.json next to this script (unless --check is given).
Exit code 1 if a check fails.
"""
import argparse
import csv
import json
import math
import os
import re
import sys

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                 # the euvds package directory
PROJECT = os.path.dirname(ROOT)
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)

from euvds.knowledge import equations, taxonomy  # noqa: E402

FILES = tuple((v[1], k) for k, v in taxonomy.KINDS.items())
LEVELS = ("page-opened", "search-index-text", "snippet-only", "inference")
TYPES = ("primary", "paper", "secondary", "third-party", "inference")
CONFIDENCE = ("high", "medium", "low")
USED_BY = ("budget:optical_path", "budget:overlay", "budget:focus", "budget:model_fidelity",
           "gym:plant", "gym:production", "gym:review", "gym:budget", "reality_check", "none")
LIST_FIELDS = ("used_by", "objects", "related", "classes", "lifecycle", "inputs", "outputs", "tools",
               "interfaces", "materials", "failure_modes", "tags")
NEEDS_QUOTE = ("parameter", "equation", "process", "component")
TITLES = (("requirement", "Requirements and specifications"),
          ("failure_mode", "Failure modes"),
          ("sim_to_real", "Simulation-to-reality residuals"),
          ("design_rule", "Design rules"),
          ("model_fault", "Fault classes of the training environment"),
          ("parameter", "Parameters"),
          ("equation", "Equations"),
          ("process", "Processes"),
          ("component", "Components"))


def load():
    """(sources by id, entries) of the knowledge base; every entry carries its kind."""
    with open(os.path.join(HERE, "sources.yaml"), encoding="utf-8") as f:
        sources = {s["id"]: s for s in yaml.safe_load(f)["sources"]}
    entries = []
    for name, kind in FILES:
        path = os.path.join(HERE, name)
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            d = yaml.safe_load(f)
        if d.get("kind") != kind:
            raise ValueError("%s: kind is %r, expected %r" % (name, d.get("kind"), kind))
        for e in d["entries"]:
            e["kind"] = kind
            e["_file"] = name
            for k in LIST_FIELDS:                               # a single value may be written without brackets
                if isinstance(e.get(k), str):
                    e[k] = [e[k]]
            entries.append(e)
    return sources, entries


def value_text(v):
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, (int, float)):
        return "%g" % v
    if isinstance(v, (list, tuple)):
        return " to ".join(value_text(x) for x in v)
    return str(v)


def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def validate(sources, entries):
    fails = []

    def bad(msg):
        fails.append(msg)

    with open(os.path.join(ROOT, "model", "uncertainty_register.csv"), encoding="utf-8") as f:
        register = {r["object"] for r in csv.DictReader(f)}
    ids = {}
    for e in entries:
        if e["id"] in ids:
            bad("duplicate id %s (%s and %s)" % (e["id"], ids[e["id"]], e["_file"]))
        ids[e["id"]] = e["_file"]
    gym_classes = None
    try:
        from euvds.gym import plant
        gym_classes = {c.id for c in plant.FAULT_CLASSES}
    except Exception:
        pass
    listed = set()
    seen = {}
    for e in entries:
        i = e["id"]
        kind = e["kind"]
        if not i.startswith(taxonomy.KINDS[kind][0]):
            bad("%s: id of a %s starts with %s" % (i, kind, taxonomy.KINDS[kind][0]))
        if e.get("source") not in sources:
            bad("%s: unknown source %r" % (i, e.get("source")))
        if e.get("verification") not in LEVELS:
            bad("%s: verification %r not in %s" % (i, e.get("verification"), LEVELS))
        if e.get("source_type") not in TYPES:
            bad("%s: source_type %r not in %s" % (i, e.get("source_type"), TYPES))
        if e.get("confidence") not in CONFIDENCE:
            bad("%s: confidence %r not in %s" % (i, e.get("confidence"), CONFIDENCE))
        src = sources.get(e.get("source"), {})
        if e.get("verification") == "inference" and src.get("url"):
            bad("%s: marked as inference but names the source %s" % (i, e.get("source")))
        if e.get("verification") != "inference" and not src.get("url"):
            bad("%s: has no source url" % i)
        if kind in NEEDS_QUOTE and e.get("verification") != "inference" and not e.get("quote"):
            bad("%s: no supporting quote from the source" % i)
        if e.get("subsystem") not in taxonomy.SUBSYSTEMS:
            bad("%s: subsystem %r not in taxonomy.SUBSYSTEMS" % (i, e.get("subsystem")))
        life = taxonomy.normalise_lifecycle(e.get("lifecycle"))
        if not life:
            bad("%s: no lifecycle stage" % i)
        for s in life:
            if s not in taxonomy.LIFECYCLE:
                bad("%s: lifecycle %r not in taxonomy.LIFECYCLE" % (i, s))
        for o in e.get("objects", ()):
            if o not in register:
                bad("%s: object %s is not in the uncertainty register" % (i, o))
        for u in e.get("used_by", ()):
            if u not in USED_BY:
                bad("%s: used_by %r not in %s" % (i, u, USED_BY))
        for r in e.get("related", ()):
            if r not in ids:
                bad("%s: related entry %s does not exist" % (i, r))
        for f in e.get("failure_modes", ()):
            if re.match(r"^[A-Z]+-\d+$", str(f)) and f not in ids:
                bad("%s: failure mode %s does not exist" % (i, f))
        for c in e.get("classes", ()):
            listed.add(c)
            if gym_classes is not None and c not in gym_classes:
                bad("%s: fault class %s is not in gym/plant.py" % (i, c))
        for k in ("statement", "subject"):
            if not e.get(k):
                bad("%s: missing %s" % (i, k))
            elif not isinstance(e[k], str):
                bad("%s: %s must be a string" % (i, k))
        key = (kind, " ".join(str(e.get("statement", "")).lower().split()))
        if key in seen:
            bad("%s: same statement as %s" % (i, seen[key]))
        seen[key] = i
        if kind == "parameter":
            if not e.get("name"):
                bad("%s: parameter without a name" % i)
            elif not isinstance(e["name"], str):
                bad("%s: the name of a parameter must be a string" % i)
            if "units" not in e:
                bad("%s: parameter without units (write 1 for a dimensionless value)" % i)
            v = e.get("value")
            if v is None or (isinstance(v, str) and not v.strip()):
                bad("%s: parameter without a value" % i)
            elif isinstance(v, (list, tuple)):
                if len(v) != 2 or not all(_number(x) for x in v) or v[0] > v[1]:
                    bad("%s: a range is written as [low, high] of two numbers" % i)
            elif not _number(v) and not isinstance(v, str):
                bad("%s: value must be a number, a [low, high] range or a string" % i)
        elif kind == "equation":
            vs = e.get("variables") or []
            if not isinstance(vs, list) or not vs:
                bad("%s: equation without variables" % i)
                continue
            names = []
            for v in vs:
                if not isinstance(v, dict) or not v.get("name") or "units" not in v or not v.get("description"):
                    bad("%s: every variable needs name, units and description" % i)
                else:
                    names.append(v["name"])
            if len(set(names)) != len(names):
                bad("%s: a variable name is declared twice" % i)
            if not e.get("expression"):
                bad("%s: equation without an expression" % i)
            else:
                for m in equations.check(e["expression"], names):
                    bad("%s: %s" % (i, m))
            for v in vs:
                if not isinstance(v, dict):
                    continue
                for m in equations.check_domain(v.get("domain")):
                    bad("%s: variable %s: %s" % (i, v.get("name"), m))
                r = v.get("range")
                const = v.get("constant") is True
                if "constant" in v and not isinstance(v["constant"], bool):
                    bad("%s: variable %s: constant must be true or false" % (i, v.get("name")))
                if r is not None:
                    shape = isinstance(r, (list, tuple)) and len(r) == 2 and all(_number(x) for x in r)
                    if not shape or not (r[0] < r[1] or (const and r[0] == r[1])):
                        bad("%s: variable %s: a range is [low, high] of two numbers with low < high "
                            "(or equal ends for a constant)" % (i, v.get("name")))
                    elif _number(v.get("typical")) and not (r[0] <= v["typical"] <= r[1]):
                        bad("%s: variable %s: the typical value lies outside the range" % (i, v.get("name")))
                if "integer" in v and not isinstance(v["integer"], bool):
                    bad("%s: variable %s: integer must be true or false" % (i, v.get("name")))
            if "result_units" in e and not (isinstance(e["result_units"], str) and e["result_units"].strip()):
                bad("%s: result_units must be a non-empty string" % i)
            if e.get("constraint") is not None:
                for m in equations.check_subset(e["constraint"], names):
                    bad("%s: constraint: %s" % (i, m))
        elif kind == "process":
            steps = e.get("steps") or []
            if not isinstance(steps, list) or len(steps) < 2 or not all(isinstance(s, str) and s.strip() for s in steps):
                bad("%s: a process needs at least two steps" % i)
            for k in ("inputs", "outputs"):
                if not isinstance(e.get(k), list):
                    bad("%s: %s must be a list" % (i, k))
            if not e.get("outputs"):
                bad("%s: a process without outputs" % i)
            if not e.get("acceptance"):
                bad("%s: a process needs an acceptance criterion" % i)
            elif not isinstance(e["acceptance"], str):
                bad("%s: the acceptance criterion must be one string" % i)
        elif kind == "component":
            if not e.get("function"):
                bad("%s: component without a function" % i)
            elif not isinstance(e["function"], str):
                bad("%s: the function must be one string" % i)
            for k in ("interfaces", "materials"):
                if not isinstance(e.get(k), list):
                    bad("%s: %s must be a list (it may be empty)" % (i, k))
    if gym_classes is not None:
        for c in sorted(gym_classes - listed):
            bad("gym fault class %s has no knowledge entry" % c)
    return fails


def _source_line(e, s):
    return "source %s (%s, %s) · verification %s · confidence %s · subsystem %s · lifecycle %s" % (
        e["source"], s["publisher"], e["source_type"], e["verification"], e["confidence"],
        e.get("subsystem", "-"), ", ".join(taxonomy.normalise_lifecycle(e.get("lifecycle"))) or "-")


def render(sources, entries):
    L = ["# Knowledge base of the EUV scanner model", "",
         "Generated by euvds/knowledge/render_knowledge.py from the YAML files in this directory; "
         "do not edit this file by hand.", "",
         "Every entry names a source and says how far that source was verified in the session "
         "that added it:", "",
         "| level | meaning |", "|---|---|",
         "| page-opened | the page was fetched and read |",
         "| search-index-text | the text of the page as returned by the search tool; the page itself was not opened |",
         "| snippet-only | only the search-result snippet was seen |",
         "| inference | no source: derived by reasoning, by hand calculation or by running the model |", "",
         "Nothing in this file is ASML proprietary data.  Figures that only a secondary source "
         "reports are marked as such even when that source attributes them to ASML.", ""]
    count = {}
    for e in entries:
        k = (e["kind"], e["verification"])
        count[k] = count.get(k, 0) + 1
    L += ["## Summary", "", "| kind | " + " | ".join(LEVELS) + " | total |", "|---" * (len(LEVELS) + 2) + "|"]
    for kind, title in TITLES:
        row = [count.get((kind, lv), 0) for lv in LEVELS]
        if sum(row):
            L.append("| %s | %s | %d |" % (title, " | ".join(str(v) for v in row), sum(row)))
    by_sub = {}
    for e in entries:
        by_sub[e.get("subsystem")] = by_sub.get(e.get("subsystem"), 0) + 1
    L += ["", "| subsystem | entries |", "|---|---|"]
    for name in taxonomy.SUBSYSTEMS:
        L.append("| %s | %d |" % (name, by_sub.get(name, 0)))
    L += ["", "## Sources", "", "| id | publisher | type | verification | url |", "|---|---|---|---|---|"]
    for s in sources.values():
        L.append("| %s | %s | %s | %s | %s |" % (s["id"], s["publisher"], s["type"], s["verification"],
                                                 s["url"] or "-"))
    L.append("")
    for kind, title in TITLES:
        rows = [e for e in entries if e["kind"] == kind]
        if not rows:
            continue
        L += ["## " + title, ""]
        if kind == "parameter":
            L += ["| id | subject | quantity | value | units | conditions | source | verification | confidence |",
                  "|---|---|---|---|---|---|---|---|---|"]
            for e in rows:
                L.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
                    e["id"], e["subject"], e.get("name", ""), value_text(e.get("value")), e.get("units", ""),
                    e.get("conditions", ""), e["source"], e["verification"], e["confidence"]))
            L.append("")
            continue
        for e in rows:
            s = sources[e["source"]]
            head = "**%s - %s**" % (e["id"], e["subject"])
            if e.get("value") is not None:
                head += "  ·  %s %s" % (value_text(e["value"]), e.get("units", ""))
            if e.get("conditions"):
                head += " (%s)" % e["conditions"]
            L += [head, "", e["statement"], ""]
            if kind == "equation":
                if e.get("relation"):
                    L += ["  relation: " + tick("%s = %s" % tuple(e["relation"])), ""]
                else:
                    L += ["  expression: " + tick(e["expression"]) + ("  =  " + e["result"] if e.get("result") else ""), ""]
                if e.get("result_description"):
                    L += ["  result: " + tick(str(e.get("result", ""))) + " (" + str(e["result_description"]) + ")", ""]
                L += ["  | variable | units | meaning | typical | domain | plausible range |",
                      "  |---|---|---|---|---|---|"]
                for v in e.get("variables", []):
                    L.append("  | %s | %s | %s | %s | %s | %s |" % (
                        v.get("name"), v.get("units"), v.get("description"),
                        value_text(v["typical"]) if v.get("typical") is not None else "",
                        equations.domain_text(v.get("domain")),
                        (value_text(v["range"]) if v.get("range") is not None else "")
                        + (" (constant)" if v.get("constant") else "")))
                if e.get("constraint"):
                    L += ["  constraint: " + tick(e["constraint"]) + " > 0"]
                L.append("")
            elif kind == "process":
                L += ["  steps:"]
                for n, step in enumerate(e.get("steps", []), 1):
                    L.append("  %d. %s" % (n, step))
                L += ["", "  inputs: " + "; ".join(e.get("inputs") or []),
                      "  outputs: " + "; ".join(e.get("outputs") or []),
                      "  tools: " + "; ".join(e.get("tools") or []),
                      "  acceptance: " + e.get("acceptance", ""), ""]
            elif kind == "component":
                L += ["  function: " + e.get("function", ""),
                      "  interfaces: " + "; ".join(e.get("interfaces") or []),
                      "  materials: " + "; ".join(e.get("materials") or []), ""]
            L += [_source_line(e, s)]
            extra = []
            if e.get("objects"):
                extra.append("objects: " + ", ".join(e["objects"]))
            if e.get("classes"):
                extra.append("fault classes: " + ", ".join(e["classes"]))
            if e.get("related"):
                extra.append("related: " + ", ".join(e["related"]))
            if e.get("used_by"):
                extra.append("used by: " + ", ".join(e["used_by"]))
            if e.get("evidence"):
                extra.append("evidence: " + e["evidence"])
            if e.get("check"):
                extra.append("check: " + e["check"])
            for k in ("cause", "symptom", "detection", "mitigation", "failure_modes"):
                if e.get(k):
                    extra.append(k.replace("_", " ") + ": " + "; ".join(e[k]) if isinstance(e[k], list) else k.replace("_", " ") + ": " + e[k])
            if extra:
                L += ["", "  " + "  ·  ".join(extra)]
            if e.get("quote"):
                L += ["", "  quote: " + tick(e["quote"])]
            if e.get("note"):
                L += ["", "  note: " + e["note"]]
            L.append("")
    index = {"sources": sources, "entries": [{k: v for k, v in e.items() if k != "_file"} for e in entries]}
    return "\n".join(L), json.dumps(index, indent=1, sort_keys=True, ensure_ascii=False)


def tick(text):
    return chr(96) + str(text) + chr(96)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Validate the knowledge base and render it as Markdown and JSON.")
    ap.add_argument("--check", action="store_true",
                    help="do not write; report whether KNOWLEDGE_BASE.md and index.json are up to date")
    a = ap.parse_args(argv)
    sources, entries = load()
    fails = validate(sources, entries)
    for m in fails[:40]:
        print("  FAIL", m)
    if len(fails) > 40:
        print("  ... and %d more" % (len(fails) - 40))
    md, js = render(sources, entries)
    stale = []
    for name, text in (("KNOWLEDGE_BASE.md", md), ("index.json", js)):
        path = os.path.join(HERE, name)
        if a.check:
            with open(path, encoding="utf-8") as f:
                if f.read() != text:
                    stale.append(name)
        else:
            with open(path, "w", encoding="utf-8") as f:
                f.write(text)
    if a.check:
        print("rendered files are %s" % ("out of date: " + ", ".join(stale) if stale else "up to date"))
        if stale:
            fails.append("rendered files out of date: " + ", ".join(stale))
    by = {}
    for e in entries:
        by[e["verification"]] = by.get(e["verification"], 0) + 1
    print("%d entries, %d sources, %s; %d check(s) failed" % (
        len(entries), len(sources), ", ".join("%s %d" % kv for kv in sorted(by.items())), len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    raise SystemExit(main())
