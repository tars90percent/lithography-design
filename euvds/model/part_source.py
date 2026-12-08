"""EUV source: source vessel, collector mirror, tin droplet generator, tin
catcher, hydrogen debris mitigation, turbo pumps, drive-laser input optics."""
import math

import bmesh
from mathutils import Vector

from euvds.model import euvlib as L
from euvds.model import params as P

SUB = "EUV source"
B_ASML = "ASML EUV lithography systems page (how EUV works)"
B_EST = "my estimate - no published dimension"


def collector_x(r):
    """x coordinate of the collector surface at radius r (ellipsoid)."""
    return (P.X_PLASMA + P.COL_C) - P.COL_A * math.sqrt(1.0 - (r / P.COL_B) ** 2)


def build(C, M):
    S, F = C["source"], C["front"]
    z0 = P.SRC_Z
    xp = P.X_PLASMA

    # ------------------------------------------------------------ vessel shell
    outer = [(0.090, -4.20), (0.120, -4.20), (0.300, -4.15), (0.420, -4.06), (0.500, -3.95),
             (0.520, -3.85), (0.520, -2.55), (0.075, -2.20), (0.075, -2.12)]
    inner = [(0.045, -2.12), (0.045, -2.20), (0.495, -2.55), (0.495, -3.85), (0.475, -3.94),
             (0.400, -4.04), (0.290, -4.13), (0.120, -4.18), (0.090, -4.18)]
    prof = outer + inner
    o = L.lathe("SV_Vessel_BackHalf", prof, (0, 0, z0), M["steel_vac"], S, axis="X", segs=48,
                arc=(0, math.pi))
    L.meta(o, SUB, "medium",
           "Horizontal axis and ~1.0 m diameter are my reading of published NXE cut-away graphics; "
           "no source-vessel dimensions are published.", B_ASML,
           "Vacuum vessel that contains the tin plasma source (back half, y >= 0)")
    o = L.lathe("SV_Vessel_FrontHalf", prof, (0, 0, z0), M["steel_vac"], F, axis="X", segs=48,
                arc=(math.pi, 2 * math.pi))
    L.meta(o, SUB, "medium", "Front half of the source vessel; hidden in cut-away views.", B_ASML,
           "Front half of the source vessel")

    for nm, x in (("SV_Flange_Left", -3.85), ("SV_Flange_Right", -2.55)):
        o = L.flange(nm, (x, 0, z0), "X", 0.585, 0.52, 0.045, M["steel_brushed"], S, nbolts=40,
                     bolt_r=0.011, bolt_len=0.02)
        L.meta(o, SUB, "low", "Flange positions and bolt count are invented.", B_EST,
               "Vessel flange with bolt circle")

    o = L.lathe("SV_IF_Aperture", [(0.020, -2.112), (0.075, -2.112), (0.075, -2.100), (0.020, -2.100)],
                (0, 0, z0), M["steel_dark"], S, axis="X", segs=32)
    L.meta(o, SUB, "medium", "The intermediate focus is documented; this aperture plate is my guess.",
           B_ASML, "Aperture plate at the intermediate focus (IF)")

    # ------------------------------------------------------------ collector
    rs = [P.COL_HOLE + (P.COL_R - P.COL_HOLE) * i / 14 for i in range(15)]
    prof = [(r, collector_x(r)) for r in rs] + [(r, collector_x(r) - 0.045) for r in reversed(rs)]
    idx = [0] * 14 + [1] + [1] * 14 + [1]
    o = L.lathe("SV_Collector_Mirror", prof, (0, 0, z0), [M["multilayer"], M["zerodur"]], S,
                axis="X", segs=64, mat_idx=idx)
    L.meta(o, SUB, "low",
           "650 mm diameter, ellipsoid shape and 1.5 m plasma-to-IF distance are estimates; "
           "a secondary source quotes up to 5.5 sr collection, which this geometry does not reach (~3.1 sr).",
           B_ASML + " (collector exists); OpenEUV project values for the ellipsoid", 
           "Ellipsoidal multilayer collector mirror with a central hole for the drive laser")
    xm = collector_x(P.COL_R)
    bm = bmesh.new()
    L.bm_add_lathe(bm, [(0.326, xm - 0.07), (0.372, xm - 0.07), (0.372, xm + 0.01), (0.326, xm + 0.01)],
                   48, None, True, True, None, (0, 0, z0), L.axis_matrix("X"))
    for ang in (90, 210, 330):
        a = math.radians(ang)
        c, s = math.cos(a), math.sin(a)
        L.bm_add_cyl(bm, (xm - 0.03, 0.37 * c, z0 + 0.37 * s), (xm - 0.03, 0.495 * c, z0 + 0.495 * s), 0.014, 10)
    o = L._new_obj(bm, "SV_Collector_Mount", M["steel_dark"], S)
    L.meta(o, SUB, "low", "Mount ring and three struts are a generic guess; the real collector is actively "
           "aligned and water cooled.", B_EST, "Collector support ring with three struts")
    for nm, dy, m in (("SV_Collector_Cooling_Supply", -0.05, "water_blue"),
                      ("SV_Collector_Cooling_Return", 0.05, "water_red")):
        o = L.tube(nm, [(xm - 0.03, dy, z0 - 0.37), (xm - 0.03, dy, z0 - 0.62), (xm - 0.03, 0.62, z0 - 0.62)],
                   0.008, M[m], S, fillet=0.04)
        L.meta(o, SUB, "speculative", "Cooling line routing is invented.", B_EST,
               "Collector cooling water line")

    # ------------------------------------------------------------ droplet generator / catcher
    o = L.cyl("SV_DropletGenerator_Nozzle", 0.012, 0.30, (xp, 0, z0 + 0.42), M["steel_brushed"], S, segs=16)
    L.meta(o, SUB, "medium", "Position above the plasma point is schematic.", B_ASML,
           "Nozzle tube of the tin droplet generator")
    o = L.cyl("SV_DropletGenerator_Piezo", 0.036, 0.06, (xp, 0, z0 + 0.57), M["gold"], S, segs=24)
    L.meta(o, SUB, "low", "A piezo actuator is standard in droplet generators; its form here is generic.",
           "general LPP source literature", "Piezo actuator that breaks the tin jet into droplets")
    o = L.cyl("SV_DropletGenerator_Body", 0.055, 0.24, (xp, 0, z0 + 0.72), M["steel_vac"], S, segs=32, bevel=0.006)
    L.meta(o, SUB, "low", "Generic body shape.", B_EST, "Droplet generator body")
    o = L.cyl("SV_Tin_Reservoir", 0.085, 0.26, (xp, 0, z0 + 0.97), M["steel_brushed"], S, segs=32, bevel=0.008)
    L.meta(o, SUB, "low", "Reservoir size and position are guesses.", B_EST, "Molten tin reservoir")
    o = L.box("SV_Tin_Heater", (0.22, 0.22, 0.15), (xp, 0, z0 + 0.97), M["steel_dark"], S, bevel=0.006)
    L.meta(o, SUB, "speculative", "Heater block is invented.", B_EST, "Heater block around the tin reservoir")
    o = L.flange("SV_Port_DropletGenerator", (xp, 0, z0 + 0.535), "Z", 0.10, 0.02, 0.03, M["steel_brushed"], S,
                 nbolts=12, bolt_r=0.006, bolt_len=0.012)
    L.meta(o, SUB, "low", "Port flange is generic.", B_EST, "Top port flange for the droplet generator")
    bm = bmesh.new()
    L.bm_add_box(bm, (0.24, 0.30, 0.02), (xp, 0.05, z0 + 0.84), None, 0.004)
    for dx in (-0.09, 0.09):
        L.bm_add_cyl(bm, (xp + dx, 0.14, z0 + 0.52), (xp + dx, 0.14, z0 + 0.84), 0.012, 10)
    o = L._new_obj(bm, "SV_DropletGenerator_Bracket", M["steel_dark"], S)
    L.meta(o, SUB, "speculative", "Support bracket is invented.", B_EST, "Droplet generator support bracket")
    o = L.tube("SV_Tin_DropletStream", [(xp, 0, z0 + 0.27), (xp, 0, z0 - 0.27)], 0.0016, M["tin"], S, segs=6)
    L.meta(o, SUB, "medium", "Real droplets are 25-30 um in diameter at ~50 kHz; drawn as a 3 mm line so it is visible.",
           B_ASML + "; semiconductorx.com (droplet size and rate)", "Stream of molten tin droplets")
    o = L.lathe("SV_Tin_Catcher", [(0.0, -0.36), (0.030, -0.36), (0.030, -0.275), (0.042, -0.255), (0.036, -0.255),
                                    (0.024, -0.28), (0.0, -0.30)], (xp, 0, z0), M["steel_brushed"], S, segs=24)
    L.meta(o, SUB, "medium", "A tin catcher opposite the generator is standard; shape is generic.",
           "general LPP source literature", "Tin catcher cup")
    o = L.cyl("SV_Tin_Drain", 0.015, 0.20, (xp, 0, z0 - 0.46), M["steel_brushed"], S, segs=12)
    L.meta(o, SUB, "low", "Drain line is generic.", B_EST, "Tin drain line")
    o = L.cyl("SV_Tin_Canister", 0.06, 0.20, (xp, 0, z0 - 0.66), M["steel_brushed"], S, segs=24, bevel=0.006)
    L.meta(o, SUB, "low", "Collection canister is generic.", B_EST, "Tin collection canister")
    o = L.flange("SV_Port_TinCatcher", (xp, 0, z0 - 0.535), "Z", 0.08, 0.02, 0.03, M["steel_brushed"], S,
                 nbolts=10, bolt_r=0.005, bolt_len=0.012)
    L.meta(o, SUB, "low", "Port flange is generic.", B_EST, "Bottom port flange for the tin catcher")
    o = L.sphere("SV_Tin_Plasma", 0.012, (xp, 0, z0), M["plasma"], S, segs=16, rings=8)
    L.meta(o, SUB, "high", "The plasma is sub-millimetre; enlarged about 25x to be visible. "
           "The quoted ~220,000 C is from a secondary source.", B_ASML + "; semiconductorx.com",
           "Tin plasma that emits 13.5 nm light")

    # ------------------------------------------------------------ hydrogen debris mitigation
    o = L.torus("SV_H2_Manifold", 0.40, 0.012, (xm + 0.05, 0, z0), M["h2"], S, axis="X", segs=48, rsegs=8)
    L.meta(o, SUB, "medium", "Hydrogen buffer gas for debris mitigation is documented; the ring manifold is my guess.",
           "US 11,874,608 / WO 2020/086478 (H2 flow in EUV source); safeguard.sh explainer",
           "Hydrogen injection ring in front of the collector")
    bm = bmesh.new()
    for k in range(16):
        a = 2 * math.pi * k / 16
        c, s = math.cos(a), math.sin(a)
        L.bm_add_cyl(bm, (xm + 0.05, 0.40 * c, z0 + 0.40 * s), (xm + 0.075, 0.355 * c, z0 + 0.355 * s), 0.004, 6)
    o = L._new_obj(bm, "SV_H2_Nozzles", M["steel_brushed"], S)
    L.meta(o, SUB, "low", "Nozzle count and direction are invented.", B_EST, "Hydrogen nozzles")
    o = L.tube("SV_H2_FeedLine", [(xm + 0.05, 0.0, z0 - 0.40), (xm + 0.05, 0.0, z0 - 0.72), (xm + 0.05, 0.75, z0 - 0.72)],
               0.008, M["h2"], S, fillet=0.05)
    L.meta(o, SUB, "speculative", "Feed line routing is invented.", B_EST, "Hydrogen feed line")

    # ------------------------------------------------------------ vacuum pumps
    for i, (x, y) in enumerate(((-3.15, 0.22), (-2.72, 0.22))):
        bm = bmesh.new()
        L.bm_add_cyl(bm, (x, y, z0 - 0.52), (x, y, z0 - 0.80), 0.10, 32)
        L.bm_add_cyl(bm, (x, y, z0 - 0.50), (x, y, z0 - 0.53), 0.135, 32)
        L.bm_add_cyl(bm, (x, y, z0 - 0.80), (x, y, z0 - 0.86), 0.06, 24)
        o = L._new_obj(bm, f"SV_TurboPump_{i + 1}", M["steel_brushed"], S)
        L.meta(o, SUB, "medium", "Turbomolecular pumps on the source vessel are standard; number, size and position are guesses.",
               "Pfeiffer Vacuum EUV application note (turbopumps in EUV tools)", "Turbomolecular pump")
        o = L.tube(f"SV_TurboPump_{i + 1}_Foreline", [(x, y, z0 - 0.86), (x, y, z0 - 1.00), (x, 0.82, z0 - 1.00),
                                                      (x, 0.82, 0.62)], 0.025, M["steel_brushed"], S, fillet=0.06)
        L.meta(o, SUB, "speculative", "Foreline routing is invented.", B_EST, "Pump foreline")

    # ------------------------------------------------------------ supports and source frame
    for i, x in enumerate((-3.75, -2.80)):
        o = L.box(f"SV_Saddle_{i + 1}", (0.10, 0.84, 0.34), (x, 0, 1.33), M["steel_dark"], S, bevel=0.008)
        L.meta(o, SUB, "low", "Saddle shape is generic.", B_EST, "Vessel saddle support")
    bm = bmesh.new()
    L.bm_add_box(bm, (2.10, 1.30, 0.08), (-3.30, 0, 1.12), None, 0.008)
    for sx in (-4.28, -2.32):
        for sy in (-0.58, 0.58):
            L.bm_add_box(bm, (0.10, 0.10, 1.04), (sx, sy, 0.58), None, 0.006)
    for sy in (-0.58, 0.58):
        L.bm_add_box(bm, (1.96, 0.06, 0.06), (-3.30, sy, 0.40))
        L.bm_add_box(bm, (1.96, 0.06, 0.06), (-3.30, sy, 0.85))
    for sx in (-4.28, -2.32):
        L.bm_add_box(bm, (0.06, 1.16, 0.06), (sx, 0, 0.40))
    o = L._new_obj(bm, "SV_SourceFrame", M["steel_dark"], S)
    L.meta(o, SUB, "medium", "The source is a separate module on its own frame; this table is a generic stand.",
           "semiconductorx.com (source is a separate module)", "Source frame (table on four legs)")
    o = L.box("SV_ControlBox", (0.50, 0.35, 0.45), (-3.95, 0.42, 1.385), M["rack"], S, bevel=0.01)
    L.meta(o, SUB, "speculative", "Control box is invented.", B_EST, "Source control electronics box")

    # ------------------------------------------------------------ drive-laser input optics
    body, front = L.shell_box("SV_LaserInput_Housing", -4.65, -4.20, -0.22, 0.22, 1.78, 2.22, 0.02,
                              M["steel_vac"], S, front_coll=F)
    L.meta(body, SUB, "low", "The housing and its 90-degree turning mirror are my construction: a US customs "
           "ruling only says the periscope turns the beam 90 degrees into the light-source module.",
           "US CBP ruling NY N350440", "Housing for the drive-laser turning mirror and focusing lens")
    L.meta(front, SUB, "low", "Front wall of the laser input housing; hidden in cut-away views.", B_EST,
           "Front wall of the laser input housing")
    o = L.mirror("SV_Laser_TurnMirror", 0.10, 1e6, 0.02, (-4.45, 0, z0), (0.7071, 0, -0.7071),
                 [M["gold"], M["copper"]], S, segs=32)
    L.meta(o, SUB, "low", "A 45-degree mirror turning the vertical beam onto the source axis is my assumption.",
           B_EST, "Turning mirror for the CO2 drive laser")
    o = L.mirror("SV_Laser_FocusLens", 0.11, 0.25, 0.012, (-4.27, 0, z0), (1, 0, 0), [M["znse"], M["znse"]], S,
                 segs=32)
    L.meta(o, SUB, "low", "TRUMPF mentions a focusing unit; a ZnSe lens is the usual optic for 10.6 um light.",
           "TRUMPF EUV drive laser page", "ZnSe focusing lens for the CO2 drive laser")

    # ------------------------------------------------------------ periscope (beam transport)
    prof = [(0.070, -0.75), (0.085, -0.75), (0.085, 1.78), (0.070, 1.78)]
    o = L.lathe("SV_Periscope_Tube_BackHalf", prof, (-4.45, 0, 0), M["steel_vac"], S, axis="Z", segs=24,
                arc=(0, math.pi))
    L.meta(o, SUB, "medium", "Beam transport from the sub-fab up through the clean-room floor is documented; "
           "tube diameter is a guess.", "US CBP ruling NY N350440", "Beam-transport periscope tube (back half)")
    o = L.lathe("SV_Periscope_Tube_FrontHalf", prof, (-4.45, 0, 0), M["steel_vac"], F, axis="Z", segs=24,
                arc=(math.pi, 2 * math.pi))
    L.meta(o, SUB, "medium", "Front half of the periscope tube; hidden in cut-away views.",
           "US CBP ruling NY N350440", "Beam-transport periscope tube (front half)")
    for nm, z in (("SV_Periscope_FloorFlange", 0.02), ("SV_Periscope_TopFlange", 1.765)):
        o = L.flange(nm, (-4.45, 0, z), "Z", 0.14, 0.085, 0.03, M["steel_brushed"], S, nbolts=12, bolt_r=0.007,
                     bolt_len=0.012)
        L.meta(o, SUB, "low", "Flange is generic.", B_EST, "Periscope flange")

    # ------------------------------------------------------------ viewports and gauges
    for i, (x, ang) in enumerate(((-3.30, 55), (-2.90, 125))):
        a = math.radians(ang)
        c, s = math.cos(a), math.sin(a)
        p0 = Vector((x, 0.50 * c, z0 + 0.50 * s))
        p1 = Vector((x, 0.58 * c, z0 + 0.58 * s))
        bm = bmesh.new()
        L.bm_add_cyl(bm, p0, p1, 0.05, 24)
        o = L._new_obj(bm, f"SV_Viewport_{i + 1}", M["steel_brushed"], S)
        L.meta(o, SUB, "speculative", "Viewports are typical but their number and place are invented.", B_EST,
               "Viewport port")
        bm = bmesh.new()
        L.bm_add_cyl(bm, p1 - Vector((0, c, s)) * 0.004, p1, 0.042, 24)
        o = L._new_obj(bm, f"SV_Viewport_{i + 1}_Glass", M["glass"], S)
        L.meta(o, SUB, "speculative", "See SV_Viewport_1.", B_EST, "Viewport glass")
    for i, (x, y) in enumerate(((-2.95, 0.25), (-3.45, -0.20))):
        o = L.cyl(f"SV_Gauge_{i + 1}", 0.025, 0.10, (x, y, z0 + 0.55), M["steel_brushed"], S, segs=16)
        L.meta(o, SUB, "speculative", "Vacuum gauges are generic.", B_EST, "Vacuum gauge")
