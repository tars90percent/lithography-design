"""Support systems inside the enclosure: electronics racks, cooling unit, gas
cabinet, roughing pump, cable tray and the pipework that ties them to the
vacuum modules.

None of this is machine specific.  A real scanner needs all of these
functions, but their number, size and position are not published, so every
object here is tagged speculative."""
import bmesh

from euvds.model import euvlib as L
from euvds.model import params as P

SUB = "Support systems"
B_EST = "my estimate - no published dimension"
B_GEN = "generic clean-room equipment - not machine specific"
XM = P.collector_x(P.COL_R) - 0.03          # where the collector cooling lines end


def _rack(tag, x, y, M, S):
    bm = bmesh.new()
    L.bm_add_box(bm, (0.58, 0.60, 1.92), (x, y, 1.04), None, 0.008, 0)
    L.bm_add_box(bm, (0.58, 0.60, 0.08), (x, y, 0.04), None, 0.0, 1)
    L.bm_add_box(bm, (0.50, 0.012, 1.76), (x, y - 0.306, 1.04), None, 0.0, 1)
    for k in range(10):
        L.bm_add_box(bm, (0.06, 0.008, 0.014), (x - 0.17, y - 0.314, 1.80 - 0.06 * k), None, 0.0,
                     3 if k in (3, 7) else 2)
    L.bm_add_box(bm, (0.20, 0.008, 0.12), (x + 0.10, y - 0.314, 1.50), None, 0.0, 4)
    o = L._new_obj(bm, f"SUP_ControlRack_{tag}", [M["rack"], M["rack_dark"], M["led_green"], M["led_amber"],
                                                  M["screen"]], S)
    L.meta(o, SUB, "speculative", "Control and power electronics are needed, but the number of racks, their size "
           "and their place are invented.", B_GEN, f"Electronics rack {tag} with status LEDs and a display")
    return o


