import bpy
import math
import os
import sys
import json
from mathutils import Vector

TAU = math.pi * 2.0
HINT_Y = Vector((0.0, 1.0, 0.0))
HINT_Z = Vector((0.0, 0.0, 1.0))

TORSO = [
    (0.455, 0.000, 0.082, 0.053),
    (0.490, 0.000, 0.092, 0.060),
    (0.540, 0.000, 0.090, 0.058),
    (0.600, 0.002, 0.078, 0.052),
    (0.660, -0.003, 0.084, 0.058),
    (0.720, -0.004, 0.092, 0.063),
    (0.770, -0.002, 0.095, 0.060),
    (0.800, 0.000, 0.088, 0.052),
    (0.822, 0.000, 0.060, 0.042),
    (0.842, 0.000, 0.034, 0.034),
]

# v5: arm shortened ~5% (shoulder x unchanged, wrist moved inward) and forearm
# thickened slightly (wrist/hand radii kept close to v4 so the hand still fits).
# v6: unchanged.
ARM = [
    (0.0600, 0.0260), (0.0953, 0.0340), (0.1395, 0.0320), (0.2058, 0.0300),
    (0.2597, 0.0280), (0.3030, 0.0270), (0.3516, 0.0210), (0.3887, 0.0185),
]

# v5: HAND kept as a reference constant; v5 hand_parts no longer consumes HAND.
# v6: unchanged.
HAND = [
    (0.3995, 0.024, 0.019), (0.4274, 0.031, 0.017), (0.4646, 0.033, 0.016),
    (0.4971, 0.027, 0.015), (0.5204, 0.017, 0.011), (0.5297, 0.007, 0.007),
]

LEG = [
    (0.044, 0.000, 0.505, 0.039), (0.046, 0.000, 0.440, 0.038),
    (0.048, -0.002, 0.360, 0.035), (0.050, -0.004, 0.270, 0.029),
    (0.051, 0.000, 0.190, 0.030), (0.051, 0.004, 0.105, 0.020),
    (0.051, 0.004, 0.050, 0.0155),
]

SHOE = [
    (0.034, 0.028, 0.026, 0.026), (0.010, 0.036, 0.032, 0.032),
    (-0.040, 0.030, 0.028, 0.028), (-0.075, 0.028, 0.024, 0.024),
    (-0.100, 0.022, 0.019, 0.019), (-0.108, 0.012, 0.011, 0.011),
]

ARM_Z = 0.755

# v6: hard triangle budget per character GLB (was 26,000 in the v5 brief and
# three characters shipped over it). The builder reports a breach loudly.
TRIS_BUDGET = 26000


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def srgb_to_linear(c):
    c = clamp(c)
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def cr(p0, p1, p2, p3, t):
    t2 = t * t
    t3 = t2 * t
    return 0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3)


def resample(vals, steps):
    n = len(vals)
    out = []
    for i in range(n - 1):
        p0 = vals[max(i - 1, 0)]
        p1 = vals[i]
        p2 = vals[i + 1]
        p3 = vals[min(i + 2, n - 1)]
        for k in range(steps):
            out.append(cr(p0, p1, p2, p3, k / steps))
    out.append(vals[-1])
    return out


def frames(path, hint):
    res = []
    n = len(path)
    for i in range(n):
        a = path[max(i - 1, 0)]
        b = path[min(i + 1, n - 1)]
        t = b - a
        if t.length < 1e-9:
            t = Vector((0.0, 0.0, 1.0))
        t = t.normalized()
        u = hint.cross(t)
        if u.length < 1e-4:
            u = Vector((1.0, 0.0, 0.0)).cross(t)
        u = u.normalized()
        v = t.cross(u)
        res.append((t, u, v))
    return res


def loft(path, radii, hint=HINT_Y, segs=20, steps=1, caps=(True, True)):
    rx = [r[0] if isinstance(r, tuple) else r for r in radii]
    ry = [r[1] if isinstance(r, tuple) else r for r in radii]
    if steps > 1:
        path = resample(path, steps)
        rx = resample(rx, steps)
        ry = resample(ry, steps)
    fr = frames(path, hint)
    verts = []
    faces = []
    n = len(path)
    for i in range(n):
        t, u, v = fr[i]
        for j in range(segs):
            a = TAU * j / segs
            verts.append(path[i] + u * (rx[i] * math.cos(a)) + v * (ry[i] * math.sin(a)))
    for i in range(n - 1):
        for j in range(segs):
            j2 = (j + 1) % segs
            faces.append((i * segs + j, i * segs + j2, (i + 1) * segs + j2, (i + 1) * segs + j))
    for end, ring in ((0, 0), (1, n - 1)):
        if not caps[end]:
            continue
        base = len(verts)
        t, u, v = fr[ring]
        for j in range(segs):
            a = TAU * j / segs
            verts.append(path[ring] + u * (rx[ring] * math.cos(a)) + v * (ry[ring] * math.sin(a)))
        verts.append(Vector(path[ring]))
        c = base + segs
        for j in range(segs):
            j2 = (j + 1) % segs
            if end == 0:
                faces.append((c, base + j2, base + j))
            else:
                faces.append((c, base + j, base + j2))
    return verts, faces


def ellipsoid(c, rx, ry, rz, segs=16, rings=10, deform=None, rot=None):
    verts = []
    faces = []
    c = Vector(c)
    pts = []
    pts.append((0.0, 0.0, rz))
    for k in range(1, rings):
        th = math.pi * k / rings
        for j in range(segs):
            a = TAU * j / segs
            pts.append((math.sin(th) * math.cos(a) * rx, math.sin(th) * math.sin(a) * ry, math.cos(th) * rz))
    pts.append((0.0, 0.0, -rz))
    for p in pts:
        if deform:
            p = deform(*p)
        v = Vector(p)
        if rot:
            from mathutils import Euler
            v.rotate(Euler(rot, "XYZ"))
        verts.append(v + c)
    top = 0
    bot = len(pts) - 1
    for j in range(segs):
        j2 = (j + 1) % segs
        faces.append((top, 1 + j, 1 + j2))
    for k in range(rings - 2):
        for j in range(segs):
            j2 = (j + 1) % segs
            a = 1 + k * segs + j
            b = 1 + k * segs + j2
            faces.append((a, a + segs, b + segs, b))
    last = 1 + (rings - 2) * segs
    for j in range(segs):
        j2 = (j + 1) % segs
        faces.append((bot, last + j2, last + j))
    return verts, faces


