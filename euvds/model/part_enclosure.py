"""Enclosure (environmental housing) of the scanner: walls, roof, front panels
with the opening for the FOUP load ports, accent stripe, windows, lettering,
roof filter units, status light and the operator screen.

The exterior styling is the modeller's interpretation: no photographs or
drawings were used, no trade dress or logo of any manufacturer is reproduced,
and the overall dimensions are estimates.  Only the generic lettering carries
a high confidence tag - it is a statement about this model, not about the
machine."""
import math

import bmesh

from euvds.model import euvlib as L
from euvds.model import params as P

SUB = "Enclosure"
B_EST = "my estimate - no published dimension"
X0, X1, Y0, Y1, Z0, Z1 = P.ENV
T = 0.06
Z_PLINTH = 0.10
Z_PANEL = 4.30
Z_STRIPE = 4.40
Z_ROOF = Z1 + 0.06
FRONT_SEAMS = (X0, -3.75, -2.50, -1.25, -0.30, 1.60, X1)
SIDE_SEAMS = tuple(Y0 + T + (Y1 - Y0 - 2 * T) * i / 4 for i in range(5))
BACK_SEAMS = tuple(X0 + (X1 - X0) * i / 6 for i in range(7))
PORT_BAY = (-0.24, 1.54, 0.0, 1.42)        # opening for the three load ports: x0, x1, z0, z1
STYLE = "exterior styling is the modeller's interpretation; overall size is an estimate"


def _materials(M):
    return [M["panel_white"], M["panel_grey"], M["accent_blue"], L.mat("Window_DarkGlass", (0.02, 0.03, 0.05),
                                                                        0.0, 0.08, coat=1.0), M["rack_dark"],
            L.mat("Enclosure_InnerLiner", (0.30, 0.32, 0.35), 0.0, 0.6), M["warning"],
            L.mat("EStop_Red", (0.75, 0.02, 0.02), 0.0, 0.4)]


def _front(C, M):
    bm = bmesh.new()
    yc = Y0 + T / 2
    for (xa, xb) in ((X0, PORT_BAY[0]), (PORT_BAY[1], X1)):
        L.bm_add_box(bm, (xb - xa, T - 0.02, Z_PLINTH), ((xa + xb) / 2, Y0 + 0.02 + (T - 0.02) / 2, Z_PLINTH / 2),
                     None, 0.0, 4)
    for a, b in zip(FRONT_SEAMS[:-1], FRONT_SEAMS[1:]):
        w = b - a - 0.012
        if a == FRONT_SEAMS[4]:                                   # the load-port bay
            zt = PORT_BAY[3]
            L.bm_add_box(bm, (w, T, Z_PANEL - zt), ((a + b) / 2, yc, (zt + Z_PANEL) / 2), None, 0.004, 0)
            L.bm_add_box(bm, (PORT_BAY[0] - a - 0.006, T, zt - Z_PLINTH),
                         ((a + PORT_BAY[0]) / 2, yc, (Z_PLINTH + zt) / 2), None, 0.004, 0)
            L.bm_add_box(bm, (b - PORT_BAY[1] - 0.006, T, zt - Z_PLINTH),
                         ((PORT_BAY[1] + b) / 2, yc, (Z_PLINTH + zt) / 2), None, 0.004, 0)
        else:
            L.bm_add_box(bm, (w, T, Z_PANEL - Z_PLINTH), ((a + b) / 2, yc, (Z_PLINTH + Z_PANEL) / 2), None, 0.004, 0)
        if b - a > 0.6:
            L.bm_add_box(bm, (b - a - 0.40, 0.012, 0.70), ((a + b) / 2, Y0 - 0.003, 2.10), None, 0.0, 3)
        if a != FRONT_SEAMS[4]:
            L.bm_add_box(bm, (0.025, 0.03, 0.40), (b - 0.10, Y0 - 0.02, 1.20), None, 0.004, 4)
    L.bm_add_box(bm, (0.10, 0.012, 0.10), (1.72, Y0 - 0.006, 1.30), None, 0.0, 6)
    L.bm_add_cyl(bm, (1.72, Y0 - 0.012, 1.30), (1.72, Y0 - 0.045, 1.30), 0.032, 24, None, True, 7)
    L.bm_add_box(bm, (X1 - X0, T + 0.005, Z_STRIPE - Z_PANEL), ((X0 + X1) / 2, Y0 - 0.005 + (T + 0.005) / 2,
                                                               (Z_PANEL + Z_STRIPE) / 2), None, 0.0, 2)
    L.bm_add_box(bm, (X1 - X0, T, Z1 - Z_STRIPE), ((X0 + X1) / 2, yc, (Z_STRIPE + Z1) / 2), None, 0.0, 1)
    o = L._new_obj(bm, "ENC_FrontPanels", _materials(M), C["encut"])
    L.meta(o, SUB, "speculative", "Six front panels with a bay for the three FOUP load ports, a window band and a "
           "blue stripe; " + STYLE + ".", B_EST, "Front wall panels (hidden in cut-away views)")
    return o


