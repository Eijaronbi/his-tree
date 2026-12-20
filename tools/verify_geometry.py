#!/usr/bin/env python3
"""verify_geometry.py -- Blender-free check of the charforge_rig geometry math.

This harness runs the *real* v6 mesh builder (charforge_v6.py) on a tiny
`mathutils`/`bpy` stub, then runs charforge_rig.py's bone table, weighting and
anchor-deviation code on the resulting geometry.

It needs no Blender and no third-party code, so it can be run anywhere:

    python3 work/verify_geometry.py

What it proves:
  * the v6 geometry still builds (no exceptions, same code path),
  * the triangle / vertex counts and the per-material triangle split,
  * that the 65 bone anchors can be derived for every rigged character,
  * that no bone segment is degenerate (Blender refuses zero-length bones),
  * the weight histogram (max influences, bones used, unweighted vertices),
  * which bone anchors differ from the scaled Vinish mannequin by > 2 cm.

What it cannot prove (needs the operator's Blender):
  * the armature, the actions, the GLB export, the clip playback, the sizes.
"""

import json
import math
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
# stubs
# ---------------------------------------------------------------------------

class Vec:
    """A tiny stand-in for mathutils.Vector (only what v6/charforge need)."""

    def __init__(self, v=(0.0, 0.0, 0.0)):
        object.__setattr__(self, "x", float(v[0]))
        object.__setattr__(self, "y", float(v[1]))
        object.__setattr__(self, "z", float(v[2]))
        self._upd()

    def _upd(self):
        object.__setattr__(self, "length", math.sqrt(
            self.x * self.x + self.y * self.y + self.z * self.z))

    def __setattr__(self, key, val):
        object.__setattr__(self, key, val)
        if key in ("x", "y", "z"):
            self._upd()

    def __iter__(self):
        return iter((self.x, self.y, self.z))

    def __getitem__(self, i):
        return (self.x, self.y, self.z)[i]

    def __len__(self):
        return 3

    def __add__(self, o):
        return Vec((self.x + o.x, self.y + o.y, self.z + o.z))

    def __sub__(self, o):
        return Vec((self.x - o.x, self.y - o.y, self.z - o.z))

    def __mul__(self, s):
        return Vec((self.x * s, self.y * s, self.z * s))

    def __rmul__(self, s):
        return Vec((self.x * s, self.y * s, self.z * s))

    def __truediv__(self, s):
        return Vec((self.x / s, self.y / s, self.z / s))

    def __neg__(self):
        return Vec((-self.x, -self.y, -self.z))

    def __repr__(self):
        return "Vec(%.4f, %.4f, %.4f)" % (self.x, self.y, self.z)

    def dot(self, o):
        return self.x * o.x + self.y * o.y + self.z * o.z

    def cross(self, o):
        return Vec((self.y * o.z - self.z * o.y,
                    self.z * o.x - self.x * o.z,
                    self.x * o.y - self.y * o.x))

    def normalized(self):
        n = self.length
        if n < 1e-12:
            return Vec((0.0, 0.0, 0.0))
        return Vec((self.x / n, self.y / n, self.z / n))

    def copy(self):
        return Vec((self.x, self.y, self.z))


class _Wm:
    def read_factory_settings(self, **kwargs):
        return None


class _Ops:
    def __init__(self):
        self.wm = _Wm()


class _Bpy:
    """Just enough bpy for the v6 mesh builder (no rendering, no export)."""

    def __init__(self):
        self.ops = _Ops()
        self.data = _Ops()
        self.context = _Ops()


def load_module(path, name, extra):
    src = read_text(path)
    src = src.replace("import bpy\n", "")
    src = src.replace("from mathutils import Vector\n", "")
    src = src.replace("import struct\n", "")
    lines = src.rstrip().split("\n")
    while lines and lines[-1].strip() == "":
        lines.pop()
    if lines and lines[-1] == "main()":      # the v6 module calls main() at the end
        lines.pop()
    ns = dict(extra)
    ns["__name__"] = name
    ns["__file__"] = os.path.abspath(path)
    code = "\n".join(lines)
    try:
        code = compile(code, path, "exec")
    except NameError:            # some minimal python hosts have no compile()
        pass
    exec(code, ns)
    return ns


# ---------------------------------------------------------------------------
# the check
# ---------------------------------------------------------------------------

