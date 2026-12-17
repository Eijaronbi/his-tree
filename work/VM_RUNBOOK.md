# v6 run sheet — dev VM (instabox)

Everything the VM agent needs to build, render and report v6. The builder
runs on the GPU-less box: **CYCLES CPU, denoising off** (EEVEE_NEXT cannot be
used on this box — no `libEGL.so.1`).

---

## 1. Files to carry over

| file | from | to on the VM |
|------|------|--------------|
| `charforge_v6.py` | this workspace | `/data/home/his-tree/charforge_v6.py` |
| `V6_CHANGES.md` | this workspace | `/data/home/his-tree/V6_CHANGES.md` |
| `work/V6_REVIEW.md` | this workspace | `/data/home/his-tree/V6_REVIEW.md` |
| `inputs/charforge_specs.json` | unchanged | `/data/home/his-tree/inputs/charforge_specs.json` |

`inputs/charforge_specs.json` is **byte-identical to v5** — do not edit it.

## 2. Build + render

```
cd /data/home/his-tree
python charforge_v6.py \
  --spec inputs/charforge_specs.json \
  --outdir /data/home/out/v6 \
  --render --pose
```

Single character while iterating (much faster than all 11):

```
python charforge_v6.py --spec inputs/charforge_specs.json \
  --outdir /data/home/out/v6 --render --pose --only grant
```

Outputs:

- `/data/home/out/v6/<id>.glb` — T-pose export, feet at y = 0.
- `/data/home/out/v6/faces/f_<id>.png`, `f3_`, `b_`, `s_`, `k_`, `p_`, `p3_`.
- `/data/home/out/v6/report.json` — `tris`, `verts`, `glb_bytes`, `height`,
  `minz`, `materials`, `tris_by_material` per id.

## 3. What the run must print

- **No** `TRIS OVER BUDGET` line. The builder prints one per id that is over
  26 000, with that id's triangle count and the per-material breakdown.
- No traceback.

## 4. Checks to run on the VM before reporting back

```bash
# triangle + size gate, straight from the report
python - <<'PY'
import json
r = json.load(open("/data/home/out/v6/report.json"))
rows = r["all_specs_export"]["rows"] if "all_specs_export" in r else r
for row in rows:
    print(row)
PY
```

Gate, per id: `tris` ≤ 26 000, `glb_bytes` ≤ 614 400, `minz` == 0,
`height` within ±0.01 m of the spec, and the eleven contract materials present
(`skin, skin_shade, eye_white, eye_iris, eye_pupil, brow, lips, shoes,
clothes_top, clothes_bottom, clothes_accent`).

Also check no mesh is named `Cube` / `Cube.001` (Cast.js hides those):

```bash
python - <<'PY'
import json, struct
def names(p):
    with open(p,'rb') as f:
        d = f.read()
    i = d.find(b'Cube')
    return 'Cube' in d.decode('utf8','ignore')
import glob
for p in sorted(glob.glob("/data/home/out/v6/*.glb")):
    print(p, "Cube" if names(p) else "ok")
PY
```

## 5. Proof images back to this workspace

Copy the PNGs out, then convert to JPEG at quality 82 (same as v5) into
`proofs/v6/<id>/{f_,f3_,b_,s_,k_,p_,p3_}<id>.jpg`:

```
proofs/v6/<id>/f_<id>.jpg
proofs/v6/<id>/f3_<id>.jpg
...
```

Also bring back `/data/home/out/v6/report.json` and the ten GLBs.

**The face shots are the real test.** If a beard still reads as a mask, a
hairline still steps, or a kepi still touches the brows, say which id and
which view and I will cut v7 — do not ship a face you have not looked at.

## 6. If a triangle budget is blown

Order of preference (never touch the head, the eye domes or the face):

1. coat buttons 6×4 → 5×3 (−24 tris each; −192 on grant, which has 8 buttons);
2. kepi peak 12 → 10 segments (−28);
3. kepi dome 16 → 14 segments (−52);
4. hair cap 36×6 → 34×6 (−40).

Never: head grid 44×28, eye dome tessellation, `hair_cap` rows below 5, or
the beard region (both are face quality).

## 7. Ship (only after the visual gate passes)

Live cast paths on `gh-pages`:

```
assets/models/characters/<id>.glb     amina bakary booth grant miep musa
                                        parker player_1865 salim sergeant
                                        character-male-a
```

- `lofi.glb` is **not** replaced — it is rigged. The stray pole is a fix on
  that GLB, separate from this work.
- `audience_lod/` and `audience_far/` are **not** touched.
- Swap **one** character first (`player_1865` is the avatar default and the
  most-seen), check the live page in a browser, then do the rest.
- Note the size drop: the current live GLBs are 1.3–2.8 MB; the v6 forge
  output is ≈ 0.4–0.5 MB. That is a real download win, but it also means the
  per-character `assets/textures/skins/<id>_albedo.png` binding needs a
  decision — see `work/V6_REVIEW.md` §2.
