# charforge v6 — changes from v5

Targeted at the four face-level defects that survived the v5 render: the beard
cut a black rectangle across the mouth, the kepi sat on the eyebrows, the hair
fringe read as stepped blocks, and three characters shipped over the triangle
budget. Keeps v5's structure intact: same CLI, same function names, same
material contract, same T-pose GLB contract.

File: `charforge_v6.py` (full file, written against `inputs/charforge_v5.py`).

**No spec changes.** `inputs/charforge_specs.json` is untouched — every v6
change is driven by the existing flags (`beard`, `hat`/`hat_style`,
`hair`, `coat`, `double`). No new assets, no new materials, no new flags.

---

## Defect 1 — Beard: rectangular mouth cut-out, flat mask, floating edge

**v5 path:** `build_beard(cx, geo, spec)` carved the beard out of the head's
own 44×28 face grid with a rectangular hole punched in the middle:

```python
if abs(p.x) < 0.44 and -0.56 < p.z < -0.25 and p.y < -0.35: return False
```

Three separate defects in one predicate:
1. the cut-out is a **rectangle** — v5's `f_bakary.jpg` shows a black slot
   across the mouth;
2. the beard was a **flat mask over the whole lower face** (everything below
   `z = -0.10r` in front of `y = 0.30r`), not a beard on the jaw;
3. the offset was full thickness right out to the boundary
   (`0.045 + 0.055 * clamp(...)`), so the beard's edge stood off the face as a
   floating lip.

**v6 change:** three new helpers + a rewritten `build_beard`.

- `beardline(x)` — the beard's **upper boundary** in head radii above the head
  centre: `-0.26 + 0.66 * abs(x) ** 1.6`. Just under the nose at the centre,
  rising to a sideburn at the ear. This is what makes the beard hug
  jaw / chin / cheeks instead of masking the lower face.
- `beard_back(x, z)` — how far back the beard reaches: in front of the ear at
  the sides (`0.30 - 0.58 * clamp((0.50 - abs(x)) / 0.50)`), wrapping under
  the jaw at the bottom (`+ 0.40 * clamp((-z - 0.50) / 0.35)`).
- `build_beard`'s `keep()` now uses both:
  `if p.z > beardline(p.x): return False` and
  `if p.y > beard_back(p.x, p.z): return False`.
- **The mouth opening is an oval, not a rectangle.** In `off()` the beard
  thins to 20 % of its thickness inside the ellipse
  `q = (p.x / 0.33) ** 2 + ((p.z + 0.42) / 0.085) ** 2`, with a smooth
  falloff over `q ∈ [0.5, 1.0]`. The lips stand 0.052r (≈ 6 mm) proud of the
  face, the thinned beard sits 0.008r (≈ 1 mm) proud, so the lips read
  **through** a rounded opening with no hard edge and no black slot.
- **No floating edge.** The offset is tapered by the distance to the beard's
  own boundary: `t = min(clamp((beardline(x) - p.z) / 0.07),
  clamp((beard_back(x, z) - p.y) / 0.06))`, and the offset becomes
  `base * (0.16 + 0.84 * t)` — 16 % of thickness at the edge, so the beard
  lies on the face instead of hovering off it.
- `drop()` still tucks the chin hair under the jaw, but as a ramp
  (`0.10 * rr * clamp((-rel - 0.70) / 0.25)`) rather than v5's flat 0.12r
  step, so the chin no longer has a shelf.

### Verification expectation
- `f_bakary.jpg` / `f_grant.jpg`: lips read clearly through a **rounded**
  opening; no black rectangle across the mouth; no dark slot at the chin.
- `f3_*` (3-quarter): the beard's silhouette follows the jaw and cheek, it
  does not read as a flat mask stuck on the front of the face; the edge sits
  on the face (no shadow line / floating lip along the jaw).
- `b_*` (back): the beard stops in front of the ear — the ear is not buried.
- Tri delta: **+68** per bearded character (bakary, salim, musa, grant).
  The beard is a bigger region than v5's mask (jaw + cheeks + sideburn) and
  is measured at 486 faces vs v5's 418 on the same head grid.

---

## Defect 2 — Kepi sat on the eyebrows / brim in front of the face

**v5 path:** `build_hat(cx, geo, spec)`, kepi branch: band at
`z0 = cz + 0.42 * r`, accent band radius `0.865 * r`, peak running from
`y = -0.80 * r` to `y = -1.40 * r` at `z0 + 0.02r → z0 - 0.09r`.