def _side(C, M, name, x, sign, coll):
    """Side wall between the front and back walls.  sign = -1 for the left wall."""
    bm = bmesh.new()
    yc = (Y0 + Y1) / 2
    xc = x + T / 2
    xo = x + (T if sign > 0 else 0.0)                    # outer face of the wall
    L.bm_add_box(bm, (T - 0.02, Y1 - Y0 - 2 * T, Z_PLINTH),
                 (xo - sign * (0.02 + (T - 0.02) / 2), yc, Z_PLINTH / 2), None, 0.0, 4)
    for a, b in zip(SIDE_SEAMS[:-1], SIDE_SEAMS[1:]):
        L.bm_add_box(bm, (T, b - a - 0.012, Z_PANEL - Z_PLINTH), (xc, (a + b) / 2, (Z_PLINTH + Z_PANEL) / 2),
                     None, 0.004, 0)
    L.bm_add_box(bm, (T + 0.005, Y1 - Y0 - 2 * T, Z_STRIPE - Z_PANEL),
                 (xo - sign * (T - 0.005) / 2, yc, (Z_PANEL + Z_STRIPE) / 2), None, 0.0, 2)
    L.bm_add_box(bm, (T, Y1 - Y0 - 2 * T, Z1 - Z_STRIPE), (xc, yc, (Z_STRIPE + Z1) / 2), None, 0.0, 1)
    for a, b in zip(SIDE_SEAMS[:-1], SIDE_SEAMS[1:]):
        for k in range(6):
            L.bm_add_box(bm, (0.012, b - a - 0.50, 0.035), (xo + sign * 0.003, (a + b) / 2, 3.20 + 0.08 * k),
                         None, 0.0, 4)
    o = L._new_obj(bm, name, _materials(M), coll)
    L.meta(o, SUB, "speculative", "Side wall with vent grilles; " + STYLE + ".", B_EST, "Side wall of the enclosure")
    return o


def _back(C, M):
    bm = bmesh.new()
    yc = Y1 - T / 2
    L.bm_add_box(bm, (X1 - X0, T - 0.02, Z_PLINTH), ((X0 + X1) / 2, Y1 - 0.02 - (T - 0.02) / 2, Z_PLINTH / 2),
                 None, 0.0, 4)
    for a, b in zip(BACK_SEAMS[:-1], BACK_SEAMS[1:]):
        L.bm_add_box(bm, (b - a - 0.012, T, Z_PANEL - Z_PLINTH), ((a + b) / 2, yc, (Z_PLINTH + Z_PANEL) / 2),
                     None, 0.004, 0)
    L.bm_add_box(bm, (X1 - X0, T + 0.005, Z_STRIPE - Z_PANEL), ((X0 + X1) / 2, Y1 + 0.005 - (T + 0.005) / 2,
                                                               (Z_PANEL + Z_STRIPE) / 2), None, 0.0, 2)
    L.bm_add_box(bm, (X1 - X0, T, Z1 - Z_STRIPE), ((X0 + X1) / 2, yc, (Z_STRIPE + Z1) / 2), None, 0.0, 1)
    L.bm_add_box(bm, (X1 - X0 - 2 * T, 0.012, Z1 - Z_PLINTH), ((X0 + X1) / 2, Y1 - T - 0.006,
                                                              (Z_PLINTH + Z1) / 2), None, 0.0, 5)
    o = L._new_obj(bm, "ENC_BackWall", _materials(M), C["enclosure"])
    L.meta(o, SUB, "speculative", "Back wall with a dark inner liner that gives the cut-away views a backdrop; "
           + STYLE + ".", B_EST, "Back wall of the enclosure")
    return o


