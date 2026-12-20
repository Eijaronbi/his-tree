#!/usr/bin/env python3
"""charforge_rig.py -- HIS-TREE phase 3: rigged cast + real animation clips.

This script reuses the *unmodified* v6 procedural mesh builder
(`charforge_v6.py`) and adds, on top of it:

  * a 65-bone Blender armature per rigged character (Mixamo/Vinish bone names),
    with the bone anchors derived from that character's own v6 geometry
    (torso loft, head shell, arm shell, leg shell, finger lofts) and the bone
    *orientations* matched to the Vinish rest pose,
  * deterministic vertex weights (nearest bone segment + smooth distance
    falloff, <= 4 influences per vertex) with per-material overrides,
  * retargeting of the 7 required clips out of the Vinish CC BY 4.0 packs
    (`/data/home/anim/vinish/*.glb`) by exact bone name,
  * a GLB export that carries the skin + the 7 clips + `noPose: true` so the
    game's own vertex-shader pose path is switched off for rigged characters,
  * QA renders (one frame per clip at the timestamps required by the brief,
    plus a T-pose face view) under `<outdir>/faces/`.

Characters that stay static (`musa`, `parker`, `miep`, `character-male-a`) are
exported through the untouched v6 path so the run is a drop-in replacement for
the current `assets/models/characters/*.glb`.

Usage (Blender 4.x):

    /usr/bin/blender -b --python charforge_rig.py -- \
        --spec specs.json --outdir out/rig --anim-dir /data/home/anim/vinish \
        [--render] [--only <id>]

Extra (optional) flags:
    --v6 <path>        path to charforge_v6.py   (default: next to this file)
    --rig-inputs <p>  path to rig_inputs.json    (default: next to specs.json)

Everything runs offline: no network, no third-party code, only Blender's
bundled Python + the standard library.

NOT VERIFIED HERE: this script was written on a machine without Blender, so
nothing below has been executed.  Every number the script prints (triangle
counts, GLB byte sizes, weight histograms, anchor deviations, render times) is
produced by the operator's Blender run.  See RIG_CHANGES.md for the full list
of open verification items.
"""

import bpy
import math
import os
import sys
import json
import struct

from mathutils import Vector

TAU = math.pi * 2.0

# ---------------------------------------------------------------------------
# constants
# ---------------------------------------------------------------------------

# Cast split (ANIMATION_SPEC.md section 1 + the phase-3 brief).
RIGGED_IDS = ["amina", "bakary", "salim", "grant", "booth", "sergeant", "player_1865"]
STATIC_IDS = ["musa", "parker", "miep", "character-male-a"]
# Lofi is deliberately NOT touched (phase-3 brief, item 6).

# The seven clips, exactly as named in the brief.  `sprint` must never be
# exported: ThirdPersonController._pick prefers it over `run`.
CLIP_NAMES = ["idle", "walk", "run", "attack", "hit", "death", "talk"]

# Target frame rates (ANIMATION_SPEC.md section 2).
CLIP_FPS = {"idle": 24, "walk": 24, "run": 24, "attack": 30,
            "hit": 30, "death": 30, "talk": 24}

# Clip map fallback (identical to rig_inputs.json -> clip_map).  Used only
# when rig_inputs.json cannot be found; the file always wins.
CLIP_MAP_FALLBACK = [
    {"target": "idle", "source_pack": "a2-idles", "source_clip": "Idle",
     "source_duration": 3.2, "target_duration": 2.0, "loop": True},
    {"target": "walk", "source_pack": "a1-locomotion", "source_clip": "Walk",
     "source_duration": 1.06, "target_duration": 1.0, "loop": True},
    {"target": "run", "source_pack": "a1-locomotion", "source_clip": "Run",
     "source_duration": 0.7, "target_duration": 0.66, "loop": True},
    {"target": "attack", "source_pack": "a7-unarmed-combat", "source_clip": "Punch",
     "source_duration": 1.3, "target_duration": 0.5, "loop": False},
    {"target": "hit", "source_pack": "a7-unarmed-combat", "source_clip": "Hit Front",
     "source_duration": 1.4, "target_duration": 0.4, "loop": False},
    {"target": "death", "source_pack": "a7-unarmed-combat", "source_clip": "Death Backward",
     "source_duration": 3.2, "target_duration": 1.8, "loop": False},
    {"target": "talk", "source_pack": "a2-idles", "source_clip": "Look Around",
     "source_duration": 6.0, "target_duration": 1.6, "loop": True},
]

# Vinish pack file names on the operator VM.
PACK_FILES = {"a1-locomotion": "vinish-a1-locomotion.glb",
              "a2-idles": "vinish-a2-idles.glb",
              "a7-unarmed-combat": "vinish-a7-unarmed-combat.glb",
              "a8-weapon-combat": "vinish-a8-weapon-combat.glb"}

# The ~1.8 m Vinish mannequin used by rig_inputs.json.  Used as the fallback
# when rig_inputs.json is unavailable and as the reference for bone
# orientations / anchor sanity checking.  Coordinates are (x, y_up, z_fwd).
MANNEQUIN_POS = {
    "Hips": (0.0, 0.9614, 0.0),
    "Spine": (0.0, 1.0534, -0.0041),
    "Spine1": (0.0, 1.1557, -0.0102),
    "Spine2": (0.0, 1.2631, -0.0164),
    "Neck": (0.0, 1.4574, -0.0307),
    "Head": (0.0, 1.5116, -0.0082),
    "HeadTop_End": (0.0, 1.8, 0.0123),
    "LeftShoulder": (0.046, 1.4144, -0.0307),
    "LeftArm": (0.1759, 1.4144, -0.0348),
    "LeftForeArm": (0.4469, 1.4144, -0.0348),
    "LeftHand": (0.6975, 1.4144, -0.0348),
    "LeftHandThumb1": (0.726, 1.399, -0.0039),
    "LeftHandThumb2": (0.758, 1.3848, 0.0186),
    "LeftHandThumb3": (0.7841, 1.3741, 0.034),
    "LeftHandThumb4": (0.8055, 1.3658, 0.0447),
    "LeftHandIndex1": (0.8019, 1.418, -0.0027),
    "LeftHandIndex2": (0.8434, 1.418, -0.0004),
    "LeftHandIndex3": (0.8731, 1.4168, 0.0008),
    "LeftHandIndex4": (0.898, 1.4156, 0.0008),
    "LeftHandMiddle1": (0.8055, 1.4192, -0.0253),
    "LeftHandMiddle2": (0.8505, 1.4192, -0.0253),
    "LeftHandMiddle3": (0.8826, 1.418, -0.0253),
    "LeftHandMiddle4": (0.9099, 1.4168, -0.0253),
    "LeftHandRing1": (0.8007, 1.4168, -0.0478),
    "LeftHandRing2": (0.8399, 1.4168, -0.049),
    "LeftHandRing3": (0.8695, 1.4156, -0.0502),
    "LeftHandRing4": (0.8944, 1.4144, -0.0502),
    "LeftHandPinky1": (0.7924, 1.4121, -0.0692),
    "LeftHandPinky2": (0.8233, 1.4121, -0.0716),
    "LeftHandPinky3": (0.8458, 1.4109, -0.0727),
    "LeftHandPinky4": (0.866, 1.4097, -0.0727),
    "RightShoulder": (-0.046, 1.4144, -0.0307),
    "RightArm": (-0.1759, 1.4144, -0.0348),
    "RightForeArm": (-0.4469, 1.4144, -0.0348),
    "RightHand": (-0.6975, 1.4144, -0.0348),
    "RightHandThumb1": (-0.726, 1.399, -0.0039),
    "RightHandThumb2": (-0.758, 1.3848, 0.0186),
    "RightHandThumb3": (-0.7841, 1.3741, 0.034),
    "RightHandThumb4": (-0.8055, 1.3658, 0.0447),
    "RightHandIndex1": (-0.8019, 1.418, -0.0027),
    "RightHandIndex2": (-0.8434, 1.418, -0.0004),
    "RightHandIndex3": (-0.8731, 1.4168, 0.0008),
    "RightHandIndex4": (-0.898, 1.4156, 0.0008),
    "RightHandMiddle1": (-0.8055, 1.4192, -0.0253),
    "RightHandMiddle2": (-0.8505, 1.4192, -0.0253),
    "RightHandMiddle3": (-0.8826, 1.418, -0.0253),
    "RightHandMiddle4": (-0.9099, 1.4168, -0.0253),
    "RightHandRing1": (-0.8007, 1.4168, -0.0478),
    "RightHandRing2": (-0.8399, 1.4168, -0.049),
    "RightHandRing3": (-0.8695, 1.4156, -0.0502),
    "RightHandRing4": (-0.8944, 1.4144, -0.0502),
    "RightHandPinky1": (-0.7924, 1.4121, -0.0692),
    "RightHandPinky2": (-0.8233, 1.4121, -0.0716),
    "RightHandPinky3": (-0.8458, 1.4109, -0.0727),
    "RightHandPinky4": (-0.866, 1.4097, -0.0727),
    "LeftUpLeg": (0.0951, 0.9051, 0.0),
    "LeftLeg": (0.1002, 0.5114, 0.0123),
    "LeftFoot": (0.1043, 0.09, -0.0286),
    "LeftToeBase": (0.1043, 0.0307, 0.0869),
    "LeftToe_End": (0.1043, 0.0307, 0.179),
    "RightUpLeg": (-0.0951, 0.9051, 0.0),
    "RightLeg": (-0.1002, 0.5114, 0.0123),
    "RightFoot": (-0.1043, 0.09, -0.0286),
    "RightToeBase": (-0.1043, 0.0307, 0.0869),
    "RightToe_End": (-0.1043, 0.0307, 0.179),
}

