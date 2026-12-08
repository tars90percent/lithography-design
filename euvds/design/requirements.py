"""The design point: what a design has to meet, and where its numbers come from.

A design point is a YAML file in designs/ that names

    design        its id
    title         one line
    status        delivered, candidate, ...
    parameters    the module that holds the design parameters
    budgets       the error budgets that describe the design
    requirements  the ids of the requirements the design must meet
    references    the ids of the published values the model is compared with

The definition of a requirement (metric, statistic, limit, source) is in the budget that
measures it; the design point says which requirements are its gate.  verify_design.py checks
the delivered budgets against this file.
"""
import os

import yaml

PROJECT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DESIGNS = os.path.join(PROJECT, "designs")
DEFAULT = os.path.join(DESIGNS, "scanner_v1.yaml")
KEYS = ("design", "title", "status", "parameters", "budgets", "requirements", "references")


def load_design(path=None):
    """Read a design point.  Raises ValueError if a key is missing or a list is empty or has duplicates."""
    path = path or DEFAULT
    with open(path, encoding="utf-8") as f:
        d = yaml.safe_load(f)
    missing = [k for k in KEYS if not d.get(k)]
    if missing:
        raise ValueError("%s: missing or empty: %s" % (path, ", ".join(missing)))
    for k in ("budgets", "requirements", "references"):
        if len(set(d[k])) != len(d[k]):
            raise ValueError("%s: %s has duplicates" % (path, k))
    d["path"] = path
    return d
