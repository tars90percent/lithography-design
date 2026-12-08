"""Projection optics box (POB): vacuum body, neck, the six projection mirrors,
their mounts, the mirror block and a few sensors."""
import math

import bmesh
from mathutils import Vector

from euvds.model import euvlib as L
from euvds.model import params as P

SUB = "Projection optics box"
B_ASML = "ASML EUV lithography systems page (how EUV works)"
B_PAT = "Zeiss patent US 7,973,908 B2 (six-mirror EUV projection system), Table 4 (embodiment 2)"
B_SEC = "secondary descriptions of EUV scanners (six projection mirrors, mirror block, metrology frame)"
B_EST = "my estimate - no published dimension"


def _n3(name):
    nx, nz = P.mirror_normal(name)
    return (nx, 0.0, nz)


def _p3(pt, y=0.0):
    return (pt[0], y, pt[1])


def _half(name, a_body, a_port, coll, M):
    """Half (rear or front) of the POB shell: body, neck with the illumination port, top flange."""
    bm = bmesh.new()
    R, Ri = P.POB_R, P.POB_R - 0.015
    rn, rni = P.POB_NECK_R, P.POB_NECK_R - 0.012
    z0, z1 = P.POB_Z0, P.POB_Z1
    nz0, nz1 = P.POB_NECK_Z0, P.POB_NECK_Z1
    p0, p1 = P.POB_NECK_PORT
    prof = [(R, z0), (R, z1), (rn, z1), (rn, p0), (rni, p0), (rni, z1 - 0.015), (Ri, z1 - 0.015), (Ri, z0)]
    L.bm_add_lathe(bm, prof, 64, a_body, True, True, None)
    prof = [(rn, p0), (rn, p1), (rni, p1), (rni, p0)]
    L.bm_add_lathe(bm, prof, 48, a_port, True, True, None)
    prof = [(rn, p1), (rn, nz1), (rni, nz1), (rni, p1)]
    L.bm_add_lathe(bm, prof, 48, a_body, True, True, None)
    prof = [(0.40, P.WS_CHAMBER[5]), (R, P.WS_CHAMBER[5]), (R, z0), (0.40, z0)]
    L.bm_add_lathe(bm, prof, 64, a_body, True, True, None)
    return L._new_obj(bm, name, M["steel_vac"], coll)