# Bone hierarchy (Vinish / Mixamo naming).
BONE_PARENT = {
    "Hips": None,
    "Spine": "Hips", "Spine1": "Spine", "Spine2": "Spine1",
    "Neck": "Spine2", "Head": "Neck", "HeadTop_End": "Head",
    "LeftShoulder": "Spine2", "LeftArm": "LeftShoulder",
    "LeftForeArm": "LeftArm", "LeftHand": "LeftForeArm",
    "RightShoulder": "Spine2", "RightArm": "RightShoulder",
    "RightForeArm": "RightArm", "RightHand": "RightForeArm",
    "LeftUpLeg": "Hips", "LeftLeg": "LeftUpLeg",
    "LeftFoot": "LeftLeg", "LeftToeBase": "LeftFoot", "LeftToe_End": "LeftToeBase",
    "RightUpLeg": "Hips", "RightLeg": "RightUpLeg",
    "RightFoot": "RightLeg", "RightToeBase": "RightFoot", "RightToe_End": "RightToeBase",
}
for _side in ("Left", "Right"):
    for _f in ("Thumb", "Index", "Middle", "Ring", "Pinky"):
        for _i in range(1, 5):
            _n = "%sHand%s%d" % (_side, _f, _i)
            BONE_PARENT[_n] = "LeftHand" if _side == "Left" else "RightHand"
            if _i > 1:
                BONE_PARENT[_n] = "%sHand%s%d" % (_side, _f, _i - 1)

# Which child continues the direction of a bone (used for bone tails).
BONE_CHILD = {}
for _n, _p in BONE_PARENT.items():
    if _p is not None:
        BONE_CHILD.setdefault(_p, _n)

# Weighting material groups (phase-3 brief, item 3).
MATERIAL_GROUPS = {
    "head": ["Neck", "Head"],
    "shoes": ["LeftLeg", "LeftFoot", "LeftToeBase", "LeftToe_End",
              "RightLeg", "RightFoot", "RightToeBase", "RightToe_End"],
    "top": ["Hips", "Spine", "Spine1", "Spine2", "Neck",
            "LeftShoulder", "LeftArm", "RightShoulder", "RightArm"],
    "bottom": ["Hips", "LeftUpLeg", "LeftLeg", "LeftFoot",
               "RightUpLeg", "RightLeg", "RightFoot"],
}
HEAD_MATERIALS = ["skin_shade", "eye_white", "eye_iris", "eye_iris_ring",
                  "eye_pupil", "brow", "lips", "hair", "beard", "hat",
                  "glasses_frame"]

MAX_INFLUENCES = 4
TRIS_BUDGET = 26000
GLB_BUDGET = 1.5 * 1024 * 1024
ANCHOR_TOL = 0.02          # metres -- brief: flag anything above 2 cm
WEIGHT_RADIUS = 0.075      # metres, scaled by the character's height

# QA render frames (brief item 7).
QA_FRAMES = [("idle", 1.0), ("walk", 0.5), ("run", 0.33),
             ("attack", 0.25), ("hit", 0.2), ("death", 0.9)]


# ---------------------------------------------------------------------------
# small linear-algebra helpers (pure python, no numpy)
# ---------------------------------------------------------------------------

def m3_identity():
    return [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]


def m3_mul(a, b):
    return [[sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)]
            for i in range(3)]


def m3_t(a):
    return [[a[j][i] for j in range(3)] for i in range(3)]


def m3_v(a, v):
    return [sum(a[i][k] * v[k] for k in range(3)) for i in range(3)]


def m3_det(a):
    return (a[0][0] * (a[1][1] * a[2][2] - a[1][2] * a[2][1])
            - a[0][1] * (a[1][0] * a[2][2] - a[1][2] * a[2][0])
            + a[0][2] * (a[1][0] * a[2][1] - a[1][1] * a[2][0]))


def m3_inv(a):
    d = m3_det(a)
    if abs(d) < 1e-12:
        return m3_identity()
    c = [[0.0] * 3 for _ in range(3)]
    c[0][0] = (a[1][1] * a[2][2] - a[1][2] * a[2][1]) / d
    c[0][1] = (a[0][2] * a[2][1] - a[0][1] * a[2][2]) / d
    c[0][2] = (a[0][1] * a[1][2] - a[0][2] * a[1][1]) / d
    c[1][0] = (a[1][2] * a[2][0] - a[1][0] * a[2][2]) / d
    c[1][1] = (a[0][0] * a[2][2] - a[0][2] * a[2][0]) / d
    c[1][2] = (a[0][2] * a[1][0] - a[0][0] * a[1][2]) / d
    c[2][0] = (a[1][0] * a[2][1] - a[1][1] * a[2][0]) / d
    c[2][1] = (a[0][1] * a[2][0] - a[0][0] * a[2][1]) / d
    c[2][2] = (a[0][0] * a[1][1] - a[0][1] * a[1][0]) / d
    return c


def q_norm(q):
    n = math.sqrt(sum(c * c for c in q))
    if n < 1e-12:
        return [0.0, 0.0, 0.0, 1.0]
    return [c / n for c in q]


def q_from_m3(m):
    """Shepperd's method -> quaternion (x, y, z, w)."""
    tr = m[0][0] + m[1][1] + m[2][2]
    if tr > 0.0:
        s = math.sqrt(tr + 1.0) * 2.0
        w = 0.25 * s
        x = (m[2][1] - m[1][2]) / s
        y = (m[0][2] - m[2][0]) / s
        z = (m[1][0] - m[0][1]) / s
    elif m[0][0] > m[1][1] and m[0][0] > m[2][2]:
        s = math.sqrt(1.0 + m[0][0] - m[1][1] - m[2][2]) * 2.0
        w = (m[2][1] - m[1][2]) / s
        x = 0.25 * s
        y = (m[0][1] + m[1][0]) / s
        z = (m[0][2] + m[2][0]) / s
    elif m[1][1] > m[2][2]:
        s = math.sqrt(1.0 + m[1][1] - m[0][0] - m[2][2]) * 2.0
        w = (m[0][2] - m[2][0]) / s
        x = (m[0][1] + m[1][0]) / s
        y = 0.25 * s
        z = (m[1][2] + m[2][1]) / s
    else:
        s = math.sqrt(1.0 + m[2][2] - m[0][0] - m[1][1]) * 2.0
        w = (m[1][0] - m[0][1]) / s
        x = (m[0][2] + m[2][0]) / s
        y = (m[1][2] + m[2][1]) / s
        z = 0.25 * s
    return q_norm([x, y, z, w])


def m3_from_q(q):
    x, y, z, w = q_norm(q)
    xx, yy, zz = x * x, y * y, z * z
    xy, xz, yz = x * y, x * z, y * z
    wx, wy, wz = w * x, w * y, w * z
    return [
        [1.0 - 2.0 * (yy + zz), 2.0 * (xy - wz), 2.0 * (xz + wy)],
        [2.0 * (xy + wz), 1.0 - 2.0 * (xx + zz), 2.0 * (yz - wx)],
        [2.0 * (xz - wy), 2.0 * (yz + wx), 1.0 - 2.0 * (xx + yy)],
    ]


def q_slerp(a, b, t):
    a = q_norm(a)
    b = q_norm(b)
    d = sum(a[i] * b[i] for i in range(4))
    if d < 0.0:
        b = [-c for c in b]
        d = -d
    if d > 0.9995:
        return q_norm([a[i] + t * (b[i] - a[i]) for i in range(4)])
    th0 = math.acos(max(-1.0, min(1.0, d)))
    th = th0 * t
    s0 = math.sin(th0 - th) / math.sin(th0)
    s1 = math.sin(th) / math.sin(th0)
    return q_norm([s0 * a[i] + s1 * b[i] for i in range(4)])


def vec_sub(a, b):
    return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]


def vec_len(a):
    return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])


# Blender (Z up, -Y front) <-> glTF (Y up, +Z front).
C_BLU_TO_GLTF = [[1.0, 0.0, 0.0], [0.0, 0.0, 1.0], [0.0, -1.0, 0.0]]
C_GLTF_TO_BLU = [[1.0, 0.0, 0.0], [0.0, 0.0, -1.0], [0.0, 1.0, 0.0]]


