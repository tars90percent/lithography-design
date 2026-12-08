"""The model-fidelity budget: the uncertainty register turned into numeric intervals.

Every register object gets a size factor per axis (uniform, about 1) and a position offset per
axis (normal, about 0); the widths follow the confidence class and can be overridden per
object in budgets/fidelity_overrides.yaml.  The forward model (budget_models.fidelity)
rebuilds the machine and subsystem envelopes, re-traces the illuminator with the perturbed
mirror positions, and recomputes the quantities that have a published value.
"""
import csv
import math
import os

import yaml

from euvds.budgets import budget_models as BM
from euvds.budgets.error_budget import Budget, Contributor, Dist

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(os.path.dirname(HERE), "model")


def build():
    with open(os.path.join(HERE, "fidelity_overrides.yaml"), encoding="utf-8") as f:
        ov = yaml.safe_load(f)
    with open(os.path.join(HERE, "fidelity_boxes.csv"), encoding="utf-8") as f:
        boxes = list(csv.DictReader(f))
    with open(os.path.join(MODEL_DIR, "uncertainty_register.csv"), encoding="utf-8") as f:
        reg = {r["object"]: r for r in csv.DictReader(f)}
    groups = ov.get("groups", {})
    sub_ov = ov.get("subsystem_overrides", {})
    contribs, subsystems = [], []
    for b in boxes:
        conf = b["confidence"]
        d = dict(ov["prior_defaults"][conf])
        d.update(sub_ov.get(b["subsystem"], {}))
        d.update(ov.get("object_overrides", {}).get(b["object"], {}))
        if b["subsystem"] in groups:
            d.update(groups[b["subsystem"]]["residual"])
        if b["subsystem"] not in subsystems:
            subsystems.append(b["subsystem"])
        basis = reg.get(b["object"], {}).get("basis", "")
        for ax in "xyz":
            ext = float(b[ax + "1"]) - float(b[ax + "0"])
            sig = min(d["size_rel"] * ext, d["size_abs"])
            a = sig * math.sqrt(3.0) / ext if ext > 1e-9 else 0.0
            sdist = Dist("uniform", lo=1.0 - a, hi=1.0 + a) if a > 0 else Dist("fixed", value=1.0)
            contribs.append(Contributor(
                "%s_S%s" % (b["object"], ax.upper()), "%s_s%s" % (b["object"], ax), sdist, nominal=1.0,
                kind="systematic", subsystem=b["subsystem"], objects=[b["object"]], confidence=conf,
                basis=basis, units="factor", note="size factor along %s" % ax))
            p = d.get("pos_%s_abs" % ax, d["pos_abs"])
            pdist = Dist("normal", sigma=p) if p > 0 else Dist("fixed", value=0.0)
            contribs.append(Contributor(
                "%s_P%s" % (b["object"], ax.upper()), "%s_p%s" % (b["object"], ax), pdist, nominal=0.0,
                kind="systematic", subsystem=b["subsystem"], objects=[b["object"]], confidence=conf,
                basis=basis, units="m", note="position offset along %s" % ax))
    for name, g in groups.items():
        mem = [b for b in boxes if b["subsystem"] == name]
        names = [b["object"] for b in mem]
        for ax in "xyz":
            ext = max(float(b[ax + "1"]) for b in mem) - min(float(b[ax + "0"]) for b in mem)
            a = min(g["size_rel"] * ext, g["size_abs"]) * math.sqrt(3.0) / ext if ext > 1e-9 else 0.0
            sdist = Dist("uniform", lo=1.0 - a, hi=1.0 + a) if a > 0 else Dist("fixed", value=1.0)
            contribs.append(Contributor(
                "GRP_%s_S%s" % (name, ax.upper()), "GRP_%s_s%s" % (name, ax), sdist, nominal=1.0,
                kind="systematic", subsystem=name, objects=names, confidence=g.get("confidence", ""),
                basis="group prior - not a measurement", units="factor",
                note="common size factor of the %s structure along %s" % (name, ax)))
            contribs.append(Contributor(
                "GRP_%s_P%s" % (name, ax.upper()), "GRP_%s_p%s" % (name, ax), Dist("normal", sigma=g["pos_abs"]),
                nominal=0.0, kind="systematic", subsystem=name, objects=names, confidence=g.get("confidence", ""),
                basis="group prior - not a measurement", units="m",
                note="common position offset of the %s structure along %s" % (name, ax)))
    env = "Machine envelope (clean-room part: no environment, drawn beams or sub-fab laser)"
    lay = "Illuminator layout under the position priors"
    col = "Collector"
    metrics = {
        "machine_extent_x": {"label": "machine length (x)", "units": "m", "display": "m", "abs_interval": True,
                             "group": env, "pareto": True},
        "machine_extent_y": {"label": "machine depth (y)", "units": "m", "display": "m", "abs_interval": True,
                             "group": env, "pareto": True},
        "machine_extent_z": {"label": "machine height (z)", "units": "m", "display": "m", "abs_interval": True,
                             "group": env, "pareto": True},
    }
    for s in subsystems:
        for ax in "xyz":
            metrics["ext:%s:%s" % (s, ax)] = {
                "label": "%s extent %s" % (s, ax), "units": "m", "display": "m", "abs_interval": True,
                "group": "Subsystem extents", "compact": "axes"}
    metrics.update({
        "path_length_if_to_reticle": {"label": "path length, intermediate focus to reticle", "units": "m",
                                      "display": "m", "abs_interval": True, "group": lay, "pareto": True},
        "max_incidence": {"label": "largest angle of incidence on the six mirrors", "units": "rad", "display": "deg",
                          "nominal_display": "deg", "abs_interval": True, "group": lay, "pareto": True,
                          "ranking": "mc"},
        "beam_angle_to_pob": {"label": "beam angle to the POB axis", "units": "rad", "display": "deg",
                              "nominal_display": "deg", "abs_interval": True, "group": lay},
        "spot_rel": {"label": "spot offset along the reticle", "units": "m", "display": "mm",
                     "abs_interval": True, "group": lay},
        "beam_on_all_mirrors": {"label": "drawn chief ray still lands on all six mirrors", "display": "prob",
                                "group": lay},
        "collector_sr": {"label": "collector solid angle", "units": "sr", "display": "sr", "abs_interval": True,
                         "group": col},
        "accepted_sr": {"label": "accepted source solid angle", "units": "sr", "display": "sr", "abs_interval": True,
                        "group": col},
        "incidence_on_reticle": {"label": "angle of incidence on the reticle", "units": "rad", "display": "deg",
                                 "show": False},
        "mask_to_m1_distance": {"label": "reticle to M1 distance", "units": "m", "display": "m", "show": False},
        "m1_m2_distance": {"label": "M1 to M2 distance", "units": "m", "display": "m", "show": False},
        "reticle_size_x": {"label": "reticle size", "units": "m", "display": "m", "show": False},
        "wafer_diameter": {"label": "wafer diameter", "units": "m", "display": "m", "show": False},
        "m1_roc": {"label": "M1 radius of curvature", "units": "m", "display": "m", "show": False},
        "m2_roc": {"label": "M2 radius of curvature", "units": "m", "display": "m", "show": False},
    })
    return Budget(
        "model_fidelity", "How wrong could this reconstruction be? (model-fidelity budget)",
        "Every register object gets a size factor and a position offset per axis, with a width set by "
        "its confidence class.  The model rebuilds the envelopes, re-traces the illuminator with the "
        "perturbed mirror positions, and recomputes the quantities that have a published value.",
        contribs, metrics, model=BM.fidelity, references=ov["references"],
        prior_status="The prior widths are modelling assumptions chosen by confidence class "
                     "(budgets/fidelity_overrides.yaml); they are not measurements.",
        notes=["Size factor: uniform(1 - a, 1 + a) with a = sqrt(3) * min(size_rel * extent, size_abs) / "
               "extent, so the standard deviation of the size is min(size_rel * extent, size_abs): relative "
               "for small parts, capped in absolute terms for long parts (walls, trays, pipes) that are "
               "sized to fit the machine.  Position: normal(0, pos_abs) per axis.",
               "POB_M1 and POB_M2 move with the reticle plane, because the patent fixes their distance from "
               "the reticle and from each other; their z prior is relative to that plane.",
               "The two distances to the patent (reticle to M1, M1 to M2) are measured between the mirror "
               "vertices along the optical axis, which is how the patent defines them; the points where the "
               "drawn chief ray meets M1 and M2 are not used.",
               "The illuminator metrics say how far the real layout could be from the drawn one.  A real "
               "illuminator is re-optimised for its actual mirror positions, so a low probability for the "
               "drawn chief ray is a statement about this reconstruction, not about the machine."],
        linearize=set(BM.REF_KEYS) | set(BM.LAYOUT_KEYS), model_takes_only=True, top=8,
        plot={"kind": "fidelity", "metrics": ["max_incidence", "collector_sr"]})
