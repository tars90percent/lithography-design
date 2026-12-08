"""Shared coordinates for the EUV lithography machine model (metres, Z up, front = -Y).

The layout is a schematic reconstruction of an ASML TWINSCAN NXE-class 0.33 NA
scanner.  Only a handful of numbers are published (see MODEL_NOTES.md); the
rest are estimates chosen so that the optical path is self-consistent.

The optical path lives in the XZ plane (y = 0).  The illuminator layout was
found with design_illuminator.py and is checked by verify_optics.py.
"""
import math

# ---------------------------------------------------------------- key planes
Z_WAFER = 1.20            # wafer surface
Z_MASK = 3.40             # reticle surface at the illuminated field
CRA_DEG = 6.0             # chief ray angle at the reticle (design value used in the literature)
MASK_FIELD = (-0.080, 0.0, Z_MASK)   # illuminated field point (80 mm off the POB axis)
WAFER_FIELD = (0.020, 0.0, Z_WAFER)  # 4x reduced, inverted image of the field point
BEAM_R = 0.012            # radius used for the drawn chief rays (real beams are cones)

# ---------------------------------------------------------------- EUV source
SRC_Z = 2.00              # height of the source vessel axis (horizontal, along X)
X_PLASMA = -3.60          # tin plasma point (first focus of the collector)
X_IF = -2.10              # intermediate focus (second focus), 1.50 m from the plasma
COL_A, COL_B, COL_C = 0.8636, 0.4282, 0.750   # collector ellipsoid semi-axes / focal distance
COL_R = 0.325             # collector clear radius (650 mm diameter)
COL_HOLE = 0.040          # central hole for the drive laser


def collector_x(r):
    """x coordinate of the collector surface at radius r (ellipsoid)."""
    return (X_PLASMA + COL_C) - COL_A * math.sqrt(1.0 - (r / COL_B) ** 2)


_X_RIM = collector_x(COL_R)
IF_HALF_ANGLE = math.atan2(COL_R, X_IF - _X_RIM)          # cone half-angle leaving the collector rim towards the IF
PLASMA_HALF_ANGLE = math.atan2(COL_R, _X_RIM - X_PLASMA)  # collection half-angle seen from the plasma
COLLECTOR_SR = 2 * math.pi * (1 - math.cos(PLASMA_HALF_ANGLE))

# ---------------------------------------------------------------- illuminator (x, z) in the plane of incidence
IL1 = (-1.050, 2.000)     # condenser mirror C0 (1.05 m from the intermediate focus)
IL2 = (-1.775, 2.222)     # field facet mirror FFM
IL3 = (-0.617, 2.839)     # pupil facet mirror PFM
IL4 = (-0.826, 2.151)     # relay mirror R1
IL5 = (-0.284, 2.978)     # relay mirror R2
IL6 = (-0.233, 2.680)     # relay mirror R3, sends the beam to the reticle
IL_RADII = [0.20, 0.18, 0.16, 0.09, 0.06, 0.03]
# vessel cross-section in the XZ plane (clockwise seen from the front, -Y)
ILL_VESSEL = [(-1.98, 1.62), (-0.60, 1.62), (-0.60, 2.62), (-0.185, 2.62), (-0.185, 3.25), (-1.98, 3.25)]
ILL_Y = (-0.45, 0.45)     # vessel depth
ILL_IF_PORT = (1.94, 2.06)        # opening in the left wall for the beam from the intermediate focus
ILL_EXIT_PORT = (2.77, 2.95)      # opening in the right wall for the beam to the POB neck

# ---------------------------------------------------------------- projection optics box
POB_R = 0.52
POB_Z0, POB_Z1 = 1.42, 2.60
POB_NECK_R = 0.155
POB_NECK_Z0, POB_NECK_Z1 = 2.60, 3.28
POB_NECK_PORT = (3.00, 3.15)      # slot in the left side of the neck for the illumination beam
M1 = (0.0, 2.03)          # concave, large, 1.37 m below the reticle
M1_HIT = (-0.080, 2.032)
M2 = (0.03, 2.872669)     # nearly flat, 0.842669 m above M1 (patent US 7,973,908 B2, Table 4)
M2_HIT = (0.005, 2.872669)
M3 = (0.15, 2.15)         # convex
M4 = (0.40, 2.48)         # concave
M5 = (0.30, 1.42)         # convex, lowest mirror
M6 = (0.12, 1.72)         # concave, last mirror
POB_MIRROR_RADII = [0.23, 0.06, 0.05, 0.07, 0.04, 0.15]

# ---------------------------------------------------------------- stages
RET_TILT_DEG = 6.0
RET_CHAMBER = (-0.72, 0.72, -0.72, 0.72, 3.33, 4.07)
WS_CHAMBER = (-0.75, 1.75, -0.85, 0.75, 0.78, 1.36)
EXPOSE_POS = (0.02, 0.0)          # wafer centre under the POB
MEASURE_POS = (1.05, 0.0)         # second wafer stage (metrology position)

