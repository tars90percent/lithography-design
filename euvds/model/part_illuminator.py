"""Illuminator: vacuum vessel, condenser mirror, field and pupil facet mirrors,
three relay mirrors, mirror mounts, beam ducts and the support frame."""
import math

import bmesh
from mathutils import Vector

from euvds.model import euvlib as L
from euvds.model import params as P

SUB = "Illuminator"
B_ASML = "ASML EUV lithography systems page (how EUV works)"
B_SEC = "secondary descriptions of EUV illuminators (condenser, field facet mirror, pupil facet mirror, relay mirrors)"
B_EST = "my estimate - no published dimension"


def _n3(name):
    nx, nz = P.mirror_normal(name)
    return (nx, 0.0, nz)


def _p3(pt, y=0.0):
    return (pt[0], y, pt[1])


def _mount(name, pt, normal, r, thick, M, coll, y_back, conf, note, desc):
    """Backing plate, post to the rear wall and an actuator block for one mirror."""
    p = Vector(_p3(pt))
    n = Vector(normal)
    back = p - n * (thick + 0.012)
    bm = bmesh.new()
    L.bm_add_box(bm, (1.5 * r, 1.5 * r, 0.024), back - n * 0.012, L.frame_from_normal(n))
    end = Vector((back.x, y_back - 0.012, back.z))
    L.bm_add_cyl(bm, back - n * 0.02, end, max(0.016, 0.11 * r), 12)
    L.bm_add_box(bm, (0.09, 0.05, 0.09), (back.x, y_back - 0.025, back.z))
    o = L._new_obj(bm, name, M["steel_dark"], coll)
    L.meta(o, SUB, conf, note, B_EST, desc)
    return o


