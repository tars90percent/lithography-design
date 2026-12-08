"""View definitions shared by build_euv.py, render_euv.py and annotate.py.

CAMERAS: name -> (type, lens_mm or ortho_scale, location, target)
VIEWS:   name -> layer, camera, resolution, samples and the labels that
         annotate.py draws on the rendered image.
"""
CAMERAS = {
    "CAM_Exterior_34": ("PERSP", 35.0, (-11.6, -12.4, 7.0), (-1.5, -0.5, 1.7)),
    "CAM_Cutaway_Side": ("ORTHO", 10.4, (-1.2, -14.0, 2.35), (-1.2, 0.0, 2.35)),
    "CAM_Optics_Side": ("ORTHO", 7.0, (-1.85, -14.0, 2.55), (-1.85, 0.0, 2.55)),
    "CAM_Cutaway_34": ("PERSP", 35.0, (-9.6, -10.2, 7.6), (-1.2, 0.1, 1.8)),
    "CAM_Subfab": ("ORTHO", 10.4, (-1.7, -14.0, 1.0), (-1.7, 0.0, 1.0)),
}

SIDE_LABELS = [
    ("Drive laser input housing", (-4.45, 0.0, 2.0), "low"),
    ("Beam-transport periscope", (-4.45, 0.0, 0.9), "medium"),
    ("Source vessel", (-3.0, 0.0, 2.52), "medium"),
    ("Collector mirror", (-3.41, 0.0, 2.0), "low"),
    ("Tin droplet generator", (-3.60, 0.0, 2.90), "medium"),
    ("Tin catcher", (-3.60, 0.0, 1.55), "medium"),
    ("Turbo pumps", (-2.95, 0.22, 1.30), "medium"),
    ("Intermediate focus (IF)", (-2.10, 0.0, 2.0), "high"),
    ("Illuminator vessel", (-1.30, 0.0, 3.25), "low"),
    ("Condenser C0", (-1.05, 0.0, 2.0), "medium"),
    ("Field facet mirror", (-1.775, 0.0, 2.222), "medium"),
    ("Pupil facet mirror", (-0.617, 0.0, 2.839), "medium"),
    ("Relay mirrors R1-R3", (-0.50, 0.0, 2.50), "low"),
    ("Projection optics box", (-0.52, 0.0, 1.75), "medium"),
    ("M1-M6 projection mirrors", (0.20, 0.0, 2.0), "low"),
    ("Reticle (reflective mask)", (-0.08, 0.0, 3.42), "high"),
    ("Reticle stage", (0.0, 0.0, 3.80), "medium"),
    ("Reticle handler", (0.46, 0.0, 4.17), "low"),
    ("Reticle library", (1.40, 0.20, 3.72), "speculative"),
    ("Wafer stage (exposure)", (0.02, 0.0, 1.10), "medium"),
    ("Wafer stage (measure)", (1.05, 0.0, 1.10), "medium"),
    ("Metrology frame", (0.76, 0.86, 2.2), "low"),
    ("Base frame", (1.6, 0.0, 0.35), "medium"),
    ("Control racks", (1.81, 1.22, 1.5), "speculative"),
    ("Cooling unit", (-4.30, 1.15, 1.2), "speculative"),
    ("Gas cabinet", (-3.30, 1.30, 1.0), "speculative"),
    ("Cable tray", (-2.4, 1.86, 3.63), "speculative"),
    ("Clean-room floor slab", (-6.2, 0.0, -0.15), "high"),
]

OPTICS_LABELS = [
    ("Drive laser input", (-4.45, 0.0, 2.0), "low"),
    ("Tin plasma", (-3.60, 0.0, 2.0), "high"),
    ("Collector", (-3.41, 0.0, 2.0), "low"),
    ("Intermediate focus", (-2.10, 0.0, 2.0), "high"),
    ("Condenser C0", (-1.05, 0.0, 2.0), "medium", (0.40, 0.86)),
    ("Field facet mirror", (-1.775, 0.0, 2.222), "medium", (0.40, 0.80)),
    ("Pupil facet mirror", (-0.617, 0.0, 2.839), "medium"),
    ("R1", (-0.826, 0.0, 2.151), "low"),
    ("R2", (-0.284, 0.0, 2.978), "low"),
    ("R3", (-0.233, 0.0, 2.680), "low"),
    ("Reticle", (-0.08, 0.0, 3.40), "high"),
    ("POB neck", (0.155, 0.0, 3.10), "low"),
    ("M1", (0.0, 0.0, 2.03), "medium"),
    ("M2", (0.03, 0.0, 2.872669), "medium"),
    ("M3", (0.15, 0.0, 2.15), "low"),
    ("M4", (0.40, 0.0, 2.48), "low"),
    ("M5", (0.30, 0.0, 1.42), "low"),
    ("M6", (0.12, 0.0, 1.72), "low"),
    ("Wafer", (0.02, 0.0, 1.20), "high"),
]