The brow tube tops out at `cz + 0.443r`, so the v5 band (starting at
`cz + 0.42r`) sat **on** the eyebrows, and the peak reached ~6 cm in front of
the face — v5's `f_parker.jpg` and `f_player_1865.jpg` read as a plate over
the eyes.

**v6 change** (`build_hat`, kepi branch only; the boater branch is untouched
because no spec uses it):

| item | v5 | v6 |
|------|-----|----|
| band bottom | `cz + 0.42r` | `cz + 0.52r` (lifted 0.10r ≈ 1.2 cm) |
| accent band radius | `0.865r` | `0.855r` (shrunk) |
| dome radii | 0.84 / 0.85 / 0.88 / 0.88 r | unchanged |
| peak front tip | `y = -1.40r`, `z = z0 - 0.09r` | `y = -1.12r`, `z = z0 - 0.02r` (trimmed + raised) |
| peak radii | 0.56 / 0.53 / 0.40 r | 0.60 / 0.56 / 0.42 r (slightly wider, shorter) |
| dome / band / peak segments | 32 / 32 / 20 | 16 / 16 / 12 (see Defect 4) |

The brow tube's top is `cz + 0.443r` and the band now starts at `cz + 0.52r`
→ **0.077r (≈ 9 mm) of clearance**, so no z-fighting and no brow poking
through the band. The peak's lower lip is at `z0 - 0.02r = cz + 0.50r`, still
above the brows, and it projects ~2.5 cm past the face instead of 6 cm.

`build_character`'s `extra` for hat characters goes `0.016 → 0.022`, because
the hat now sits higher and the total height (hat included) must stay at
`spec.height`: v5 height factor `1.008/1.016 = 0.992`, v6 `1.0148/1.022 =
0.993` — the same.

### Verification expectation
- `f_parker.jpg`, `f_grant.jpg`, `f_sergeant.jpg`, `f_player_1865.jpg`:
  the kepi band sits **above** the eyebrows with visible forehead between
  band and brow; the brows are not in shadow or clipped by the band.
- `f3_*`: the peak is shorter and reads as a kepi visor, not a plate over the
  eyes; no gap between the peak and the band.
- `k_*` (back-side): the dome's back seam still closes; the hair does not
  poke through the crown (the hair cap's offset is ramped to zero above
  `rp.z = 0.95r` for hat characters).
- Tri delta: **−560** per hat character (parker, grant, sergeant,
  player_1865). The kepi was 1 176 tris in v5 (dome 832 + band 64 +
  peak 280); it is 616 in v6 (416 + 32 + 168).

---

## Defect 3 — Hair fringe read as stepped blocks

**v5 path:** `build_hair(cx, geo, spec)` built the hair by carving the head's
44×28 face grid through `head_shell` with a hairline predicate
`keep = lambda p: p.z > hairline_z(p)`.

Two problems: the boundary was a **stair-stepped polyline** (the head grid is
44 columns wide, so the hairline snapped in visible steps across the forehead
— v5's `f_miep.jpg`, `f_booth.jpg`, `f_character-male-a.jpg`,
`f_player_1865.jpg`), and the offset was full thickness right out to the
boundary, so the hair's edge floated off the scalp.

**v6 change:** the hair is no longer carved out of the head grid. It is its
own smooth cap.

- **`hairline_curve(a)`** — the hairline is now one smooth closed curve
  around the head, parameterised by azimuth `a` (0 = right ear, +π/2 = back,
  −π/2 = front). The front hairline is `0.58 - 0.45 * abs(0.88 cos a) ** 2`
  (dipping at the temples), the back sits low at `-0.35`, and the sideburn is
  a **smooth Gaussian bump** either side of the ears:
  `max(exp(-((t / 0.60) ** 2)), exp(-(((t - π) / 0.60) ** 2)))`.
  v5's hard `zl = max(zl, 0.16)` test — the step where the sideburn band met
  the back of the head — is gone.
- **`hair_cap(cx, ncols=36, nrows=6, afro, under_hat)`** — the cap is built
  on the *same* skull surface as the head (same ellipsoid + same
  `head_deform`), offset along the skull normal:
  - rows run from the crown (`th = 0.05`) to the boundary
    (`th_end = acos(zb / 1.08)`), so the rows **follow the skull curve** and
    the surface is a smooth function of the skull, not a grid selection;
  - the offset **tapers to 18 %** at the boundary
    (`off = base * (0.18 + 0.82 * taper)`), so the hair's edge lies on the
    scalp — no floating lip;
  - the crown pole is placed at the same offset as the first ring
    (`cz + (1.08 + pole_base) * r`), otherwise the crown of the head reads
    as a dimple;
  - under a kepi the offset is ramped to zero above `rp.z = 0.95r`
    (`clamp((0.95 - rp.z) / 0.10)`, a smooth ramp, no step) so the hair
    cannot push through the crown. The fringe at `0.58r` is untouched.
