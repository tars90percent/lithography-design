"""Wafer handling: FOUP load ports, atmospheric wafer handler with two robot
arms, airlock (load lock) and vacuum wafer handler with two robot arms.

Everything here sits in front of the wafer stage (towards -Y) and is collected
in FRONT_EQUIPMENT so that it can be hidden in the cut-away views, where it
would otherwise cover the stages.
"""
import bmesh

from euvds.model import euvlib as L
from euvds.model import params as P

SUB = "Wafer handling"
B_CUST = "US CBP ruling NY N336802 (wafer handling module of an EXE:5000: FOUP loading dock, atmospheric wafer " \
         "handler with two robot arms, airlock, vacuum wafer handler with two robot arms)"
B_ASML = "ASML EUV lithography systems page (wafers enter through an air lock, wafer handler robot arms)"
B_EST = "my estimate - no published dimension"
PORT_X = (0.05, 0.65, 1.25)
Y_FRONT = P.ENV[2]          # enclosure front face (-2.75)


def build(C, M):
    H = C["handlers"]

    # ------------------------------------------------------------ FOUP load ports
    for k, x in enumerate(PORT_X):
        bm = bmesh.new()
        L.bm_add_box(bm, (0.44, 0.42, 0.92), (x, Y_FRONT - 0.21, 0.46))
        L.bm_add_box(bm, (0.46, 0.46, 0.03), (x, Y_FRONT - 0.23, 0.935))
        L.bm_add_box(bm, (0.44, 0.04, 0.40), (x, Y_FRONT + 0.02, 1.12))
        o = L._new_obj(bm, f"WH_LoadPort_{k + 1}", M["panel_grey"], H)
        L.meta(o, SUB, "medium", "FOUP load ports are standard; the number (three) and the positions are my choice.",
               B_CUST, "FOUP load port (pedestal, dock plate and port door frame)")
        o = L.box(f"WH_FOUP_{k + 1}", (0.40, 0.36, 0.34), (x, Y_FRONT - 0.23, 1.12), M["foup"], H, bevel=0.01)
        L.meta(o, SUB, "medium", "A FOUP holds 300 mm wafers; the shell is drawn semi-transparent.", B_CUST,
               "FOUP on the load port")
        if k == 1:
            bm = bmesh.new()
            for j in range(6):
                L.bm_add_cyl(bm, (x, Y_FRONT - 0.23, 1.00 + 0.04 * j), (x, Y_FRONT - 0.23, 1.001 + 0.04 * j), 0.15, 32)
            o = L._new_obj(bm, "WH_FOUP_2_Wafers", M["silicon"], H)
            L.meta(o, SUB, "medium", "Six of the 25 slots are drawn.", B_EST, "Wafers inside FOUP 2")

    # ------------------------------------------------------------ atmospheric wafer handler (two arms)
    bx, by = 0.65, -2.15
    bm = bmesh.new()
    L.bm_add_cyl(bm, (bx, by, 0.0), (bx, by, 0.95), 0.09, 24)
    L.bm_add_box(bm, (0.24, 0.24, 0.12), (bx, by, 1.01))
    o = L._new_obj(bm, "WH_AtmosphericHandler_Base", M["rack"], H)
    L.meta(o, SUB, "medium", "An atmospheric wafer handler with two robot arms is documented (for the EXE:5000; "
           "the NXE class uses the same idea); the shape is generic.", B_CUST, "Atmospheric wafer handler base")
    bm = bmesh.new()
    L.bm_add_box(bm, (0.10, 0.50, 0.04), (bx, by - 0.25, 1.06))
    L.bm_add_box(bm, (0.32, 0.12, 0.008), (bx, by - 0.52, 1.084))
    o = L._new_obj(bm, "WH_AtmosphericHandler_Arm1", M["alu"], H)
    L.meta(o, SUB, "low", "Arm 1 reaches towards the load ports; its pose is invented.", B_CUST,
           "Arm 1 of the atmospheric wafer handler (towards the load ports)")
    bm = bmesh.new()
    L.bm_add_box(bm, (0.10, 0.45, 0.04), (bx, by + 0.23, 1.10))
    L.bm_add_box(bm, (0.32, 0.12, 0.008), (bx, by + 0.48, 1.124))
    o = L._new_obj(bm, "WH_AtmosphericHandler_Arm2", M["alu"], H)
    L.meta(o, SUB, "low", "Arm 2 reaches towards the airlock; its pose is invented.", B_CUST,
           "Arm 2 of the atmospheric wafer handler (towards the airlock)")
    o = L.cyl("WH_AtmosphericHandler_Wafer", 0.15, 0.001, (bx, by + 0.50, 1.1295), M["silicon"], H, segs=32)
    L.meta(o, SUB, "medium", "Wafer on the end effector of arm 2.", B_EST, "Wafer carried by the atmospheric handler")

    # ------------------------------------------------------------ airlock (load lock)
    ax0, ax1, ay0, ay1, az0, az1 = 0.35, 0.95, -1.55, -0.85, 0.90, 1.30
    body, front = L.shell_box("WH_Airlock", ax0, ax1, ay0, ay1, az0, az1, 0.012, M["steel_vac"], H, front_coll=H)
    L.meta(body, SUB, "medium", "Wafers enter and leave the vacuum through an airlock; its size and place are "
           "my construction.", B_ASML, "Airlock (load lock) between the atmospheric handler and the wafer chamber")
    L.meta(front, SUB, "low", "Door of the airlock on the atmospheric side.", B_EST, "Airlock door (atmospheric side)")
    for nm, y, note in (("WH_GateValve_AtmosphereSide", ay0 - 0.015, "Gate valve on the atmospheric side."),
                        ("WH_GateValve_VacuumSide", ay1 + 0.015, "Gate valve between the airlock and the wafer chamber.")):
        o = L.box(nm, (0.52, 0.03, 0.34), (0.65, y, 1.10), M["steel_brushed"], H)
        L.meta(o, SUB, "low", note + "  Shape is generic.", B_EST, "Gate valve of the airlock")
    o = L.box("WH_Airlock_Slot", (0.36, 0.50, 0.01), (0.65, -1.20, 0.96), M["alu"], H)
    L.meta(o, SUB, "speculative", "Wafer slot inside the airlock is invented.", B_EST, "Wafer slot in the airlock")
    o = L.cyl("WH_Airlock_Wafer", 0.15, 0.001, (0.65, -1.20, 0.9665), M["silicon"], H, segs=32)
    L.meta(o, SUB, "medium", "Wafer waiting in the airlock.", B_EST, "Wafer in the airlock")

    # ------------------------------------------------------------ vacuum wafer handler (two arms)
    vx, vy = 0.65, -0.60
    bm = bmesh.new()
    L.bm_add_cyl(bm, (vx, vy, 0.85), (vx, vy, 1.02), 0.06, 24)
    L.bm_add_box(bm, (0.16, 0.16, 0.06), (vx, vy, 1.05))
    o = L._new_obj(bm, "WH_VacuumHandler_Base", M["rack"], H)
    L.meta(o, SUB, "medium", "A vacuum wafer handler with two robot arms is documented (EXE:5000); the shape and "
           "position are generic.", B_CUST, "Vacuum wafer handler base (inside the wafer chamber)")
    for k, (dy, dz) in enumerate(((0.20, 1.09), (0.22, 1.07))):
        bm = bmesh.new()
        L.bm_add_box(bm, (0.07, 0.34, 0.02), (vx, vy + dy, dz))
        L.bm_add_box(bm, (0.32, 0.12, 0.006), (vx, vy + dy + 0.20, dz + 0.013))
        o = L._new_obj(bm, f"WH_VacuumHandler_Arm{k + 1}", M["alu"], H)
        L.meta(o, SUB, "low", "Arm pose is invented.", B_CUST, f"Arm {k + 1} of the vacuum wafer handler")
    o = L.cyl("WH_VacuumHandler_Wafer", 0.15, 0.001, (vx, vy + 0.42, 1.1105), M["silicon"], H, segs=32)
    L.meta(o, SUB, "medium", "Wafer on the end effector of the vacuum handler.", B_EST, "Wafer carried by the vacuum handler")