def build(C, M):
    _front(C, M)
    _side(C, M, "ENC_LeftWall", X0, -1.0, C["encut"])
    _side(C, M, "ENC_RightWall", X1 - T, 1.0, C["enclosure"])
    _back(C, M)

    # ------------------------------------------------------------ roof, filter units, status light
    bm = bmesh.new()
    L.bm_add_box(bm, (X1 - X0 + 0.04, Y1 - Y0 + 0.04, 0.06), ((X0 + X1) / 2, (Y0 + Y1) / 2, Z1 + 0.03), None, 0.006, 0)
    for x in (-3.60, -1.20, 1.20):
        for y in (-1.00, 0.60):
            L.bm_add_box(bm, (1.20, 0.60, 0.25), (x, y, Z_ROOF + 0.125), None, 0.01, 1)
            L.bm_add_box(bm, (1.00, 0.42, 0.012), (x, y, Z_ROOF + 0.256), None, 0.0, 2)
    o = L._new_obj(bm, "ENC_Roof", [M["panel_grey"], M["panel_white"], M["rack_dark"]], C["encut"])
    L.meta(o, SUB, "speculative", "Roof slab with six filter fan units; " + STYLE + ".", B_EST,
           "Roof with filter fan units (hidden in cut-away views)")
    bm = bmesh.new()
    sx, sy = 2.30, -2.45
    L.bm_add_cyl(bm, (sx, sy, Z_ROOF), (sx, sy, Z_ROOF + 0.20), 0.02, 16, None, True, 0)
    for k, mi in enumerate((1, 2, 3)):
        L.bm_add_cyl(bm, (sx, sy, Z_ROOF + 0.20 + 0.07 * k), (sx, sy, Z_ROOF + 0.27 + 0.07 * k), 0.04, 24, None, True, mi)
    o = L._new_obj(bm, "ENC_StatusLight", [M["steel_brushed"], M["led_green"], M["led_amber"], M["led_red"]], C["encut"])
    L.meta(o, SUB, "speculative", "A signal tower is common on clean-room equipment; it is invented here.", B_EST,
           "Status light tower (green / amber / red)")

    # ------------------------------------------------------------ lettering (generic, no manufacturer marks)
    o = L.text3d("ENC_Label_Main", "EUV LITHOGRAPHY SCANNER", 0.26, (-2.65, Y0 - 0.002, 3.72), (math.pi / 2, 0, 0),
                 M["label"], C["encut"], extrude=0.002)
    L.meta(o, SUB, "high", "Generic lettering that states what this model is; it is not a marking of any real "
           "machine.", "this model", "Main lettering on the front panels")
    o = L.text3d("ENC_Label_Sub", "SCHEMATIC MODEL  -  NOT A PRODUCT MODEL", 0.11, (-2.65, Y0 - 0.002, 3.42),
                 (math.pi / 2, 0, 0), M["label"], C["encut"], extrude=0.002)
    L.meta(o, SUB, "high", "Generic lettering that states what this model is; it is not a marking of any real "
           "machine.", "this model", "Second line of lettering on the front panels")

    # ------------------------------------------------------------ operator screen on the front wall
    bm = bmesh.new()
    hx, hz = 2.10, 1.55
    L.bm_add_box(bm, (0.56, 0.04, 0.36), (hx, Y0 - 0.03, hz), None, 0.006, 0)
    L.bm_add_box(bm, (0.50, 0.006, 0.30), (hx, Y0 - 0.052, hz), None, 0.0, 1)
    L.bm_add_box(bm, (0.06, 0.05, 0.22), (hx, Y0 - 0.03, hz - 0.21), None, 0.0, 0)
    L.bm_add_box(bm, (0.50, 0.16, 0.02), (hx, Y0 - 0.10, hz - 0.26), None, 0.004, 0)
    L.bm_add_box(bm, (0.40, 0.12, 0.008), (hx, Y0 - 0.10, hz - 0.246), None, 0.0, 2)
    o = L._new_obj(bm, "ENC_OperatorScreen", [M["rack_dark"], M["screen"], M["black"]], C["encut"])
    L.meta(o, SUB, "speculative", "An operator console is plausible; its place and shape are invented.", B_EST,
           "Operator screen with keyboard shelf (hidden in cut-away views)")