- `hairline_z(p)` is **removed** — it had no other caller.
- `build_hair` keeps v5's `long` and `bun` extras unchanged (the long-hair
  loft and the bun ellipsoid are byte-identical to v5); the `afro` branch
  now routes through `hair_cap(..., afro=True)` with the same 0.20–0.24 r
  offset it had.

### Verification expectation
- `f_miep.jpg`, `f_booth.jpg`, `f_character-male-a.jpg`,
  `f_player_1865.jpg`: the hairline is a **smooth curve** across the
  forehead — no stair-steps, no blocky corners; the hair's edge sits on the
  scalp with no floating lip or shadow line along the boundary.
- `f3_*`: the temple transition into the sideburn is a smooth dip, not a
  step; the hair does not float above the skull at the sides.
- `b_*` / `k_*`: the back of the head is covered smoothly to the nape; the
  crown has no dimple.
- Tri delta: **−172** for every character with hair (568 → 396): the cap is
  36 columns × 6 rows = 360 side tris + 36 pole tris.

---

## Defect 4 — parker / grant / sergeant over the 26 000 triangle budget

**v5 path:** v5 shipped parker 26 560, grant 26 916, sergeant 26 124 tris —
over the 26 000 bar (the v5 report's own note says
*"tris over 26k for parker/grant/sergeant"*). The overshoot is not one
thing: it is a smooth kepi built at 32 segments, 48 coat buttons built at
8×6 segments, and a hair cap carved at full head-grid resolution.

**v6 change:** three trims, all in already-defective geometry, none of them
touching the protected parts (hands/fingers, recessed eye domes, shoulder
caps, trouser pelvis, arm length):

| what | function | v5 | v6 | Δ |
|------|----------|----|----|---|
| kepi dome segments | `build_hat` | 32 | 16 | −416 |
| kepi accent band segments | `build_hat` | 32 | 16 | −32 |
| kepi peak segments | `build_hat` | 20 | 12 | −112 |
| coat button segments | `build_outfit` | 8 × 6 | 6 × 4 | −44 per button |
| hair cap | `hair_cap` | head-grid carve | 36 × 6 | −172 per character |

The coat buttons were the worst offender: 11 mm studs at 8×6 segments are
**80 tris each**, so 8 buttons (grant, sergeant) cost 640 tris and 4 buttons
(parker, player_1865) cost 320. At 6×4 they cost 36 each.

**New guard rails** (so this cannot silently regress):
- `TRIS_BUDGET = 26000` at the top of the file;
- `Geo.tris_by_material()` — per-material triangle counts;
- `stats()` prints **`TRIS OVER BUDGET <id> <tris> budget 26000`** plus the
  per-material breakdown, so the VM run shows exactly which material to
  trim next;
- `report.json` now carries `tris_by_material` per id.

### Projected tri counts (v5 baseline + the exact deltas above)

v5 baseline is the authoritative `proofs/v5/report.json` on the `proofs`
branch. Hair/beard/hat/button deltas are **computed**, not guessed: the
head grid, `hairline_z`, `hairline_curve`, `hair_cap`, `beardline`,
`beard_back` and the `loft`/`ellipsoid` tri formulas were ported to a
separate checker and run against the same head mesh, giving 568 → 396 for the
hair, 418 → 486 for the beard, 1 176 → 616 for the kepi and 80 → 36 per
button.

| id | v5 tris | hair | hat | buttons | beard | **v6 projected** | bar |
|----|---------|------|-----|---------|-------|------------------|-----|
| amina | 19 152 | — | — | — | — | **19 152** | ok |
| bakary | 19 944 | — | — | — | +68 | **20 012** | ok |
| salim | 19 944 | — | — | — | +68 | **20 012** | ok |
| musa | 19 944 | — | — | — | +68 | **20 012** | ok |
| parker | 26 560 | −172 | −560 | −176 (4) | — | **25 652** | ok |
| grant | 26 916 | −172 | −560 | −352 (8) | +68 | **25 900** | ok |
| booth | 25 020 | −172 | — | — | — | **24 848** | ok |
| sergeant | 26 124 | −172 | −560 | −352 (8) | — | **25 040** | ok |
| miep | 23 608 | −172 | — | — | — | **23 436** | ok |
| player_1865 | 25 804 | −172 | −560 | −176 (4) | — | **24 896** | ok |
| character-male-a | 24 500 | −172 | — | — | — | **24 328** | ok |

