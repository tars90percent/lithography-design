"""A one-line-per-entry digest of the knowledge base, for whoever researches more entries.

    python3 -m euvds.knowledge.digest > digest.txt

The digest lets a research agent see what the base already says without reading every file.
"""
import datetime
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)

from euvds.knowledge import render_knowledge as RK  # noqa: E402
from euvds.knowledge import taxonomy  # noqa: E402

WIDTH = 150


def value_text(v):
    if isinstance(v, bool):
        return str(v)
    if isinstance(v, (int, float)):
        return "%g" % v
    if isinstance(v, (list, tuple)):
        return " to ".join(value_text(x) for x in v)
    return str(v)


def line(e):
    s = " ".join(str(e.get("statement", "")).split())
    if len(s) > WIDTH:
        s = s[:WIDTH].rsplit(" ", 1)[0] + " [...]"
    out = "%s [%s] %s:%s" % (e["id"], e.get("subsystem", "machine"), e.get("subject", ""), s)
    if e.get("value") is not None:
        out += " = %s %s" % (value_text(e["value"]), e.get("units", ""))
    return out


def digest():
    _sources, entries = RK.load()
    L = ["Digest of the knowledge base on %s: %d entries.  Do not repeat these statements."
         % (datetime.date.today().isoformat(), len(entries)), ""]
    for kind, (prefix, _file, _desc) in taxonomy.KINDS.items():
        rows = [e for e in entries if e["kind"] == kind]
        if not rows:
            continue
        L.append("## %s (%d)" % (kind, len(rows)))
        L += [line(e) for e in rows]
        L.append("")
    return "\n".join(L)


if __name__ == "__main__":
    sys.stdout.write(digest())
