"""Blender-free checks for the GLB side of charforge_rig.py.

Covers the parts that work/verify_geometry.py cannot reach:

  * Pack.load(): the node walk, the bone mapping and the rest transforms,
  * read_accessor(): the sampler data of an animation channel,
  * prepare_channels() / sample_track() / retarget_clip(),
  * postprocess_glb(): clip renaming, the `noPose` flag and the
    `eye_iris_ring` -> `eye_eye_iris` material alias.

`open()`, `bytes` and `bytearray` are stubbed, so the harness runs on any
plain python:

    python3 work/verify_glb.py

What it cannot prove (needs the operator's Blender):
  * the real GLB framing written by write_glb() and read back by read_glb(),
  * the exported file sizes, the Blender action layout, the clip playback.
"""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# Optional injection point: a host that cannot open files directly can put
# {absolute path: text} in here before running the harness.
INJECTED = {}


def read_text(path):
    if path in INJECTED:
        return INJECTED[path]
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


# ---------------------------------------------------------------------------
# a tiny struct replacement (float values come from a fixed table)
# ---------------------------------------------------------------------------

FMT_SIZE = {"b": 1, "B": 1, "h": 2, "H": 2, "i": 4, "I": 4,
            "f": 4, "d": 8, "q": 8, "Q": 8}

# IEEE-754 single precision bit patterns for the values used in the tests
FLOAT_BITS = {
    0.0: 0x00000000, 1.0: 0x3F800000, 0.5: 0x3F000000, 2.0: 0x40000000,
    -1.0: 0xBF800000, 0.25: 0x3E800000, 3.0: 0x40400000, 0.1: 0x3DCCCCCD,
    0.75: 0x3F400000, 4.0: 0x40800000, -0.5: 0xBF000000, 0.125: 0x3E000000,
    6.0: 0x40C00000, 5.0: 0x40A00000, 0.0625: 0x3D800000, 8.0: 0x41000000,
    0.9: 0x3F666666, 1.5: 0x3FC00000, 2.5: 0x40200000, 0.70710678: 0x3F3504F3,
}
BITS_FLOAT = {}
for _v, _b in FLOAT_BITS.items():
    BITS_FLOAT[_b] = _v


class Struct:
    """Just enough of the struct module for the glTF reader/writer."""

    def calcsize(self, fmt):
        total = 0
        for ch in fmt:
            if ch in "<>=!":
                continue
            total += FMT_SIZE[ch]
        return total

    def unpack_from(self, fmt, data, off=0):
        vals = []
        for ch in fmt:
            if ch in "<>=!":
                continue
            n = FMT_SIZE[ch]
            chunk = data[off:off + n]
            off += n
            bits = 0
            for i, byte in enumerate(chunk):
                bits |= byte << (8 * i)
            if ch == "f":
                if bits not in BITS_FLOAT:
                    raise ValueError("float 0x%08x is not in the test table" % bits)
                vals.append(BITS_FLOAT[bits])
            else:
                vals.append(bits)
        return tuple(vals)

    def pack(self, fmt, *values):
        out = []
        vi = 0
        for ch in fmt:
            if ch in "<>=!":
                continue
            n = FMT_SIZE[ch]
            if ch == "f":
                want = values[vi]
                vi += 1
                bits = FLOAT_BITS.get(want)
                if bits is None:
                    raise ValueError("float %r is not in the test table" % want)
            else:
                bits = int(values[vi])
                vi += 1
            for i in range(n):
                out.append((bits >> (8 * i)) & 0xFF)
        return out


# ---------------------------------------------------------------------------
# the vector stub (same one as verify_geometry.py)
# ---------------------------------------------------------------------------

class Vec:
    def __init__(self, seq=(0.0, 0.0, 0.0)):
        self.x = float(seq[0])
        self.y = float(seq[1])
        self.z = float(seq[2])

    def __add__(self, o):
        return Vec((self.x + o.x, self.y + o.y, self.z + o.z))

    def __sub__(self, o):
        return Vec((self.x - o.x, self.y - o.y, self.z - o.z))

    def __mul__(self, s):
        return Vec((self.x * s, self.y * s, self.z * s))

    __rmul__ = __mul__

    def length(self):
        return (self.x ** 2 + self.y ** 2 + self.z ** 2) ** 0.5

    def normalized(self):
        n = self.length()
        if n < 1e-12:
            return Vec((0.0, 0.0, 0.0))
        return Vec((self.x / n, self.y / n, self.z / n))

    def copy(self):
        return Vec((self.x, self.y, self.z))