def build(C, M):
    B, F = C["pob"], C["front"]
    gap = math.radians(22.0)
    o = _half("POB_Body_RearHalf", (0.0, math.pi), (0.0, math.pi - gap), B, M)
    L.meta(o, SUB, "medium",
           "A projection optics box under high vacuum with six mirrors is documented.  The 1.04 m diameter, the "
           "1.18 m body height and the neck are my estimates; the neck is drawn narrower than the real beam "
           "envelope needs (the real imaging beam is a cone with NA 0.0825 at the reticle, not a thin ray).",
           B_ASML, "Projection optics box vacuum body (rear half, y >= 0)")
    o = _half("POB_Body_FrontHalf", (math.pi, 2 * math.pi), (math.pi + gap, 2 * math.pi), F, M)
    L.meta(o, SUB, "medium", "Front half of the POB body; hidden in cut-away views.", B_ASML,
           "Projection optics box vacuum body (front half)")
    o = L.lathe("POB_TopFlange", [(P.POB_NECK_R - 0.012, P.POB_NECK_Z1), (0.20, P.POB_NECK_Z1),
                                  (0.20, P.RET_CHAMBER[4]), (P.POB_NECK_R - 0.012, P.RET_CHAMBER[4])],
                (0, 0, 0), M["steel_brushed"], B, segs=48)
    L.meta(o, SUB, "low", "Flange between the POB neck and the reticle chamber is a guess.", B_EST,
           "Flange ring between the POB neck and the reticle chamber")

    # ------------------------------------------------------------ mirrors
    specs = [
        ("POB_M1", "M1", P.M1, 1.565, 0.06, "medium",
         "M1 is the large concave mirror 1.37 m below the reticle; the distance and the radius of curvature "
         "(1565 mm) come from Table 4 of the Zeiss patent.  Its diameter (460 mm) is my estimate.",
         "Projection mirror M1 (concave)"),
        ("POB_M2", "M2", P.M2, 15.703, 0.025, "medium",
         "M2 is the small, almost flat mirror 0.842669 m above M1 (vertex to vertex); the distance and "
         "the radius of curvature (15703 mm) come from Table 4 of the Zeiss patent.  Its diameter is my "
         "estimate.",
         "Projection mirror M2 (nearly flat)"),
        ("POB_M3", "M3", P.M3, -0.5, 0.03, "low",
         "M3 (convex): position, diameter and curvature are my schematic values; the patent data for M3 could "
         "not be retrieved.", "Projection mirror M3 (convex)"),
        ("POB_M4", "M4", P.M4, 0.6, 0.04, "low",
         "M4 (concave): position, diameter and curvature are my schematic values.", "Projection mirror M4 (concave)"),
        ("POB_M5", "M5", P.M5, -0.4, 0.03, "low",
         "M5 (convex, lowest mirror): position, diameter and curvature are my schematic values.",
         "Projection mirror M5 (convex)"),
        ("POB_M6", "M6", P.M6, 0.5, 0.05, "low",
         "M6 (concave, last mirror before the wafer): position, diameter and curvature are my schematic values.",
         "Projection mirror M6 (concave)"),
    ]
    for nm, key, pt, roc, th, conf, note, desc in specs:
        o = L.mirror(nm, 2 * P.POB_MIRROR_RADII[int(key[1]) - 1], roc, th, _p3(pt), _n3(key),
                     [M["multilayer"], M["zerodur"]], B, segs=64)
        L.meta(o, SUB, conf, note, B_PAT if key in ("M1", "M2") else B_SEC, desc)

    # ------------------------------------------------------------ mirror block and mounts
    bm = bmesh.new()
    L.bm_add_box(bm, (0.76, 0.06, 1.08), (0.0, 0.29, 2.02))
    o = L._new_obj(bm, "POB_MirrorBlock", M["steel_dark"], B)
    L.meta(o, SUB, "speculative",
           "In a real scanner the mirrors hang on a common mirror block that is part of the metrology frame; "
           "this simple plate behind the mirrors is a stand-in.", B_SEC, "Mirror block (simplified plate)")
    bm = bmesh.new()
    L.bm_add_lathe(bm, [(0.10, 1.90), (0.19, 1.90), (0.19, 1.95), (0.10, 1.95)], 48, None, True, True, None)
    L.bm_add_box(bm, (0.30, 0.22, 0.04), (0.0, 0.16, 1.925))
    for a in (30, 150, 270):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        L.bm_add_cyl(bm, (0.145 * c, 0.145 * s, 1.95), (0.145 * c, 0.145 * s, 1.972), 0.012, 10)
    o = L._new_obj(bm, "POB_M1_Mount", M["steel_dark"], B)
    L.meta(o, SUB, "speculative", "Mount ring and support beam for M1 are invented.", B_EST, "Mount for M1")
    bm = bmesh.new()
    L.bm_add_lathe(bm, [(0.05, 1.80), (0.12, 1.80), (0.12, 1.85), (0.05, 1.85)], 48, None, True, True, None,
                   (0.12, 0, 0))
    L.bm_add_box(bm, (0.12, 0.22, 0.04), (0.12, 0.16, 1.825))
    for a in (30, 150, 270):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        L.bm_add_cyl(bm, (0.12 + 0.085 * c, 0.085 * s, 1.80), (0.12 + 0.085 * c, 0.085 * s, 1.772), 0.010, 10)
    o = L._new_obj(bm, "POB_M6_Mount", M["steel_dark"], B)
    L.meta(o, SUB, "speculative", "Mount ring and support beam for M6 are invented.", B_EST, "Mount for M6")
    bm = bmesh.new()
    zm = P.M2[1]              # the mount follows the mirror: plate 35 mm, arm 40 mm above the vertex
    L.bm_add_box(bm, (0.10, 0.10, 0.012), (P.M2[0], 0.0, zm + 0.035))
    L.bm_add_cyl(bm, (P.M2[0], 0.0, zm + 0.040), (P.M2[0], P.POB_NECK_R - 0.014, zm + 0.040), 0.015, 12)
    o = L._new_obj(bm, "POB_M2_Mount", M["steel_dark"], B)
    L.meta(o, SUB, "speculative", "Mount for M2 is invented.", B_EST, "Mount for M2")
    bm = bmesh.new()
    L.bm_add_cyl(bm, (0.15, 0.0, 2.105), (0.15, 0.26, 2.105), 0.02, 12)
    L.bm_add_box(bm, (0.07, 0.07, 0.02), (0.15, 0.0, 2.112))
    o = L._new_obj(bm, "POB_M3_Mount", M["steel_dark"], B)
    L.meta(o, SUB, "speculative", "Mount for M3 is invented.", B_EST, "Mount for M3")
    bm = bmesh.new()
    L.bm_add_cyl(bm, (0.415, 0.0, 2.52), (0.415, 0.0, P.POB_Z1 - 0.015), 0.02, 12)
    L.bm_add_box(bm, (0.08, 0.08, 0.02), (0.415, 0.0, 2.525))
    o = L._new_obj(bm, "POB_M4_Mount", M["steel_dark"], B)
    L.meta(o, SUB, "speculative", "Mount for M4 is invented.", B_EST, "Mount for M4")
    bm = bmesh.new()
    L.bm_add_cyl(bm, (0.30, 0.0, 1.385), (0.30, 0.26, 1.385), 0.012, 12)
    L.bm_add_box(bm, (0.05, 0.05, 0.012), (0.30, 0.0, 1.39))
    o = L._new_obj(bm, "POB_M5_Mount", M["steel_dark"], B)
    L.meta(o, SUB, "speculative", "Mount for M5 is invented.", B_EST, "Mount for M5")

    # ------------------------------------------------------------ sensors
    for k, (x, z) in enumerate(((-0.25, 2.30), (0.20, 1.60), (-0.10, 2.50))):
        o = L.box(f"POB_Sensor_{k + 1}", (0.08, 0.05, 0.06), (x, 0.235, z), M["rack_dark"], B, bevel=0.004)
        L.meta(o, SUB, "speculative", "Alignment and level sensors exist in a real POB; these boxes are invented.",
               B_EST, "Sensor box on the mirror block")
