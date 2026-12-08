"""Self-consistency check of the schematic optical path (pure Python, no Blender).

Checks, for the beam segments drawn in the model:
  * angle of incidence on every mirror (computed from params.optical_path())
  * that no beam segment passes through a mirror it is not meant to hit
  * that no two beam segments cross
  * that the illuminator mirrors sit inside the illuminator vessel outline
Run:  python3 euvds/model/verify_optics.py
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(os.path.dirname(HERE))
if PROJECT not in sys.path:
    sys.path.insert(0, PROJECT)

from euvds.model import params as P


def sub(a, b): return (a[0] - b[0], a[1] - b[1])
def dot(a, b): return a[0] * b[0] + a[1] * b[1]
def norm(a):
    l = math.hypot(*a)
    return (a[0] / l, a[1] / l)


def seg_dist(p, a, b):
    """distance from point p to segment ab"""
    ab = sub(b, a)
    t = max(0.0, min(1.0, dot(sub(p, a), ab) / dot(ab, ab)))
    return math.hypot(p[0] - (a[0] + t * ab[0]), p[1] - (a[1] + t * ab[1]))


def seg_seg_dist(a, b, c, d):
    def cross(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    d1, d2, d3, d4 = cross(a, b, c), cross(a, b, d), cross(c, d, a), cross(c, d, b)
    if d1 * d2 < 0 and d3 * d4 < 0:
        return 0.0
    return min(seg_dist(c, a, b), seg_dist(d, a, b), seg_dist(a, c, d), seg_dist(b, c, d))


def inside_polygon(p, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        if (a[1] > p[1]) != (b[1] > p[1]):
            xi = a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if xi > p[0]:
                inside = not inside
    return inside


def check(verbose=True):
    path = P.optical_path()
    names = [p[0] for p in path]
    radii = dict(zip(["IL1", "IL2", "IL3", "IL4", "IL5", "IL6"], P.IL_RADII))
    radii.update(dict(zip(["M1", "M2", "M3", "M4", "M5", "M6"], P.POB_MIRROR_RADII)))
    centres = {n: P.mirror_point(n) for n in radii}
    problems = []
    if verbose:
        print("angle of incidence on every mirror (deg) and mirror normal (x, z):")
    for n in P.mirror_names():
        a = P.incidence_angle(n)
        nx, nz = P.mirror_normal(n)
        if verbose:
            print(f"  {n:3s} {a:5.1f}   normal ({nx:+.3f}, {nz:+.3f})")
        if a > 25.0:
            problems.append(f"{n} has a large angle of incidence ({a:.1f} deg)")
    if verbose:
        print("clearance check (beam centre line vs every mirror it is not meant to hit):")
    for k in range(len(path) - 1):
        a_name, a = path[k]
        b_name, b = path[k + 1]
        for m, r in radii.items():
            if m in (a_name, b_name, a_name.replace("_HIT", ""), b_name.replace("_HIT", "")):
                continue
            n = P.mirror_normal(m)
            t = (-n[1], n[0])            # the mirror seen edge-on: a segment along its tangent
            c = centres[m]
            m0 = (c[0] - r * t[0], c[1] - r * t[1])
            m1 = (c[0] + r * t[0], c[1] + r * t[1])
            d = seg_seg_dist(a, b, m0, m1)
            if d < P.BEAM_R + 0.01:
                problems.append(f"segment {a_name}->{b_name} passes {d * 1000:.0f} mm from {m}")
                if verbose:
                    print(f"  !! segment {a_name}->{b_name} passes {d * 1000:.0f} mm from {m}")
    for k in range(len(path) - 1):
        for j in range(k + 2, len(path) - 1):
            d = seg_seg_dist(path[k][1], path[k + 1][1], path[j][1], path[j + 1][1])
            if d < 2 * P.BEAM_R + 0.01:
                problems.append(f"segments {path[k][0]}->{path[k + 1][0]} and {path[j][0]}->{path[j + 1][0]} cross or touch")
                if verbose:
                    print(f"  !! segments {path[k][0]}->{path[k + 1][0]} and {path[j][0]}->{path[j + 1][0]} come within {d * 1000:.0f} mm")
    for m in ["IL1", "IL2", "IL3", "IL4", "IL5", "IL6"]:
        if not inside_polygon(centres[m], P.ILL_VESSEL):
            problems.append(f"{m} is outside the illuminator vessel outline")
    if verbose:
        print("  no blocking or crossing found" if not problems else "  PROBLEMS: " + "; ".join(problems))
        print("illumination beam angle to the POB axis: %.1f deg" % math.degrees(math.atan2(P.MASK_FIELD[0] - P.IL6[0], P.MASK_FIELD[2] - P.IL6[1])))
        print("mask-to-M1 distance: %.6f m   mask-to-wafer track: %.3f m   M1-to-M2: %.6f m   (vertex to vertex, the patent definition)" % (P.Z_MASK - P.M1[1], P.Z_MASK - P.Z_WAFER, P.M2[1] - P.M1[1]))
        print("the same between the points where the drawn chief ray meets the mirrors: mask-to-M1 %.6f m   M1-to-M2 %.6f m" % (P.Z_MASK - P.M1_HIT[1], P.M2_HIT[1] - P.M1_HIT[1]))
        print("collector: half-angle from plasma %.1f deg (%.2f sr), cone half-angle to IF %.1f deg" % (math.degrees(P.PLASMA_HALF_ANGLE), P.COLLECTOR_SR, math.degrees(P.IF_HALF_ANGLE)))
    return problems


if __name__ == "__main__":
    check()
