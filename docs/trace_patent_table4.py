"""Meridional ray trace of the two Code-V prescriptions in Zeiss patent US 7,973,908 B2.

Investigation aid for docs/DESIGN_GATE_INVESTIGATION.md.  It is not part of the euvds
package and nothing in run_all.py calls it.  Run it from anywhere: python3 docs/trace_patent_table4.py  Units: mm.  The optical axis is z,
the object plane is z = 0 and z grows in the direction of the first ray segment.  Code-V
convention: the thickness on a row is the axial distance from that surface's vertex to the
next surface's vertex; a positive radius puts the centre of curvature at larger z.
The asphere is z = c r^2 / (1 + sqrt(1 - (1 + k) c^2 r^2)) + A r^4 + ... + G r^16.

The chief ray of a field point is the ray that, after M1 and M2, passes through the centre
of the aperture stop; its starting slope is solved for, not assumed.
"""
import math

# name, radius, thickness to the next surface, (K, A, B, C, D, E, F, G)
TABLE2 = [
    ("Object", None, 1351.812, None),
    ("M1", -1609.941, -862.328, (4.23267e-01, 0.0, -2.71320e-18, -3.71861e-23, 3.51126e-28, -1.77767e-33, 3.61049e-39, 0.0)),
    ("M2", -32274.534, 341.926, (0.0, -4.17915e-10, -1.15185e-15, -1.14119e-20, 8.38563e-25, -4.09092e-29, 8.42185e-34, 0.0)),
    ("STOP", None, 170.402, None),
    ("M3", 362.594, -412.328, (0.0, -4.10814e-09, -1.63054e-15, 8.77156e-19, -3.23574e-22, 5.86002e-26, -3.98152e-30, 0.0)),
    ("M4", 655.909, 865.517, (0.0, 4.63505e-12, 2.65424e-17, 1.07460e-22, -4.81883e-28, 6.95403e-33, -1.87310e-38, 0.0)),
    ("M5", 502.855, -303.188, (0.0, 1.55594e-08, 2.38130e-13, -1.22439e-17, 9.52770e-21, -2.65653e-24, 4.10045e-28, 0.0)),
    ("M6", 379.839, 348.188, (0.0, 1.21305e-10, 1.19693e-15, 9.38799e-21, 6.68586e-26, 1.78686e-30, -5.29356e-35, 0.0)),
    ("Image", None, 0.0, None),
]
TABLE2_ANGLES = [3.05, 11.95, 17.44, 5.39, 10.33, 4.24]

# The C column of Table 4 was lost in the text extraction of the patent page; C = 0 here.
TABLE4 = [
    ("Object", None, 1369.621, None),
    ("M1", -1565.388, -842.669, (3.63157e-01, 0.0, -3.02378e-18, 0.0, 3.26430e-28, -1.70632e-33, 3.55014e-39, 0.0)),
    ("M2", -15703.249, 328.922, (0.0, -4.74840e-10, -1.15814e-15, 0.0, 9.92209e-25, -5.68771e-29, 1.32214e-33, 0.0)),
    ("STOP", None, 163.747, None),
    ("M3", 352.189, -392.669, (0.0, -4.75853e-09, -8.77224e-15, 0.0, -7.05786e-22, 1.26194e-25, -8.94279e-30, 0.0)),
    ("M4", 626.221, 828.048, (0.0, 5.58470e-12, 3.44256e-17, 0.0, -1.49569e-28, 7.03255e-33, -1.85310e-38, 0.0)),
    ("M5", 473.887, -285.379, (0.0, 1.63993e-08, 3.15576e-13, 0.0, 1.02591e-20, -3.10467e-24, 5.68288e-28, 0.0)),
    ("M6", 360.755, 330.379, (0.0, 1.47089e-10, 1.59277e-15, 0.0, 1.02063e-25, 3.43323e-30, -1.09955e-34, 0.0)),
    ("Image", None, 0.0, None),
]
TABLE4_ANGLES = [3.15, 12.03, 17.31, 5.34, 10.25, 4.23]


def build(rows):
    z = 0.0
    out = {}
    for name, radius, thickness, coefs in rows:
        out[name] = (z, radius, coefs)
        z += thickness
    return out


def sag(r, c, k, poly):
    disc = 1.0 - (1.0 + k) * c * c * r * r
    if disc <= 0.0:
        raise ValueError("ray beyond the asphere")
    s = c * r * r / (1.0 + math.sqrt(disc))
    p = r * r
    for a in poly:
        p *= r * r
        s += a * p
    return s


def dsag(r, c, k, poly):
    disc = 1.0 - (1.0 + k) * c * c * r * r
    d = c * r / math.sqrt(disc)
    p = r * r * r
    n = 4
    for a in poly:
        d += n * a * p
        p *= r * r
        n += 2
    return d


