"""Forward models for the error budgets (numpy, vectorised over the samples).

Every model takes (draws, nom, only): draws maps an input name to an array of sampled VALUES,
nom maps the same names to the model's nominal value, and only is an optional set of metric
names to compute.  The offset from the model is draw - nominal.
"""
import csv
import math
import os
import re

import numpy as np

from euvds.model import params as P

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(os.path.dirname(HERE), "model")
ILS = ("IL1", "IL2", "IL3", "IL4", "IL5", "IL6")
IL_OBJECT = {"IL1": "IL_Condenser_C0", "IL2": "IL_FieldFacetMirror", "IL3": "IL_PupilFacetMirror",
             "IL4": "IL_Relay_R1", "IL5": "IL_Relay_R2", "IL6": "IL_Relay_R3"}
M_SC = (P.COL_A + P.COL_C) / (P.COL_A - P.COL_C)     # collector magnification, plasma -> intermediate focus
_VP = [getattr(P, m) for m in ILS]
VESSEL_REF = (sum(p[0] for p in _VP) / len(_VP), sum(p[1] for p in _VP) / len(_VP))
RET_TILT = math.radians(P.RET_TILT_DEG)
EXCLUDE_MACHINE = ("Environment", "Optical path", "Drive laser (sub-fab)")
FOLLOWS = {"POB_M1": "RS_Reticle", "POB_M2": "RS_Reticle"}   # positioned relative to the reticle plane
GROUP_SUBSYSTEMS = ("Enclosure",)      # parts of one structure: shared size factor and offset per axis
LAYOUT_KEYS = ("path_length_if_to_reticle", "max_incidence", "beam_angle_to_pob", "incidence_on_reticle",
               "beam_on_all_mirrors", "spot_rel")
REF_KEYS = ("mask_to_m1_distance", "m1_m2_distance", "reticle_size_x", "wafer_diameter", "m1_roc",
            "m2_roc", "collector_sr", "accepted_sr")


def illuminator_offsets(off, n):
    """Trace the illumination chief ray from the intermediate focus to the reticle.

    Inputs, all offsets from the nominal layout (missing keys are zero):
      tilt_ILk          rad   rotation of mirror k about the y axis (in the plane of incidence)
      dx_ILk, dz_ILk    m     mirror position
      dr_ILk            m     clear radius of the mirror
      VESSEL_EXPANSION  -     relative thermal expansion of the vessel about its centre
      IF_ALIGN_DX/DZ    m     alignment of the source vessel to the illuminator
      PLASMA_DX/DZ      m     plasma position (magnified by the collector, see M_SC)
      RETICLE_DX        m     along the reticle surface
      RETICLE_DZ        m     along the reticle normal
      RETICLE_TILT      rad   tilt of the reticle
    """
    z = np.zeros(n)
    g = lambda k: off.get(k, z)
    ox = P.X_IF + g("IF_ALIGN_DX") + M_SC * g("PLASMA_DX")
    oz = P.SRC_Z + g("IF_ALIGN_DZ") + M_SC * g("PLASMA_DZ")
    s = g("VESSEL_EXPANSION")
    d_x = d_z = None
    path = np.zeros(n)
    out, inc, ok = {}, [], np.ones(n, dtype=bool)
    for i, m in enumerate(ILS):
        px, pz = getattr(P, m)
        cx = VESSEL_REF[0] + (1.0 + s) * (px - VESSEL_REF[0]) + g("dx_" + m)
        cz = VESSEL_REF[1] + (1.0 + s) * (pz - VESSEL_REF[1]) + g("dz_" + m)
        n0 = P.mirror_normal(m)
        a = g("tilt_" + m)
        ca, sa = np.cos(a), np.sin(a)
        nx = n0[0] * ca - n0[1] * sa
        nz = n0[0] * sa + n0[1] * ca
        if d_x is None:
            ex, ez = cx - ox, cz - oz
            el = np.hypot(ex, ez)
            d_x, d_z = ex / el, ez / el
        t = ((cx - ox) * nx + (cz - oz) * nz) / (d_x * nx + d_z * nz)
        hx, hz = ox + t * d_x, oz + t * d_z
        path = path + t
        c = d_x * nx + d_z * nz
        out["lat_" + m] = -(hx - cx) * nz + (hz - cz) * nx
        theta = np.arccos(np.clip(np.abs(c), 0.0, 1.0))
        inc.append(theta)
        out["inc_" + m] = theta
        r = P.IL_RADII[i] + g("dr_" + m)
        out["aperture_use_" + m] = np.abs(out["lat_" + m]) / r
        ok &= np.abs(out["lat_" + m]) <= (r - P.BEAM_R)
        d_x, d_z = d_x - 2.0 * c * nx, d_z - 2.0 * c * nz
        ox, oz = hx, hz
    tilt = RET_TILT + g("RETICLE_TILT")
    mn_x, mn_z = np.sin(tilt), np.cos(tilt)
    mt_x, mt_z = np.cos(tilt), -np.sin(tilt)
    rx, rz = g("RETICLE_DX"), g("RETICLE_DZ")
    fx = P.MASK_FIELD[0] + rx * mt_x + rz * mn_x
    fz = P.MASK_FIELD[2] + rx * mt_z + rz * mn_z
    t = ((fx - ox) * mn_x + (fz - oz) * mn_z) / (d_x * mn_x + d_z * mn_z)
    hx, hz = ox + t * d_x, oz + t * d_z
    out["spot_rel"] = (hx - fx) * mt_x + (hz - fz) * mt_z
    out["beam_angle_to_pob"] = np.arctan2(d_x, d_z)
    out["incidence_on_reticle"] = out["beam_angle_to_pob"] - tilt
    out["max_incidence"] = np.maximum.reduce(inc)
    out["beam_on_all_mirrors"] = ok.astype(float)
    out["path_length_if_to_reticle"] = path + t
    return out