def build(C, M):
    S = C["support"]

    # ------------------------------------------------------------ electronics racks (back wall, right)
    for tag, x in (("A", 1.50), ("B", 2.12)):
        _rack(tag, x, 1.52, M, S)

    # ------------------------------------------------------------ cooling unit (chiller)
    cx, cy = -4.30, 1.50
    bm = bmesh.new()
    L.bm_add_box(bm, (1.00, 0.70, 1.72), (cx, cy, 0.94), None, 0.01, 0)
    L.bm_add_box(bm, (1.00, 0.70, 0.08), (cx, cy, 0.04), None, 0.0, 1)
    L.bm_add_box(bm, (0.70, 0.012, 0.70), (cx - 0.05, cy - 0.356, 1.25), None, 0.0, 1)
    for k in range(7):
        L.bm_add_box(bm, (0.66, 0.010, 0.02), (cx - 0.05, cy - 0.362, 0.97 + 0.09 * k), None, 0.0, 0)
    L.bm_add_box(bm, (0.20, 0.010, 0.14), (cx + 0.33, cy - 0.356, 1.50), None, 0.0, 2)
    L.bm_add_cyl(bm, (cx - 0.20, cy, 1.80), (cx - 0.20, cy, 1.86), 0.22, 32, None, True, 1)
    o = L._new_obj(bm, "SUP_CoolingUnit", [M["panel_grey"], M["rack_dark"], M["screen"]], S)
    L.meta(o, SUB, "speculative", "Mirror and collector cooling is needed (the collector is water cooled, the "
           "projection mirrors are temperature controlled); the unit itself is generic.", B_GEN,
           "Cooling unit (chiller) with grille, display and fan")

    # pipes to the collector cooling lines
    o = L.tube("SUP_Cooling_Supply_Collector", [(-4.05, 1.15, 1.38), (-4.05, 0.70, 1.38), (XM - 0.01, 0.70, 1.38),
                                                (XM - 0.01, 0.62, 1.38)], 0.012, M["water_blue"], S, fillet=0.05)
    L.meta(o, SUB, "speculative", "Pipe routing is invented.", B_EST, "Cooling water supply pipe to the collector")
    o = L.tube("SUP_Cooling_Return_Collector", [(-3.90, 1.15, 1.38), (-3.90, 0.76, 1.38), (XM + 0.01, 0.76, 1.38),
                                                (XM + 0.01, 0.62, 1.38)], 0.012, M["water_red"], S, fillet=0.05)
    L.meta(o, SUB, "speculative", "Pipe routing is invented.", B_EST, "Cooling water return pipe from the collector")

    # pipes to the projection optics box
    o = L.tube("SUP_Cooling_Supply_POB", [(-4.15, 1.50, 1.80), (-4.15, 1.50, 3.10), (-0.10, 1.50, 3.10),
                                          (-0.10, 0.60, 3.10), (-0.10, 0.60, 2.66), (-0.10, 0.36, 2.66),
                                          (-0.10, 0.36, 2.60)], 0.014, M["water_blue"], S, fillet=0.06)
    L.meta(o, SUB, "speculative", "Projection mirrors are temperature controlled in a real scanner; this pipe run "
           "is invented.", B_EST, "Cooling water supply pipe to the projection optics box")
    o = L.tube("SUP_Cooling_Return_POB", [(-4.05, 1.58, 1.80), (-4.05, 1.58, 3.02), (-0.02, 1.58, 3.02),
                                          (-0.02, 0.68, 3.02), (-0.02, 0.68, 2.66), (-0.02, 0.40, 2.66),
                                          (-0.02, 0.40, 2.60)], 0.014, M["water_red"], S, fillet=0.06)
    L.meta(o, SUB, "speculative", "See SUP_Cooling_Supply_POB.", B_EST,
           "Cooling water return pipe from the projection optics box")

    # ------------------------------------------------------------ gas cabinet (hydrogen for the source)
    gx, gy = -3.30, 1.55
    bm = bmesh.new()
    L.bm_add_box(bm, (0.80, 0.50, 1.52), (gx, gy, 0.84), None, 0.01, 0)
    L.bm_add_box(bm, (0.80, 0.50, 0.08), (gx, gy, 0.04), None, 0.0, 1)
    L.bm_add_box(bm, (0.30, 0.012, 0.50), (gx - 0.18, gy - 0.256, 1.15), None, 0.0, 1)
    L.bm_add_box(bm, (0.16, 0.008, 0.16), (gx + 0.22, gy - 0.254, 1.30), None, 0.0, 2)
    L.bm_add_box(bm, (0.03, 0.02, 0.14), (gx + 0.30, gy - 0.26, 0.95), None, 0.0, 1)
    o = L._new_obj(bm, "SUP_GasCabinet", [M["rack"], M["rack_dark"], M["warning"]], S)
    L.meta(o, SUB, "speculative", "Hydrogen buffer gas is supplied to the source; a gas cabinet is a guess.", B_GEN,
           "Gas cabinet with warning sign")
    o = L.tube("SUP_Hydrogen_Line", [(XM + 0.05, 1.30, 1.28), (XM + 0.05, 0.75, 1.28)], 0.008, M["h2"], S)
    L.meta(o, SUB, "speculative", "Line routing is invented.", B_EST, "Hydrogen line from the cabinet to the source")

    # ------------------------------------------------------------ roughing pump and foreline manifold
    bm = bmesh.new()
    L.bm_add_box(bm, (0.50, 0.36, 0.40), (-2.95, 1.05, 0.24), None, 0.01, 0)
    L.bm_add_box(bm, (0.54, 0.40, 0.04), (-2.95, 1.05, 0.02), None, 0.0, 1)
    L.bm_add_cyl(bm, (-2.95, 1.05, 0.44), (-2.95, 1.05, 0.52), 0.07, 24, None, True, 1)
    L.bm_add_box(bm, (0.16, 0.01, 0.10), (-2.95, 0.865, 0.30), None, 0.0, 1)
    o = L._new_obj(bm, "SUP_RoughingPump", [M["rack"], M["rack_dark"]], S)
    L.meta(o, SUB, "speculative", "Turbomolecular pumps need a backing pump; this dry pump is generic.", B_GEN,
           "Roughing (backing) pump")
    o = L.tube("SUP_Foreline_Manifold", [(-3.15, 0.82, 0.62), (-2.72, 0.82, 0.62)], 0.025, M["steel_brushed"], S)
    L.meta(o, SUB, "speculative", "Foreline manifold is invented.", B_EST, "Foreline manifold of the source pumps")
    o = L.tube("SUP_Foreline_Drop", [(-2.95, 0.82, 0.62), (-2.95, 0.82, 0.30), (-2.95, 0.87, 0.30)], 0.025,
               M["steel_brushed"], S, fillet=0.05)
    L.meta(o, SUB, "speculative", "Foreline drop is invented.", B_EST, "Foreline from the manifold to the roughing pump")

    # ------------------------------------------------------------ cable tray along the back wall
    bm = bmesh.new()
    L.bm_add_box(bm, (7.40, 0.16, 0.012), (-1.20, 1.86, 3.60), None, 0.0, 0)
    for sy in (-0.08, 0.08):
        L.bm_add_box(bm, (7.40, 0.012, 0.06), (-1.20, 1.86 + sy, 3.63), None, 0.0, 0)
    for x in (-4.80, -3.20, -1.60, 0.0, 1.60, 2.40):
        L.bm_add_box(bm, (0.04, 0.04, 0.87), (x, 1.92, 4.055), None, 0.0, 0)
    o = L._new_obj(bm, "SUP_CableTray", M["alu"], S)
    L.meta(o, SUB, "speculative", "Cable trays are standard; this one is invented.", B_GEN, "Cable tray with hangers")
    for k, (dy, m) in enumerate(((-0.05, "cable"), (0.0, "cable_orange"), (0.05, "cable"))):
        o = L.tube(f"SUP_CableRun_{k + 1}", [(-4.85, 1.86 + dy, 3.625), (2.45, 1.86 + dy, 3.625)], 0.018, M[m], S)
        L.meta(o, SUB, "speculative", "Cable runs are invented.", B_GEN, "Cable run in the tray")
    for tag, x in (("A", 1.50), ("B", 2.12)):
        o = L.tube(f"SUP_CableDrop_Rack{tag}", [(x, 1.86, 3.60), (x, 1.86, 3.40), (x, 1.60, 3.20), (x, 1.60, 2.00)],
                   0.02, M["cable"], S, fillet=0.08)
        L.meta(o, SUB, "speculative", "Cable drops are invented.", B_GEN, f"Cable drop to rack {tag}")
    o = L.tube("SUP_CableDrop_Source", [(-3.95, 1.86, 3.60), (-3.95, 1.86, 3.40), (-3.95, 0.62, 3.40),
                                        (-3.95, 0.62, 1.45), (-3.95, 0.59, 1.45)], 0.02, M["cable"], S, fillet=0.08)
    L.meta(o, SUB, "speculative", "Cable drop is invented.", B_GEN, "Cable drop to the source control box")
