"""Frames: base frame, three pneumatic isolators and the metrology frame that
carries the projection optics box and the reticle stage."""
import bmesh

from euvds.model import euvlib as L
from euvds.model import params as P

SUB = "Frames"
B_TWIN = "descriptions of the TWINSCAN architecture (metrology frame carries the projection lens and the " \
         "measurement systems, base frame carries the wafer-stage actuators, three actively controlled " \
         "pneumatic isolators)"
B_EST = "my estimate - no published dimension"


def build(C, M):
    Fr = C["frames"]
    o = L.box("FR_BaseFrame", (2.64, 1.74, 0.53), (0.50, -0.05, 0.515), M["steel_dark"], Fr, bevel=0.01)
    L.meta(o, SUB, "medium", "The base frame carries the wafer-stage actuators; it is drawn as a solid block "
           "under the wafer chamber, its size is an estimate.", B_TWIN, "Base frame")
    bm = bmesh.new()
    for (x, y) in ((-0.62, -0.72), (1.62, -0.72), (0.50, 0.62)):
        L.bm_add_cyl(bm, (x, y, 0.0), (x, y, 0.25), 0.14, 32)
    o = L._new_obj(bm, "FR_PneumaticIsolators", M["steel_brushed"], Fr)
    L.meta(o, SUB, "medium", "Three actively controlled pneumatic isolators are documented; their size and "
           "positions are guesses.", B_TWIN, "Pneumatic isolators (three)")
    bm = bmesh.new()
    for x in (-0.66, 0.76):
        L.bm_add_box(bm, (0.20, 0.20, 3.25), (x, 0.86, 2.405))
    for z in (1.60, 2.50):
        L.bm_add_box(bm, (1.62, 0.16, 0.16), (0.05, 0.86, z))
    L.bm_add_box(bm, (1.62, 0.20, 0.14), (0.05, 0.86, 3.98))
    L.bm_add_box(bm, (1.80, 0.30, 0.06), (0.05, 0.86, 0.75))
    o = L._new_obj(bm, "FR_MetrologyFrame", M["steel_dark"], Fr)
    L.meta(o, SUB, "low", "The metrology frame carries the projection optics box, the reticle stage and the "
           "measurement systems.  In a real scanner it is a massive frame around these modules; here it is a "
           "simplified portal behind them.", B_TWIN, "Metrology frame (simplified portal frame)")
    bm = bmesh.new()
    for z in (1.70, 2.30):
        L.bm_add_cyl(bm, (-0.66, 0.76, z), (-0.42, 0.31, z), 0.04, 12)
        L.bm_add_cyl(bm, (0.76, 0.76, z), (0.42, 0.31, z), 0.04, 12)
    for x in (-0.66, 0.76):
        L.bm_add_box(bm, (0.12, 0.06, 0.12), (x, 0.75, 3.60))
    o = L._new_obj(bm, "FR_MetrologyFrame_Brackets", M["steel_dark"], Fr)
    L.meta(o, SUB, "speculative", "Struts to the POB and brackets to the reticle chamber are invented.", B_EST,
           "Brackets of the metrology frame")
    o = L.tube("FR_CableBundle", [(1.82, 0.30, 0.50), (2.05, 0.30, 0.50), (2.05, 0.30, 0.03)], 0.03, M["cable"], Fr,
               fillet=0.08)
    L.meta(o, SUB, "speculative", "Cable routing is invented.", B_EST, "Cable bundle from the base frame to the floor")