def bl_to_gltf_vec(v):
    return [v[0], v[2], -v[1]]


def gltf_to_bl_vec(v):
    return [v[0], -v[2], v[1]]


def mannequin_pos(name):
    """Mannequin (x, y_up, z_fwd) -> Blender (x, -z_fwd, y_up) in metres."""
    x, y, z = MANNEQUIN_POS[name]
    return [x, -z, y]


def mannequin_delta(a, b):
    """Delta a->b in Blender-frame metres."""
    return vec_sub(mannequin_pos(b), mannequin_pos(a))


# ---------------------------------------------------------------------------
# GLB reading / writing (stdlib only)
# ---------------------------------------------------------------------------

GLB_JSON = 0x4E4F534A
GLB_BIN = 0x004E4942

COMP = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
NCOMP = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}


def read_glb(path):
    with open(path, "rb") as fh:
        data = fh.read()
    if len(data) < 12 or data[:4] != b"glTF":
        raise ValueError("%s is not a GLB file" % path)
    total = struct.unpack_from("<I", data, 8)[0]
    off = 12
    js = None
    binary = b""
    while off + 8 <= min(total, len(data)):
        clen, ctype = struct.unpack_from("<II", data, off)
        chunk = data[off + 8: off + 8 + clen]
        if ctype == GLB_JSON:
            js = json.loads(chunk.decode("utf-8"))
        elif ctype == GLB_BIN:
            binary = chunk
        off += 8 + clen
    if js is None:
        raise ValueError("%s has no JSON chunk" % path)
    return js, binary


def write_glb(path, js, binary):
    jsb = json.dumps(js, separators=(",", ":")).encode("utf-8")
    jsb += b" " * ((4 - len(jsb) % 4) % 4)
    binary = bytes(binary)
    binary += b"\0" * ((4 - len(binary) % 4) % 4)
    total = 12 + 8 + len(jsb) + 8 + len(binary)
    out = b"glTF" + struct.pack("<II", 2, total)
    out += struct.pack("<II", len(jsb), GLB_JSON) + jsb
    out += struct.pack("<II", len(binary), GLB_BIN) + binary
    with open(path, "wb") as fh:
        fh.write(out)
    return total


def read_accessor(js, binary, index):
    acc = js["accessors"][index]
    count = acc["count"]
    ncomp = NCOMP[acc["type"]]
    fmt = COMP[acc["componentType"]]
    csize = struct.calcsize("<" + fmt)
    view = js["bufferViews"][acc["bufferView"]]
    base = view.get("byteOffset", 0) + acc.get("byteOffset", 0)
    stride = view.get("byteStride") or (ncomp * csize)
    out = []
    off = base
    for _ in range(count):
        out.append(struct.unpack_from("<" + fmt * ncomp, binary, off))
        off += stride
    return out


class BinBuilder:
    """Append-only helper that adds accessors to an existing glTF buffer."""

    def __init__(self, js, binary):
        self.js = js
        self.data = bytearray(binary)
        views = js.setdefault("bufferViews", [])
        self.next_view = len(views)
        self.next_acc = len(js.setdefault("accessors", []))
        if len(self.data) % 4:
            self.data += b"\0" * (4 - len(self.data) % 4)

    def _view(self, payload, target):
        off = len(self.data)
        self.data += payload
        self.data += b"\0" * ((4 - len(self.data) % 4) % 4)
        self.js["bufferViews"].append({
            "buffer": 0, "byteOffset": off, "byteLength": len(payload),
            "target": target,
        })
        v = self.next_view
        self.next_view += 1
        return v

    def add_floats(self, values, ncomp, target=34962):
        payload = struct.pack("<%df" % len(values), *values)
        vi = self._view(payload, target)
        self.js["accessors"].append({
            "bufferView": vi, "componentType": 5126, "count": len(values) // ncomp,
            "type": {1: "SCALAR", 2: "VEC2", 3: "VEC3", 4: "VEC4"}[ncomp],
        })
        idx = self.next_acc
        self.next_acc += 1
        return idx


# ---------------------------------------------------------------------------
# v6 loader (the v6 module is executed with its trailing main() call removed)
# ---------------------------------------------------------------------------

def load_v6(path):
    if not os.path.isfile(path):
        raise SystemExit("FATAL: cannot find charforge_v6.py at %s" % path)
    with open(path, "r", encoding="utf-8") as fh:
        src = fh.read()
    lines = src.rstrip().split("\n")
    while lines and lines[-1].strip() in ("", "main()", "main()  # noqa"):
        lines.pop()
    ns = {"__name__": "charforge_v6_module", "__file__": os.path.abspath(path)}
    exec(compile("\n".join(lines), path, "exec"), ns)
    for fn in ("build_character", "to_object", "make_mats", "export_glb",
               "stats", "setup_render", "shot", "Geo"):
        if fn not in ns:
            raise SystemExit("FATAL: %s does not expose %s()" % (path, fn))
    return ns


# ---------------------------------------------------------------------------
# v6 constants that live inside v6's build_* functions (they are not module
# level in v6, so they are mirrored here, with the v6 line they come from).
# ---------------------------------------------------------------------------

V6_DELTOID_X = 0.046      # build_body: ellipsoid at side*0.046*T
V6_DELTOID_R = 0.040      # build_body: ... with radius 0.040*T
V6_NECK_BASE_Z = 0.800    # build_body: neck cylinder 0.80*T -> 0.89*T
V6_FINGER_ORDER = ("Index", "Middle", "Ring", "Pinky")


def _unit(v, fallback=Vector((0.0, 0.0, 1.0))):
    v = Vector(v)
    if v.length < 1e-9:
        return Vector(fallback)
    return v.normalized()


def _perp_frame(y_axis, ref):
    """Right-handed frame (x, y, z) with y = y_axis, z ~ ref."""
    y = _unit(y_axis)
    r = Vector(ref)
    z = r - y * r.dot(y)
    if z.length < 1e-6:
        alt = Vector((1.0, 0.0, 0.0))
        if abs(y.dot(alt)) > 0.9:
            alt = Vector((0.0, 1.0, 0.0))
        z = alt - y * alt.dot(y)
    z = z.normalized()
    x = y.cross(z)
    return x, y, z


def q_gltf_to_blu(q):
    """A glTF-frame (Y up, +Z front) quaternion -> Blender frame (Z up, -Y front)."""
    m = m3_from_q(q)
    c = C_GLTF_TO_BLU
    mb = m3_mul(m3_mul(c, m), C_BLU_TO_GLTF)
    return q_from_m3(mb)


def v_gltf_to_blu(v):
    return gltf_to_bl_vec(v)


# ---------------------------------------------------------------------------
# bone anchors: derived from the character's own v6 geometry
# ---------------------------------------------------------------------------

