#!/usr/bin/env python3
"""Re-derive the rigged characters' animation rotations directly in glTF space.

The Blender retarget (tools/charforge_rig.py) keyed source *deltas* into the
target armature's pose-bone basis, which mixes two different joint-frame
conventions, and the exported clips ended up a fixed ~180 deg away from the
rest pose on every joint.  This tool keeps the GLB's rest pose, skin, nodes,
timings and Hips translation channels untouched and rewrites only the rotation
channels of the seven game clips, using world-space deltas from the Vinish
source packs:

    D_b(t) = Wsrc_b(t) * conj(Wsrc_rest_b)
    Wtgt_b(t) = D_b(t) * Wtgt_rest_b
    L_b(t) = conj(Wtgt_parent(t)) * Wtgt_b(t)

Usage:
  python3 retarget_clips.py <glb> [<glb> ...] [--anim-dir DIR] [--out-dir DIR]

Pure stdlib, no Blender.
"""
import json
import math
import os
import shutil
import struct
import sys

CLIP_MAP = [
    {"target": "idle", "pack": "a2-idles", "clip": "Idle"},
    {"target": "walk", "pack": "a1-locomotion", "clip": "Walk"},
    {"target": "run", "pack": "a1-locomotion", "clip": "Run"},
    {"target": "attack", "pack": "a7-unarmed-combat", "clip": "Punch"},
    {"target": "hit", "pack": "a7-unarmed-combat", "clip": "Hit Front"},
    {"target": "death", "pack": "a7-unarmed-combat", "clip": "Death Backward"},
    {"target": "talk", "pack": "a2-idles", "clip": "Look Around"},
]
PACK_FILES = {
    "a1-locomotion": "vinish-a1-locomotion.glb",
    "a2-idles": "vinish-a2-idles.glb",
    "a7-unarmed-combat": "vinish-a7-unarmed-combat.glb",
    "a8-weapon-combat": "vinish-a8-weapon-combat.glb",
}
DEFAULT_ANIM_DIR = "/data/home/anim/vinish"


def read_glb(path):
    with open(path, "rb") as f:
        raw = f.read()
    magic, version, length = struct.unpack("<III", raw[:12])
    if magic != 0x46546C67:
        raise ValueError("not a GLB: %s" % path)
    js = None
    bin_ = b""
    off = 12
    while off < length:
        clen, ctype = struct.unpack("<II", raw[off:off + 8])
        chunk = raw[off + 8:off + 8 + clen]
        off += 8 + clen
        if ctype == 0x4E4F534A:
            js = json.loads(chunk.decode("utf-8"))
        elif ctype == 0x004E4942:
            bin_ = bytearray(chunk)
    return js, bin_


def write_glb(path, js, bin_):
    js_bytes = json.dumps(js, separators=(",", ":")).encode("utf-8")
    js_bytes += b" " * ((4 - len(js_bytes) % 4) % 4)
    bin_bytes = bytes(bin_)
    bin_bytes += b"\x00" * ((4 - len(bin_bytes) % 4) % 4)
    total = 12 + 8 + len(js_bytes) + 8 + len(bin_bytes)
    with open(path, "wb") as f:
        f.write(struct.pack("<III", 0x46546C67, 2, total))
        f.write(struct.pack("<II", len(js_bytes), 0x4E4F534A))
        f.write(js_bytes)
        f.write(struct.pack("<II", len(bin_bytes), 0x004E4942))
        f.write(bin_bytes)


def acc_info(js, idx):
    a = js["accessors"][idx]
    bv = js["bufferViews"][a["bufferView"]]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
    if a["componentType"] != 5126:
        raise ValueError("expected float accessor %d" % idx)
    start = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride") or (4 * ncomp)
    return {"count": a["count"], "ncomp": ncomp, "start": start, "stride": stride}