class _Bpy:
    def __init__(self):
        self.ops = None
        self.data = None
        self.context = None


def load_module(path, name, extra):
    src = read_text(path)
    src = src.replace("import bpy\n", "")
    src = src.replace("from mathutils import Vector\n", "")
    src = src.replace("import struct\n", "")
    lines = src.rstrip().split("\n")
    while lines and lines[-1].strip() == "":
        lines.pop()
    if lines and lines[-1] == "main()":
        lines.pop()
    ns = dict(extra)
    ns["__name__"] = name
    ns["__file__"] = os.path.abspath(path)
    exec("\n".join(lines), ns)
    return ns


# ---------------------------------------------------------------------------
# a synthetic Vinish pack
# ---------------------------------------------------------------------------

# 3 keyframes: t = 0.0, 0.5, 1.0
BIN_TIMES = (b"\x00\x00\x00\x00"
             b"\x00\x00\x00\x3f"
             b"\x00\x00\x80\x3f")
# hips rotation: identity, +90 deg about Z, identity
BIN_HIPS_ROT = (b"\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x80\x3f"
                b"\x00\x00\x00\x00\x00\x00\x00\x00\xf3\x04\x35\x3f\xf3\x04\x35\x3f"
                b"\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x80\x3f")
# hips translation: (0, 1, 0) three times
BIN_HIPS_LOC = (b"\x00\x00\x00\x00\x00\x00\x80\x3f\x00\x00\x00\x00"
                b"\x00\x00\x00\x00\x00\x00\x80\x3f\x00\x00\x00\x00"
                b"\x00\x00\x00\x00\x00\x00\x80\x3f\x00\x00\x00\x00")
# spine rotation: identity, +45 deg about Z, identity
BIN_SPINE_ROT = (b"\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x80\x3f"
                 b"\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x80\x3e\xf3\x04\x35\x3f"
                 b"\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x00\x80\x3f")

PACK_BINARY = BIN_TIMES + BIN_HIPS_ROT + BIN_HIPS_LOC + BIN_SPINE_ROT


def pack_js():
    return {
        "asset": {"version": "2.0"},
        "scenes": [{"nodes": [0]}],
        "nodes": [
            {"name": "Armature", "children": [1]},
            {"name": "Armature:Hips", "children": [2],
             "translation": [0.0, 1.0, 0.0], "rotation": [0.0, 0.0, 0.0, 1.0]},
            {"name": "Armature:Spine", "children": [3],
             "translation": [0.0, 0.5, 0.0], "rotation": [0.0, 0.0, 0.0, 1.0]},
            {"name": "Armature:Head",
             "translation": [0.0, 0.25, 0.0], "rotation": [0.0, 0.0, 0.0, 1.0]},
        ],
        "materials": [{"name": "eye_iris_ring"}, {"name": "skin"}],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": len(BIN_TIMES)},
            {"buffer": 0, "byteOffset": 12, "byteLength": len(BIN_HIPS_ROT)},
            {"buffer": 0, "byteOffset": 12 + len(BIN_HIPS_ROT),
             "byteLength": len(BIN_HIPS_LOC)},
            {"buffer": 0, "byteOffset": 12 + len(BIN_HIPS_ROT) + len(BIN_HIPS_LOC),
             "byteLength": len(BIN_SPINE_ROT)},
        ],
        "accessors": [
            {"bufferView": 0, "componentType": 5126, "count": 3, "type": "SCALAR"},
            {"bufferView": 1, "componentType": 5126, "count": 3, "type": "VEC4"},
            {"bufferView": 2, "componentType": 5126, "count": 3, "type": "VEC3"},
            {"bufferView": 3, "componentType": 5126, "count": 3, "type": "VEC4"},
        ],
        "animations": [{
            "name": "Idle",
            "channels": [
                {"sampler": 0, "target": {"node": 1, "path": "rotation"}},
                {"sampler": 1, "target": {"node": 1, "path": "translation"}},
                {"sampler": 2, "target": {"node": 2, "path": "rotation"}},
            ],
            "samplers": [
                {"input": 0, "output": 1, "interpolation": "LINEAR"},
                {"input": 0, "output": 2, "interpolation": "LINEAR"},
                {"input": 0, "output": 3, "interpolation": "LINEAR"},
            ],
        }],
    }