def tube(points, radii, segs=8, steps=4, hint=HINT_Z):
    pts = [Vector(p) for p in points]
    return loft(pts, list(radii), hint, segs, steps, (True, True))


def subset(vf, keep):
    verts, faces = vf
    used = {}
    nv = []
    nf = []
    for f in faces:
        c = Vector((0, 0, 0))
        for i in f:
            c += verts[i]
        c /= len(f)
        if not keep(c):
            continue
        idx = []
        for i in f:
            if i not in used:
                used[i] = len(nv)
                nv.append(verts[i])
            idx.append(used[i])
        nf.append(tuple(idx))
    return nv, nf


class Geo:
    def __init__(self):
        self.mats = []
        self.verts = []
        self.faces = []
        self.fmat = []
        self.arm = []

    def mat_index(self, name):
        if name not in self.mats:
            self.mats.append(name)
        return self.mats.index(name)

    def add(self, mat, vf, arm=False):
        verts, faces = vf
        idx = self.mat_index(mat)
        base = len(self.verts)
        for v in verts:
            self.verts.append(Vector(v))
            self.arm.append(arm)
        for f in faces:
            self.faces.append(tuple(base + i for i in f))
            self.fmat.append(idx)

    def ground(self):
        zmin = min(v.z for v in self.verts)
        for v in self.verts:
            v.z -= zmin
        return zmin

    def tris(self):
        return sum(len(f) - 2 for f in self.faces)

    def tris_by_material(self):
        per = {}
        for f, m in zip(self.faces, self.fmat):
            name = self.mats[m]
            per[name] = per.get(name, 0) + (len(f) - 2)
        return per