def acc_read(js, bin_, idx):
    info = acc_info(js, idx)
    out = []
    for i in range(info["count"]):
        off = info["start"] + i * info["stride"]
        out.append(struct.unpack_from("<" + "f" * info["ncomp"], bin_, off))
    return out


def acc_write(js, bin_, idx, rows):
    info = acc_info(js, idx)
    if len(rows) != info["count"]:
        raise ValueError("row count mismatch for accessor %d" % idx)
    for i, row in enumerate(rows):
        if len(row) != info["ncomp"]:
            raise ValueError("component count mismatch")
        off = info["start"] + i * info["stride"]
        struct.pack_into("<" + "f" * info["ncomp"], bin_, off, *row)


# ---------------------------------------------------------------------------
# quaternion helpers ([x, y, z, w] like glTF)
# ---------------------------------------------------------------------------
def qmul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return [
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    ]


def qconj(q):
    return [-q[0], -q[1], -q[2], q[3]]


def qnorm(q):
    n = math.sqrt(sum(x * x for x in q))
    if n < 1e-12:
        return [0.0, 0.0, 0.0, 1.0]
    return [x / n for x in q]


def qslerp(a, b, f):
    d = sum(x * y for x, y in zip(a, b))
    if d < 0.0:
        b = [-x for x in b]
        d = -d
    if d > 0.9995:
        return qnorm([a[i] + (b[i] - a[i]) * f for i in range(4)])
    th = math.acos(min(1.0, d))
    s = math.sin(th)
    w0 = math.sin((1.0 - f) * th) / s
    w1 = math.sin(f * th) / s
    return qnorm([a[i] * w0 + b[i] * w1 for i in range(4)])


def qang(a, b):
    d = abs(sum(x * y for x, y in zip(a, b)))
    return 2.0 * math.degrees(math.acos(min(1.0, d)))


def short_name(name):
    return (name or "").split(":")[-1]


class Skeleton:
    def __init__(self, js, bin_):
        self.js = js
        self.bin = bin_
        self.nodes = js["nodes"]
        self.parent = {}
        for i, n in enumerate(self.nodes):
            for c in n.get("children", []):
                self.parent[c] = i
        self.name_to_node = {}
        for i, n in enumerate(self.nodes):
            nm = short_name(n.get("name"))
            if nm and nm not in self.name_to_node:
                self.name_to_node[nm] = i
        self.rest_local = []
        for n in self.nodes:
            self.rest_local.append(qnorm(list(n.get("rotation", [0.0, 0.0, 0.0, 1.0]))))
        self.wrest = [None] * len(self.nodes)
        for i in range(len(self.nodes)):
            self.wrest[i] = self.world_rest(i)

    def world_rest(self, i):
        q = [0.0, 0.0, 0.0, 1.0]
        p = i
        while p is not None:
            q = qmul(self.rest_local[p], q)
            p = self.parent.get(p)
        return q


class Clip:
    def __init__(self, skel, anim):
        self.skel = skel
        self.anim = anim
        self.rot = {}  # node -> (times, quats)
        self.loc = {}
        samplers = anim.get("samplers", [])
        for ch in anim.get("channels", []):
            tgt = ch.get("target", {})
            node = tgt.get("node")
            path = tgt.get("path")
            if node is None or path not in ("rotation", "translation"):
                continue
            smp = samplers[ch.get("sampler", 0)]
            times = [r[0] for r in acc_read(skel.js, skel.bin, smp["input"])]
            vals = acc_read(skel.js, skel.bin, smp["output"])
            if path == "rotation":
                self.rot[node] = (times, [qnorm(list(v)) for v in vals])
            else:
                self.loc[node] = (times, [list(v) for v in vals])
        span = 0.0
        for times, _ in list(self.rot.values()) + list(self.loc.values()):
            if times:
                span = max(span, times[-1])
        self.span = span

    @staticmethod
    def _sample(times, vals, t, is_quat):
        if not times:
            return None
        if t <= times[0]:
            return vals[0]
        if t >= times[-1]:
            return vals[-1]
        lo, hi = 0, len(times) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if times[mid] <= t:
                lo = mid
            else:
                hi = mid
        t0, t1 = times[lo], times[hi]
        f = 0.0 if t1 <= t0 else (t - t0) / (t1 - t0)
        if is_quat:
            return qslerp(vals[lo], vals[hi], f)
        v0, v1 = vals[lo], vals[hi]
        return [v0[i] + (v1[i] - v0[i]) * f for i in range(len(v0))]

    def world_at(self, node, t, cache):
        if node in cache:
            return cache[node]
        times, vals = self.rot.get(node, (None, None))
        if times:
            local = self._sample(times, vals, t, True)
        else:
            local = self.skel.rest_local[node]
        p = self.skel.parent.get(node)
        if p is None:
            w = local
        else:
            w = qmul(self.world_at(p, t, cache), local)
        cache[node] = w
        return w


