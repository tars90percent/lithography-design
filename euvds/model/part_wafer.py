"""Wafer stage: vacuum chamber with two independent stages (exposure and
metrology position), chucks, wafers, interferometers and a pump."""
import bmesh

from euvds.model import euvlib as L
from euvds.model import params as P

SUB = "Wafer stage"
B_ASML = "ASML EUV lithography systems page (how EUV works)"
B_TWIN = "descriptions of the TWINSCAN architecture (two independent 6-DOF wafer stages, base frame, metrology frame)"
B_EST = "my estimate - no published dimension"
B_NXE = "ASML TWINSCAN NXE:3400B product page (wafer alignment at the measurement position, level sensor)"


def _stage(tag, xc, yc, M, coll, with_wafer=True):
    bm = bmesh.new()
    for sx in (-0.27, 0.27):
        L.bm_add_box(bm, (0.04, 1.40, 0.03), (xc + sx, -0.05, 0.865))
    o = L._new_obj(bm, f"WS_{tag}_Rails", M["steel_dark"], coll)
    L.meta(o, SUB, "speculative", "Long-stroke guide rails are generic.", B_EST, f"Guide rails of the {tag} wafer stage")
    o = L.box(f"WS_{tag}_BalanceMass", (0.50, 0.50, 0.03), (xc, yc, 0.865), M["steel_dark"], coll)
    L.meta(o, SUB, "low", "Counterweights / balance masses are part of the TWINSCAN architecture; this thin plate "
           "under the carrier is a stand-in.", B_TWIN, f"Balance mass of the {tag} wafer stage")
    o = L.box(f"WS_{tag}_LongStrokeCarrier", (0.56, 0.56, 0.10), (xc, yc, 0.93), M["alu"], coll, bevel=0.005)
    L.meta(o, SUB, "medium", "The long-stroke carrier moves the stage over the base frame; the shape is generic.",
           B_TWIN, f"Long-stroke carrier of the {tag} wafer stage")
    o = L.box(f"WS_{tag}_ShortStroke", (0.46, 0.46, 0.03), (xc, yc, 0.995), M["alu"], coll, bevel=0.003)
    L.meta(o, SUB, "medium", "A short-stroke 6-DOF stage on top of the long-stroke stage is the usual design; "
           "the shape is generic.", B_TWIN, f"Short-stroke stage of the {tag} wafer stage")
    o = L.box(f"WS_{tag}_MirrorBlock", (0.40, 0.40, 0.10), (xc, yc, 1.06), M["zerodur"], coll, bevel=0.004)
    L.meta(o, SUB, "low", "A Zerodur mirror block with interferometer mirrors is typical for ASML stages; "
           "the shape is generic.", B_TWIN, f"Mirror block of the {tag} wafer stage")
    o = L.box(f"WS_{tag}_ChuckBody", (0.34, 0.34, 0.06), (xc, yc, 1.14), M["alu"], coll, bevel=0.004)
    L.meta(o, SUB, "medium", "Wafer chucks are electrostatic; the shape is generic.", B_ASML,
           f"Electrostatic chuck body of the {tag} wafer stage")
    o = L.cyl(f"WS_{tag}_Chuck", 0.15, 0.029, (xc, yc, 1.1845), M["alu"], coll, segs=48)
    L.meta(o, SUB, "medium", "Chuck top for a 300 mm wafer; the diameter is the wafer size.", B_ASML,
           f"Wafer chuck of the {tag} wafer stage")
    if with_wafer:
        o = L.cyl(f"WS_{tag}_Wafer", 0.15, 0.001, (xc, yc, 1.1995), M["silicon"], coll, segs=48)
        L.meta(o, SUB, "high", "300 mm silicon wafer; its top surface is the wafer plane z = 1.20 m.", B_ASML,
               f"300 mm wafer on the {tag} stage")


def build(C, M):
    Wc = C["wafer"]
    x0, x1, y0, y1, z0, z1 = P.WS_CHAMBER
    body, front = L.shell_box("WS_Chamber", x0, x1, y0, y1, z0, z1, 0.02, M["steel_vac"], Wc, front_coll=C["front"],
                              top_hole=(-0.37, 0.37, -0.37, 0.37))
    L.meta(body, SUB, "medium",
           "A vacuum chamber that holds the two wafer stages under the POB is documented; its 2.5 x 1.6 m "
           "footprint and the square opening under the POB are my construction.", B_ASML,
           "Wafer stage vacuum chamber (rear part; the front wall is a separate object)")
    L.meta(front, SUB, "medium", "Front wall of the wafer stage chamber; hidden in cut-away views.", B_EST,
           "Front wall of the wafer stage chamber")
    o = L.box("WS_StageBasePlate", (2.40, 1.50, 0.05), (0.50, -0.05, 0.825), M["steel_dark"], Wc)
    L.meta(o, SUB, "low", "The base frame carries the wafer-stage actuators; this plate is a simplification.",
           B_TWIN, "Base plate under the wafer stages")
    _stage("Exposure", P.EXPOSE_POS[0], P.EXPOSE_POS[1], M, Wc)
    _stage("Measure", P.MEASURE_POS[0], P.MEASURE_POS[1], M, Wc)
    for k, x in enumerate((P.EXPOSE_POS[0], P.MEASURE_POS[0])):
        o = L.box(f"WS_Interferometer_{k + 1}", (0.10, 0.08, 0.08), (x, y1 - 0.06, 1.08), M["rack_dark"], Wc, bevel=0.004)
        L.meta(o, SUB, "speculative", "Laser interferometers measure the stage position; these boxes are invented.",
               B_EST, "Interferometer block on the chamber wall")
    # alignment and level sensors at the measurement position (documented function, invented shape)
    xm = P.MEASURE_POS[0]
    for nm, y, z, sz, desc in (("WS_AlignmentSensor", 0.30, 1.52, (0.16, 0.12, 0.10), "Wafer alignment sensor"),
                               ("WS_LevelSensor", -0.25, 1.50, (0.12, 0.10, 0.08), "Level sensor")):
        o = L.box(nm, sz, (xm, y, z), M["rack_dark"], Wc, bevel=0.004)
        L.meta(o, SUB, "low", "Wafer alignment at the measurement position and a level sensor are documented; "
               "the shape and the place of this box are invented, and it would need a port in the chamber roof.",
               B_NXE, desc + " above the measurement position")
    bm = bmesh.new()
    for y in (0.30, -0.25):
        L.bm_add_cyl(bm, (xm, y, 1.56), (xm, y, 1.70), 0.02, 12)
    L.bm_add_box(bm, (0.10, 0.80, 0.05), (xm, 0.30, 1.72))
    L.bm_add_box(bm, (0.26, 0.06, 0.06), (0.95, 0.76, 1.72))
    o = L._new_obj(bm, "WS_SensorBracket", M["steel_dark"], Wc)
    L.meta(o, SUB, "speculative", "Bracket to the metrology frame is invented.", B_EST,
           "Bracket that carries the alignment and level sensors")
    bm = bmesh.new()
    L.bm_add_cyl(bm, (1.45, y1, 1.05), (1.45, y1 + 0.18, 1.05), 0.09, 24)
    L.bm_add_cyl(bm, (1.45, y1 + 0.18, 1.05), (1.45, y1 + 0.24, 1.05), 0.05, 16)
    o = L._new_obj(bm, "WS_TurboPump", M["steel_brushed"], Wc)
    L.meta(o, SUB, "speculative", "A pump on the wafer chamber is plausible; size and place are invented.",
           B_EST, "Turbomolecular pump on the wafer stage chamber")
