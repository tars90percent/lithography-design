"""
euvlib.py - procedural modelling helpers for the EUV lithography machine model.

Blender 4.2 LTS, run headless:  blender -b -P euvds/model/build_euv.py

Everything is built with bmesh so the script has no external dependencies.
Units are metres, Z is up, the machine front (wafer load ports) faces -Y.

Confidence tagging
------------------
Every part created through this library is tagged with `meta()`:
    confidence  high | medium | low | speculative
    note        what exactly is uncertain
    basis       where the part's existence / function is documented
The object colour (ob.color) is set to the confidence colour so that a
view layer with the "Confidence" override material shows a heat map.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

CONF_COLORS = {
    "high": (0.05, 0.60, 0.15, 1.0),        # green
    "medium": (1.00, 0.85, 0.00, 1.0),      # yellow
    "low": (1.00, 0.30, 0.00, 1.0),         # orange
    "speculative": (0.75, 0.05, 0.60, 1.0), # magenta
}
REGISTER = []          # object names, in creation order
_colls = {}
_mats = {}


# --------------------------------------------------------------------------
# collections / metadata
# --------------------------------------------------------------------------
def collection(name, parent=None):
    if name in _colls:
        return _colls[name]
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    _colls[name] = c
    return c


def meta(ob, subsystem, confidence, note="", basis="", desc=""):
    """Tag an object with its subsystem and how confident we are about it."""
    assert confidence in CONF_COLORS, confidence
    ob["subsystem"] = subsystem
    ob["confidence"] = confidence
    ob["uncertainty_note"] = note
    ob["basis"] = basis
    ob["description"] = desc
    ob.color = CONF_COLORS[confidence]
    REGISTER.append(ob.name)
    return ob


# --------------------------------------------------------------------------
# materials
# --------------------------------------------------------------------------
def mat(name, color=(0.8, 0.8, 0.8), metallic=0.0, rough=0.5, emission=None,
        strength=0.0, alpha=1.0, transmission=0.0, ior=1.45, coat=0.0):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Metallic"].default_value = metallic
    b.inputs["Roughness"].default_value = rough
    if emission is not None:
        b.inputs["Emission Color"].default_value = (*emission, 1.0)
        b.inputs["Emission Strength"].default_value = strength
    if alpha < 1.0:
        b.inputs["Alpha"].default_value = alpha
    if transmission > 0.0:
        b.inputs["Transmission Weight"].default_value = transmission
        b.inputs["IOR"].default_value = ior
    if coat > 0.0:
        b.inputs["Coat Weight"].default_value = coat
    m.diffuse_color = (*color, 1.0)
    _mats[name] = m
    return m


def glow_mat(name, color, strength=4.0, opacity=0.5):
    """Emissive + transparent mix, used for light cones and beams."""
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    mix = nt.nodes.new("ShaderNodeMixShader")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    mix.inputs[0].default_value = opacity
    nt.links.new(tr.outputs[0], mix.inputs[1])
    nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    m.diffuse_color = (*color, opacity)
    _mats[name] = m
    return m


# --------------------------------------------------------------------------
# orientation helpers
# --------------------------------------------------------------------------
def axis_matrix(axis):
    """3x3 rotation taking local +Z onto `axis`.

    For 'X', '-X', 'Z' and vectors in the XZ plane the local Y axis stays
    aligned with world Y, so a half-lathe (local phi in [0, pi]) is the
    world-space y >= 0 half.
    """
    if isinstance(axis, Matrix):
        return axis.to_3x3()
    if isinstance(axis, str):
        table = {
            "Z": ((1, 0, 0), (0, 1, 0), (0, 0, 1)),
            "-Z": ((1, 0, 0), (0, -1, 0), (0, 0, -1)),
            "X": ((0, 0, 1), (0, 1, 0), (-1, 0, 0)),
            "-X": ((0, 0, -1), (0, 1, 0), (1, 0, 0)),
            "Y": ((1, 0, 0), (0, 0, 1), (0, -1, 0)),
            "-Y": ((1, 0, 0), (0, 0, -1), (0, 1, 0)),
        }
        return Matrix(table[axis])
    z = Vector(axis).normalized()
    return Vector((0, 0, 1)).rotation_difference(z).to_matrix()


def frame_from_normal(normal, up=(0, 0, 1)):
    """Rotation whose local +Z is `normal` and whose local +Y is as close to
    `up` as possible."""
    z = Vector(normal).normalized()
    u = Vector(up)
    if abs(z.dot(u)) > 0.999:
        u = Vector((0, 1, 0)) if abs(z.y) < 0.9 else Vector((1, 0, 0))
    x = u.cross(z).normalized()
    y = z.cross(x).normalized()
    return Matrix((x, y, z)).transposed()


# --------------------------------------------------------------------------
# low level bmesh helpers
# --------------------------------------------------------------------------
def _merge(dst, src, mat_idx=None):
    """Append bmesh `src` into bmesh `dst` and free `src`."""
    if mat_idx is not None:
        for f in src.faces:
            f.material_index = mat_idx
    me = bpy.data.meshes.new("_tmp_merge")
    src.to_mesh(me)
    src.free()
    dst.from_mesh(me)
    bpy.data.meshes.remove(me)


def bm_add_box(bm, size, center=(0, 0, 0), rot=None, bevel=0.0, mat_idx=0):
    t = bmesh.new()
    bmesh.ops.create_cube(t, size=1.0)
    bmesh.ops.scale(t, vec=Vector(size), verts=t.verts[:])
    if bevel > 0.0:
        bmesh.ops.bevel(t, geom=t.edges[:], offset=bevel, segments=2,
                        affect='EDGES', profile=0.5)
    M = Matrix.Translation(Vector(center))
    if rot is not None:
        M = M @ (rot.to_4x4() if len(rot) == 3 else rot)
    t.transform(M)
    _merge(bm, t, mat_idx)


def bm_add_cyl(bm, p0, p1, r, segs=12, r2=None, caps=True, mat_idx=0):
    p0 = Vector(p0)
    p1 = Vector(p1)
    d = p1 - p0
    L = d.length
    if L < 1e-9:
        return
    t = bmesh.new()
    bmesh.ops.create_cone(t, cap_ends=caps, cap_tris=False, segments=segs,
                          radius1=r, radius2=r if r2 is None else r2, depth=L)
    dn = d / L
    if dn.z < -0.999999:
        rot = Matrix.Rotation(math.pi, 4, 'X')
    else:
        rot = Vector((0, 0, 1)).rotation_difference(dn).to_matrix().to_4x4()
    t.transform(Matrix.Translation((p0 + p1) / 2) @ rot)
    _merge(bm, t, mat_idx)


def bm_add_tube(bm, pts, r, segs=10, fillet=0.0, fsegs=5, caps=True, mat_idx=0):
    path = fillet_path(pts, fillet, fsegs) if fillet > 0 else [Vector(p) for p in pts]
    t = bmesh.new()
    rings = []
    N = None
    T_prev = None
    for i, p in enumerate(path):
        if i == 0:
            T = (path[1] - path[0]).normalized()
        elif i == len(path) - 1:
            T = (path[-1] - path[-2]).normalized()
        else:
            T = (path[i + 1] - path[i - 1]).normalized()
        if N is None:
            up = Vector((0, 0, 1)) if abs(T.z) < 0.9 else Vector((1, 0, 0))
            N = T.cross(up).normalized()
        else:
            N = (T_prev.rotation_difference(T) @ N).normalized()
        B = T.cross(N).normalized()
        rings.append([t.verts.new(p + r * (math.cos(a) * N + math.sin(a) * B))
                      for a in (2 * math.pi * k / segs for k in range(segs))])
        T_prev = T
    for i in range(len(rings) - 1):
        for k in range(segs):
            k2 = (k + 1) % segs
            t.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
    if caps:
        t.faces.new(rings[0][::-1])
        t.faces.new(rings[-1])
    _merge(bm, t, mat_idx)


def fillet_path(pts, R, n=5):
    pts = [Vector(p) for p in pts]
    out = [pts[0]]
    for i in range(1, len(pts) - 1):
        A, B, C = pts[i - 1], pts[i], pts[i + 1]
        d1 = A - B
        d2 = C - B
        l1, l2 = d1.length, d2.length
        d1n, d2n = d1 / l1, d2 / l2
        ang = math.acos(max(-1.0, min(1.0, d1n.dot(d2n))))
        if ang > math.pi - 1e-3 or ang < 1e-3:
            out.append(B)
            continue
        t = R / math.tan(ang / 2)
        tmax = 0.45 * min(l1, l2)
        if t > tmax:
            t = tmax
        Reff = t * math.tan(ang / 2)
        p0 = B + d1n * t
        center = B + (d1n + d2n).normalized() * (Reff / math.sin(ang / 2))
        axis = d2n.cross(d1n).normalized()
        v0 = p0 - center
        sweep = math.pi - ang
        for k in range(n + 1):
            out.append(center + Matrix.Rotation(sweep * k / n, 3, axis) @ v0)
    out.append(pts[-1])
    return out


def bm_add_lathe(bm, profile, segs=64, arc=None, closed=True, cap=True,
                 mat_idx=None, origin=(0, 0, 0), rot=None):
    """Surface of revolution about local Z.

    profile : list of (r, z).  r == 0 points become poles.
    closed  : the profile is a closed loop (ring cross-section).
    arc     : None for a full turn, or (a0, a1) radians.  With an arc and a
              closed profile the two cut faces (the profile polygon) are added.
    mat_idx : optional material index per profile segment.
    """
    t = bmesh.new()
    n = len(profile)
    full = arc is None
    a0, a1 = (0.0, 2 * math.pi) if full else arc
    steps = segs if full else segs + 1
    rings = []
    for (r, z) in profile:
        if r < 1e-9:
            v = t.verts.new((0.0, 0.0, z))
            rings.append([v] * steps)
        else:
            rings.append([t.verts.new((r * math.cos(a0 + (a1 - a0) * j / segs),
                                       r * math.sin(a0 + (a1 - a0) * j / segs), z))
                          for j in range(steps)])
    for i in range(n if closed else n - 1):
        i2 = (i + 1) % n
        for j in range(segs):
            j2 = (j + 1) % steps if full else j + 1
            quad = [rings[i][j], rings[i][j2], rings[i2][j2], rings[i2][j]]
            uniq = []
            for v in quad:
                if v not in uniq:
                    uniq.append(v)
            if len(uniq) >= 3:
                try:
                    f = t.faces.new(uniq)
                    if mat_idx:
                        f.material_index = mat_idx[i]
                except ValueError:
                    pass
    if (not full) and closed and cap:
        for j in (0, steps - 1):
            vs = [rings[i][j] for i in range(n)]
            uniq = []
            for v in vs:
                if not uniq or uniq[-1] is not v:
                    uniq.append(v)
            if len(uniq) > 1 and uniq[0] is uniq[-1]:
                uniq.pop()
            if len(uniq) >= 3:
                try:
                    t.faces.new(uniq)
                except ValueError:
                    pass
    M = Matrix.Translation(Vector(origin))
    if rot is not None:
        M = M @ rot.to_4x4()
    t.transform(M)
    if mat_idx is None:
        _merge(bm, t, 0)
    else:
        _merge(bm, t, None)


# --------------------------------------------------------------------------
# object level primitives
# --------------------------------------------------------------------------
def _new_obj(bm, name, mats, coll, loc=(0, 0, 0), rot=None, smooth=True,
             sharp=40.0):
    me = bpy.data.meshes.new(name)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.set_sharp_from_angle(angle=math.radians(sharp))
    if not isinstance(mats, (list, tuple)):
        mats = [mats]
    for m in mats:
        if m is not None:
            me.materials.append(m)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.location = loc
    if rot is not None:
        if isinstance(rot, Matrix):
            ob.rotation_euler = rot.to_euler()
        else:
            ob.rotation_euler = rot
    return ob


def box(name, size, loc, mats, coll, rot=None, bevel=0.0):
    bm = bmesh.new()
    bm_add_box(bm, size, (0, 0, 0), None, bevel)
    return _new_obj(bm, name, mats, coll, loc, rot)


def cyl(name, r, h, loc, mats, coll, axis="Z", r2=None, segs=48, bevel=0.0):
    bm = bmesh.new()
    t = bmesh.new()
    bmesh.ops.create_cone(t, cap_ends=True, cap_tris=False, segments=segs,
                          radius1=r, radius2=r if r2 is None else r2, depth=h)
    if bevel > 0.0:
        edges = [e for e in t.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-9]
        bmesh.ops.bevel(t, geom=edges, offset=bevel, segments=2, affect='EDGES',
                        profile=0.5)
    _merge(bm, t)
    return _new_obj(bm, name, mats, coll, loc, axis_matrix(axis))


def lathe(name, profile, loc, mats, coll, axis="Z", segs=64, arc=None,
          closed=True, cap=True, mat_idx=None, sharp=40.0):
    bm = bmesh.new()
    bm_add_lathe(bm, profile, segs, arc, closed, cap, mat_idx)
    return _new_obj(bm, name, mats, coll, loc, axis_matrix(axis), sharp=sharp)


def tube(name, pts, r, mats, coll, segs=10, fillet=0.0, fsegs=5, caps=True):
    bm = bmesh.new()
    bm_add_tube(bm, pts, r, segs, fillet, fsegs, caps)
    return _new_obj(bm, name, mats, coll)


def sphere(name, r, loc, mats, coll, segs=32, rings=16):
    prof = [(r * math.sin(math.pi * i / rings), -r * math.cos(math.pi * i / rings))
            for i in range(rings + 1)]
    prof[0] = (0.0, -r)
    prof[-1] = (0.0, r)
    return lathe(name, prof, loc, mats, coll, "Z", segs, closed=False)


def torus(name, R, r, loc, mats, coll, axis="Z", segs=64, rsegs=12):
    prof = [(R + r * math.cos(2 * math.pi * i / rsegs), r * math.sin(2 * math.pi * i / rsegs))
            for i in range(rsegs)]
    return lathe(name, prof, loc, mats, coll, axis, segs)


def cone_light(name, p0, p1, r0, r1, mats, coll, segs=48):
    """Open cone frustum between two points (used for light envelopes)."""
    p0 = Vector(p0)
    p1 = Vector(p1)
    d = p1 - p0
    L = d.length
    bm = bmesh.new()
    ring0 = [bm.verts.new((r0 * math.cos(2 * math.pi * k / segs),
                           r0 * math.sin(2 * math.pi * k / segs), 0.0)) for k in range(segs)]
    ring1 = [bm.verts.new((r1 * math.cos(2 * math.pi * k / segs),
                           r1 * math.sin(2 * math.pi * k / segs), L)) for k in range(segs)]
    for k in range(segs):
        k2 = (k + 1) % segs
        if r0 < 1e-9:
            bm.faces.new((ring0[0], ring1[k2], ring1[k]))
        elif r1 < 1e-9:
            bm.faces.new((ring0[k], ring0[k2], ring1[0]))
        else:
            bm.faces.new((ring0[k], ring0[k2], ring1[k2], ring1[k]))
    rot = Vector((0, 0, 1)).rotation_difference(d.normalized()).to_matrix()
    return _new_obj(bm, name, mats, coll, p0, rot)


def mirror(name, diameter, roc, thickness, loc, normal, mats, coll, hole_r=0.0,
           segs=64, sag_segs=12, up=(0, 0, 1)):
    """Mirror blank with a spherical front surface.

    roc > 0 : concave towards `normal`; roc < 0 : convex.
    The front-surface vertex sits at `loc`; the blank extends backwards.
    mats = [face material, body material].
    """
    R = diameter / 2.0
    sgn = 1.0 if roc > 0 else -1.0
    Rr = abs(roc)

    def zf(r):
        return sgn * (Rr - math.sqrt(max(Rr * Rr - r * r, 0.0)))

    prof = []
    idx = []
    r0 = hole_r
    nr = sag_segs + 1
    for i in range(nr):
        r = r0 + (R - r0) * i / sag_segs
        prof.append((r, zf(r)))
        if i < sag_segs:
            idx.append(0)
    zb = -thickness
    ch = min(0.004, thickness * 0.2)
    prof.append((R, zb + ch))
    idx.append(1)
    prof.append((R - ch, zb))
    idx.append(1)
    if hole_r > 0:
        prof.append((hole_r + ch, zb))
        idx.append(1)
        prof.append((hole_r, zb + ch))
        idx.append(1)
        idx.append(1)          # closing segment = hole wall, back to the first point
    else:
        prof.append((0.0, zb))
        idx.append(1)
        idx.append(1)          # closing segment along the axis (degenerate, no faces)
    bm = bmesh.new()
    bm_add_lathe(bm, prof, segs, None, True, True, idx)
    return _new_obj(bm, name, mats, coll, loc, frame_from_normal(normal, up), sharp=35.0)


def facet_mirror(name, nx, ny, fw, fh, gap, loc, normal, mats, coll, up=(0, 0, 1),
                 thickness=0.03):
    """Faceted mirror (field / pupil facet mirror): grid of small rectangles on
    a backing plate.  mats = [facet material, body material]."""
    bm = bmesh.new()
    W = nx * (fw + gap) - gap
    H = ny * (fh + gap) - gap
    bm_add_box(bm, (W + 0.03, H + 0.03, thickness), (0, 0, -thickness / 2 - 0.004), None, 0.003, 1)
    for i in range(nx):
        for j in range(ny):
            cx = -W / 2 + fw / 2 + i * (fw + gap)
            cy = -H / 2 + fh / 2 + j * (fh + gap)
            # elliptical outline
            if (cx / (W / 2 + fw * 0.6)) ** 2 + (cy / (H / 2 + fh * 0.6)) ** 2 > 1.0:
                continue
            bm_add_box(bm, (fw, fh, 0.004), (cx, cy, -0.002), None, 0.0, 0)
    return _new_obj(bm, name, mats, coll, loc, frame_from_normal(normal, up), sharp=30.0)


def flange(name, center, axis, r_out, r_in, thick, mats, coll, nbolts=24,
           bolt_r=0.008, bolt_len=0.03, bolt_mat_idx=0, both_sides=True):
    """Ring flange with a bolt circle, one object."""
    bm = bmesh.new()
    c = min(0.004, thick * 0.25)
    prof = [(r_in, -thick / 2), (r_out - c, -thick / 2), (r_out, -thick / 2 + c),
            (r_out, thick / 2 - c), (r_out - c, thick / 2), (r_in, thick / 2)]
    bm_add_lathe(bm, prof, max(48, nbolts * 2), None, True, True, None)
    rb = (r_out + r_in) / 2 + (r_out - r_in) * 0.08
    for k in range(nbolts):
        a = 2 * math.pi * k / nbolts
        x, y = rb * math.cos(a), rb * math.sin(a)
        bm_add_cyl(bm, (x, y, -thick / 2 - bolt_len), (x, y, thick / 2 + (bolt_len if both_sides else 0)),
                   bolt_r, 8, None, True, bolt_mat_idx)
    return _new_obj(bm, name, mats, coll, center, axis_matrix(axis))


def shell_box(name, x0, x1, y0, y1, z0, z1, t, mats, coll, front_coll=None,
              top_hole=None, bottom_hole=None, bevel=0.0):
    """Hollow rectangular vessel built from wall slabs.

    The front (-Y) wall is returned separately (and linked to `front_coll`
    when given) so that it can be hidden for cut-away views.
    top_hole / bottom_hole : optional (hx0, hx1, hy0, hy1) rectangular opening.
    Returns (body, front_wall).
    """
    bm = bmesh.new()

    def slab(xa, xb, ya, yb, za, zb):
        if xb - xa > 1e-6 and yb - ya > 1e-6 and zb - za > 1e-6:
            bm_add_box(bm, (xb - xa, yb - ya, zb - za), ((xa + xb) / 2, (ya + yb) / 2, (za + zb) / 2),
                       None, bevel)

    slab(x0, x0 + t, y0, y1, z0, z1)          # left
    slab(x1 - t, x1, y0, y1, z0, z1)          # right
    slab(x0 + t, x1 - t, y1 - t, y1, z0, z1)  # back
    for (za, zb, hole) in ((z0, z0 + t, bottom_hole), (z1 - t, z1, top_hole)):
        if hole is None:
            slab(x0 + t, x1 - t, y0, y1 - t, za, zb)
        else:
            hx0, hx1, hy0, hy1 = hole
            slab(x0 + t, hx0, y0, y1 - t, za, zb)
            slab(hx1, x1 - t, y0, y1 - t, za, zb)
            slab(hx0, hx1, y0, hy0, za, zb)
            slab(hx0, hx1, hy1, y1 - t, za, zb)
    body = _new_obj(bm, name, mats, coll)
    bm = bmesh.new()
    bm_add_box(bm, (x1 - x0, t, z1 - z0), ((x0 + x1) / 2, y0 + t / 2, (z0 + z1) / 2), None, bevel)
    front = _new_obj(bm, name + "_FrontWall", mats, front_coll or coll)
    return body, front


def offset_polygon(pts, t):
    """Inset a simple polygon by t (mitred corners). pts = [(x, z), ...]."""
    n = len(pts)
    area = sum(pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1] for i in range(n)) / 2
    sgn = 1.0 if area > 0 else -1.0
    out = []
    for i in range(n):
        p0 = Vector(pts[i - 1])
        p1 = Vector(pts[i])
        p2 = Vector(pts[(i + 1) % n])
        e1 = (p1 - p0).normalized()
        e2 = (p2 - p1).normalized()
        a1 = p1 + Vector((-e1.y, e1.x)) * sgn * t
        a2 = p1 + Vector((-e2.y, e2.x)) * sgn * t
        den = e1.x * e2.y - e1.y * e2.x
        if abs(den) < 1e-9:
            out.append(a1)
        else:
            s = ((a2.x - a1.x) * e2.y - (a2.y - a1.y) * e2.x) / den
            out.append(a1 + e1 * s)
    return out


def shell_prism(name, outline, y0, y1, t, mats, coll, front_coll=None, skip=()):
    """Hollow vessel whose cross-section in the XZ plane is an arbitrary polygon.

    The walls follow the outline (thickness t), the back wall (+Y) closes it,
    and the front (-Y) wall is a separate object so it can be hidden for
    cut-away views.  Edges listed in "skip" get no wall (ports).
    Returns (body, front_wall).
    """
    outer = [Vector(p) for p in outline]
    inner = offset_polygon(outline, t)
    n = len(outer)
    bm = bmesh.new()
    O0 = [bm.verts.new((p.x, y0, p.y)) for p in outer]
    O1 = [bm.verts.new((p.x, y1, p.y)) for p in outer]
    I0 = [bm.verts.new((p.x, y0, p.y)) for p in inner]
    I1 = [bm.verts.new((p.x, y1 - t, p.y)) for p in inner]   # inner face of the rear wall
    for i in range(n):
        j = (i + 1) % n
        if i in skip:
            # port: no wall, but close the cut ends of the neighbouring walls
            bm.faces.new((O0[i], I0[i], I1[i], O1[i]))
            bm.faces.new((O0[j], O1[j], I1[j], I0[j]))
            continue
        bm.faces.new((O0[i], O0[j], O1[j], O1[i]))
        bm.faces.new((I0[j], I0[i], I1[i], I1[j]))
        bm.faces.new((O0[i], O0[j], I0[j], I0[i]))
    bm.faces.new(O1)
    bm.faces.new(I1[::-1])
    body = _new_obj(bm, name, mats, coll, smooth=False)
    bm = bmesh.new()
    bm.faces.new([bm.verts.new((p.x, y0, p.y)) for p in outer])
    front = _new_obj(bm, name + "_FrontWall", mats, front_coll or coll, smooth=False)
    return body, front


def text3d(name, body, size, loc, rot, mats, coll, extrude=0.0015, align="CENTER"):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align
    cu.align_y = "CENTER"
    ob = bpy.data.objects.new(name, cu)
    coll.objects.link(ob)
    ob.location = loc
    if isinstance(rot, Matrix):
        ob.rotation_euler = rot.to_euler()
    else:
        ob.rotation_euler = rot
    cu.materials.append(mats)
    return ob


def join(objs, name, mats, coll):
    """Merge several mesh objects into one (world-space geometry)."""
    bm = bmesh.new()
    for o in objs:
        me = o.data.copy()
        me.transform(o.matrix_basis)
        bm.from_mesh(me)
        bpy.data.meshes.remove(me)
    for o in objs:
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    return _new_obj(bm, name, mats, coll)