class PackSet:
    def __init__(self, anim_dir):
        self.packs = {}
        self.clips = {}
        for key, fname in PACK_FILES.items():
            path = os.path.join(anim_dir, fname)
            if not os.path.isfile(path):
                continue
            js, bin_ = read_glb(path)
            skel = Skeleton(js, bin_)
            for anim in js.get("animations", []):
                nm = (anim.get("name") or "").strip().lower()
                if (key, nm) not in self.clips:
                    self.clips[(key, nm)] = Clip(skel, anim)
        # source rest world rotations cache per clip
        self.wrest_by_clip = {}

    def get(self, pack, clip_name):
        nm = (clip_name or "").strip().lower()
        clip = self.clips.get((pack, nm))
        if clip is None:
            for (k, n), c in self.clips.items():
                if n == nm:
                    return c
        return clip

    def rest_world(self, clip, node):
        if id(clip) not in self.wrest_by_clip:
            self.wrest_by_clip[id(clip)] = {}
        cache = self.wrest_by_clip[id(clip)]
        if node not in cache:
            cache[node] = clip.skel.world_rest(node)
        return cache[node]


def retarget_file(src_path, out_path, packs, log):
    js, bin_ = read_glb(src_path)
    skel = Skeleton(js, bin_)
    anims = {a.get("name"): a for a in js.get("animations", [])}
    report = {}
    for entry in CLIP_MAP:
        tname = entry["target"]
        anim = anims.get(tname)
        if anim is None:
            log("  MISSING TARGET CLIP %s" % tname)
            continue
        src_clip = packs.get(entry["pack"], entry["clip"])
        if src_clip is None:
            log("  MISSING SOURCE CLIP %s/%s" % (entry["pack"], entry["clip"]))
            continue
        samplers = anim.get("samplers", [])
        # target time grid for this clip (from its rotation channels)
        rot_channels = []
        tgt_span = 0.0
        for ch in anim.get("channels", []):
            tgt = ch.get("target", {})
            if tgt.get("path") != "rotation":
                continue
            smp = samplers[ch.get("sampler", 0)]
            times = [r[0] for r in acc_read(js, bin_, smp["input"])]
            tgt_span = max(tgt_span, times[-1] if times else 0.0)
            rot_channels.append((ch, smp, times))
        if not rot_channels or tgt_span <= 1e-6 or src_clip.span <= 1e-6:
            log("  EMPTY CLIP %s" % tname)
            continue
        scale = src_clip.span / tgt_span

        # target world rest rotations for every joint
        # animated joints: world = D(t) * wrest; non-animated ancestors: wrest
        joint_nodes = set()
        for ch, smp, times in rot_channels:
            joint_nodes.add(ch["target"]["node"])
        # Make sure parents are computed before children: node indices in glTF
        # are usually hierarchical but not guaranteed; sort by depth.
        def depth(i):
            d = 0
            p = skel.parent.get(i)
            while p is not None:
                d += 1
                p = skel.parent.get(p)
            return d

        # map target joint node -> source node (by normalized bone name)
        src_for = {}
        for node in joint_nodes:
            nm = short_name(skel.nodes[node].get("name"))
            snode = src_clip.skel.name_to_node.get(nm)
            if snode is None:
                src_for[node] = None
            else:
                src_for[node] = snode
        matched = sum(1 for v in src_for.values() if v is not None)
        if matched == 0:
            log("  NO BONE MATCH for clip %s" % tname)
            continue

        # precompute source rest world rotation per matched target node
        src_wrest = {node: src_clip.skel.world_rest(snode)
                     for node, snode in src_for.items() if snode is not None}

        # for each target output frame, compute all target local rotations
        max_frames = max(len(times) for _, _, times in rot_channels)
        out_rows = {node: [] for node in joint_nodes}
        # all target nodes that must be traversed top-down (joints + ancestors)
        needed = set(joint_nodes)
        for node in list(joint_nodes):
            p = skel.parent.get(node)
            while p is not None:
                needed.add(p)
                p = skel.parent.get(p)
        ordered = sorted(needed, key=lambda i: (depth(i), i))

        for k in range(max_frames):
            t_tgt = None
            # use the frame time of each channel individually; compute world
            # once per channel frame via t grid (times all identical between
            # channels in our GLBs, so use channel 0's grid)
            t_tgt = rot_channels[0][2][k] if k < len(rot_channels[0][2]) else rot_channels[0][2][-1]
            t_src = t_tgt * scale
            src_cache = {}
            deltas = {}
            for node, snode in src_for.items():
                if snode is None:
                    continue
                w_src = src_clip.world_at(snode, t_src, src_cache)
                deltas[node] = qmul(w_src, qconj(src_wrest[node]))
            w_tgt = {}
            for i in ordered:
                if i in deltas:
                    w = qmul(deltas[i], skel.wrest[i])
                elif i in joint_nodes:
                    w = skel.wrest[i]
                else:
                    w = skel.wrest[i]
                w_tgt[i] = w
            for node in joint_nodes:
                if node not in deltas:
                    local = skel.rest_local[node]
                else:
                    p = skel.parent.get(node)
                    wp = w_tgt[p] if p is not None else [0.0, 0.0, 0.0, 1.0]
                    local = qmul(qconj(wp), w_tgt[node])
                out_rows[node].append(qnorm(local))

        # write back per channel (respect each channel's own frame count)
        for ch, smp, times in rot_channels:
            node = ch["target"]["node"]
            rows = out_rows[node]
            n = len(times)
            if len(rows) != n:
                # resample our computed rows onto this channel's times
                rows = rows[:n] if len(rows) >= n else rows + [rows[-1]] * (n - len(rows))
            acc_write(js, bin_, smp["output"], rows)
        report[tname] = {"prepared": True, "frames": max_frames, "bones": matched,
                         "tgt_span": round(tgt_span, 3), "src_span": round(src_clip.span, 3)}
    write_glb(out_path, js, bin_)
    return report


def main():
    argv = sys.argv[1:]
    anim_dir = DEFAULT_ANIM_DIR
    out_dir = None
    paths = []
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--anim-dir":
            anim_dir = argv[i + 1]
            i += 2
        elif a == "--out-dir":
            out_dir = argv[i + 1]
            i += 2
        else:
            paths.append(a)
            i += 1
    if not paths:
        print(__doc__)
        return 1
    if not os.path.isdir(anim_dir):
        print("anim dir not found:", anim_dir)
        return 1
    packs = PackSet(anim_dir)
    print("loaded source clips:", len(packs.clips))
    for p in paths:
        out = p
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
            out = os.path.join(out_dir, os.path.basename(p))
        rep = retarget_file(p, out, packs, print)
        print("PATCHED", os.path.basename(p), "->", out, json.dumps(rep))
    return 0


if __name__ == "__main__":
    sys.exit(main())