# ---------------------------------------------------------------- machine envelope (enclosure)
ENV = (-5.00, 2.60, -2.75, 2.00, 0.0, 4.55)   # x0, x1, y0, y1, z0, z1
FLOOR = (-7.4, 3.4, -3.6, 2.8, -0.30, 0.0)    # clean-room floor slab
SUBFAB_Z = -2.40


# ---------------------------------------------------------------- optical path (single source of truth)
def optical_path():
    """Ordered list of (name, (x, z)) the chief ray passes through."""
    return [
        ("IF", (X_IF, SRC_Z)),
        ("IL1", IL1), ("IL2", IL2), ("IL3", IL3), ("IL4", IL4), ("IL5", IL5), ("IL6", IL6),
        ("MASK", (MASK_FIELD[0], MASK_FIELD[2])),
        ("M1_HIT", M1_HIT), ("M2_HIT", M2_HIT), ("M3", M3), ("M4", M4), ("M5", M5), ("M6", M6),
        ("WAFER", (WAFER_FIELD[0], WAFER_FIELD[2])),
    ]


def mirror_names():
    return ["IL1", "IL2", "IL3", "IL4", "IL5", "IL6", "M1", "M2", "M3", "M4", "M5", "M6"]


def mirror_point(name):
    """Point where the chief ray meets the mirror (M1 and M2 are hit off-axis)."""
    return {"M1": M1_HIT, "M2": M2_HIT}.get(name, globals()[name])


def _unit(a):
    l = math.hypot(a[0], a[1])
    return (a[0] / l, a[1] / l)


_PATH_KEY = {"M1": "M1_HIT", "M2": "M2_HIT"}


def mirror_normal(name):
    """Unit normal (x, z) of a mirror: bisector of the reversed incoming and the outgoing ray."""
    path = optical_path()
    keys = [p[0] for p in path]
    i = keys.index(_PATH_KEY.get(name, name))
    d_in = _unit((path[i][1][0] - path[i - 1][1][0], path[i][1][1] - path[i - 1][1][1]))
    d_out = _unit((path[i + 1][1][0] - path[i][1][0], path[i + 1][1][1] - path[i][1][1]))
    return _unit((d_out[0] - d_in[0], d_out[1] - d_in[1]))


def incidence_angle(name):
    """Angle of incidence in degrees (0 = normal incidence)."""
    path = optical_path()
    keys = [p[0] for p in path]
    i = keys.index(_PATH_KEY.get(name, name))
    d_in = _unit((path[i][1][0] - path[i - 1][1][0], path[i][1][1] - path[i - 1][1][1]))
    d_out = _unit((path[i + 1][1][0] - path[i][1][0], path[i + 1][1][1] - path[i][1][1]))
    c = max(-1.0, min(1.0, d_in[0] * d_out[0] + d_in[1] * d_out[1]))
    return (180.0 - math.degrees(math.acos(c))) / 2.0


# ---------------------------------------------------------------- annotation anchors (text, (x, y, z), confidence)
LABELS = [
    ("Drive laser (sub-fab)", (-5.3, 0.0, -1.25), "high"),
    ("Beam transport periscope", (-4.45, 0.0, 0.9), "medium"),
    ("Source vessel", (-3.0, 0.0, 2.56), "high"),
    ("Collector mirror", (-3.55, 0.0, 2.0), "medium"),
    ("Tin droplet generator", (-3.60, 0.0, 2.95), "high"),
    ("Tin catcher", (-3.60, 0.0, 1.42), "medium"),
    ("Intermediate focus", (-2.10, 0.0, 2.0), "high"),
    ("Illuminator vessel", (-1.30, 0.0, 3.30), "high"),
    ("Condenser mirror C0", (-1.05, 0.0, 2.00), "medium"),
    ("Field facet mirror", (-1.775, 0.0, 2.222), "medium"),
    ("Pupil facet mirror", (-0.617, 0.0, 2.839), "medium"),
    ("Relay mirrors R1-R3", (-0.50, 0.0, 2.50), "low"),
    ("Projection optics box", (-0.30, 0.0, 1.75), "high"),
    ("M1", (0.0, 0.0, 2.03), "low"),
    ("M2", (0.03, 0.0, 2.872669), "low"),
    ("M3", (0.15, 0.0, 2.15), "low"),
    ("M4", (0.40, 0.0, 2.48), "low"),
    ("M5", (0.30, 0.0, 1.42), "low"),
    ("M6", (0.12, 0.0, 1.72), "low"),
    ("Reticle (reflective mask)", (-0.08, 0.0, 3.42), "high"),
    ("Reticle stage", (0.0, 0.0, 3.80), "high"),
    ("Reticle handler / library", (1.35, 0.0, 3.75), "medium"),
    ("Wafer stage (exposure)", (0.02, 0.0, 1.10), "high"),
    ("Wafer stage (measure)", (1.05, 0.0, 1.10), "high"),
    ("Wafer handler", (0.55, -1.65, 1.5), "high"),
    ("FOUP load ports", (0.60, -2.45, 1.5), "medium"),
    ("Metrology frame", (0.95, 1.05, 2.2), "medium"),
    ("Base frame", (1.6, 0.0, 0.35), "medium"),
    ("Turbo pumps", (-2.95, 0.2, 1.30), "medium"),
]
