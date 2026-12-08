"""Search for a planar, physically sensible illuminator layout (pure Python).

A mirror hit near normal incidence sends the beam back within 2*theta of the
reverse direction, so a real illuminator is a zig-zag between mirrors that face
each other.  This script looks for mirror positions (in the XZ plane) that keep
every angle of incidence in a plausible range, keep the mirrors inside the
illuminator vessel and keep the beam clear of mirrors it is not meant to hit.

Mirrors:  IL1 condenser, IL2 field facet, IL3 pupil facet, IL4-IL6 relay mirrors.
IL1 lies on the source axis, IL6 is fixed by the POB neck / reticle geometry.
"""
import math
import random
import sys

IF = (-2.10, 2.00)
MASK = (-0.080, 3.40)
IL6 = (-0.233, 2.68)
POLY = [(-1.98, 1.62), (-0.60, 1.62), (-0.60, 2.60), (-0.185, 2.60), (-0.185, 3.25), (-1.98, 3.25)]
RAD = [0.15, 0.18, 0.16, 0.09, 0.07, 0.03]      # IL1..IL6 clear radii
BEAM_R = 0.012
NAMES = ["IL1", "IL2", "IL3", "IL4", "IL5", "IL6"]


def sub(a, b): return (a[0] - b[0], a[1] - b[1])
def dot(a, b): return a[0] * b[0] + a[1] * b[1]
def length(a): return math.hypot(a[0], a[1])


def seg_dist(p, a, b):
    ab = sub(b, a)
    t = max(0.0, min(1.0, dot(sub(p, a), ab) / dot(ab, ab)))
    return length((p[0] - a[0] - t * ab[0], p[1] - a[1] - t * ab[1]))


def seg_seg(a, b, c, d):
    def cross(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    if cross(a, b, c) * cross(a, b, d) < 0 and cross(c, d, a) * cross(c, d, b) < 0:
        return 0.0
    return min(seg_dist(c, a, b), seg_dist(d, a, b), seg_dist(a, c, d), seg_dist(b, c, d))


def inside_margin(p, r):
    """signed distance to the polygon boundary (positive inside), minus r"""
    n = len(POLY)
    best = 1e9
    inside = False
    for i in range(n):
        a, b = POLY[i], POLY[(i + 1) % n]
        best = min(best, seg_dist(p, a, b))
        if (a[1] > p[1]) != (b[1] > p[1]):
            xi = a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if xi > p[0]:
                inside = not inside
    return (best if inside else -best) - r


def angles(pts):
    path = [IF] + pts + [IL6, MASK]
    out = []
    for k in range(1, len(path) - 1):
        d_in = sub(path[k], path[k - 1])
        d_out = sub(path[k + 1], path[k])
        c = dot(d_in, d_out) / (length(d_in) * length(d_out))
        out.append((180.0 - math.degrees(math.acos(max(-1.0, min(1.0, c))))) / 2.0)
    return out


def cost(pts, detail=False):
    path = [IF] + pts + [IL6, MASK]
    th = angles(pts)
    c = max(th) + 0.05 * sum(th) + 0.3 * sum(length(sub(path[k + 1], path[k])) for k in range(len(path) - 1))
    pen = []
    for k, p in enumerate(pts):
        m = inside_margin(p, RAD[k] + 0.025)
        if m < 0:
            pen.append(-m * 400)
    n = len(path)
    for k in range(n - 1):
        a, b = path[k], path[k + 1]
        if length(sub(b, a)) < 0.15:
            pen.append((0.15 - length(sub(b, a))) * 300)
        for j in range(1, n - 1):
            if j in (k, k + 1):
                continue
            d = seg_dist(path[j], a, b) - RAD[j - 1] - BEAM_R
            if d < 0.03:
                pen.append((0.03 - d) * 400)
        for j in range(k + 2, n - 1):
            d = seg_seg(a, b, path[j], path[j + 1]) - 2 * BEAM_R
            if d < 0.04:
                pen.append((0.04 - d) * 400)
    for j in range(1, n - 1):
        for k in range(j + 2, n - 1):
            d = length(sub(path[j], path[k])) - RAD[j - 1] - RAD[k - 1]
            if d < 0.03:
                pen.append((0.03 - d) * 400)
    for t in th:
        if t < 6.0:
            pen.append((6.0 - t) * 20)
    c += sum(pen)
    if detail:
        return c, th, pen
    return c


def random_start(rng):
    pts = []
    while len(pts) < 5:
        p = (rng.uniform(-1.9, -0.25), rng.uniform(1.7, 3.15))
        if inside_margin(p, 0.12) > 0:
            pts.append(p)
    pts[0] = (min(-1.05, max(-1.45, pts[0][0])), 2.00)
    return pts


HAND = [
    [(-1.05, 2.00), (-1.75, 2.75), (-0.88, 2.52), (-0.81, 2.144), (-0.31, 3.01)],
    [(-1.422, 2.000), (-1.775, 2.258), (-0.793, 2.082), (-1.097, 2.003), (-0.280, 3.155)],
    [(-1.10, 2.00), (-1.78, 2.45), (-0.95, 2.35), (-1.35, 3.05), (-0.80, 2.30)],
    [(-1.30, 2.00), (-1.80, 2.30), (-1.05, 2.20), (-1.40, 2.90), (-0.75, 2.35)],
]


def optimise(seed, iters=40000, start=None):
    rng = random.Random(seed)
    pts = list(start) if start else random_start(rng)
    best = cost(pts)
    step = 0.25 if not start else 0.08
    for it in range(iters):
        if it % 2500 == 0 and it:
            step = max(0.003, step * 0.6)
        cand = list(pts)
        i = rng.randrange(5)
        if i == 0:
            cand[0] = (min(-1.05, max(-1.45, cand[0][0] + rng.gauss(0, step))), 2.00)
        else:
            cand[i] = (cand[i][0] + rng.gauss(0, step), cand[i][1] + rng.gauss(0, step))
        c = cost(cand)
        if c < best:
            best, pts = c, cand
    return best, pts


if __name__ == "__main__":
    results = []
    for s, h in enumerate(HAND):
        results.append(optimise(100 + s, start=h))
    for seed in range(int(sys.argv[1]) if len(sys.argv) > 1 else 16):
        results.append(optimise(seed))
    results.sort(key=lambda t: t[0])
    for b, p in results[:5]:
        c, th, pen = cost(p, True)
        print("cost %.2f  max %.1f  angles %s  pen %.2f" % (c, max(th), " ".join("%.1f" % t for t in th), sum(pen)))
        print("   " + "  ".join("%s (%.3f, %.3f)" % (NAMES[i], q[0], q[1]) for i, q in enumerate(p + [IL6])))