def collector_offsets(off, n):
    """Collector and condenser acceptance.

    Inputs: COL_R, COL_B, COL_C (m, collector clear radius, ellipsoid semi-minor axis, focal
    distance), IF_DISTANCE (m, plasma to intermediate focus), dr_IL1 (m, condenser radius),
    C0_DISTANCE (m, intermediate focus to condenser), and the intermediate focus offsets.
    """
    z = np.zeros(n)
    g = lambda k: off.get(k, z)
    col_r = P.COL_R + g("COL_R")
    col_b = P.COL_B + g("COL_B")
    col_c = P.COL_C + g("COL_C")
    d_if = (P.X_IF - P.X_PLASMA) + g("IF_DISTANCE")
    q = np.clip(1.0 - (col_r / col_b) ** 2, 0.0, None)
    rim = col_c - P.COL_A * np.sqrt(q)                      # rim position measured from the plasma
    theta_c = np.arctan2(col_r, rim)                        # collection half-angle seen from the plasma
    theta_if = np.arctan2(col_r, d_if - rim)                # cone half-angle at the intermediate focus
    sr = 2.0 * math.pi * (1.0 - np.cos(theta_c))
    c0_r = P.IL_RADII[0] + g("dr_IL1")
    c0_d = math.hypot(P.IL1[0] - P.X_IF, P.IL1[1] - P.SRC_Z) + g("C0_DISTANCE")
    theta_c0 = np.arctan2(c0_r, c0_d)
    frac = (1.0 - np.cos(np.minimum(theta_c0, theta_if))) / (1.0 - np.cos(theta_if))
    return {"collection_half_angle": theta_c, "collector_sr": sr, "if_cone_half_angle": theta_if,
            "c0_accept_half_angle": theta_c0, "accepted_fraction": frac, "accepted_sr": sr * frac,
            "if_spot_shift": np.hypot(g("IF_ALIGN_DX") + M_SC * g("PLASMA_DX"),
                                      g("IF_ALIGN_DZ") + M_SC * g("PLASMA_DZ"))}


def optical_path(draws, nom, only=None):
    n = len(next(iter(draws.values())))
    off = {k: v - nom[k] for k, v in draws.items()}
    out = illuminator_offsets(off, n)
    out.update(collector_offsets(off, n))
    return out


# ----------------------------------------------------------------------------- model fidelity
_BOXES = None