def make_material(name, color, roughness=0.62, metallic=0.0, specular=0.3):
    lin = (srgb_to_linear(color[0]), srgb_to_linear(color[1]), srgb_to_linear(color[2]))
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (lin[0], lin[1], lin[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    for key in ("Specular IOR Level", "Specular"):
        if key in bsdf.inputs:
            bsdf.inputs[key].default_value = specular
            break
    mat.diffuse_color = (lin[0], lin[1], lin[2], 1.0)
    return mat


def mul(c, f):
    return [clamp(c[0] * f), clamp(c[1] * f), clamp(c[2] * f)]


def torso_at(z):
    n = len(TORSO)
    z = min(max(z, TORSO[0][0]), TORSO[-1][0])
    i = 0
    while i < n - 2 and z > TORSO[i + 1][0]:
        i += 1
    a = TORSO[i]
    b = TORSO[i + 1]
    t = (z - a[0]) / (b[0] - a[0])
    p0 = TORSO[max(i - 1, 0)]
    p3 = TORSO[min(i + 2, n - 1)]
    return tuple(cr(p0[k], a[k], b[k], p3[k], t) for k in (1, 2, 3))


class Ctx:
    pass


def torso_loft(cx, z0, z1, off, n=22, flare=0.0, segs=28):
    path = []
    radii = []
    for k in range(n + 1):
        z = z0 + (z1 - z0) * k / n
        yo, rx, ry = torso_at(z)
        f = 1.0 + flare * (1.0 - k / n) if flare else 1.0
        path.append(Vector((0.0, yo * cx.T, z * cx.T)))
        radii.append(((rx * cx.bw + off) * cx.T * f, (ry * cx.bd + off) * cx.T * f))
    return loft(path, radii, HINT_Y, segs, 1, (True, True))


def arm_sections(cx, side):
    pts = [Vector((side * x * cx.T, 0.0, ARM_Z * cx.T)) for x, r in ARM]
    rad = [r * cx.T for x, r in ARM]
    return resample(pts, 4), resample(rad, 4)


def arm_part(cx, side, x0, x1, off, segs=18):
    path, rad = arm_sections(cx, side)
    p = []
    r = []
    for q, rr in zip(path, rad):
        ax = abs(q.x) / cx.T
        if x0 <= ax <= x1:
            p.append(q)
            r.append(rr + off * cx.T)
    if len(p) < 2:
        return [], []
    return loft(p, r, HINT_Y, segs, 1, (True, True))


def leg_sections(cx, side):
    pts = [Vector((side * x * cx.T, y * cx.T, z * cx.T)) for x, y, z, r in LEG]
    rad = [r * cx.T for x, y, z, r in LEG]
    return resample(pts, 4), resample(rad, 4)


def leg_part(cx, side, z0, z1, off, flare=0.0, segs=18):
    path, rad = leg_sections(cx, side)
    p = []
    r = []
    for q, rr in zip(path, rad):
        zf = q.z / cx.T
        if z0 <= zf <= z1:
            fl = flare * clamp((0.12 - zf) / 0.07) if flare else 0.0
            p.append(q)
            r.append(rr + (off + fl) * cx.T)
    if len(p) < 2:
        return [], []
    return loft(p, r, HINT_Y, segs, 1, (True, True))


def hand_parts(cx, side):
    """v5: returns (palm, thumb, fingers) where fingers is a list of 4 lofts.

    Palm is a 3-point tapered loft slightly wider than the arm wrist so the
    hand-wrist junction reads cleanly. Four fingers (index, middle, ring,
    pinky) branch forward from the palm front with 3-point tapered lofts;
    their bases sit slightly inside the palm so the base cap is hidden.
    The thumb is kept similar to v4.
    All meshes are tagged arm=True so they follow the arm pose rotation.
    v6: unchanged (the brief says keep the v5 hands).
    """
    T = cx.T
    # Palm: 3-point tapered loft, x from 0.380 to 0.420 (overlaps arm wrist at 0.3887).
    palm_pts = [
        Vector((side * 0.3800 * T, 0.0, ARM_Z * T)),
        Vector((side * 0.4000 * T, 0.0, ARM_Z * T)),
        Vector((side * 0.4200 * T, 0.0, ARM_Z * T)),
    ]
    palm_rad = [
        (0.0210 * T, 0.0185 * T),
        (0.0270 * T, 0.0165 * T),
        (0.0270 * T, 0.0155 * T),
    ]
    palm = loft(palm_pts, palm_rad, HINT_Z, 16, 4, (True, True))

    # 4 fingers: index, middle, ring, pinky. y offsets spread across palm width.
    # Lengths and bases chosen so middle is longest, pinky shortest.
    base_x = 0.4150  # slightly inside palm front so base cap is hidden
    base_z = ARM_Z
    finger_specs = [
        # (y_offset, length, base_rad, tip_rad)
        (-0.018, 0.045, 0.0110, 0.0065),  # index (next to thumb)
        (-0.006, 0.055, 0.0115, 0.0070),  # middle (longest)
        (0.006, 0.050, 0.0110, 0.0065),  # ring
        (0.018, 0.040, 0.0100, 0.0060),  # pinky
    ]
    fingers = []
    for y_off, length, b_rad, t_rad in finger_specs:
        fp = [
            Vector((side * base_x * T, y_off * T, base_z * T)),
            Vector((side * (base_x + length * 0.35) * T, y_off * T, base_z * T - 0.003 * T)),
            Vector((side * (base_x + length * 0.70) * T, y_off * T, base_z * T - 0.006 * T)),
            Vector((side * (base_x + length) * T, y_off * T, base_z * T - 0.009 * T)),
        ]
        fr = [b_rad * T, (b_rad - 0.0015) * T, (b_rad - 0.0025) * T, t_rad * T]
        fingers.append(loft(fp, fr, HINT_Z, 8, 2, (True, True)))

    # Thumb (kept similar to v4; placed slightly inward of v4 so it still reads
    # as a thumb relative to the new palm front).
    tp = [Vector((side * 0.4050 * T, -0.010 * T, ARM_Z * T + 0.004 * T)),
          Vector((side * 0.4280 * T, -0.032 * T, ARM_Z * T + 0.002 * T)),
          Vector((side * 0.4530 * T, -0.050 * T, ARM_Z * T - 0.001 * T)),
          Vector((side * 0.4720 * T, -0.058 * T, ARM_Z * T - 0.003 * T))]
    thumb = loft(tp, [0.0170 * T, 0.0150 * T, 0.0125 * T, 0.0085 * T], HINT_Z, 12, 3, (True, True))

    return palm, thumb, fingers


def shoe_part(cx, side):
    T = cx.T
    pts = [Vector((side * 0.053 * T, y * T, z * T)) for y, z, a, b in SHOE]
    rad = [(a * T, b * T) for y, z, a, b in SHOE]
    return loft(pts, rad, HINT_Z, 18, 4, (True, True))


def head_deform(r):
    def f(x, y, z):
        nz = z / (r * 1.08)
        if nz < 0.0:
            t = -nz
            x *= 1.0 - 0.34 * t * t
            y *= 1.0 - 0.18 * t
            if y < 0.0:
                y -= 0.055 * r * t * t
            z *= 1.0 - 0.05 * t
        elif nz < 0.35:
            x *= 1.0 + 0.04 * (1.0 - nz / 0.35)
        if y > 0.0:
            y *= 0.94
        if 0.05 * r < z < 0.42 * r and y < 0.0:
            y -= 0.020 * r
        return (x, y, z)
    return f


def build_head(cx, geo):
    r = cx.r
    cz = cx.cz
    head = ellipsoid((0.0, 0.0, cz), r * 0.88, r * 0.94, r * 1.08, 44, 28, head_deform(r))
    geo.add("skin", head)
    cx.head = head
    return head


def front_y(cx, x, z, tol=0.16):
    best = None
    for v in cx.head[0]:
        if abs(v.x - x) < tol * cx.r and abs(v.z - z) < tol * cx.r and v.y < 0.0:
            if best is None or v.y < best:
                best = v.y
    return best if best is not None else -0.8 * cx.r


def side_x(cx, z, tol=0.12):
    best = 0.0
    for v in cx.head[0]:
        if abs(v.z - z) < tol * cx.r and abs(v.y) < 0.35 * cx.r:
            best = max(best, abs(v.x))
    return best or 0.85 * cx.r


def head_shell(cx, keep, off_fn, drop_fn=None):
    r = cx.r
    cz = cx.cz
    verts, faces = cx.head
    nv = []
    used = {}
    nf = []
    for f in faces:
        c = Vector((0, 0, 0))
        for i in f:
            c += verts[i]
        c /= len(f)
        rel = Vector((c.x / r, c.y / r, (c.z - cz) / r))
        if not keep(rel):
            continue
        idx = []
        for i in f:
            if i not in used:
                used[i] = len(nv)
                v = verts[i]
                rx = (v.x) / (r * r * 0.88 * 0.88)
                ry = (v.y) / (r * r * 0.94 * 0.94)
                rz = (v.z - cz) / (r * r * 1.08 * 1.08)
                nrm = Vector((rx, ry, rz)).normalized()
                o = off_fn(Vector((v.x / r, v.y / r, (v.z - cz) / r))) * r
                p = v + nrm * o
                if drop_fn:
                    p = drop_fn(p, r, cz)
                nv.append(p)
            idx.append(used[i])
        nf.append(tuple(idx))
    return nv, nf


# ---------------------------------------------------------------------------
# v6: hair
#
# v5 built the hair by carving the head's own 44x28 face grid (head_shell with
# a hairline predicate). Two defects came out of that:
#   1. the hairline was a stair-stepped polyline - the "stepped blocks" across
#      the forehead in the v5 proofs (miep, booth, character-male-a, player_1865),
#   2. the hair stood off the scalp by the full offset right up to its edge,
#      so the boundary read as a floating lip.
#
# v6 builds the hair as its own smooth cap:
#   * the boundary is one smooth closed curve around the head (hairline_curve),
#   * the surface follows the skull curve (same ellipsoid + head_deform as the
#     head itself), offset along the skull normal,
#   * the offset tapers to 18% at the boundary so the edge lies on the scalp,
#   * under a kepi the offset falls to zero above the band so the hair cannot
#     push through the crown.
# ---------------------------------------------------------------------------


def hairline_curve(a):
    """v6: the hairline as one smooth closed curve around the head.

    a = 0 at the character's right ear, +pi/2 at the back of the head,
    -pi/2 at the front. Returns the boundary height in head radii above the
    head centre.

    The sideburn is a smooth bump either side of the ears (v5 used a hard
    `max(zl, 0.16)` test that left a step where the sideburn band met the
    back of the head).
    """
    ex = 0.88 * math.cos(a)
    ey = 0.94 * math.sin(a)
    # the front hairline dips towards the temples, the back sits low
    w = clamp((ey + 0.4) / 0.7)
    front = 0.58 - 0.45 * (abs(ex) ** 2)
    zl = front * (1.0 - w) + (-0.35) * w
    # sideburns: smooth bump either side of the ears
    t = a
    while t > math.pi:
        t -= TAU
    while t < -math.pi:
        t += TAU
    side = max(math.exp(-((t / 0.60) ** 2)), math.exp(-(((t - math.pi) / 0.60) ** 2)))
    return zl + (0.16 - zl) * side


def hair_cap(cx, ncols=36, nrows=6, afro=False, under_hat=False):
    """v6: hair as its own smooth cap over the skull (see the note above)."""
    r = cx.r
    cz = cx.cz
    deform = head_deform(r)
    verts = []
    faces = []
    th_top = 0.05
    for j in range(ncols):
        a = TAU * j / ncols
        zb = clamp(hairline_curve(a), -0.98, 0.98)
        th_end = math.acos(zb / 1.08)
        for k in range(nrows):
            th = th_top + (th_end - th_top) * k / (nrows - 1)
            rel = Vector((math.sin(th) * math.cos(a) * 0.88 * r,
                          math.sin(th) * math.sin(a) * 0.94 * r,
                          math.cos(th) * 1.08 * r))
            rel = Vector(deform(rel.x, rel.y, rel.z))
            nrm = Vector((rel.x / (r * r * 0.88 * 0.88),
                          rel.y / (r * r * 0.94 * 0.94),
                          rel.z / (r * r * 1.08 * 1.08))).normalized()
            rp = Vector((rel.x / r, rel.y / r, rel.z / r))
            if afro:
                base = 0.20 + 0.04 * clamp(rp.z)
            else:
                base = 0.055 + 0.035 * clamp(rp.z) + 0.03 * clamp(-rp.y - 0.3) * clamp(rp.z)
            # taper the offset at the boundary so the hair edge lies on the scalp
            taper = clamp((th_end - th) / 0.30)
            off = base * (0.18 + 0.82 * taper)
            if under_hat:
                # under the kepi the hair must not push through the crown. The
                # ramp is smooth (0.85r -> 0.95r) so it cannot introduce a step
                # of its own; the fringe below 0.58r is untouched.
                off *= clamp((0.95 - rp.z) / 0.10)
            verts.append(rel + nrm * (off * r) + Vector((0.0, 0.0, cz)))
    for k in range(nrows - 1):
        for j in range(ncols):
            j2 = (j + 1) % ncols
            faces.append((k * ncols + j, (k + 1) * ncols + j, (k + 1) * ncols + j2, k * ncols + j2))
    top = len(verts)
    # v6: the pole must sit above the first ring, not below it. The first ring
    # carries the full hair offset, so the pole is placed at the same offset
    # above the crown - otherwise the crown of the head reads as a dimple.
    pole_base = (0.20 + 0.04) if afro else (0.055 + 0.035)
    if under_hat:
        pole_base = 0.0
    verts.append(Vector((0.0, 0.0, cz + (1.08 + pole_base) * r)))
    for j in range(ncols):
        j2 = (j + 1) % ncols
        faces.append((top, j, j2))
    return verts, faces


def build_hair(cx, geo, spec):
    r = cx.r
    cz = cx.cz
    style = spec.get("hair", "short")
    if spec.get("game_attire") or style in ("none", "bald"):
        return
    under_hat = bool(spec.get("hat")) and not spec.get("game_attire")
    geo.add("hair", hair_cap(cx, afro=(style == "afro"), under_hat=under_hat))
    if style == "long":
        path = [Vector((0, 0.58 * r, cz + 0.30 * r)), Vector((0, 0.66 * r, cz - 0.50 * r)), Vector((0, 0.62 * r, cz - 1.20 * r)), Vector((0, 0.56 * r, cz - 1.80 * r))]
        geo.add("hair", loft(path, [(0.90 * r, 0.34 * r), (0.96 * r, 0.30 * r), (0.90 * r, 0.26 * r), (0.70 * r, 0.20 * r)], HINT_Y, 20, 4, (True, True)))
    elif style == "bun":
        geo.add("hair", ellipsoid((0, 0.55 * r, cz + 0.78 * r), 0.38 * r, 0.36 * r, 0.34 * r, 16, 10))


def build_face(cx, geo, spec):
    r = cx.r
    cz = cx.cz
    ez = cz + r * 0.07
    eye_dx = r * 0.385
    eye_r = r * 0.215
    ic = spec.get("eye_color", [0.30, 0.18, 0.09])
    for side in (-1, 1):
        ex = side * eye_dx
        zf = front_y(cx, ex, ez)
        geo.add("eye_white", ellipsoid((ex, zf + eye_r * 0.35, ez), eye_r * 0.85, eye_r * 0.18, eye_r * 0.80, 20, 12))
        ir = eye_r * 0.58
        geo.add("eye_iris", ellipsoid((ex, zf + eye_r * 0.22, ez), ir, ir * 0.12, ir * 0.95, 16, 8))
        geo.add("eye_pupil", ellipsoid((ex, zf + eye_r * 0.15, ez), ir * 0.40, ir * 0.10, ir * 0.40, 14, 6))
        lid = ellipsoid((ex, zf + eye_r * 0.14, ez + eye_r * 0.05), eye_r * 0.92, eye_r * 0.30, eye_r * 0.92, 18, 12)
        geo.add("skin", subset(lid, lambda c: c.z > ez + eye_r * 0.66))
        base = ez + eye_r + 0.12 * r
        bp = []
        for dx, dz in ((0.125, 0.000), (0.280, 0.040), (0.470, 0.030), (0.655, -0.050)):
            x = side * dx * r * 1.0
            z = base + dz * r
            bp.append((x, front_y(cx, x, z) - 0.010 * r, z))
        geo.add("brow", tube(bp, [0.022 * r, 0.038 * r, 0.036 * r, 0.020 * r], 8, 4))
    nz = cz - 0.06 * r
    nf = front_y(cx, 0.0, nz)
    geo.add("skin", ellipsoid((0, nf + 0.07 * r, nz + 0.02 * r), 0.075 * r, 0.10 * r, 0.20 * r, 14, 10))
    geo.add("skin", ellipsoid((0, nf + 0.02 * r, nz - 0.10 * r), 0.105 * r, 0.12 * r, 0.085 * r, 14, 10))
    for side in (-1, 1):
        geo.add("skin", ellipsoid((side * 0.095 * r, nf + 0.06 * r, nz - 0.10 * r), 0.060 * r, 0.075 * r, 0.060 * r, 10, 8))
    mz = cz - 0.40 * r
    w = spec.get("mouth_width", 1.0) * r * 0.36
    mp = []
    for k in range(-3, 4):
        x = w * k / 3.0
        z = mz + 0.05 * r * (k / 3.0) ** 2
        mp.append((x, front_y(cx, x, z) - 0.008 * r, z))
    geo.add("lips", tube(mp, [0.020 * r, 0.032 * r, 0.040 * r, 0.044 * r, 0.040 * r, 0.032 * r, 0.020 * r], 8, 3))
    mfy = front_y(cx, 0.0, mz - 0.07 * r)
    geo.add("lips", ellipsoid((0, mfy + 0.012 * r, mz - 0.07 * r), 0.17 * r, 0.04 * r, 0.04 * r, 12, 8))
    for side in (-1, 1):
        sx = side_x(cx, cz - 0.04 * r)
        geo.add("skin", ellipsoid((side * (sx + 0.012 * r), 0.02 * r, cz - 0.02 * r), 0.040 * r, 0.075 * r, 0.150 * r, 16, 12))
        geo.add("skin_shade", ellipsoid((side * (sx + 0.045 * r), 0.09 * r, cz - 0.04 * r), 0.022 * r, 0.05 * r, 0.12 * r, 10, 8))
    if spec.get("glasses"):
        for side in (-1, 1):
            ex = side * eye_dx
            fy = front_y(cx, ex, ez) - 0.06 * r
            ring = []
            for k in range(25):
                a = TAU * k / 24.0
                ring.append((ex + math.cos(a) * r * 0.27, fy, ez + math.sin(a) * r * 0.27))
            geo.add("glasses_frame", tube(ring, [0.026 * r] * 25, 6, 1))
            geo.add("glasses_frame", tube([(side * 0.60 * r, fy + 0.02 * r, ez + 0.05 * r), (side * 0.86 * r, 0.10 * r, ez + 0.05 * r)], [0.022 * r, 0.022 * r], 6, 2))
        geo.add("glasses_frame", tube([(-0.12 * r, fy, ez + 0.05 * r), (0.0, fy - 0.02 * r, ez + 0.09 * r), (0.12 * r, fy, ez + 0.05 * r)], [0.022 * r] * 3, 6, 3))


# ---------------------------------------------------------------------------
# v6: hat
#
# v5 put the kepi band at cz + 0.42r with a 0.865r accent band and a peak that
# ran from y = -0.80r to y = -1.40r. The band therefore sat across the
# eyebrows (the brow tube tops out at cz + 0.443r) and the peak reached 6 cm
# in front of the face, so the hat read as a plate over the eyes (parker,
# sergeant, grant, player_1865 in the v5 proofs).
#
# v6: band lifted to cz + 0.52r, band radius pulled in to 0.855r, peak
# shortened to y = -0.72r .. -1.12r and dropped so its lower lip clears the
# brows, and the whole hat drops from 32 to 16 segments (it is a smooth
# dome - the cut is invisible at play distance and buys triangle budget).
# ---------------------------------------------------------------------------


def build_hat(cx, geo, spec):
    if not spec.get("hat") or spec.get("game_attire"):
        return
    r = cx.r
    cz = cx.cz
    style = spec.get("hat_style", "kepi")
    if style == "boater":
        z0 = cz + 0.62 * r
        geo.add("hat", loft([Vector((0, 0, z0)), Vector((0, 0, z0 + 0.035 * r))], [1.16 * r, 1.12 * r], HINT_Y, 32, 1))
        geo.add("hat", loft([Vector((0, 0, z0 + 0.02 * r)), Vector((0, 0, z0 + 0.60 * r))], [0.76 * r, 0.74 * r], HINT_Y, 32, 1))
        geo.add("clothes_accent", loft([Vector((0, 0, z0 + 0.03 * r)), Vector((0, 0, z0 + 0.17 * r))], [0.915 * r, 0.912 * r], HINT_Y, 32, 1, (False, False)))
    else:
        # v6: lifted clear of the brows, band pulled in, peak trimmed.
        z0 = cz + 0.52 * r
        pts = [Vector((0, 0.02 * r, z0)), Vector((0, 0.02 * r, z0 + 0.35 * r)),
               Vector((0, 0.02 * r, z0 + 0.70 * r)), Vector((0, 0.00, z0 + 0.78 * r))]
        geo.add("hat", loft(pts, [0.84 * r, 0.85 * r, 0.88 * r, 0.88 * r], HINT_Y, 16, 3))
        geo.add("clothes_accent", loft([Vector((0, 0.02 * r, z0 + 0.00)), Vector((0, 0.02 * r, z0 + 0.12 * r))], [0.855 * r, 0.855 * r], HINT_Y, 16, 1, (False, False)))
        vp = [Vector((0, -0.72 * r, z0 + 0.06 * r)), Vector((0, -0.96 * r, z0 + 0.02 * r)), Vector((0, -1.12 * r, z0 - 0.02 * r))]
        geo.add("hat", loft(vp, [(0.60 * r, 0.028 * r), (0.56 * r, 0.028 * r), (0.42 * r, 0.028 * r)], HINT_Z, 12, 3))


# ---------------------------------------------------------------------------
# v6: beard
#
# v5 kept every head face below z = -0.10 and in front of y = 0.30, with a
# rectangular hole cut out of the middle:
#     abs(p.x) < 0.44 and -0.56 < p.z < -0.25 and p.y < -0.35
# That rectangle was the black cut-out across bakary's mouth, the beard was a
# flat mask over the whole lower face instead of a beard on the jaw, and the
# full-thickness offset ran right out to the beard's edge so the edge stood
# off the face.
#
# v6:
#   * the beard follows the jawline (beardline) and stops in front of the ears
#     (beard_back), so it hugs jaw/chin/cheeks instead of masking the face,
#   * the mouth opening is an oval: the beard thins around the lips so the
#     lips read through a rounded opening - no rectangle, no hard edge,
#   * the offset tapers to 16% at the beard's boundary, so the beard's edge
#     lies on the face instead of floating off it.
# ---------------------------------------------------------------------------


def beardline(x):
    """v6: the beard's upper boundary, in head radii above the head centre.

    Just under the nose at the centre, rising to a sideburn at the ear.
    """
    return -0.26 + 0.66 * (abs(x) ** 1.6)


def beard_back(x, z):
    """v6: how far back the beard reaches, in head radii.

    In front of the ear at the sides, wrapping under the jaw at the bottom.
    """
    a = abs(x)
    yb = 0.30 - 0.58 * clamp((0.50 - a) / 0.50)
    yb += 0.40 * clamp((-z - 0.50) / 0.35)
    return yb


def build_beard(cx, geo, spec):
    if not spec.get("beard"):
        return
    r = cx.r

    def keep(p):
        if p.z > beardline(p.x):
            return False
        if p.y > beard_back(p.x, p.z):
            return False
        return True

    def off(p):
        base = 0.042 + 0.030 * clamp(-p.z - 0.45)
        # v6: taper the offset out at the beard's boundary so the edge lies on
        # the face instead of standing off it as a floating lip.
        t = min(clamp((beardline(p.x) - p.z) / 0.07),
                clamp((beard_back(p.x, p.z) - p.y) / 0.06))
        th = base * (0.16 + 0.84 * t)
        # v6: the mouth opening is an oval, not a rectangular cut-out. The
        # beard thins around the lips so they read through a rounded opening.
        q = (p.x / 0.33) ** 2 + ((p.z + 0.42) / 0.085) ** 2
        if q < 1.0:
            th *= 0.20 + 0.80 * clamp((q - 0.50) / 0.50)
        return th

    def drop(p, rr, cz):
        rel = (p.z - cz) / rr
        if rel < -0.70:
            p = Vector((p.x, p.y, p.z - 0.10 * rr * clamp((-rel - 0.70) / 0.25)))
        return p

    geo.add("beard", head_shell(cx, keep, off, drop))


def build_body(cx, geo, spec):
    T = cx.T
    geo.add("skin", torso_loft(cx, 0.455, 0.842, 0.0, 30))
    nk = [Vector((0, 0.002 * T, 0.80 * T)), Vector((0, 0.0, 0.86 * T)), Vector((0, 0.0, 0.89 * T))]
    geo.add("skin", loft(nk, [0.0295 * T, 0.0285 * T, 0.0285 * T], HINT_Y, 20, 3))
    for side in (-1, 1):
        geo.add("skin", ellipsoid((side * 0.046 * T, 0.0, ARM_Z * T), 0.040 * T, 0.034 * T, 0.046 * T, 14, 10))
        geo.add("skin", arm_part(cx, side, 0.0, 1.0, 0.0), arm=True)
        # v5: hand_parts returns (palm, thumb, fingers); add all with arm=True.
        palm, thumb, fingers = hand_parts(cx, side)
        geo.add("skin", palm, arm=True)
        geo.add("skin", thumb, arm=True)
        for f in fingers:
            geo.add("skin", f, arm=True)
        geo.add("skin", leg_part(cx, side, 0.0, 1.0, 0.0))
        geo.add("shoes", shoe_part(cx, side))


def build_outfit(cx, geo, spec):
    T = cx.T
    coat = spec.get("coat", False)
    sleeve = spec.get("sleeve", "long")
    game = spec.get("game_attire", False)
    top_hem = 0.535 if coat else 0.52
    if not game:
        off = 0.016 if coat else 0.009
        geo.add("clothes_top", torso_loft(cx, top_hem, 0.842, off, 26, 0.06 if coat else 0.0))
        geo.add("clothes_accent", loft([Vector((0, 0, 0.822 * T)), Vector((0, 0, 0.852 * T))], [0.0355 * T, 0.0335 * T], HINT_Y, 24, 1, (False, False)))
        if sleeve != "none":
            xe = 0.3809 if sleeve == "long" else 0.2042
            so = 0.014 if coat else 0.009
            for side in (-1, 1):
                geo.add("clothes_top", ellipsoid((side * 0.052 * T, 0.0, ARM_Z * T), 0.052 * T, 0.042 * T, 0.058 * T, 14, 10))
                geo.add("clothes_top", arm_part(cx, side, 0.0, xe, so), arm=True)
                if sleeve == "long":
                    geo.add("clothes_accent", arm_part(cx, side, xe - 0.014, xe, so + 0.004), arm=True)
        if coat:
            rows = (-1, 1) if spec.get("double") else (0,)
            for zb in (0.57, 0.63, 0.69, 0.75):
                yo, rx, ry = torso_at(zb)
                for row in rows:
                    # v6: coat buttons dropped from 8x6 segments to 6x4. They
                    # are 11 mm studs; at 80 tris each they were the single
                    # biggest waste in the character (640 tris on grant alone,
                    # which is most of grant's 916-tri overshoot).
                    geo.add("clothes_accent", ellipsoid((row * 0.022 * T, (yo - ry * cx.bd - 0.0195) * T, zb * T), 0.0055 * T, 0.0035 * T, 0.0055 * T, 6, 4))
        belt_z = 0.585
        yo, rx, ry = torso_at(belt_z)
        bo = 0.013 if coat else 0.011
        geo.add("clothes_accent", torso_loft(cx, belt_z - 0.010, belt_z + 0.010, bo + (0.007 if coat else 0.0), 2))
        geo.add("clothes_accent", ellipsoid((0, (yo - ry * cx.bd - bo - 0.006) * T, belt_z * T), 0.014 * T, 0.004 * T, 0.011 * T, 8, 6))
    if spec.get("skirt") and not game:
        rows = [(0.62, 0.090, 0.066), (0.58, 0.108, 0.082), (0.50, 0.130, 0.100), (0.40, 0.150, 0.118), (0.30, 0.168, 0.134), (0.20, 0.182, 0.146), (0.15, 0.188, 0.150)]
        path = [Vector((0, 0, z * T)) for z, a, b in rows]
        rad = [(a * T * cx.bw, b * T * cx.bd) for z, a, b in rows]
        geo.add("clothes_bottom", loft(path, rad, HINT_Y, 32, 3, (True, True)))
        geo.add("clothes_accent", loft([Vector((0, 0, 0.150 * T)), Vector((0, 0, 0.166 * T))], [(0.189 * T * cx.bw, 0.151 * T * cx.bd), (0.1885 * T * cx.bw, 0.1505 * T * cx.bd)], HINT_Y, 32, 1, (False, False)))
    else:
        # v5: trousers pelvis taper ends at z=0.470 (top of trouser leg shells)
        # with rx >= 0.099 so the silhouette is continuous into the leg shells
        # below. The taper no longer extends down to z=0.355 with a narrow
        # bottom - that produced the dark "hip crease" where the conical pelvis
        # ended against the cylindrical leg shells.
        prows = [(0.610, 0.084, 0.059),
                 (0.560, 0.095, 0.065),
                 (0.510, 0.099, 0.067),
                 (0.490, 0.099, 0.066),
                 (0.470, 0.099, 0.060)]
        ppath = [Vector((0.0, 0.0, z * T)) for z, a, b in prows]
        prad = [(a * T * cx.bw, b * T * cx.bd) for z, a, b in prows]
        geo.add("clothes_bottom", loft(ppath, prad, HINT_Y, 30, 4, (True, True)))
        for side in (-1, 1):
            geo.add("clothes_bottom", leg_part(cx, side, 0.062, 0.470, 0.008, 0.008))


def build_character(spec, outdir=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    H = spec.get("height", 1.72)
    if spec.get("hat") and not spec.get("game_attire"):
        # v6: the kepi sits higher than v5, so the figure is scaled down a
        # touch more to keep the character's total height (hat included) the
        # same as the spec height.
        extra = 0.022
    elif spec.get("hair") == "afro":
        extra = 0.012
    elif spec.get("hair") == "bun":
        extra = 0.016
    else:
        extra = 0.004
    cx = Ctx()
    cx.T = H / (1.0 + extra)
    cx.r = 0.0675 * cx.T
    cx.cz = 0.927 * cx.T
    b = spec.get("build", 0.0)
    cx.bw = 1.0 + 0.07 * b
    cx.bd = 1.0 + 0.10 * b
    geo = Geo()
    build_body(cx, geo, spec)
    build_head(cx, geo)
    build_face(cx, geo, spec)
    build_hair(cx, geo, spec)
    build_hat(cx, geo, spec)
    build_beard(cx, geo, spec)
    build_outfit(cx, geo, spec)
    cx.shift = geo.ground()
    cx.geo = geo
    return cx


def make_mats(spec):
    skin = spec.get("skin_color", [0.62, 0.42, 0.32])
    ic = spec.get("eye_color", [0.30, 0.18, 0.09])
    hair = spec.get("hair_color", [0.09, 0.06, 0.05])
    top = spec.get("top_color", [0.30, 0.34, 0.42])
    acc = spec.get("accent_color", top)
    return {
        "skin": make_material("skin", skin, 0.62, 0.0, 0.25),
        "skin_shade": make_material("skin_shade", mul(skin, 0.72), 0.62, 0.0, 0.2),
        "eye_white": make_material("eye_white", (0.95, 0.93, 0.90), 0.25, 0.0, 0.5),
        "eye_iris_ring": make_material("eye_iris_ring", mul(ic, 0.55), 0.5, 0.0, 0.15),
        "eye_iris": make_material("eye_iris", mul(ic, 1.35), 0.45, 0.0, 0.15),
        "eye_pupil": make_material("eye_pupil", (0.02, 0.02, 0.025), 0.3, 0.0, 0.3),
        "lips": make_material("lips", spec.get("lip_color", [0.52, 0.26, 0.22]), 0.55),
        "brow": make_material("brow", spec.get("brow_color", mul(hair, 0.85)), 0.8),
        "hair": make_material("hair", hair, 0.78),
        "beard": make_material("beard", spec.get("beard_color", hair), 0.82),
        "clothes_top": make_material("clothes_top", top, 0.82),
        "clothes_bottom": make_material("clothes_bottom", spec.get("bottom_color", [0.18, 0.20, 0.26]), 0.84),
        "clothes_accent": make_material("clothes_accent", acc, 0.6),
        "shoes": make_material("shoes", spec.get("shoe_color", [0.10, 0.09, 0.09]), 0.5),
        "hat": make_material("hat", spec.get("hat_color", [0.12, 0.12, 0.14]), 0.82),
        "glasses_frame": make_material("glasses_frame", spec.get("glasses_color", [0.05, 0.05, 0.06]), 0.35, 0.6),
    }


def to_object(cx, spec, verts=None, name=None):
    geo = cx.geo
    mats = make_mats(spec)
    me = bpy.data.meshes.new(name or spec["id"])
    vs = verts if verts is not None else geo.verts
    me.from_pydata([tuple(v) for v in vs], [], geo.faces)
    me.update()
    for m in geo.mats:
        me.materials.append(mats[m])
    me.polygons.foreach_set("material_index", geo.fmat)
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    obj = bpy.data.objects.new(name or spec["id"], me)
    bpy.context.collection.objects.link(obj)
    return obj


def posed_verts(cx):
    geo = cx.geo
    zs = [v.z for v in geo.verts]
    minz = min(zs)
    h = max(zs) - minz
    shoulder = ARM_Z * cx.T
    pvx = 0.060 * cx.T
    xs = []
    for v in geo.verts:
        if minz + h * 0.55 <= v.z <= minz + h * 0.78 and abs(v.y) <= h * 0.08:
            xs.append(abs(v.x))
    xs.sort()
    th = xs[int(0.72 * (len(xs) - 1))] if xs else h * 0.11
    th = max(h * 0.045, min(h * 0.24, th))
    down = 1.40
    out = [Vector(v) for v in geo.verts]
    ca = math.cos(down)
    sa = math.sin(down)
    for i, v in enumerate(geo.verts):
        if not geo.arm[i]:
            continue
        side = 1.0 if v.x >= 0 else -1.0
        dx = side * v.x - pvx
        dz = v.z - shoulder
        lx = pvx + dx * ca + dz * sa
        out[i] = Vector((side * lx, v.y, shoulder - dx * sa + dz * ca))
    return out, {"torsoHalf": th, "armMeasured": 0.0, "armDown": down, "armVerts": sum(1 for i in geo.arm if geo.arm[i]), "shoulderFrac": 0.855}


def stats(cx, spec):
    geo = cx.geo
    xs = [v.x for v in geo.verts]
    ys = [v.y for v in geo.verts]
    zs = [v.z for v in geo.verts]
    pv, pinfo = posed_verts(cx)
    per = geo.tris_by_material()
    st = {
        "id": spec["id"], "height": round(max(zs), 4), "minz": round(min(zs), 5),
        "span_x": round(max(xs) - min(xs), 4), "depth_y": round(max(ys) - min(ys), 4),
        "tris": geo.tris(), "verts": len(geo.verts), "materials": geo.mats,
        "arm_axis_frac": round(ARM_Z * cx.T / max(zs), 4), "pose": pinfo,
        "tris_by_material": per,
    }
    if st["tris"] > TRIS_BUDGET:
        st["over_budget"] = st["tris"] - TRIS_BUDGET
        print("TRIS OVER BUDGET", spec["id"], st["tris"], "budget", TRIS_BUDGET,
              json.dumps(per, sort_keys=True))
    return st


def export_glb(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    try:
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_apply=True, export_yup=True,
                                  export_animations=False, export_cameras=False, export_lights=False,
                                  use_selection=True, export_extras=False, export_texcoords=False,
                                  export_normals=True)
    except TypeError:
        bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True,
                                  export_animations=False, use_selection=True)


def setup_render(res=(460, 600)):
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 120
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 4
    scene.render.resolution_x = res[0]
    scene.render.resolution_y = res[1]
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    world = bpy.data.worlds.new("W")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.20, 0.21, 0.24, 1)
    bg.inputs[1].default_value = 0.6

    def area(name, loc, energy, size, rot):
        data = bpy.data.lights.new(name, type="AREA")
        data.energy = energy
        data.size = size
        ob = bpy.data.objects.new(name, data)
        ob.location = loc
        ob.rotation_euler = rot
        bpy.context.collection.objects.link(ob)

    area("key", (-1.2, -1.6, 2.2), 130, 1.8, (math.radians(58), 0, math.radians(-36)))
    area("fill", (1.4, -1.2, 1.5), 60, 2.2, (math.radians(75), 0, math.radians(48)))
    area("rim", (0.4, 1.8, 1.9), 70, 1.4, (math.radians(120), 0, math.radians(180)))
    cam_data = bpy.data.cameras.new("cam")
    cam = bpy.data.objects.new("cam", cam_data)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    cam_data.clip_start = 0.01
    return cam, cam_data


def shot(path, cam, cam_data, target_z, dist, lens, angle=0.0, res=None):
    scene = bpy.context.scene
    if res:
        scene.render.resolution_x, scene.render.resolution_y = res
    cam_data.lens = lens
    cam.location = (math.sin(angle) * dist, -math.cos(angle) * dist, target_z)
    cam.rotation_euler = (math.radians(90), 0, angle)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def render_all(cx, spec, outdir, with_pose):
    faces = os.path.join(outdir, "faces")
    os.makedirs(faces, exist_ok=True)
    cam, cd = setup_render()
    H = max(v.z for v in cx.geo.verts)
    cz = cx.cz - cx.shift
    id_ = spec["id"]
    shot(os.path.join(faces, "f_" + id_ + ".png"), cam, cd, cz, 1.0, 85, 0.0, (460, 600))
    shot(os.path.join(faces, "f3_" + id_ + ".png"), cam, cd, cz, 1.0, 85, math.radians(35), (460, 600))
    shot(os.path.join(faces, "b_" + id_ + ".png"), cam, cd, H * 0.52, H * 1.75, 50, 0.0, (600, 800))
    shot(os.path.join(faces, "s_" + id_ + ".png"), cam, cd, H * 0.52, H * 1.75, 50, math.radians(90), (600, 800))
    shot(os.path.join(faces, "k_" + id_ + ".png"), cam, cd, H * 0.52, H * 1.75, 50, math.radians(180), (600, 800))
    if with_pose:
        pv, _ = posed_verts(cx)
        obj = bpy.data.objects.get(id_)
        obj.hide_render = True
        pobj = to_object(cx, spec, pv, id_ + "_posed")
        shot(os.path.join(faces, "p_" + id_ + ".png"), cam, cd, H * 0.52, H * 1.75, 50, 0.0, (600, 800))
        shot(os.path.join(faces, "p3_" + id_ + ".png"), cam, cd, H * 0.52, H * 1.75, 50, math.radians(45), (600, 800))
        bpy.data.objects.remove(pobj)
        obj.hide_render = False


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    spec_path = None
    outdir = "/data/home/out/forge"
    do_render = False
    do_pose = False
    only = None
    i = 0
    while i < len(argv):
        if argv[i] == "--spec":
            spec_path = argv[i + 1]
            i += 2
        elif argv[i] == "--outdir":
            outdir = argv[i + 1]
            i += 2
        elif argv[i] == "--only":
            only = argv[i + 1]
            i += 2
        elif argv[i] == "--render":
            do_render = True
            i += 1
        elif argv[i] == "--pose":
            do_pose = True
            i += 1
        else:
            i += 1
    specs = json.load(open(spec_path))
    os.makedirs(outdir, exist_ok=True)
    report = []
    for spec in specs:
        if only and spec.get("id") != only:
            continue
        if spec.get("skip"):
            print("SKIPPED", spec["id"])
            continue
        cx = build_character(spec)
        obj = to_object(cx, spec)
        glb = os.path.join(outdir, spec["id"] + ".glb")
        export_glb(obj, glb)
        st = stats(cx, spec)
        st["glb_bytes"] = os.path.getsize(glb)
        report.append(st)
        print("EXPORTED", json.dumps(st))
        if do_render:
            render_all(cx, spec, outdir, do_pose)
            print("RENDERED", spec["id"])
    json.dump(report, open(os.path.join(outdir, "report.json"), "w"), indent=1)


main()