def build(C, M):
    I, F = C["illum"], C["front"]
    y0, y1 = P.ILL_Y
    t = 0.02
    yb = y1 - t

    # ------------------------------------------------------------ vessel
    xL, zB = P.ILL_VESSEL[0]
    xR1, zS = P.ILL_VESSEL[2]
    xR2, zT = P.ILL_VESSEL[4]
    e0, e1 = P.ILL_EXIT_PORT
    i0, i1 = P.ILL_IF_PORT
    outline = [(xL, zB), (xR1, zB), (xR1, zS), (xR2, zS), (xR2, e0), (xR2, e1), (xR2, zT), (xL, zT),
               (xL, i1), (xL, i0)]
    body, front = L.shell_prism("IL_Vessel", outline, y0, y1, t, M["steel_vac"], I, front_coll=F, skip=(4, 8))
    L.meta(body, SUB, "low",
           "An illuminator vacuum vessel is documented, but its outline, size and the position of the two beam "
           "ports are my construction.  The step in the lower right corner clears the projection optics box.",
           B_ASML, "Illuminator vacuum vessel (rear part; the front wall is a separate object)")
    L.meta(front, SUB, "low", "Front wall of the illuminator vessel; hidden in cut-away views.", B_EST,
           "Front wall of the illuminator vessel")

    # ------------------------------------------------------------ mirrors
    o = L.mirror("IL_Condenser_C0", 2 * P.IL_RADII[0], 1.2, 0.05, _p3(P.IL1), _n3("IL1"),
                 [M["multilayer"], M["zerodur"]], I, segs=64)
    L.meta(o, SUB, "medium",
           "A condenser mirror that collects the light from the intermediate focus is documented; its size, "
           "curvature and position are schematic.  At 1.05 m from the IF a 400 mm mirror only accepts about "
           "10.8 deg of the 13.9 deg cone that leaves the collector, so the outer part would be vignetted.",
           B_SEC, "Condenser mirror C0 (concave multilayer mirror)")
    o = L.facet_mirror("IL_FieldFacetMirror", 9, 9, 0.032, 0.032, 0.006, _p3(P.IL2), _n3("IL2"),
                       [M["multilayer"], M["zerodur"]], I, thickness=0.04)
    L.meta(o, SUB, "medium",
           "A field facet mirror is documented; the number of facets (here 69), their size and the position are "
           "schematic.  Real field facet mirrors carry hundreds of facets.", B_SEC,
           "Field facet mirror FFM (grid of small mirrors on a backing plate)")
    o = L.facet_mirror("IL_PupilFacetMirror", 8, 8, 0.032, 0.032, 0.006, _p3(P.IL3), _n3("IL3"),
                       [M["multilayer"], M["zerodur"]], I, thickness=0.04)
    L.meta(o, SUB, "medium",
           "A pupil facet mirror is documented; the number of facets (here 52), their size and the position are "
           "schematic.", B_SEC, "Pupil facet mirror PFM (grid of small mirrors on a backing plate)")
    for nm, key, roc, th, note in (
            ("IL_Relay_R1", "IL4", 0.8, 0.03, "Relay mirror R1: existence is documented, position and size are schematic."),
            ("IL_Relay_R2", "IL5", 0.6, 0.025, "Relay mirror R2: existence is documented, position and size are schematic."),
            ("IL_Relay_R3", "IL6", 0.5, 0.02, "Relay mirror R3: existence is documented; it is placed so that the beam "
                                              "reaches the reticle at 12 deg to the POB axis (6 deg to the reticle normal).")):
        o = L.mirror(nm, 2 * P.IL_RADII[int(key[2]) - 1], roc, th, _p3(getattr(P, key)), _n3(key),
                     [M["multilayer"], M["zerodur"]], I, segs=48)
        L.meta(o, SUB, "low", note, B_SEC, nm.replace("IL_Relay_", "Relay mirror R"))

    # ------------------------------------------------------------ mounts
    _mount("IL_Condenser_Mount", P.IL1, _n3("IL1"), P.IL_RADII[0], 0.05, M, I, yb, "speculative",
           "Mount shape is invented.", "Mount for the condenser mirror")
    _mount("IL_FieldFacet_Mount", P.IL2, _n3("IL2"), P.IL_RADII[1], 0.04, M, I, yb, "speculative",
           "Mount shape is invented.", "Mount for the field facet mirror")
    _mount("IL_PupilFacet_Mount", P.IL3, _n3("IL3"), P.IL_RADII[2], 0.04, M, I, yb, "speculative",
           "Mount shape is invented.", "Mount for the pupil facet mirror")
    _mount("IL_Relay_R1_Mount", P.IL4, _n3("IL4"), P.IL_RADII[3], 0.03, M, I, yb, "speculative",
           "Mount shape is invented.", "Mount for relay mirror R1")
    _mount("IL_Relay_R2_Mount", P.IL5, _n3("IL5"), P.IL_RADII[4], 0.025, M, I, yb, "speculative",
           "Mount shape is invented.", "Mount for relay mirror R2")
    _mount("IL_Relay_R3_Mount", P.IL6, _n3("IL6"), P.IL_RADII[5], 0.02, M, I, yb, "speculative",
           "Mount shape is invented.", "Mount for relay mirror R3")

    # ------------------------------------------------------------ beam ducts
    o = L.lathe("IL_IF_Duct", [(0.040, -2.105), (0.052, -2.105), (0.052, -1.975), (0.040, -1.975)],
                (0, 0, P.SRC_Z), M["steel_vac"], I, axis="X", segs=32)
    L.meta(o, SUB, "speculative", "A short duct between the source vessel and the illuminator is a guess.", B_EST,
           "Duct between the intermediate focus and the illuminator vessel")
    a = Vector((-0.190, 0.0, 2.883))
    b = Vector((-0.152, 0.0, 3.061))
    d = b - a
    o = L.lathe("IL_Exit_Duct", [(0.030, 0.0), (0.040, 0.0), (0.040, d.length), (0.030, d.length)], a,
                M["steel_vac"], I, axis=d.normalized(), segs=32)
    L.meta(o, SUB, "speculative",
           "The duct that carries the illumination beam into the POB neck is invented; in a real machine the "
           "illuminator and the POB are separate modules joined by a beam tube with a vacuum valve.",
           B_EST, "Duct that carries the illumination beam from the illuminator into the POB neck")

    # ------------------------------------------------------------ support frame
    bm = bmesh.new()
    L.bm_add_box(bm, (1.20, 0.80, 0.04), (-1.30, 0, 1.60))
    for sx in (-1.86, -0.86):
        for sy in (-0.36, 0.36):
            L.bm_add_box(bm, (0.08, 0.08, 1.52), (sx, sy, 0.82))
    for sy in (-0.36, 0.36):
        L.bm_add_box(bm, (1.00, 0.05, 0.05), (-1.36, sy, 0.45))
        L.bm_add_box(bm, (1.00, 0.05, 0.05), (-1.36, sy, 1.10))
    for sx in (-1.86, -0.86):
        L.bm_add_box(bm, (0.05, 0.72, 0.05), (sx, 0, 0.45))
    o = L._new_obj(bm, "IL_SupportFrame", M["steel_dark"], I)
    L.meta(o, SUB, "low", "A table-style support is a generic guess.", B_EST, "Support frame under the illuminator vessel")

    # ------------------------------------------------------------ viewports and gauge
    for k, (x, y) in enumerate(((-1.55, 0.25), (-1.05, -0.20))):
        bm = bmesh.new()
        L.bm_add_cyl(bm, (x, y, zT - 0.005), (x, y, zT + 0.06), 0.05, 24)
        o = L._new_obj(bm, f"IL_Viewport_{k + 1}", M["steel_brushed"], I)
        L.meta(o, SUB, "speculative", "Viewports are typical; number and place are invented.", B_EST, "Viewport")
        bm = bmesh.new()
        L.bm_add_cyl(bm, (x, y, zT + 0.058), (x, y, zT + 0.064), 0.042, 24)
        o = L._new_obj(bm, f"IL_Viewport_{k + 1}_Glass", M["glass"], I)
        L.meta(o, SUB, "speculative", "See IL_Viewport_1.", B_EST, "Viewport glass")
    o = L.cyl("IL_VacuumGauge", 0.025, 0.10, (-1.78, -0.30, zT + 0.05), M["steel_brushed"], I, segs=16)
    L.meta(o, SUB, "speculative", "Vacuum gauge is generic.", B_EST, "Vacuum gauge")