def _boxes():
    global _BOXES
    if _BOXES is None:
        with open(os.path.join(HERE, "fidelity_boxes.csv"), encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        for b in rows:
            for k in ("x0", "x1", "y0", "y1", "z0", "z1", "lx0", "lx1", "ly0", "ly1", "lz0", "lz1"):
                b[k] = float(b[k])
            b["cx"], b["hx"] = 0.5 * (b["x0"] + b["x1"]), 0.5 * (b["x1"] - b["x0"])
            b["cy"], b["hy"] = 0.5 * (b["y0"] + b["y1"]), 0.5 * (b["y1"] - b["y0"])
            b["cz"], b["hz"] = 0.5 * (b["z0"] + b["z1"]), 0.5 * (b["z1"] - b["z0"])
            b["group"] = b["subsystem"] if b["subsystem"] in GROUP_SUBSYSTEMS else None
        _BOXES = rows
    return _BOXES


def _box(name):
    return next(b for b in _boxes() if b["object"] == name)


def _pob_roc(name):
    """radius of curvature used for a projection mirror in part_pob.py"""
    with open(os.path.join(MODEL_DIR, "part_pob.py"), encoding="utf-8") as f:
        m = re.search(r'\("%s", "M\d", P\.M\d, ([-+0-9.eE]+),' % name, f.read())
    return float(m.group(1))


def fidelity(draws, nom, only=None):
    """Every register object gets a size factor (about 1) per axis and a position offset per
    axis: draws["<object>_sx"] ... draws["<object>_pz"]."""
    n = len(next(iter(draws.values())))
    out = {}
    boxes = _boxes()
    if only is None or any(k.startswith(("machine_extent", "ext:")) for k in only):
        mn = [np.full(n, np.inf)] * 3
        mx = [np.full(n, -np.inf)] * 3
        sub = {}
        for b in boxes:
            o = b["object"]
            sx, sy, sz = draws[o + "_sx"], draws[o + "_sy"], draws[o + "_sz"]
            px, py, pz = draws[o + "_px"], draws[o + "_py"], draws[o + "_pz"]
            if o in FOLLOWS:
                pz = pz + draws[FOLLOWS[o] + "_pz"]
            if b["group"]:
                g = "GRP_%s_" % b["group"]
                sx, sy, sz = sx * draws[g + "sx"], sy * draws[g + "sy"], sz * draws[g + "sz"]
                px, py, pz = px + draws[g + "px"], py + draws[g + "py"], pz + draws[g + "pz"]
            lo = (b["cx"] - b["hx"] * sx + px, b["cy"] - b["hy"] * sy + py, b["cz"] - b["hz"] * sz + pz)
            hi = (b["cx"] + b["hx"] * sx + px, b["cy"] + b["hy"] * sy + py, b["cz"] + b["hz"] * sz + pz)
            if b["subsystem"] not in EXCLUDE_MACHINE:
                for a in range(3):
                    mn[a] = np.minimum(mn[a], lo[a])
                    mx[a] = np.maximum(mx[a], hi[a])
            s = sub.setdefault(b["subsystem"], [[np.full(n, np.inf)] * 3, [np.full(n, -np.inf)] * 3])
            for a in range(3):
                s[0][a] = np.minimum(s[0][a], lo[a])
                s[1][a] = np.maximum(s[1][a], hi[a])
        for a, ax in enumerate("xyz"):
            out["machine_extent_" + ax] = mx[a] - mn[a]
        for name, s in sub.items():
            for a, ax in enumerate("xyz"):
                out["ext:%s:%s" % (name, ax)] = s[1][a] - s[0][a]
    if only is None or any(k in only for k in LAYOUT_KEYS):
        off = {}
        for i, m in enumerate(ILS):
            o = IL_OBJECT[m]
            off["dx_" + m] = draws[o + "_px"]
            off["dz_" + m] = draws[o + "_pz"]
            off["dr_" + m] = P.IL_RADII[i] * (draws[o + "_sz"] - 1.0)
        rx, rz = draws["RS_Reticle_px"], draws["RS_Reticle_pz"]
        off["RETICLE_DX"] = rx * math.cos(RET_TILT) - rz * math.sin(RET_TILT)
        off["RETICLE_DZ"] = rx * math.sin(RET_TILT) + rz * math.cos(RET_TILT)
        il = illuminator_offsets(off, n)
        for k in LAYOUT_KEYS:
            out[k] = il[k]
    if only is None or any(k in only for k in REF_KEYS):
        # vertex to vertex along the optical axis, the definition the Zeiss patent gives for its distances
        out["mask_to_m1_distance"] = P.Z_MASK - (P.M1[1] + draws["POB_M1_pz"])
        out["m1_m2_distance"] = (P.M2[1] + draws["POB_M2_pz"]) - (P.M1[1] + draws["POB_M1_pz"])
        rb = _box("RS_Reticle")
        out["reticle_size_x"] = (rb["lx1"] - rb["lx0"]) * draws["RS_Reticle_sx"]
        wb = _box("WS_Exposure_Wafer")
        out["wafer_diameter"] = (wb["lx1"] - wb["lx0"]) * draws["WS_Exposure_Wafer_sx"]
        out["m1_roc"] = np.full(n, _pob_roc("POB_M1"))
        out["m2_roc"] = np.full(n, _pob_roc("POB_M2"))
        col = collector_offsets({"COL_R": P.COL_R * (draws["SV_Collector_Mirror_sy"] - 1.0)}, n)
        out["collector_sr"] = col["collector_sr"]
        out["accepted_sr"] = col["accepted_sr"]
    return out