**grant is the tight one (100 tris of headroom).** If the VM run measures
grant above 26 000, the next lever in order: drop the coat buttons to 5×3
(−24 more per button → −192 on grant), then the kepi peak to 10 segments
(−28). Do **not** touch the head or eye tessellation — the face is the thing
being fixed.

GLB size: v5's largest was grant at 528 056 bytes, and v6 has fewer
triangles than v5 for every character, so all GLBs stay under 0.6 MB.
(Re-measure on the VM; `report.json` carries `glb_bytes`.)

---

## What I deliberately did NOT change

- **Hands and fingers** (`hand_parts`, `build_body`) — v5's palm + thumb +
  4-finger lofts are kept as-is. The only diff in that region is two
  leading spaces removed from two comment lines.
- **Recessed eye domes** (`build_face`: eye_white / eye_iris / eye_pupil /
  upper lid / brow / nose / lips / ears) — byte-identical to v5.
- **Shoulder caps** (`build_body`, `build_outfit`) — untouched.
- **Trousers pelvis** (`build_outfit`'s `prows`) — untouched.
- **`ARM` / `ARM_Z` / arm length and the `posed_verts` arm rotation** —
  untouched.
- **Torso, legs, shoes** — untouched.
- **`TORSO` table** — untouched.
- **Material contract** — `skin / skin_shade / eye_white / eye_iris /
  eye_pupil / brow / lips / shoes / clothes_top / clothes_bottom /
  clothes_accent` all still emitted; `hair`, `beard`, `hat`, `glasses_frame`
  are still extras (the contract is a subset, not a closed set).
- **Game-attire dispatch** (`game_attire = true` → bare skin torso, no
  shirt, no skirt, trousers only) — untouched. amina / bakary / salim /
  musa are unaffected by every change above except bakary's, salim's and
  musa's beard.
- **CLI** (`--spec`, `--outdir`, `--render`, `--pose`, `--only`) — unchanged.
- **Render setup** — CYCLES CPU, 120 samples, `use_denoising = False`,
  max bounces 4, same three area lights, same 460×600 face / 600×800 body
  resolutions. PNG out, JPEG at q 82 downstream.
- **`charforge_specs.json`** — untouched (see above).
- **Theatre stage and audience** (`audience_lod/`, `audience_far/`) — not
  touched.
- **Lofi** — still `skip: true`; the stray pole in Lofi's mesh is a fix on
  the existing rigged GLB, not a re-forge. v6 does not touch Lofi.

One dead line was removed: `ellipsoid_eye = None` in `build_face` (v5 left
it unused). No geometry effect.

---

## How to verify

On the dev VM (`/data/home/his-tree`), with this file and
`inputs/charforge_specs.json`:

```
python charforge_v6.py \
  --spec inputs/charforge_specs.json \
  --outdir /data/home/out/v6 \
  --render --pose
```

Then, per character id in `/data/home/out/v6/faces/`:

- `f_<id>.png` — face. **Beard**: lips read through a rounded opening, no
  black rectangle. **Hat**: band above the brows with forehead showing.
  **Hair**: smooth hairline, no stepped blocks.
- `f3_<id>.png` — 3-quarter. Same checks plus cheek/jaw shading.
- `b_<id>.png` — back. Beard stops in front of the ear; hair covers the
  nape smoothly; no crown dimple.
- `s_<id>.png`, `k_<id>.png` — side and back-side. No shadow line or
  floating lip along the beard edge or the hair edge.
- `p_<id>.png`, `p3_<id>.png` — posed. Arms and fingers unchanged from v5.

And `/data/home/out/v6/report.json` for `tris`, `verts`, `glb_bytes`,
`tris_by_material` per id.

**Gate:**

- Height within ±1 cm of `spec.height`.
- Tris ≤ 26 000 per id — **and the run must not print
  `TRIS OVER BUDGET`**.
- GLB ≤ 0.6 MB per id.
- Feet at y = 0, T-pose export (the game's `armDown:'auto'` vertex path
  handles the pose).

**What I could not verify here:** this server has no Blender and no sandbox
box, so I did not run a render and I have not seen a v6 proof image. The
triangle figures above are computed from an exact port of the changed
tessellation against v5's authoritative baseline, not measured from a v6
build. The geometry changes themselves (hat lift, beard region, hair cap)
have been reasoned through against the head's own dimensions, but they have
**not** been looked at. The face shots are the real test — if a beard or a
fringe still fails, say which view and I will cut the next revision.
