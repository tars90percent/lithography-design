"""Fill the register counts into MODEL_NOTES.md and turn the section mark into backticks."""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
p = os.path.join(HERE, "MODEL_NOTES.md")
s = open(p, encoding="utf-8").read()
s = s.replace(chr(167), chr(96))
with open(os.path.join(HERE, "register_summary.json"), encoding="utf-8") as f:
    summary = json.load(f)
order = ["high", "medium", "low", "speculative"]
conf = summary["by_confidence"]
lines = ["The register holds %d objects: " % summary["objects"]
         + ", ".join("%d %s" % (conf.get(k, 0), k) for k in order) + ".", "",
         "| Subsystem | high | medium | low | speculative | total |", "| --- | --- | --- | --- | --- | --- |"]
for sub in sorted(summary["by_subsystem"]):
    d = summary["by_subsystem"][sub]
    row = [d.get(k, 0) for k in order]
    lines.append("| %s | %s | %d |" % (sub, " | ".join(str(v) for v in row), sum(row)))
s = s.replace("REGISTER_COUNTS", "\n".join(lines))
open(p, "w", encoding="utf-8").write(s)
print("notes updated")
