"""Reticle stage: vacuum chamber, tilted reticle with chuck, short-stroke and
long-stroke stages, balance mass, stage base, reticle handler and library."""
import math

import bmesh
from mathutils import Matrix, Vector

from euvds.model import euvlib as L
from euvds.model import params as P

SUB = "Reticle stage"
B_ASML = "ASML EUV lithography systems page (how EUV works)"
B_ZEISS = "safeguard.sh explainer citing ZEISS (reticle and stage figures)"
B_CUST = "US CBP ruling NY N336802 (wafer handling module of an EXE:5000; architecture only)"
B_EST = "my estimate - no published dimension"
TILT = math.radians(P.RET_TILT_DEG)
RT = Matrix.Rotation(TILT, 3, "Y")          # local z -> reticle normal, local x -> along the tilted surface
F0 = Vector(P.MASK_FIELD)                    # illuminated field point = centre of the patterned area


def W(lx, ly, lz):
    """local (tilted) coordinates -> world"""
    return F0 + RT @ Vector((lx, ly, lz))


def build(C, M):
    R, F = C["reticle"], C["front"]
    x0, x1, y0, y1, z0, z1 = P.RET_CHAMBER

    # ------------------------------------------------------------ vacuum chamber
    body, front = L.shell_box("RS_Chamber", x0, x1, y0, y1, z0, z1, 0.02, M["steel_vac"], R, front_coll=F,
                              top_hole=(0.30, 0.62, -0.28, 0.28), bottom_hole=(-0.16, 0.16, -0.16, 0.16))
    L.meta(body, SUB, "low",
           "A vacuum chamber around the reticle stage is documented; its size, the opening for the POB neck and "
           "the handler opening in the roof are my construction.", B_ASML,
           "Reticle stage vacuum chamber (rear part; the front wall is a separate object)")
    L.meta(front, SUB, "low", "Front wall of the reticle chamber; hidden in cut-away views.", B_EST,
           "Front wall of the reticle chamber")

    # ------------------------------------------------------------ reticle and chuck (tilted 6 degrees)
    o = L.box("RS_Reticle", (0.1524, 0.1524, 0.00635), W(0, 0, 0.003175), M["reticle"], R, rot=RT)
    L.meta(o, SUB, "high",
           "152.4 mm square reflective reticle (6 inch, about 6 mm thick) with a 104 x 132 mm patterned area; "
           "the 6 degree tilt to the POB axis follows the usual description of EUV scanners.  The reticle is "
           "centred on the illuminated field, 80 mm off the POB axis.", B_ZEISS,
           "Reflective reticle (mask), patterned side facing down")
    o = L.box("RS_Reticle_PatternArea", (0.104, 0.132, 0.0004), W(0, 0, -0.0002), M["multilayer"], R, rot=RT)
    L.meta(o, SUB, "medium", "Patterned area 104 x 132 mm (drawn as a plain bright rectangle).", B_ZEISS,
           "Patterned area of the reticle")
    o = L.box("RS_Pellicle_Frame", (0.140, 0.140, 0.003), W(0, 0, -0.0045), M["alu"], R, rot=RT)
    L.meta(o, SUB, "low", "EUV pellicles exist, but whether this tool has one installed is not verified; "
           "the frame is 140 mm square, a guess.", B_EST, "Pellicle frame")
    o = L.box("RS_Pellicle_Membrane", (0.120, 0.120, 0.0003), W(0, 0, -0.0045), M["pellicle"], R, rot=RT)
    L.meta(o, SUB, "low", "See RS_Pellicle_Frame.  A real EUV pellicle is a ~50 nm membrane.", B_EST,
           "Pellicle membrane")
    o = L.box("RS_ElectrostaticChuck", (0.170, 0.170, 0.024), W(0, 0, 0.0185), M["alu"], R, rot=RT, bevel=0.003)
    L.meta(o, SUB, "medium", "Reticle chucks in EUV scanners are electrostatic; the shape is generic.", B_SEC,
           "Electrostatic reticle chuck")

    # ------------------------------------------------------------ stages (tilted)
    o = L.box("RS_ShortStrokeStage", (0.24, 0.24, 0.06), W(0, 0, 0.060), M["zerodur"], R, rot=RT, bevel=0.004)
    L.meta(o, SUB, "medium", "A short-stroke stage on top of a long-stroke stage is the usual architecture; "
           "sizes are guesses.", B_ASML, "Short-stroke reticle stage")
    o = L.box("RS_LongStrokeCarriage", (0.40, 0.46, 0.07), W(0, 0, 0.125), M["alu"], R, rot=RT, bevel=0.005)
    L.meta(o, SUB, "medium", "The reticle stage scans the reticle (up to about 15 g, a general ASML figure); "
           "the carriage shape is generic.", B_ZEISS, "Long-stroke reticle stage carriage (scan direction = Y)")
    o = L.box("RS_BalanceMass", (0.36, 0.40, 0.07), W(0, 0.47, 0.125), M["steel_dark"], R, rot=RT, bevel=0.005)
    L.meta(o, SUB, "low", "A balance mass that moves against the carriage is common in ASML stages; "
           "its presence and shape here are a guess.", B_EST, "Balance mass for the reticle stage")
    bm = bmesh.new()
    for sx in (-0.15, 0.15):
        L.bm_add_box(bm, (0.04, 1.20, 0.03), W(sx, 0, 0.175), RT)
    o = L._new_obj(bm, "RS_LinearMotor_Rails", M["steel_dark"], R)
    L.meta(o, SUB, "speculative", "Linear motor tracks are generic.", B_EST, "Linear motor rails of the reticle stage")
    o = L.box("RS_StageBase", (0.60, 1.20, 0.06), W(0, 0, 0.220), M["steel_dark"], R, rot=RT, bevel=0.006)
    L.meta(o, SUB, "low", "The stage base is carried by the metrology frame in a real scanner; this plate is a "
           "simplification.", B_EST, "Reticle stage base plate")
    o = L.box("RS_PositionSensor", (0.06, 0.06, 0.05), W(-0.24, 0.0, 0.085), M["rack_dark"], R, rot=RT)
    L.meta(o, SUB, "speculative", "Position sensor is generic.", B_EST, "Reticle stage position sensor")

    # ------------------------------------------------------------ handler, library, cables, pump
    bm = bmesh.new()
    L.bm_add_box(bm, (0.34, 0.56, 0.16), (0.46, 0.0, z1 + 0.10))
    L.bm_add_box(bm, (0.07, 0.07, 0.24), (0.46, 0.0, z1 - 0.02))
    L.bm_add_box(bm, (0.20, 0.16, 0.012), (0.40, 0.0, z1 - 0.15))
    o = L._new_obj(bm, "RS_ReticleHandler", M["rack"], R)
    L.meta(o, SUB, "low", "A reticle handler that loads reticles into the stage is standard, but its form and "
           "position are invented.", B_EST, "Reticle handler (simplified robot arm above the chamber roof)")
    o = L.box("RS_ReticleLibrary", (0.60, 0.70, 0.55), (1.40, 0.20, 3.72), M["rack"], R, bevel=0.01)
    L.meta(o, SUB, "speculative", "Reticle library is invented.", B_EST, "Reticle library cabinet")
    for k, y in enumerate((-0.15, 0.20, 0.55)):
        o = L.box(f"RS_ReticlePod_{k + 1}", (0.20, 0.20, 0.03), (1.40, y, 4.02), M["foup"], R)
        L.meta(o, SUB, "speculative", "Reticle pods are invented.", B_EST, "Reticle pod in the library")
    o = L.tube("RS_CableBundle", [W(0.10, 0.30, 0.25), (0.10, 0.40, 3.80), (0.10, 0.60, 4.00), (0.10, 0.69, 4.00)],
               0.02, M["cable"], R, fillet=0.04)
    L.meta(o, SUB, "speculative", "Cable routing is invented.", B_EST, "Reticle stage cable bundle")
    bm = bmesh.new()
    L.bm_add_cyl(bm, (0.45, 0.72, 3.75), (0.45, 0.90, 3.75), 0.08, 24)
    L.bm_add_cyl(bm, (0.45, 0.90, 3.75), (0.45, 0.96, 3.75), 0.05, 16)
    o = L._new_obj(bm, "RS_TurboPump", M["steel_brushed"], R)
    L.meta(o, SUB, "speculative", "A pump on the reticle chamber is plausible; size and place are invented.",
           B_EST, "Turbomolecular pump on the reticle chamber")


B_SEC = "general EUV scanner descriptions (electrostatic chucks, stage architecture)"
