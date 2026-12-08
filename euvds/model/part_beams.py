"""Light paths drawn as thin rays: EUV beam (source cone, illuminator, projection
optics) and the CO2 drive-laser beam.  Both wavelengths are invisible; the
colours are a visualization convention and the rays are drawn far thicker than
the real beams (see MODEL_NOTES.md)."""
import bmesh
from mathutils import Vector

from euvds.model import euvlib as L
from euvds.model import params as P

SUB = "Optical path"
B_ASML = "ASML EUV lithography systems page (how EUV works)"
B_TRUMPF = "TRUMPF EUV drive laser page"
B_EST = "my estimate - no published dimension"
COL_NOTE = ("13.5 nm light is invisible; the violet colour is a visualization convention and the ray is drawn "
            "with a 12 mm radius (the real beam is a cone of rays).")


def build(C, M):
    O = C["beams"]
    path = P.optical_path()
    pts = [(p[1][0], 0.0, p[1][1]) for p in path]
    names = [p[0] for p in path]
    k = names.index("MASK")

    def ray(name, a, b, mat):
        bm = bmesh.new()
        L.bm_add_cyl(bm, pts[a], pts[b], P.BEAM_R, 12)
        return L._new_obj(bm, name, mat, O)

    for i in range(k):
        o = ray(f"EUV_Ray_{names[i]}_{names[i + 1]}", i, i + 1, M["euv_ray"])
        L.meta(o, SUB, "low" if i else "medium",
               "Illuminator beam path: the sequence IF -> condenser -> field facet mirror -> pupil facet mirror "
               "-> relay mirrors -> reticle is documented, but this planar layout is my own schematic.  " + COL_NOTE,
               B_ASML, f"EUV chief ray, {names[i]} to {names[i + 1]}")
    for i in range(k, len(path) - 1):
        o = ray(f"EUV_Ray_{names[i]}_{names[i + 1]}", i, i + 1, M["euv_ray"])
        L.meta(o, SUB, "low",
               "Projection beam path: six reflective mirrors with 4:1 reduction are documented, but the mirror "
               "positions are my schematic.  " + COL_NOTE, B_ASML,
               f"EUV chief ray, {names[i]} to {names[i + 1]}")

    # light collected by the collector and focused on the intermediate focus
    x_rim = P.collector_x(P.COL_R)
    o = L.cone_light("EUV_Source_Cone_ToIF", (x_rim, 0, P.SRC_Z), (P.X_IF, 0, P.SRC_Z), P.COL_R, 0.004,
                     M["euv_cone"], O, segs=48)
    L.meta(o, SUB, "medium",
           "The collector focuses the plasma light on the intermediate focus; the cone drawn here follows the "
           "collector rim.  " + COL_NOTE, B_ASML, "EUV light cone from the collector rim to the intermediate focus")
    o = L.cone_light("EUV_Source_Cone_FromPlasma", (P.X_PLASMA, 0, P.SRC_Z), (x_rim, 0, P.SRC_Z), 0.004, P.COL_R,
                     M["euv_cone"], O, segs=48)
    L.meta(o, SUB, "medium", "Light emitted by the plasma towards the collector.  " + COL_NOTE, B_ASML,
           "EUV light cone from the plasma to the collector rim")

    # CO2 drive laser: sub-fab -> periscope -> turning mirror -> collector hole -> plasma
    zl = -1.60
    way = [(-6.22, 0, zl), (-4.45, 0, zl), (-4.45, 0, P.SRC_Z), (P.X_PLASMA, 0, P.SRC_Z)]
    bm = bmesh.new()
    for a, b in zip(way[:-1], way[1:]):
        L.bm_add_cyl(bm, a, b, P.BEAM_R, 12)
    o = L._new_obj(bm, "CO2_DriveLaser_Beam", M["co2_ray"], O)
    L.meta(o, SUB, "medium",
           "The CO2 drive laser beam (10.6 um, invisible; drawn red) runs from the sub-fab through the periscope "
           "and the hole in the collector to the tin plasma.  Two pulses (pre-pulse and main pulse) are used; "
           "they are drawn as one continuous beam.", B_TRUMPF + "; US CBP ruling NY N350440",
           "CO2 drive-laser beam (pre-pulse and main pulse drawn as one ray)")
