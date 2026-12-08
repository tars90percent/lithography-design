"""Add subsystem and lifecycle tags to the knowledge entries written before the taxonomy existed.

    python3 euvds/knowledge/tag_existing.py          # add the tags that are missing
    python3 euvds/knowledge/tag_existing.py --check  # report entries that carry no tags

The mapping below was made by reading every entry; it is kept so that the choice can be audited.
The script edits the YAML files as text (two lines after the id of each entry) and changes
nothing else.
"""
import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)

from euvds.knowledge import taxonomy  # noqa: E402

D = ["design", "operation"]
C = ["concept", "verification"]
V = ["design", "verification"]
R = "requirements"
M = {
    "REQ-001": ("machine", R), "REQ-002": ("machine", R), "REQ-003": ("machine", R), "REQ-004": ("machine", R),
    "REQ-005": ("machine", R), "REQ-006": ("machine", R), "REQ-007": ("machine", R), "REQ-008": ("machine", R),
    "REQ-009": ("machine", R), "REQ-010": ("machine", R), "REQ-011": ("machine", R), "REQ-012": ("machine", R),
    "REQ-013": ("machine", R), "REQ-014": ("machine", R), "REQ-015": ("machine", R),
    "REQ-016": ("wafer_handling", R), "REQ-017": ("wafer_stage", R), "REQ-018": ("metrology", R),
    "REQ-019": ("wafer_stage", R), "REQ-020": ("reticle", R), "REQ-021": ("reticle", R),
    "REQ-022": ("projection_optics", R), "REQ-023": ("source", R), "REQ-024": ("source", R),
    "REQ-025": ("source", R), "REQ-026": ("machine", R), "REQ-027": ("source", R), "REQ-028": ("source", R),
    "REQ-029": ("source", R), "REQ-030": ("source", R), "REQ-031": ("source", R), "REQ-032": ("source", R),
    "REQ-033": ("source", R), "REQ-034": ("source", R), "REQ-035": ("source", R),
    "REQ-036": ("source", [R, "operation"]), "REQ-037": ("source", R), "REQ-038": ("coatings", R),
    "REQ-039": ("coatings", R), "REQ-040": ("reticle", R), "REQ-041": ("source", R), "REQ-042": ("vacuum", R),
    "REQ-043": ("process", R), "REQ-044": ("illuminator", R), "REQ-045": ("metrology", R),
    "REQ-046": ("metrology", R), "REQ-047": ("source", R), "REQ-048": ("reticle", R),
    "FM-001": ("source", D), "FM-002": ("source", D), "FM-003": ("source", ["operation"]),
    "FM-004": ("source", D), "FM-005": ("coatings", D), "FM-006": ("coatings", D), "FM-007": ("reticle", D),
    "FM-008": ("reticle", D), "FM-009": ("source", D), "FM-010": ("vacuum", ["design", "manufacture"]),
    "FM-011": ("source", D), "FM-012": ("source", D), "FM-013": ("source", ["design"]),
    "FM-014": ("projection_optics", D), "FM-015": ("source", ["operation"]), "FM-016": ("source", D),
    "FM-017": ("source", ["design"]), "FM-018": ("source", [R, "operation"]), "FM-019": ("vacuum", D),
    "FM-020": ("machine", ["design"]),
    "SIM-001": ("illuminator", C), "SIM-002": ("coatings", C), "SIM-003": ("source", ["concept"]),
    "SIM-004": ("source", ["concept"]), "SIM-005": ("source", ["concept"]), "SIM-006": ("illuminator", ["concept"]),
    "SIM-007": ("metrology", ["concept"]), "SIM-008": ("metrology", ["concept"]), "SIM-009": ("machine", ["concept"]),
    "SIM-010": ("machine", ["concept"]), "SIM-011": ("machine", ["concept"]), "SIM-012": ("source", ["concept"]),
    "SIM-013": ("source", ["concept"]), "SIM-014": ("machine", ["concept"]), "SIM-015": ("reticle", ["concept"]),
    "SIM-016": ("wafer_stage", ["concept"]), "SIM-017": ("source", ["concept"]), "SIM-018": ("source", ["concept"]),
    "SIM-019": ("machine", ["concept"]), "SIM-020": ("machine", ["concept"]), "SIM-021": ("control", ["concept"]),
    "SIM-022": ("machine", ["concept"]),
    "RULE-001": ("illuminator", V), "RULE-002": ("illuminator", V), "RULE-003": ("illuminator", V),
    "RULE-004": ("source", V), "RULE-005": ("source", V), "RULE-006": ("illuminator", V),
    "RULE-007": ("illuminator", V), "RULE-008": ("reticle", V), "RULE-009": ("source", V),
    "RULE-010": ("source", V), "RULE-011": ("projection_optics", V), "RULE-012": ("projection_optics", V),
    "RULE-013": ("machine", [R, "verification"]), "RULE-014": ("control", ["verification", "operation"]),
    "RULE-015": ("illuminator", V),
    "MF-001": ("illuminator", C), "MF-002": ("illuminator", C), "MF-003": ("illuminator", C),
    "MF-004": ("illuminator", C), "MF-005": ("source", C), "MF-007": ("reticle", C), "MF-008": ("source", C),
    "MF-009": ("illuminator", C), "MF-010": ("illuminator", C), "MF-011": ("metrology", C),
    "MF-012": ("machine", C),
}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--check", action="store_true", help="only report entries without tags")
    a = ap.parse_args(argv)
    for name in ("requirements.yaml", "failure_modes.yaml", "sim_to_real.yaml", "design_rules.yaml",
                 "model_faults.yaml"):
        path = os.path.join(HERE, name)
        with open(path, encoding="utf-8") as f:
            lines = f.read().split("\n")
        out, missing, added = [], [], 0
        i = 0
        while i < len(lines):
            line = lines[i]
            out.append(line)
            m = re.match(r"^(\s*)- id: (\S+)\s*$", line)
            if m:
                indent, ident = m.group(1) + "  ", m.group(2)
                nxt = lines[i + 1] if i + 1 < len(lines) else ""
                if re.match(r"^\s+subsystem:", nxt):
                    pass
                elif ident in M:
                    sub, life = M[ident]
                    out.append("%ssubsystem: %s" % (indent, sub))
                    out.append("%slifecycle: [%s]" % (indent, ", ".join(taxonomy.normalise_lifecycle(life))))
                    added += 1
                else:
                    missing.append(ident)
            i += 1
        if missing:
            print("%s: no tag for %s" % (name, ", ".join(missing)))
        if added and not a.check:
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(out))
        print("%-20s %3d tagged%s" % (name, added, "" if not missing else ", %d untagged" % len(missing)))
    return 1 if missing else 0


if __name__ == "__main__":
    raise SystemExit(main())