def reflect(y0, z0, dy, dz, surf):
    zv, radius, coefs = surf
    c = 1.0 / radius
    k, poly = coefs[0], coefs[1:]
    t = (zv - z0) / dz
    for _ in range(300):
        y = y0 + t * dy
        z = z0 + t * dz
        f = z - zv - sag(y, c, k, poly)
        fp = dz - dsag(y, c, k, poly) * dy
        dt = f / fp
        t -= dt
        if abs(dt) < 1e-13:
            break
    y = y0 + t * dy
    z = z0 + t * dz
    m = dsag(y, c, k, poly)
    nx, nz = -m, 1.0
    nn = math.hypot(nx, nz)
    nx, nz = nx / nn, nz / nn
    dot = dy * nx + dz * nz
    ang = math.degrees(math.acos(min(1.0, abs(dot))))
    return y, z, dy - 2.0 * dot * nx, dz - 2.0 * dot * nz, ang


def bisect(f, a, b, tol=1e-10, it=120):
    fa, fb = f(a), f(b)
    if fa * fb > 0:
        raise ValueError("no sign change: %r %r" % (fa, fb))
    for _ in range(it):
        m = 0.5 * (a + b)
        fm = f(m)
        if fa * fm <= 0:
            b, fb = m, fm
        else:
            a, fa = m, fm
        if abs(b - a) < tol:
            break
    return 0.5 * (a + b)


def to_stop(S, y_obj, slope):
    y, z = y_obj, 0.0
    dy, dz = slope, 1.0
    n = math.hypot(dy, dz)
    dy, dz = dy / n, dz / n
    hits = []
    for name in ("M1", "M2"):
        y, z, dy, dz, ang = reflect(y, z, dy, dz, S[name])
        hits.append((name, y, z, ang, dz))
    zs = S["STOP"][0]
    t = (zs - z) / dz
    return hits, y + t * dy, zs, dy, dz


def slope_for(S, y_obj, h_stop):
    """Start slope of the ray from (y_obj, 0) that crosses the stop plane at h_stop (secant)."""
    def g(s):
        hits, ys, zs, dy, dz = to_stop(S, y_obj, s)
        if dz < 0.5:
            raise ValueError("the ray leaves M2 away from the stop")
        return ys - h_stop
    s0 = 0.0009 * y_obj
    s1 = s0 + 0.005
    g0, g1 = g(s0), g(s1)
    for _ in range(80):
        if abs(g1) < 1e-11:
            return s1
        if g1 == g0:
            break
        s2 = s1 - g1 * (s1 - s0) / (g1 - g0)
        s2 = max(-0.30, min(0.35, s2))
        s0, g0 = s1, g1
        s1, g1 = s2, g(s2)
    raise ValueError("secant did not converge for y_obj %r h_stop %r" % (y_obj, h_stop))


def trace(S, y_obj, h_stop):
    s = slope_for(S, y_obj, h_stop)
    hits, y, z, dy, dz = to_stop(S, y_obj, s)
    for name in ("M3", "M4", "M5", "M6"):
        y, z, dy, dz, ang = reflect(y, z, dy, dz, S[name])
        hits.append((name, y, z, ang, dz))
    zi = S["Image"][0]
    t = (zi - z) / dz
    return hits, y + t * dy, (dy, dz), s


def report(title, rows, angles, na):
    S = build(rows)
    print("=====", title)
    print("vertex z (mm):", ", ".join("%s %.3f" % (k, v[0]) for k, v in S.items()))
    y_obj = bisect(lambda yo: trace(S, yo, 0.0)[0][0][3] - angles[0], 1.0, 250.0)
    hits, yi, d, s = trace(S, y_obj, 0.0)
    print("field height at the object from the M1 incidence angle: %.3f mm (start slope %.5f)" % (y_obj, s))
    print("chief ray: image height %.4f mm, magnification %.5f" % (yi, yi / y_obj))
    for (name, y, z, ang, dz), ref in zip(hits, angles):
        print("  %s  hit y = %8.3f mm  z = %9.3f mm  incidence = %6.3f deg  (patent table: %.2f)  dz after = %+.4f"
              % (name, y, z, ang, ref, dz))
    def na_gap(hh):
        # a stop height the solver cannot reach is above the NA that is being looked for
        try:
            return abs(trace(S, y_obj, hh)[2][0]) - na
        except ValueError:
            return 1.0
    h = bisect(na_gap, 0.001, 120.0)
    hits_m, yi_m, d_m, _ = trace(S, y_obj, h)
    print("stop height for image-side NA %.2f: %.3f mm (stop lies %.1f mm before M3)" % (na, h, S["M3"][0] - S["STOP"][0]))
    print("marginal ray: image height %.6f mm, transverse error %.4f um, NA %.5f" % (yi_m, 1e3 * (yi_m - yi), abs(d_m[0])))
    for (name, y, z, ang, dz) in hits_m:
        print("  %s  marginal hit y = %8.3f mm  incidence = %6.3f deg" % (name, y, ang))


if __name__ == "__main__":
    report("embodiment 1, Table 2 (NA 0.25 stated)", TABLE2, TABLE2_ANGLES, 0.25)
    report("embodiment 2, Table 4 (the source of the four reference numbers)", TABLE4, TABLE4_ANGLES, 0.25)