def main():
    v6_path = os.path.join(ROOT, "inputs", "charforge_v6.py")
    rig_path = os.path.join(ROOT, "charforge_rig.py")
    spec_path = os.path.join(ROOT, "inputs", "charforge_specs.json")
    rig_in_path = os.path.join(ROOT, "inputs", "rig_inputs.json")
    for p in (v6_path, rig_path, spec_path):
        if not (p in INJECTED or os.path.isfile(p)):
            print("FATAL: missing %s" % p)
            return 1
    rig_inputs = None
    if rig_in_path in INJECTED or os.path.isfile(rig_in_path):
        try:
            rig_inputs = json.loads(read_text(rig_in_path))
        except Exception:
            rig_inputs = None
    specs = json.loads(read_text(spec_path))
    if isinstance(specs, dict):
        specs = specs.get("characters", specs.get("specs", []))

    bpy = _Bpy()
    v6 = load_module(v6_path, "v6mod", {"bpy": bpy, "Vector": Vec})
    rig = load_module(rig_path, "rigmod", {"bpy": bpy, "Vector": Vec})

    expected_bones = None
    if rig_inputs:
        expected_bones = [b["name"] for b in rig_inputs["bones"]]

    out = []
    problems = []
    for spec in specs:
        sid = spec.get("id")
        if not sid or spec.get("skip"):
            continue
        rec = rig["install_hand_recorder"](v6)
        try:
            cx = v6["build_character"](spec)
        except Exception as exc:
            problems.append("%s: build_character failed: %s" % (sid, exc))
            continue
        st = v6["stats"](cx, spec)
        row = {
            "id": sid,
            "tris": st["tris"],
            "verts": st["verts"],
            "height": st["height"],
            "minz": st["minz"],
            "materials": st["materials"],
        }
        if st["tris"] > rig["TRIS_BUDGET"]:
            problems.append("%s: %d tris over the %d budget"
                            % (sid, st["tris"], rig["TRIS_BUDGET"]))
        if sid not in rig["RIGGED_IDS"]:
            row["note"] = "static (v6 path only)"
            out.append(row)
            continue
        table = rig["build_bone_table"](cx, v6, rec)
        names = sorted(table.keys())
        if expected_bones and sorted(expected_bones) != names:
            missing = sorted(set(expected_bones) - set(names))
            extra = sorted(set(names) - set(expected_bones))
            problems.append("%s: bone table mismatch (missing %s, extra %s)"
                            % (sid, missing, extra))
        degenerate = []
        for name in names:
            head, tail = table[name]
            seg = (tail - head).length
            if seg < 1e-5:
                degenerate.append((name, round(seg, 6)))
        if degenerate:
            problems.append("%s: degenerate bone segments %s" % (sid, degenerate))
        weights, wstats = rig["compute_weights"](
            cx.geo, table, {"T": cx.T, "arm_z": v6["ARM_Z"]})
        devs = rig["anchor_deviations"](table, float(spec.get("height", 1.72)),
                                        rig_inputs)
        row["bones"] = len(names)
        row["max_influences"] = wstats["max_influences"]
        row["bones_used"] = wstats["bones_used"]
        row["unweighted_verts"] = wstats["unweighted_verts"]
        row["anchor_deviations"] = devs
        row["fingers"] = {k: sorted(v.keys()) for k, v in rec.items()}
        if wstats["max_influences"] > rig["MAX_INFLUENCES"]:
            problems.append("%s: %d influences on one vertex"
                            % (sid, wstats["max_influences"]))
        if wstats["unweighted_verts"]:
            problems.append("%s: %d vertices got no weight"
                            % (sid, wstats["unweighted_verts"]))
        out.append(row)
        print("CHECK %s" % json.dumps(row, sort_keys=True))
    print("")
    print("PROBLEMS: %d" % len(problems))
    for p in problems:
        print("  - %s" % p)
    try:
        with open(os.path.join(HERE, "verify_geometry.json"), "w",
                  encoding="utf-8") as fh:
            json.dump({"characters": out, "problems": problems}, fh, indent=1,
                      sort_keys=True)
    except Exception as exc:
        print("(could not write verify_geometry.json: %s)" % exc)
    return 0


if __name__ == "__main__":
    sys.exit(main())