EXTERIOR_LABELS = [
    ("Enclosure (my own styling)", (-5.0, 0.5, 3.0), "speculative"),
    ("FOUP load ports", (0.65, -3.17, 0.75), "medium"),
    ("Operator screen", (2.10, -2.80, 1.55), "speculative"),
    ("Roof filter fan units", (-3.6, -1.0, 4.86), "speculative"),
    ("Status light", (2.30, -2.45, 4.95), "speculative", (0.79, 0.11)),
    ("Clean-room floor slab", (-7.4, -2.0, -0.15), "high", (0.26, 0.94)),
    ("Sub-fab (drive laser below)", (-7.4, 1.0, -1.6), "medium", (0.03, 0.89)),
]

CUT34_LABELS = [
    ("Source vessel", (-3.3, 0.0, 2.52), "medium"),
    ("Illuminator vessel", (-1.3, 0.0, 3.25), "low"),
    ("Projection optics box", (-0.2, 0.0, 2.60), "medium"),
    ("Reticle stage", (0.0, 0.0, 4.07), "medium"),
    ("Reticle library", (1.40, 0.20, 3.99), "speculative"),
    ("Wafer stages", (0.5, 0.0, 1.36), "medium"),
    ("Metrology frame", (0.76, 0.86, 3.0), "low"),
    ("Control racks", (1.81, 1.22, 2.0), "speculative"),
    ("Cooling unit", (-4.30, 1.15, 1.86), "speculative"),
    ("Cable tray", (-1.6, 1.86, 3.63), "speculative"),
    ("Base frame", (1.82, -0.92, 0.5), "medium"),
    ("Clean-room floor", (-6.2, 0.5, 0.0), "high", (0.015, 0.86)),
]

# fourth entry: explicit label position as a fraction of the image (x from the left, y from the top)
SUBFAB_LABELS = [
    ("Seed laser", (-6.45, 0.0, -1.6), "medium", (0.015, 0.925)),
    ("CO2 amplifier chain", (-5.50, 0.0, -1.6), "medium", (0.15, 0.925)),
    ("RF power amplifiers", (-5.50, 0.0, -1.92), "medium", (0.15, 0.96)),
    ("Periscope unit (90 deg turn)", (-4.45, 0.0, -1.3), "medium", (0.40, 0.90)),
    ("Control cabinet", (-6.0, 0.65, -0.72), "medium", (0.015, 0.70)),
    ("Cooling system", (-4.12, 0.65, -1.30), "medium", (0.42, 0.79)),
    ("Gas cylinders", (-3.5, 0.95, -1.65), "low", (0.42, 0.86)),
    ("Beam-transport periscope", (-4.45, 0.0, 0.9), "medium", (0.015, 0.54)),
    ("Clean-room floor level (slab hidden)", (-6.5, 0.0, 0.0), "high", (0.015, 0.635)),
    ("Source vessel", (-3.0, 0.0, 2.52), "medium", (0.40, 0.04)),
]

T_SIDE = "Cut-away side view - front halves of the vessels, front/left/roof panels and wafer handlers hidden"
T_CONF = "Confidence map - every part coloured by how well it is documented"
VIEWS = {
    "exterior": dict(layer="Full", camera="CAM_Exterior_34", res=(1600, 900), samples=32, labels=EXTERIOR_LABELS,
                     cols=(0.21, 0.74), title="Exterior 3/4 view - styling is the modeller's interpretation"),
    "cutaway_side": dict(layer="Cutaway", camera="CAM_Cutaway_Side", res=(1800, 1100), samples=32,
                         labels=SIDE_LABELS, cols=(0.128, 0.872), title=T_SIDE),
    "optics_side": dict(layer="Optics", camera="CAM_Optics_Side", res=(1800, 1012), samples=32,
                        labels=OPTICS_LABELS, cols=(0.125, 0.835),
                        title="Optical path - violet: 13.5 nm EUV, red: 10.6 um CO2 drive laser (both invisible)"),
    "cutaway_34": dict(layer="Cutaway", camera="CAM_Cutaway_34", res=(1600, 900), samples=32, labels=CUT34_LABELS,
                       cols=(0.21, 0.74), title="Cut-away 3/4 view"),
    "confidence": dict(layer="Confidence", camera="CAM_Cutaway_Side", res=(1800, 1100), samples=16,
                       labels=SIDE_LABELS, legend=True, suffix=True, cols=(0.128, 0.872), title=T_CONF),
    "subfab": dict(layer="Subfab", camera="CAM_Subfab", res=(1800, 1350), samples=32, labels=SUBFAB_LABELS,
                   title="Sub-fab view - clean-room floor slab hidden"),
}