def build_bone_table(cx, v6, finger_paths):
    """Derive the 65 bone anchors from *this* character's v6 geometry.

    Returns {bone_name: (head, tail)} in Blender space (Z up, -Y front),
    metres, with the v6 ground shift already applied (so the feet sit at
    z = 0 exactly like the mesh).

    Rules (brief item 2):
      * central chain  <- the character's torso loft + head ellipsoid,
      * arms           <- the deltoid, the arm shell extent, the wrist,
      * legs           <- the thigh/knee/ankle sections of the leg shell,
      * shoes          <- the shoe loft (toe base / toe tip),
      * fingers        <- the v6 finger lofts themselves.
    The Vinish mannequin only supplies the *spacing* of the joints it owns
    (the spine chain, the elbow), never the absolute positions.
    """
    T = cx.T
    r = cx.r
    cz = cx.cz
    LEG = v6["LEG"]
    ARM = v6["ARM"]
    SHOE = v6["SHOE"]
    ARM_Z = v6["ARM_Z"]
    TORSO = v6["TORSO"]

    def P(x, y, z):
        return Vector((x * T, y * T, z * T))

    tbl = {}

    def put(name, head, tail):
        tbl[name] = (Vector(head), Vector(tail))

    # -- central chain ----------------------------------------------------
    h_hip = LEG[0][2]                       # 0.505  top of the thigh shell
    h_chest = TORSO[5][0]                   # 0.720  widest torso section
    # the mannequin's hips sit 0.0563 m (3.13% of its height) above its own
    # hip joints -> the same offset is applied to this character's hips.
    h_pelvis = h_hip + 0.0313
    m_hips, m_spine, m_spine1, m_spine2 = 0.9614, 1.0534, 1.1557, 1.2631
    span = m_spine2 - m_hips

    def spine_z(m):
        return h_pelvis + (m - m_hips) / span * (h_chest - h_pelvis)

    h_neck = V6_NECK_BASE_Z                 # 0.800  bottom of the neck cylinder
    # cx.cz and cx.r are already scaled into metres by v6, so the skull
    # anchors must NOT be scaled by T a second time.
    h_skull = cz - 1.08 * r                 # bottom of the head ellipsoid (m)
    h_crown = cz + 1.08 * r                 # top of the head ellipsoid (m)

    central = [
        ("Hips", P(0.0, 0.0, h_pelvis)),
        ("Spine", P(0.0, 0.0, spine_z(m_spine))),
        ("Spine1", P(0.0, 0.0, spine_z(m_spine1))),
        ("Spine2", P(0.0, 0.0, spine_z(m_spine2))),
        ("Neck", P(0.0, 0.0, h_neck)),
        ("Head", Vector((0.0, 0.0, h_skull))),
        ("HeadTop_End", Vector((0.0, 0.0, h_crown))),
    ]
    for i, (name, head) in enumerate(central):
        if i + 1 < len(central):
            tail = central[i + 1][1]
        else:
            tail = head + Vector((0.0, 0.0, 0.035 * T))
        put(name, head, tail)

    # -- arms -------------------------------------------------------------
    x_deltoid = V6_DELTOID_X * T
    x_shoulder = (V6_DELTOID_X + V6_DELTOID_R) * T     # acromion / shoulder joint
    x_wrist = ARM[-1][0] * T                           # last arm shell section
    x_palm = 0.4150 * T                                # v6 hand_parts: finger base
    # the mannequin's elbow sits at 51.96% of its own shoulder->wrist span
    f_elbow = (0.4469 - 0.1759) / (0.6975 - 0.1759)
    x_elbow = x_shoulder + f_elbow * (x_wrist - x_shoulder)

    for side, sign in (("Left", 1.0), ("Right", -1.0)):
        sx = sign * x_deltoid
        sh = Vector((sign * x_shoulder, 0.0, ARM_Z * T))
        el = Vector((sign * x_elbow, 0.0, ARM_Z * T))
        wr = Vector((sign * x_wrist, 0.0, ARM_Z * T))
        palm = Vector((sign * x_palm, 0.0, ARM_Z * T))
        put(side + "Shoulder", Vector((sx, 0.0, ARM_Z * T)), sh)
        put(side + "Arm", sh, el)
        put(side + "ForeArm", el, wr)
        put(side + "Hand", wr, palm)

        # -- fingers: straight off the v6 finger lofts -------------------
        paths = finger_paths.get(side, {})
        for fname in V6_FINGER_ORDER:
            pts = paths.get(fname)
            if not pts or len(pts) < 2:
                continue
            chain = []
            for k in range(4):
                a = pts[min(k, len(pts) - 1)]
                if k + 1 < len(pts):
                    b = pts[k + 1]
                else:
                    b = a + _unit(pts[-1] - pts[-2]) * (0.006 * T)
                if (b - a).length < 1e-6:
                    b = a + Vector((0.0, 0.0, 0.004 * T))
                chain.append((a, b))
            for k, (a, b) in enumerate(chain):
                put("%sHand%s%d" % (side, fname, k + 1), a, b)
        thumb = paths.get("Thumb")
        if thumb and len(thumb) >= 2:
            chain = []
            for k in range(4):
                a = thumb[min(k, len(thumb) - 1)]
                if k + 1 < len(thumb):
                    b = thumb[k + 1]
                else:
                    b = a + _unit(thumb[-1] - thumb[-2]) * (0.006 * T)
                if (b - a).length < 1e-6:
                    b = a + Vector((0.0, 0.0, 0.004 * T))
                chain.append((a, b))
            for k, (a, b) in enumerate(chain):
                put("%sHandThumb%d" % (side, k + 1), a, b)

    # -- legs -------------------------------------------------------------
    h_knee = LEG[3][2]                      # 0.270  knee (thinnest section)
    h_ankle = LEG[-1][2]                    # 0.050  ankle
    for side, sign in (("Left", 1.0), ("Right", -1.0)):
        hip = P(sign * LEG[0][0], LEG[0][1], LEG[0][2])
        knee = P(sign * LEG[3][0], LEG[3][1], LEG[3][2])
        ankle = P(sign * LEG[-1][0], LEG[-1][1], LEG[-1][2])
        toe_base = P(sign * LEG[-1][0], SHOE[3][0], SHOE[3][1])
        toe_tip = P(sign * LEG[-1][0], SHOE[-1][0], SHOE[-1][1])
        put(side + "UpLeg", hip, knee)
        put(side + "Leg", knee, ankle)
        put(side + "Foot", ankle, toe_base)
        put(side + "ToeBase", toe_base, toe_tip)
        put(side + "Toe_End", toe_tip,
            toe_tip + _unit(toe_tip - toe_base) * (0.02 * T))

    # -- v6 ground shift: the mesh moved by -cx.shift, the anchors follow --
    shift = Vector((0.0, 0.0, -cx.shift))
    for name, (head, tail) in list(tbl.items()):
        tbl[name] = (head + shift, tail + shift)

    missing = [b for b in BONE_PARENT if b not in tbl]
    if missing:
        raise SystemExit("FATAL: bone table is missing %s" % ", ".join(missing))
    return tbl


def bone_order():
    """Topological order of the 65 bones (parents first)."""
    order = []
    seen = set()

    def visit(name):
        if name in seen:
            return
        parent = BONE_PARENT.get(name)
        if parent is not None:
            visit(parent)
        if name not in seen:
            seen.add(name)
            order.append(name)

    for name in BONE_PARENT:
        visit(name)
    return order


# ---------------------------------------------------------------------------
# the armature
# ---------------------------------------------------------------------------

