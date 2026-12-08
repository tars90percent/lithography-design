"""Sub-fab: CO2 drive laser module, beam-transport periscope unit, floor slabs."""
from euvds.model import euvlib as L
from euvds.model import params as P

SUB = "Drive laser (sub-fab)"
B_CUST = "US CBP ruling NY N350440 (drive laser module of an NXE:3800E)"
B_TRUMPF = "TRUMPF EUV drive laser page"
B_EST = "my estimate - no published dimension"
ZL = -1.60     # beam height in the sub-fab


def build(C, M):
    D, F, E = C["subfab"], C["front"], C["env"]

    # ------------------------------------------------------------ floor slabs
    x0, x1, y0, y1, z0, z1 = P.FLOOR
    hx0, hx1, hy0, hy1 = -4.56, -4.34, -0.11, 0.11      # penetration for the periscope
    import bmesh
    bm = bmesh.new()
    for (xa, xb, ya, yb) in ((x0, hx0, y0, y1), (hx1, x1, y0, y1), (hx0, hx1, y0, hy0), (hx0, hx1, hy1, y1)):
        L.bm_add_box(bm, (xb - xa, yb - ya, z1 - z0), ((xa + xb) / 2, (ya + yb) / 2, (z0 + z1) / 2))
    o = L._new_obj(bm, "ENV_Cleanroom_FloorSlab", M["floor"], E, smooth=False)
    L.meta(o, "Environment", "high", "A clean-room floor with a sub-fab below is the standard arrangement; "
           "slab thickness is arbitrary.", B_CUST, "Clean-room floor slab (0.3 m thick) with a penetration for the periscope")
    o = L.box("ENV_Subfab_Floor", (x1 - x0, y1 - y0, 0.10), ((x0 + x1) / 2, (y0 + y1) / 2, P.SUBFAB_Z - 0.05),
              M["subfab_floor"], E)
    L.meta(o, "Environment", "medium", "Sub-fab height is not published; 2.4 m is a guess.", B_EST, "Sub-fab floor")
    o = L.box("ENV_Subfab_BackWall", (x1 - x0, 0.10, -P.SUBFAB_Z - 0.30), ((x0 + x1) / 2, y1 + 0.05, (P.SUBFAB_Z - 0.30) / 2),
              M["subfab_floor"], E)
    L.meta(o, "Environment", "speculative", "Back wall is only there to give the sub-fab renders a backdrop.", B_EST,
           "Sub-fab back wall")

    # ------------------------------------------------------------ seed laser and amplifier chain
    o = L.box("DL_SeedLaser", (0.45, 0.35, 0.40), (-6.45, 0, ZL), M["rack"], D, bevel=0.01)
    L.meta(o, SUB, "medium", "A seed laser module is listed in the customs ruling; its size and place are guesses.",
           B_CUST, "Seed laser module")
    for i, x in enumerate((-5.95, -5.50, -5.05)):
        bm = bmesh.new()
        L.bm_add_cyl(bm, (x - 0.20, 0, ZL), (x + 0.20, 0, ZL), 0.09, 32)
        L.bm_add_cyl(bm, (x - 0.21, 0, ZL), (x - 0.19, 0, ZL), 0.12, 32)
        L.bm_add_cyl(bm, (x + 0.19, 0, ZL), (x + 0.21, 0, ZL), 0.12, 32)
        o = L._new_obj(bm, f"DL_Amplifier_{i + 1}_Tube", M["steel_brushed"], D)
        L.meta(o, SUB, "medium", "TRUMPF describes a CO2 laser amplifier that amplifies the pulse more than 10,000x; "
               "three separate amplifier tubes are my guess.", B_TRUMPF, "CO2 laser amplifier tube")
        o = L.box(f"DL_Amplifier_{i + 1}_RF", (0.36, 0.50, 0.42), (x, 0, ZL - 0.32), M["rack_dark"], D, bevel=0.01)
        L.meta(o, SUB, "medium", "RF power amplifiers are listed in the customs ruling; packaging is a guess.",
               B_CUST, "RF power amplifier")
    # ------------------------------------------------------------ periscope unit
    body, front = L.shell_box("DL_Periscope_Unit", -4.65, -4.25, -0.20, 0.20, -1.90, -0.75, 0.02, M["steel_vac"], D,
                              front_coll=F)
    L.meta(body, SUB, "medium", "The periscope is documented; this housing is a guess.", B_CUST,
           "Beam-transport periscope unit (turns the beam 90 degrees)")
    L.meta(front, SUB, "medium", "Front wall of the periscope unit; hidden in cut-away views.", B_CUST,
           "Front wall of the periscope unit")
    o = L.mirror("DL_Periscope_Mirror", 0.10, 1e6, 0.02, (-4.45, 0, ZL), (-0.7071, 0, 0.7071),
                 [M["gold"], M["copper"]], D, segs=32)
    L.meta(o, SUB, "medium", "The 90-degree turn is documented; a single 45-degree mirror is the simplest reading.",
           B_CUST, "Periscope turning mirror")
    o = L.box("DL_Periscope_MirrorMount", (0.16, 0.05, 0.16), (-4.45, 0.10, ZL), M["steel_dark"], D, bevel=0.004)
    L.meta(o, SUB, "low", "Mirror mount with motors is mentioned in the ruling; this bracket is generic.", B_CUST,
           "Periscope mirror mount")

    # ------------------------------------------------------------ cabinets, cooling, gas, cables
    o = L.box("DL_ControlCabinet", (1.20, 0.60, 1.60), (-6.00, 0.95, -1.50), M["rack"], D, bevel=0.01)
    L.meta(o, SUB, "medium", "Electrical control cabinet and power distribution are listed in the ruling; size is a guess.",
           B_CUST, "Electrical control cabinet")
    o = L.box("DL_CoolingUnit", (1.10, 0.60, 1.30), (-4.60, 0.95, -1.65), M["rack_dark"], D, bevel=0.01)
    L.meta(o, SUB, "medium", "Cooling system is listed in the ruling; size is a guess.", B_CUST, "Cooling system")
    for i, x in enumerate((-3.75, -3.50, -3.25)):
        o = L.cyl(f"DL_GasCylinder_{i + 1}", 0.115, 1.45, (x, 0.95, -1.65), M["steel_brushed"], D, segs=24, bevel=0.03)
        L.meta(o, SUB, "low", "Gas supply is listed in the ruling; the gases (CO2/He/N2) and cylinder count are my guess.",
               B_CUST, "Gas cylinder (laser gas)")
    o = L.tube("DL_Cooling_Supply", [(-5.05, 0.70, -1.30), (-5.05, 0.30, -1.30), (-5.95, 0.30, -1.30), (-5.95, 0.30, -1.25)],
               0.02, M["water_blue"], D, fillet=0.06)
    L.meta(o, SUB, "speculative", "Cooling hose routing is invented.", B_CUST, "Cooling water supply hose")
    o = L.tube("DL_Cooling_Return", [(-4.60, 0.70, -1.20), (-4.60, 0.40, -1.20), (-5.50, 0.40, -1.20), (-5.50, 0.40, -1.25)],
               0.02, M["water_red"], D, fillet=0.06)
    L.meta(o, SUB, "speculative", "Cooling hose routing is invented.", B_CUST, "Cooling water return hose")
    o = L.tube("DL_GasLine", [(-3.50, 0.80, -0.90), (-3.50, 0.30, -0.90), (-5.50, 0.30, -0.90), (-5.50, 0.30, -1.25)],
               0.008, M["h2"], D, fillet=0.05)
    L.meta(o, SUB, "speculative", "Gas line routing is invented.", B_CUST, "Laser gas supply line")
    o = L.tube("DL_CableBundle", [(-6.00, 0.70, -0.80), (-6.00, 0.45, -0.80), (-5.50, 0.45, -0.80), (-5.50, 0.45, -1.25)],
               0.025, M["cable"], D, fillet=0.05)
    L.meta(o, SUB, "speculative", "Cable routing is invented.", B_CUST, "Electrical and data cables")
    bm = bmesh.new()
    for (x, y) in ((-6.50, 0.72), (-5.50, 0.72), (-5.05, 0.72), (-4.15, 0.72), (-6.60, 0.0), (-6.30, 0.0)):
        L.bm_add_cyl(bm, (x, y, P.SUBFAB_Z), (x, y, P.SUBFAB_Z + 0.10), 0.05, 16)
    o = L._new_obj(bm, "DL_VibrationDampers", M["rubber"], D)
    L.meta(o, SUB, "low", "Seismic connectors and vibration dampers are listed in the ruling; placement is a guess.",
           B_CUST, "Seismic connectors / vibration dampers")