def main():
    problems = []
    st = Struct()
    rig = load_module(os.path.join(ROOT, "charforge_rig.py"), "rigmod",
                      {"bpy": _Bpy(), "Vector": Vec, "struct": st})

    # the GLB framing itself is checked on the operator's Blender; here the
    # pack is handed over as (json, binary) so the reader logic can be tested.
    fake_js = pack_js()
    rig["read_glb"] = lambda path: (json.loads(json.dumps(fake_js)),
                                     PACK_BINARY)
    rig["write_glb"] = lambda path, js, binary: 0

    # ---- 1. Pack.load -----------------------------------------------------
    pack = rig["Pack"]("/packs/fake.glb")
    print("pack animations: %s" % pack.animation_names())
    print("pack bones: %s" % sorted(pack.bone_of_node.values()))
    if sorted(pack.bone_of_node.values()) != ["Head", "Hips", "Spine"]:
        problems.append("the pack did not map the three test bones")
    hp = pack.rest_world_pos.get("Hips")
    print("hips rest (blender): %s" % ([round(v, 4) for v in (hp.x, hp.y, hp.z)]
                                       if hp else None))
    if hp is None or abs(hp.z - 1.0) > 1e-6:
        problems.append("the Hips rest height is wrong: %s" % hp)
    sp = pack.rest_world_pos.get("Spine")
    if sp is None or abs(sp.z - 1.5) > 1e-6:
        problems.append("the Spine rest height is wrong: %s" % sp)

    # ---- 2. the accessors and the channels --------------------------------
    acc = rig["read_accessor"](fake_js, PACK_BINARY, 0)
    print("times accessor: %s" % (acc,))
    if [row[0] for row in acc] != [0.0, 0.5, 1.0]:
        problems.append("the scalar accessor did not decode: %s" % (acc,))
    anim = pack.animation("Idle")
    channels = pack.channels(anim)
    print("channels: %s" % sorted(channels.keys()))
    if sorted(channels.keys()) != ["Hips", "Spine"]:
        problems.append("the channel/bone mapping is wrong: %s"
                        % sorted(channels.keys()))
    rot = channels.get("Hips", {}).get("rotation")
    if not rot or len(rot[0]) != 3:
        problems.append("the hips rotation track is wrong: %s" % (rot,))
    else:
        print("hips rotation keys: %s" % ([tuple(round(v, 4) for v in q)
                                           for q in rot[1]],))

    # ---- 3. prepare / sample / retarget -----------------------------------
    prep = rig["prepare_channels"](pack, anim)
    rot = prep["Hips"]["rot"]
    print("prepared hips rot: %d keys" % len(rot[0]))
    mid = rig["sample_track"](rot[0], rot[1], 0.25)
    print("sampled at 0.25: %s" % [round(v, 4) for v in mid])
    n = (mid[0] ** 2 + mid[1] ** 2 + mid[2] ** 2 + mid[3] ** 2) ** 0.5
    if abs(n - 1.0) > 1e-4:
        problems.append("slerp produced a non-unit quaternion (|q|=%s)" % n)

    bones = ["Hips", "Spine", "Head"]
    ctx = {
        "src_local_rot": {b: [0.0, 0.0, 0.0, 1.0] for b in bones},
        "qt0": {b: [0.0, 0.0, 0.0, 1.0] for b in bones},
        "lr": {b: None for b in bones},
        "bones": bones,
        "hips_rest": [0.0, 0.0, 1.0],
        "hips_parent_rot": rig["m3_identity"](),
        "height_ratio": 1.0,
    }
    out_times = [0.0, 1.0 / 24.0, 2.0 / 24.0]
    quats, locs = rig["retarget_clip"](pack, anim, ctx, out_times)
    if quats is None:
        problems.append("retarget_clip returned nothing")
    else:
        for b in bones:
            for q in quats[b]:
                nn = (q[0] ** 2 + q[1] ** 2 + q[2] ** 2 + q[3] ** 2) ** 0.5
                if abs(nn - 1.0) > 1e-3:
                    problems.append("%s got a non-unit quaternion (|q|=%s)" % (b, nn))
                    break
        print("retarget: %d frames, hips bob %s"
              % (len(quats["Hips"]), [round(l[2], 5) for l in locs["Hips"]]))
        if len(quats["Hips"]) != 3:
            problems.append("the retarget produced the wrong frame count")

    # ---- 4. postprocess_glb -----------------------------------------------
    js2 = {
        "asset": {"version": "2.0"},
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "Hips_Char", "children": [1]}, {"name": "Armature"}],
        "materials": [{"name": "eye_iris"}, {"name": "skin"},
                      {"name": "eye_iris_ring"}],
        "animations": [
            {"name": "Idle"}, {"name": "Sprint"}, {"name": "Walk"},
            {"name": "a7-unarmed-combat_Punch"},
        ],
    }
    store = {"js": js2}

    def fake_write(path, js, binary):
        store["js"] = js

    rig["read_glb"] = lambda path: (json.loads(json.dumps(store["js"])), b"")
    rig["write_glb"] = fake_write
    res = rig["postprocess_glb"]("/out/char.glb", rigged=True,
                                  clip_names=["idle", "walk", "run", "attack",
                                              "hit", "death", "talk"],
                                  arm_name="Armature")
    print("postprocess: %s" % json.dumps(res, sort_keys=True))
    js3 = store["js"]
    names = [a.get("name") for a in js3.get("animations", [])]
    print("clips after postprocess: %s" % names)
    if "sprint" in [str(n).lower() for n in names]:
        problems.append("a sprint clip survived the postprocess")
    if names != ["idle", "walk"]:
        problems.append("the postprocess kept the wrong clips: %s" % names)
    mats = [m.get("name") for m in js3.get("materials", [])]
    print("materials after postprocess: %s" % mats)
    if "eye_eye_iris" not in mats:
        problems.append("the eye_eye_iris material name is missing")
    if "eye_iris" not in mats:
        problems.append("the eye_iris alias is missing")
    if "eye_iris_ring" not in mats:
        problems.append("the eye_iris_ring material was dropped")
    if mats.count("eye_eye_iris") != 1:
        problems.append("eye_eye_iris is not unique: %s" % mats)
    root = js3["nodes"][js3["scenes"][0]["nodes"][0]]
    print("root extras: %s" % root.get("extras"))
    if not root.get("extras", {}).get("noPose"):
        problems.append("noPose is missing on the scene root node")
    arm = [n for n in js3["nodes"] if n.get("name") == "Armature"][0]
    if not arm.get("extras", {}).get("noPose"):
        problems.append("noPose is missing on the armature node")
    if not js3.get("asset", {}).get("extras", {}).get("noPose"):
        problems.append("noPose is missing on the asset")

    # ---- 5. eye material fallback (only eye_iris_ring present) -------------
    js4 = {
        "asset": {"version": "2.0"},
        "scenes": [{"nodes": [0]}],
        "nodes": [{"name": "Hips_Char"}],
        "materials": [{"name": "eye_iris_ring"}, {"name": "skin"}],
        "animations": [{"name": "Idle"}],
    }
    store["js"] = js4
    rig["read_glb"] = lambda path: (json.loads(json.dumps(store["js"])), b"")
    rig["write_glb"] = fake_write
    rig["postprocess_glb"]("/out/char.glb", rigged=True,
                            clip_names=["idle", "walk", "run", "attack", "hit",
                                        "death", "talk"],
                            arm_name="Armature")
    mats4 = [m.get("name") for m in store["js"].get("materials", [])]
    print("fallback materials after postprocess: %s" % mats4)
    if "eye_eye_iris" not in mats4:
        problems.append("the fallback did not produce eye_eye_iris")
    if "eye_iris_ring" not in mats4:
        problems.append("the fallback dropped the eye_iris_ring alias")
    if mats4.count("eye_eye_iris") != 1:
        problems.append("fallback eye_eye_iris is not unique: %s" % mats4)

    print("")
    print("PROBLEMS: %d" % len(problems))
    for p in problems:
        print("  - %s" % p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