def create_armature(name, table, world_rot):
    """Create the Blender armature.

    world_rot[b] is the intended *world* rest rotation of bone b (a 3x3
    matrix).  The bone's head/tail come from the geometry table, the roll is
    fitted with EditBone.align_roll() so the bone frame matches the intended
    one, and the result is verified against the read-back matrices.
    """
    arm_data = bpy.data.armatures.new(name)
    arm_obj = bpy.data.objects.new(name, arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")
    ebs = {}
    for bname in bone_order():
        head, tail = table[bname]
        eb = arm_data.edit_bones.new(bname)
        eb.head = head
        eb.tail = tail
        parent = BONE_PARENT.get(bname)
        if parent is not None:
            eb.parent = ebs[parent]
        ebs[bname] = eb
    # roll: align the bone Z axis with the intended world frame
    for bname, eb in ebs.items():
        m = world_rot[bname]
        z = Vector((m[0][2], m[1][2], m[2][2]))
        eb.align_roll(z)
    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def read_rest_matrices(arm_obj):
    """{bone: (world rest matrix 4x4 as list of lists, head Vector)}"""
    out = {}
    for bone in arm_obj.data.bones:
        m = bone.matrix_local
        out[bone.name] = ([list(m[i]) for i in range(4)],
                          Vector((m[0][3], m[1][3], m[2][3])))
    return out


def rest_local_rotations(arm_obj):
    """{bone: 3x3 parent-relative rest rotation} taken from the armature."""
    bones = {b.name: b for b in arm_obj.data.bones}
    out = {}
    for name, bone in bones.items():
        m = bone.matrix_local.to_3x3()
        rot = [[m[i][j] for j in range(3)] for i in range(3)]
        parent = BONE_PARENT.get(name)
        if parent is not None and parent in bones:
            pm = bones[parent].matrix_local.to_3x3()
            pinv = m3_inv([[pm[i][j] for j in range(3)] for i in range(3)])
            rot = m3_mul(pinv, rot)
        out[name] = rot
    return out


# ---------------------------------------------------------------------------
# quaternion helpers used by the retarget
# ---------------------------------------------------------------------------

def q_mul(a, b):
    ax, ay, az, aw = a
    bx, by, bz, bw = b
    return q_norm([
        aw * bx + ax * bw + ay * bz - az * by,
        aw * by - ax * bz + ay * bw + az * bx,
        aw * bz + ax * by - ay * bx + az * bw,
        aw * bw - ax * bx - ay * by - az * bz,
    ])


def q_conj(q):
    return [-q[0], -q[1], -q[2], q[3]]


def q_between(a, b):
    """The minimal rotation taking unit vector a onto unit vector b."""
    a = _unit(a)
    b = _unit(b)
    d = a.dot(b)
    if d > 1.0 - 1e-9:
        return [0.0, 0.0, 0.0, 1.0]
    if d < -1.0 + 1e-9:
        axis = a.cross(Vector((1.0, 0.0, 0.0)))
        if axis.length < 1e-6:
            axis = a.cross(Vector((0.0, 1.0, 0.0)))
        axis = axis.normalized()
        return [axis.x, axis.y, axis.z, 0.0]
    axis = a.cross(b)
    s = math.sqrt((1.0 + d) * 2.0)
    return q_norm([axis.x / s, axis.y / s, axis.z / s, s * 0.5])


def q_axis_angle(axis, angle):
    axis = _unit(axis)
    h = angle * 0.5
    s = math.sin(h)
    return [axis.x * s, axis.y * s, axis.z * s, math.cos(h)]


# ---------------------------------------------------------------------------
# the Vinish packs
# ---------------------------------------------------------------------------

class Pack:
    """One loaded Vinish pack: rest transforms + baked animations."""

    def __init__(self, path):
        self.path = path
        self.js, self.binary = read_glb(path)
        self.nodes = self.js.get("nodes", [])
        self.animations = self.js.get("animations", [])
        self.bone_of_node = {}
        for i, n in enumerate(self.nodes):
            short = n.get("name", "").split(":")[-1]
            if short in BONE_PARENT:
                self.bone_of_node[i] = short
        self.rest_world_pos = {}
        self.rest_world_rot = {}
        self.rest_local_rot = {}
        self.rest_local_pos = {}
        self.node_world_rot = {}
        self.parent_node = {}
        for i, n in enumerate(self.nodes):
            for c in n.get("children", []):
                self.parent_node[c] = i
        self._walk_rest()

    def _walk_rest(self):
        roots = [i for i in range(len(self.nodes)) if i not in self.parent_node]
        for r in roots:
            self._walk_node(r, Vector((0.0, 0.0, 0.0)), m3_identity())

    def _walk_node(self, idx, ppos, prot):
        n = self.nodes[idx]
        t = v_gltf_to_blu(n.get("translation", [0.0, 0.0, 0.0]))
        rot = q_gltf_to_blu(n.get("rotation", [0.0, 0.0, 0.0, 1.0]))
        wpos = ppos + Vector(m3_v(prot, [t[0], t[1], t[2]]))
        wrot = m3_mul(prot, m3_from_q(rot))
        self.node_world_rot[idx] = wrot
        bone = self.bone_of_node.get(idx)
        if bone:
            self.rest_world_pos[bone] = wpos
            self.rest_world_rot[bone] = wrot
            self.rest_local_rot[bone] = rot
            self.rest_local_pos[bone] = t
        for c in n.get("children", []):
            self._walk_node(c, wpos, wrot)

    def animation_names(self):
        return [a.get("name", "") for a in self.animations]

    def animation(self, name):
        for a in self.animations:
            if a.get("name", "") == name:
                return a
        key = name.strip().lower()
        for a in self.animations:
            if a.get("name", "").strip().lower() == key:
                return a
        return None

    def channels(self, anim):
        """{bone: {"rotation": (times, quats), "translation": (times, vecs)}}"""
        out = {}
        samplers = anim.get("samplers", [])
        for ch in anim.get("channels", []):
            tgt = ch.get("target", {})
            node = tgt.get("node")
            path = tgt.get("path")
            bone = self.bone_of_node.get(node)
            if not bone or path not in ("rotation", "translation", "scale"):
                continue
            smp = samplers[ch.get("sampler", 0)]
            try:
                times = [row[0] for row in read_accessor(self.js, self.binary, smp["input"])]
                values = read_accessor(self.js, self.binary, smp["output"])
            except Exception as exc:            # pragma: no cover - defensive
                print("WARN: pack %s: cannot read sampler for %s/%s (%s)"
                      % (os.path.basename(self.path), bone, path, exc))
                continue
            out.setdefault(bone, {})[path] = (times, values)
        return out


def load_packs(anim_dir, pack_files):
    """Load the Vinish packs.  Missing files are reported, not fatal."""
    packs = {}
    if not anim_dir or not os.path.isdir(anim_dir):
        print("WARN: animation directory %r not found - exporting rigged meshes "
              "without clips" % (anim_dir,))
        return packs
    for key in sorted(pack_files.keys()):
        fname = pack_files[key]
        path = os.path.join(anim_dir, fname)
        if not os.path.isfile(path):
            print("WARN: pack %s not found at %s" % (key, path))
            continue
        try:
            packs[key] = Pack(path)
            names = packs[key].animation_names()
            print("PACK %s: %s  (%d clips: %s)"
                  % (key, fname, len(names), ", ".join(names[:14])))
        except Exception as exc:
            print("WARN: pack %s failed to load: %s" % (key, exc))
    return packs


def source_rest_rotations(packs):
    """{bone: quaternion (Blender frame)} from the first pack that has the bone."""
    out = {}
    for key in sorted(packs.keys()):
        for bone, q in packs[key].rest_local_rot.items():
            if bone not in out:
                out[bone] = q
    return out


def fallback_rest_rotations(table):
    """Rest rotations built from the mannequin (used when no pack is readable).

    The bone axis points at the first child, the roll is taken from the
    character's own forward axis (-Y in Blender space).
    """
    world = {}
    local = {}
    for name in bone_order():
        head, tail = table[name]
        y = _unit(tail - head)
        x, yy, z = _perp_frame(y, Vector((0.0, -1.0, 0.0)))
        m = [[x.x, yy.x, z.x], [x.y, yy.y, z.y], [x.z, yy.z, z.z]]
        parent = BONE_PARENT.get(name)
        if parent is not None:
            local[name] = m3_mul(m3_inv(world[parent]), m)
            world[name] = m
        else:
            local[name] = m
            world[name] = m
    return {n: q_from_m3(m) for n, m in local.items()}, world


def intended_rest_rotations(src_local_rot, table):
    """Match the target's bone frames to the Vinish rest pose.

    For every bone the *direction* comes from this character's geometry, the
    *roll* comes from the pack: the target's parent-relative rest rotation is
    the pack's rest rotation pre-multiplied by the minimal rotation that takes
    the pack's bone axis onto this character's bone axis.
    """
    world = {}
    local = {}
    for name in bone_order():
        head, tail = table[name]
        dirw = _unit(tail - head)
        qs0 = src_local_rot.get(name, [0.0, 0.0, 0.0, 1.0])
        ms = m3_from_q(qs0)
        us = Vector(m3_v(ms, [0.0, 1.0, 0.0]))
        parent = BONE_PARENT.get(name)
        if parent is not None:
            ut = Vector(m3_v(m3_inv(world[parent]), [dirw.x, dirw.y, dirw.z]))
        else:
            ut = dirw
        if us.length < 1e-6:
            us = ut
        q_align = q_between(us, ut)
        qt0 = m3_mul(m3_from_q(q_align), ms)
        local[name] = qt0
        world[name] = m3_mul(world[parent], qt0) if parent is not None else qt0
    return local, world


# ---------------------------------------------------------------------------
# weights
# ---------------------------------------------------------------------------

ALL_BONES = set(BONE_PARENT.keys())
HEAD_BONES = {"Neck", "Head"}
SHOE_BONES = set()
for _s in ("Left", "Right"):
    SHOE_BONES |= {_s + "Foot", _s + "ToeBase", _s + "Toe_End"}
TOP_TORSO_BONES = {"Hips", "Spine", "Spine1", "Spine2", "Neck",
                   "LeftShoulder", "LeftArm", "RightShoulder", "RightArm"}
TOP_SLEEVE_BONES = {"LeftShoulder", "LeftArm", "LeftForeArm",
                    "RightShoulder", "RightArm", "RightForeArm"}
BOTTOM_BONES = {"Hips", "LeftUpLeg", "LeftLeg", "RightUpLeg", "RightLeg"}


def _seg_distance(p, a, b):
    ab = b - a
    denom = ab.dot(ab)
    if denom < 1e-12:
        return (p - a).length
    t = (p - a).dot(ab) / denom
    if t < 0.0:
        t = 0.0
    elif t > 1.0:
        t = 1.0
    return (p - (a + ab * t)).length


def vertex_materials(geo):
    """{vertex index: set(material names)}"""
    per = {}
    for face, mi in zip(geo.faces, geo.fmat):
        mname = geo.mats[mi]
        for vi in face:
            per.setdefault(vi, set()).add(mname)
    return per


def allowed_bones_for(v, mname, ctx):
    """The bones a vertex of this material may be weighted to."""
    if mname in HEAD_MATERIALS:
        return HEAD_BONES
    if mname == "shoes":
        return SHOE_BONES
    if mname == "clothes_bottom":
        return BOTTOM_BONES
    if mname == "clothes_top":
        # the sleeve part of the top follows the arm, the body part the spine
        T = ctx["T"]
        arm_z = ctx["arm_z"] * T
        if abs(v.x) > 0.25 * T and abs(v.z - arm_z) < 0.16 * T:
            return TOP_SLEEVE_BONES
        return TOP_TORSO_BONES
    return ALL_BONES


def compute_weights(geo, table, ctx):
    """Deterministic nearest-bone-segment weights, <= 4 influences.

    Returns (weights, stats) where weights[vertex] = [(bone, w), ...].
    """
    T = ctx["T"]
    rng = 0.10 * T
    vmat = vertex_materials(geo)
    segs = dict(table)
    weights = []
    hist = {}
    max_inf = 0
    unweighted = 0
    for vi, v in enumerate(geo.verts):
        mats = vmat.get(vi)
        if not mats:
            mats = {"skin"}
        sets = [allowed_bones_for(v, m, ctx) for m in sorted(mats)]
        inter = set(sets[0])
        for s in sets[1:]:
            inter &= s
        cand = inter if inter else set().union(*sets)
        dists = []
        for name in cand:
            head, tail = segs[name]
            dists.append((_seg_distance(v, head, tail), name))
        if not dists:
            unweighted += 1
            weights.append([])
            continue
        dists.sort()
        d0 = dists[0][0]
        acc = []
        for d, name in dists:
            if d > d0 + rng:
                break
            t = 1.0 - (d - d0) / rng
            acc.append((name, t * t))
        total = sum(w for _, w in acc)
        acc = [(n, w / total) for n, w in acc]
        acc = acc[:MAX_INFLUENCES]
        total = sum(w for _, w in acc)
        acc = [(n, w / total) for n, w in acc]
        for n, w in acc:
            hist[n] = hist.get(n, 0) + 1
        max_inf = max(max_inf, len(acc))
        weights.append(acc)
    stats = {
        "max_influences": max_inf,
        "bones_used": len(hist),
        "verts_per_bone": dict(sorted(hist.items(), key=lambda kv: -kv[1])),
        "unweighted_verts": unweighted,
    }
    return weights, stats


def apply_weights(obj, weights):
    """Create the vertex groups and fill them with the computed weights."""
    groups = {}
    for vi, acc in enumerate(weights):
        for name, w in acc:
            g = groups.get(name)
            if g is None:
                g = obj.vertex_groups.new(name=name)
                groups[name] = g
            g.add([vi], float(w), "REPLACE")
    return groups


# ---------------------------------------------------------------------------
# v6 hand recorder: capture the finger loft paths for the finger bones
# ---------------------------------------------------------------------------

def install_hand_recorder(ns):
    """Wrap v6's hand_parts() so the finger loft paths can be read back.

    The finger bones are anchored on the v6 finger lofts themselves, so the
    loft paths have to be captured while the character is being built.
    """
    rec = {}
    # keep the *pristine* v6 functions: install_hand_recorder() may be called
    # once per character and must not wrap its own wrapper.
    orig_loft = ns.get("_charforge_orig_loft") or ns["loft"]
    orig_hand = ns.get("_charforge_orig_hand") or ns["hand_parts"]
    ns["_charforge_orig_loft"] = orig_loft
    ns["_charforge_orig_hand"] = orig_hand
    names = ["Palm", "Index", "Middle", "Ring", "Pinky", "Thumb"]

    def spy_hand(cx, side):
        calls = []

        def spy_loft(path, radii, hint=None, segs=20, steps=1, caps=(True, True)):
            calls.append([Vector(p) for p in path])
            return orig_loft(path, radii, hint, segs, steps, caps)

        ns["loft"] = spy_loft
        try:
            out = orig_hand(cx, side)
        finally:
            ns["loft"] = orig_loft
        key = "Left" if side > 0 else "Right"
        rec[key] = {}
        for nm, path in zip(names, calls):
            rec[key][nm] = path
        return out

    ns["hand_parts"] = spy_hand
    return rec


# ---------------------------------------------------------------------------
# retargeting
# ---------------------------------------------------------------------------

def prepare_channels(pack, anim):
    """{bone: {"rot": (times, quats), "loc": (times, vecs)}} in Blender frame."""
    raw = pack.channels(anim)
    out = {}
    for bone, paths in raw.items():
        entry = {}
        if "rotation" in paths:
            times, values = paths["rotation"]
            entry["rot"] = (times, [q_gltf_to_blu(q) for q in values])
        if "translation" in paths:
            times, values = paths["translation"]
            entry["loc"] = (times, [gltf_to_bl_vec(v) for v in values])
        out[bone] = entry
    return out


def sample_track(times, values, t):
    if not times or not values:
        return None
    if t <= times[0]:
        return values[0]
    if t >= times[-1]:
        return values[-1]
    lo, hi = 0, len(times) - 1
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if times[mid] <= t:
            lo = mid
        else:
            hi = mid
    t0, t1 = times[lo], times[hi]
    f = 0.0 if t1 <= t0 else (t - t0) / (t1 - t0)
    v0, v1 = values[lo], values[hi]
    if len(v0) == 4:
        return q_slerp(v0, v1, f)
    return [v0[i] + (v1[i] - v0[i]) * f for i in range(len(v0))]


def retarget_clip(pack, anim, ctx, out_times):
    """Resample a Vinish clip onto the target frame times.

    Returns (quats, locs):
        quats[bone] = [quaternion per output frame]   (the value to keyframe)
        locs[bone]  = [Vector per output frame]        (the Hips offset only)
    """
    prep = prepare_channels(pack, anim)
    src_span = 0.0
    for entry in prep.values():
        for key in ("rot", "loc"):
            if key in entry and entry[key][0]:
                src_span = max(src_span, entry[key][0][-1])
    tgt_span = out_times[-1] if out_times else 0.0
    if src_span <= 1e-6 or tgt_span <= 1e-6:
        return None, None
    scale = src_span / tgt_span

    src_local = ctx["src_local_rot"]
    qt0 = ctx["qt0"]
    lr = ctx["lr"]
    bones = ctx["bones"]

    quats = {b: [] for b in bones}
    locs = {"Hips": []}

    hips_entry = prep.get("Hips", {})
    hips_rest = ctx["hips_rest"]
    hips_parent_rot = ctx["hips_parent_rot"]

    for t_out in out_times:
        t_src = t_out * scale
        for b in bones:
            entry = prep.get(b)
            qs = None
            if entry and "rot" in entry:
                times, values = entry["rot"]
                qs = sample_track(times, values, t_src)
            if qs is None:
                ds = [0.0, 0.0, 0.0, 1.0]
            else:
                # ds is the bone's rotation *relative to its own rest frame*
                # (L_s^-1 @ B_s), so it is independent of the target's bone
                # roll: applying it reproduces the source's anatomical motion
                # on this character's own bone axes.
                ds = q_mul(q_conj(src_local.get(b, [0.0, 0.0, 0.0, 1.0])), qs)
            rq = ds
            quats[b].append(rq)
        # Hips: vertical bob only, scaled by the character's height ratio.
        dz = 0.0
        if hips_entry and "loc" in hips_entry:
            times, values = hips_entry["loc"]
            v = sample_track(times, values, t_src)
            if v is not None:
                d = [v[i] - hips_rest[i] for i in range(3)]
                w = m3_v(hips_parent_rot, d)
                dz = w[2]
        locs["Hips"].append((0.0, 0.0, dz * ctx["height_ratio"]))
    return quats, locs


# ---------------------------------------------------------------------------
# actions
# ---------------------------------------------------------------------------

def _new_fcurve(act, path, index):
    try:
        return act.fcurves.new(data_path=path, index=index)
    except Exception:
        try:
            return act.fcurves.new(path, index=index)
        except Exception:
            return None


def build_action(name, arm_obj, bones, frames, quats, locs):
    """Create one Blender action holding the retargeted clip."""
    act = bpy.data.actions.new(name)
    ad = arm_obj.animation_data_create()
    ad.action = act
    prefs = bpy.context.preferences.edit
    old_interp = getattr(prefs, "keyframe_new_interpolation_type", None)
    if old_interp is not None:
        prefs.keyframe_new_interpolation_type = "LINEAR"
    try:
        used_fcurves = True
        curves = {}
        for b in bones:
            path = 'pose.bones["%s"].rotation_quaternion' % b
            for i in range(4):
                fc = _new_fcurve(act, path, i)
                if fc is None:
                    used_fcurves = False
                    break
                curves[(path, i)] = fc
            if not used_fcurves:
                break
        if used_fcurves:
            for b in bones:
                path = 'pose.bones["%s"].rotation_quaternion' % b
                for i in range(4):
                    fc = curves[(path, i)]
                    for k, fr in enumerate(frames):
                        fc.keyframe_points.insert(fr, float(quats[b][k][i]))
            if "Hips" in locs:
                path = 'pose.bones["Hips"].location'
                for i in range(3):
                    fc = _new_fcurve(act, path, i)
                    if fc is None:
                        break
                    for k, fr in enumerate(frames):
                        fc.keyframe_points.insert(fr, float(locs["Hips"][k][i]))
        else:
            # fallback: let Blender build the curves
            for k, fr in enumerate(frames):
                for b in bones:
                    pb = arm_obj.pose.bones[b]
                    pb.rotation_quaternion = quats[b][k]
                    pb.keyframe_insert("rotation_quaternion", frame=fr)
                if "Hips" in locs:
                    pb = arm_obj.pose.bones["Hips"]
                    pb.location = locs["Hips"][k]
                    pb.keyframe_insert("location", frame=fr)
    finally:
        if old_interp is not None:
            prefs.keyframe_new_interpolation_type = old_interp
    for fc in _all_fcurves(act):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    return act


def _all_fcurves(act):
    out = []
    try:
        out.extend(list(act.fcurves))
    except Exception:
        pass
    try:
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(list(cb.fcurves))
    except Exception:
        pass
    return out


# ---------------------------------------------------------------------------
# export
# ---------------------------------------------------------------------------

def call_gltf_export(**kwargs):
    """Call the glTF exporter, dropping options this Blender does not know."""
    try:
        props = bpy.ops.export_scene.gltf.get_rna_type().properties
    except Exception:
        props = {}
    filtered = {}
    for k, v in kwargs.items():
        if not props or k in props:
            filtered[k] = v
        else:
            print("WARN: glTF exporter option %r not supported by this Blender "
                  "(ignored)" % k)
    return bpy.ops.export_scene.gltf(**filtered)


def export_rigged(obj, arm_obj, path):
    """Export the rigged character (mesh + skin + clips)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    kwargs = dict(
        filepath=path, export_format="GLB", export_apply=False, export_yup=True,
        export_skins=True, export_animations=True, export_cameras=False,
        export_lights=False, use_selection=True, export_extras=True,
        export_texcoords=False, export_normals=True,
        export_force_sampling=True, export_frame_range=False,
        export_anim_slide_to_zero=True, export_bake_animation=False,
        export_materials="EXPORT", export_def_bones=False,
    )
    if bpy.app.version >= (4, 0, 0):
        kwargs["export_animation_mode"] = "NLA_TRACKS"
    else:
        kwargs["export_nla_strips"] = True
    call_gltf_export(**kwargs)
    return path


# ---------------------------------------------------------------------------
# GLB post-processing: clip names, noPose, material alias
# ---------------------------------------------------------------------------

def _norm_name(s):
    out = []
    for ch in s.lower():
        out.append(ch if ch.isalnum() else "_")
    return "".join(out).strip("_")


def postprocess_glb(path, clip_names, rigged, arm_name):
    """Rename the clips, add `noPose` and alias the eye material.

    The GLB is re-written in place with the stdlib only (no Blender).
    """
    js, binary = read_glb(path)
    notes = []
    problems = []
    anims = js.get("animations", [])
    if rigged:
        want = [c for c in clip_names if _norm_name(c) != "sprint"]
        matched = {}
        leftover = []
        for a in anims:
            n = _norm_name(a.get("name", ""))
            hit = None
            for cn in want:
                if cn in matched:
                    continue
                if _norm_name(cn) == n:
                    hit = cn
                    break
            if hit is None:
                for cn in want:
                    if cn in matched:
                        continue
                    if n.endswith(_norm_name(cn)) or n.startswith(_norm_name(cn)):
                        hit = cn
                        break
            if hit is None:
                for cn in want:
                    if cn in matched:
                        continue
                    if _norm_name(cn) in n:
                        hit = cn
                        break
            if hit is None:
                leftover.append(a)
            else:
                matched[hit] = a
        # anything that did not map is dropped: the game must never see a
        # 'sprint' action (the controller picks it before 'run').
        for a in leftover:
            notes.append("clip %r dropped (not one of the seven game clips)"
                         % a.get("name", ""))
        missing = [c for c in want if c not in matched]
        if missing:
            problems.append("could not map %d clip(s): %s"
                            % (len(missing), ", ".join(missing)))
        js["animations"] = [matched[c] for c in want if c in matched]
        for c in want:
            a = matched.get(c)
            if a is not None and a.get("name") != c:
                notes.append("clip %r renamed to %r" % (a.get("name"), c))
                a["name"] = c
        if len(js["animations"]) != len(clip_names):
            problems.append("the GLB holds %d animations, expected %d"
                            % (len(js["animations"]), len(clip_names)))
        # noPose: the game reads root.userData.noPose; the glTF scene root
        # node's extras are copied onto scene.userData by three.js.
        scenes = js.setdefault("scenes", [])
        if scenes:
            scenes[0].setdefault("extras", {})["noPose"] = True
            roots = scenes[0].get("nodes") or []
            if roots:
                js["nodes"][roots[0]].setdefault("extras", {})["noPose"] = True
        for n in js.get("nodes", []):
            if n.get("name") == arm_name:
                n.setdefault("extras", {})["noPose"] = True
        js.setdefault("asset", {}).setdefault("extras", {})["noPose"] = True
    # The model contract requires the iris material to be named
    # `eye_eye_iris`.  v6 calls the material the iris mesh actually uses
    # `eye_iris` and also carries an unused `eye_iris_ring`.  Rename the
    # material in use and keep the old names as aliases so nothing that
    # looks the old name up breaks.
    mats = js.get("materials", [])
    names = [m.get("name") for m in mats]
    if "eye_eye_iris" not in names:
        source = "eye_iris" if "eye_iris" in names else (
            "eye_iris_ring" if "eye_iris_ring" in names else None)
        if source is not None:
            for m in mats:
                if m.get("name") == source:
                    m["name"] = "eye_eye_iris"
                    alias = json.loads(json.dumps(m))
                    alias["name"] = source
                    mats.append(alias)
                    notes.append("material %s renamed to eye_eye_iris "
                                 "(%s kept as an alias)" % (source, source))
                    break
        else:
            problems.append("no iris material found to rename to eye_eye_iris")
    write_glb(path, js, binary)
    return {
        "animations": [a.get("name", "") for a in anims],
        "notes": notes,
        "problems": problems,
    }


# ---------------------------------------------------------------------------
# QA renders
# ---------------------------------------------------------------------------

def render_qa(v6, cx, spec, outdir, arm_obj, actions):
    faces = os.path.join(outdir, "faces")
    os.makedirs(faces, exist_ok=True)
    cam, cd = v6["setup_render"]()
    shot = v6["shot"]
    H = max(v.z for v in cx.geo.verts)
    cz = cx.cz - cx.shift
    id_ = spec["id"]
    ad = arm_obj.animation_data if arm_obj else None
    if ad is not None:
        ad.action = None
        for tr in ad.nla_tracks:
            tr.mute = True
        bpy.context.scene.frame_set(1)
    shot(os.path.join(faces, "%s_face_tpose.png" % id_), cam, cd, cz, 1.0, 85,
         0.0, (460, 600))
    for clip, t in QA_FRAMES:
        act = actions.get(clip)
        if act is None or ad is None:
            continue
        ad.action = act
        frame = 1 + int(round(t * CLIP_FPS[clip]))
        bpy.context.scene.frame_set(frame)
        shot(os.path.join(faces, "%s_%s_t%0.2f.png" % (id_, clip, t)), cam, cd,
             H * 0.52, H * 1.75, 50, 0.0, (600, 800))
    if ad is not None:
        ad.action = None
        for tr in ad.nla_tracks:
            tr.mute = False
    return faces


# ---------------------------------------------------------------------------
# reporting helpers
# ---------------------------------------------------------------------------

def load_rig_inputs(path):
    if not path or not os.path.isfile(path):
        print("WARN: rig_inputs.json not found at %r - using the built-in "
              "fallbacks" % (path,))
        return None
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def resolve_clip_map(rig_inputs):
    if rig_inputs and rig_inputs.get("clip_map"):
        return rig_inputs["clip_map"]
    return CLIP_MAP_FALLBACK


def anchor_deviations(table, height, rig_inputs):
    """Bones whose derived anchor differs from the scaled mannequin by > 2 cm."""
    src = {}
    if rig_inputs:
        for b in rig_inputs.get("bones", []):
            src[b["name"]] = b["pos"]
    out = []
    k = height / 1.8
    for name in sorted(table):
        pos = src.get(name) or MANNEQUIN_POS.get(name)
        if pos is None:
            continue
        exp = mannequin_pos(name)
        head = table[name][0]
        want = Vector((exp[0] * k, exp[1] * k, exp[2] * k))
        d = (head - want).length
        if d > ANCHOR_TOL:
            out.append({
                "bone": name,
                "deviation_cm": round(d * 100.0, 2),
                "expected": [round(want.x, 4), round(want.y, 4), round(want.z, 4)],
                "actual": [round(head.x, 4), round(head.y, 4), round(head.z, 4)],
            })
    out.sort(key=lambda e: -e["deviation_cm"])
    return out


def rest_frame_error(arm_obj, world_rot):
    """Largest difference between the intended and the actual rest frames."""
    worst = 0.0
    for bone in arm_obj.data.bones:
        want = world_rot.get(bone.name)
        if want is None:
            continue
        m = bone.matrix_local.to_3x3()
        for i in range(3):
            for j in range(3):
                worst = max(worst, abs(m[i][j] - want[i][j]))
    return worst


def pack_hips_parent_rot(pack):
    for idx, bone in pack.bone_of_node.items():
        if bone == "Hips":
            p = pack.parent_node.get(idx)
            if p is None:
                return m3_identity()
            return pack.node_world_rot.get(p, m3_identity())
    return m3_identity()


# ---------------------------------------------------------------------------
# per-character builds
# ---------------------------------------------------------------------------

def build_rigged_character(spec, v6, packs, clip_map, rig_inputs, outdir,
                           do_render):
    id_ = spec["id"]
    rec = install_hand_recorder(v6)
    cx = v6["build_character"](spec)
    obj = v6["to_object"](cx, spec)

    table = build_bone_table(cx, v6, rec)
    src_local = source_rest_rotations(packs)
    if src_local:
        qt0, world_rot = intended_rest_rotations(src_local, table)
        rest_source = "vinish rest pose"
    else:
        qt0, world_rot = fallback_rest_rotations(table)
        rest_source = "fallback (no pack loaded)"
        # Without a pack the source's rest frame is unknown: assume the
        # source's bone frames are the intended target frames.
        src_local = {n: q_from_m3(m) for n, m in qt0.items()}
    arm_obj = create_armature(id_ + "_rig", table, world_rot)
    rest_err = rest_frame_error(arm_obj, world_rot)
    if rest_err > 1e-3:
        print("WARN: %s: the armature rest frames differ from the intended "
              "ones by %.5f (max element error)" % (id_, rest_err))
    lr = rest_local_rotations(arm_obj)

    weights, wstats = compute_weights(cx.geo, table,
                                      {"T": cx.T, "arm_z": v6["ARM_Z"]})
    apply_weights(obj, weights)
    obj.parent = arm_obj
    mod = obj.modifiers.new(name="Armature", type="ARMATURE")
    mod.object = arm_obj
    mod.use_vertex_groups = True
    mod.use_bone_envelopes = False

    height = float(spec.get("height", 1.72))
    ratio = height / 1.8
    bones = bone_order()
    actions = {}
    clip_info = []
    for entry in clip_map:
        target = entry.get("target")
        if not target or target not in CLIP_NAMES:
            continue
        if _norm_name(target) == "sprint":
            print("REFUSING to export the sprint clip (the controller would "
                  "prefer it over run)")
            continue
        pack = packs.get(entry.get("source_pack"))
        anim = pack.animation(entry.get("source_clip")) if pack else None
        if anim is None:
            clip_info.append({
                "target": target, "status": "MISSING SOURCE",
                "source_pack": entry.get("source_pack"),
                "source_clip": entry.get("source_clip"),
            })
            continue
        fps = CLIP_FPS[target]
        dur = float(entry.get("target_duration") or 1.0)
        nframes = int(round(dur * fps)) + 1
        frames = list(range(1, nframes + 1))
        out_times = [k / float(fps) for k in range(nframes)]
        hips_rest = list(pack.rest_local_pos.get("Hips", [0.0, 0.0, 0.0]))
        ctx = {
            "src_local_rot": src_local,
            "qt0": qt0,
            "lr": lr,
            "bones": bones,
            "height_ratio": ratio,
            "hips_rest": hips_rest,
            "hips_parent_rot": pack_hips_parent_rot(pack),
        }
        quats, locs = retarget_clip(pack, anim, ctx, out_times)
        if quats is None:
            clip_info.append({
                "target": target, "status": "EMPTY SOURCE CLIP",
                "source_pack": entry.get("source_pack"),
                "source_clip": entry.get("source_clip"),
            })
            continue
        act = build_action(target, arm_obj, bones, frames, quats, locs)
        ad = arm_obj.animation_data
        track = ad.nla_tracks.new()
        track.name = target
        strip = track.strips.new(target, 1, act)
        actions[target] = act
        clip_info.append({
            "target": target, "status": "OK",
            "source_pack": entry.get("source_pack"),
            "source_clip": entry.get("source_clip"),
            "fps": fps, "frames": nframes, "duration": dur,
            "loop": bool(entry.get("loop")),
        })
    if arm_obj.animation_data is not None:
        arm_obj.animation_data.action = None

    glb = os.path.join(outdir, id_ + ".glb")
    export_rigged(obj, arm_obj, glb)
    info = postprocess_glb(glb, CLIP_NAMES, True, id_ + "_rig")

    st = v6["stats"](cx, spec)
    st["glb_bytes"] = os.path.getsize(glb)
    st["rigged"] = True
    st["bone_count"] = len(arm_obj.data.bones)
    st["rest_source"] = rest_source
    st["rest_frame_error"] = round(rest_err, 6)
    st["clips"] = clip_info
    st["clips_exported"] = info["animations"]
    st["weights"] = {
        "max_influences": wstats["max_influences"],
        "bones_used": wstats["bones_used"],
        "unweighted_verts": wstats["unweighted_verts"],
        "verts_per_bone": wstats["verts_per_bone"],
    }
    st["anchor_deviations"] = anchor_deviations(table, height, rig_inputs)
    st["notes"] = info["notes"]
    st["problems"] = info["problems"]
    st["over_tris"] = max(0, st["tris"] - TRIS_BUDGET)
    st["over_bytes"] = max(0, st["glb_bytes"] - GLB_BUDGET)
    if do_render:
        st["qa_faces"] = render_qa(v6, cx, spec, outdir, arm_obj, actions)
    return st


def build_static_character(spec, v6, outdir, do_render):
    id_ = spec["id"]
    cx = v6["build_character"](spec)
    obj = v6["to_object"](cx, spec)
    glb = os.path.join(outdir, id_ + ".glb")
    v6["export_glb"](obj, glb)
    st = v6["stats"](cx, spec)
    st["glb_bytes"] = os.path.getsize(glb)
    st["rigged"] = False
    st["clips"] = []
    st["clips_exported"] = []
    st["notes"] = ["static export: the untouched v6 path, no clips, no noPose"]
    st["problems"] = []
    st["over_tris"] = max(0, st["tris"] - TRIS_BUDGET)
    st["over_bytes"] = max(0, st["glb_bytes"] - GLB_BUDGET)
    if do_render:
        v6["render_all"](cx, spec, outdir, False)
    return st


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    spec_path = None
    outdir = "out/rig"
    anim_dir = "/data/home/anim/vinish"
    do_render = False
    only = None
    v6_path = None
    rig_inputs_path = None
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--spec":
            spec_path = argv[i + 1]
            i += 2
        elif a == "--outdir":
            outdir = argv[i + 1]
            i += 2
        elif a == "--anim-dir":
            anim_dir = argv[i + 1]
            i += 2
        elif a == "--render":
            do_render = True
            i += 1
        elif a == "--only":
            only = argv[i + 1]
            i += 2
        elif a == "--v6":
            v6_path = argv[i + 1]
            i += 2
        elif a == "--rig-inputs":
            rig_inputs_path = argv[i + 1]
            i += 2
        else:
            print("WARN: ignoring unknown argument %r" % a)
            i += 1
    if not spec_path:
        raise SystemExit("FATAL: --spec <specs.json> is required")
    here = os.path.dirname(os.path.abspath(__file__))
    if not v6_path:
        v6_path = os.path.join(here, "charforge_v6.py")
    if not rig_inputs_path:
        rig_inputs_path = os.path.join(
            os.path.dirname(os.path.abspath(spec_path)), "rig_inputs.json")

    with open(spec_path, "r", encoding="utf-8") as fh:
        specs = json.load(fh)
    if isinstance(specs, dict):
        specs = specs.get("characters", specs.get("specs", []))
    rig_inputs = load_rig_inputs(rig_inputs_path)
    clip_map = resolve_clip_map(rig_inputs)
    packs = load_packs(anim_dir, PACK_FILES)
    if not packs:
        print("WARN: no Vinish pack could be loaded - the rigged characters "
              "will be exported as meshes without clips")
    v6 = load_v6(v6_path)
    os.makedirs(outdir, exist_ok=True)

    report = []
    for spec in specs:
        sid = spec.get("id")
        if not sid:
            continue
        if spec.get("skip"):
            print("SKIPPED %s (spec marks it as skip)" % sid)
            continue
        if only and sid != only:
            continue
        if sid in RIGGED_IDS:
            st = build_rigged_character(spec, v6, packs, clip_map, rig_inputs,
                                        outdir, do_render)
        else:
            if sid not in STATIC_IDS:
                print("WARN: %s is in neither the rigged nor the static list - "
                      "exporting it static (v6 path)" % sid)
            st = build_static_character(spec, v6, outdir, do_render)
        report.append(st)
        print("EXPORTED %s" % json.dumps(st, sort_keys=True))
    with open(os.path.join(outdir, "report.json"), "w", encoding="utf-8") as fh:
        json.dump(report, fh, indent=1, sort_keys=True)
    print("REPORT %s" % os.path.join(outdir, "report.json"))
    for st in report:
        if st.get("over_tris"):
            print("OVER TRI BUDGET %s: %d tris (budget %d)"
                  % (st["id"], st["tris"], TRIS_BUDGET))
        if st.get("over_bytes"):
            print("OVER SIZE BUDGET %s: %d bytes (budget %d)"
                  % (st["id"], st["glb_bytes"], int(GLB_BUDGET)))
        for p in st.get("problems", []):
            print("PROBLEM %s: %s" % (st["id"], p))


if __name__ == "__main__":
    main()
