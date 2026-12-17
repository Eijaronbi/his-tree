# charforge v5 — changes from v4

Targeted at the four v4 defects the operator flagged, plus a spec-vs-cast
audit. Keeps v4's structure intact: same CLI, same function names where
possible, same material contract.

File: `charforge_v5.py` (full replacement of v4 in `inputs/charforge_v4.py`).

## Defect 1 — Hands were mittens (no fingers)

**v4 path:** `hand_parts(cx, side)` returned `(palm, thumb)` where `palm`
was a 6-point tapered loft from wrist to fingertip with radii peaking at
0.031 — read as a single sausage with a thumb stub.

**v5 change:** `hand_parts(cx, side)` now returns `(palm, thumb, fingers)`
where `fingers` is a list of 4 lofts.

- `palm` — 3-point tapered loft, x = 0.380 → 0.420, radii (rx, ry):
  (0.0210, 0.0185), (0.0270, 0.0165), (0.0270, 0.0155). Slightly wider than
  the new arm wrist (0.3887) so the wrist-hand junction reads cleanly.
- `fingers` — index, middle, ring, pinky, each a 4-point tapered loft
  branching forward from `base_x = 0.4150` (slightly inside the palm front
  so the base cap is hidden inside the palm). Lengths 0.045 / 0.055 / 0.050
  / 0.040 (middle longest). Tip radii 0.0060–0.0070. y offsets ±0.018 to
  spread across palm width. z drops by 0.003 → 0.009 along the finger to
  curve toward the palm plane.
- `thumb` — same 4-point loft as v4 (radii 0.0170 → 0.0085), x slightly
  shifted (0.4050 → 0.4720) so it sits behind the new palm.

All three pieces are added to `geo` with `arm=True` so they rotate with
the arm in the posed view (v4 only tagged palm + thumb).

**`build_body`** updated to unpack the 3-tuple and add the 4 fingers.

`HAND` constant is kept as a reference but no longer consumed.

### Verification expectation
- Face/3-quarter views: hands at end of arms now show a palm + thumb + 4
  finger lofts with visible tips, no longer a continuous sausage.
- Posed (`p_*`) views: fingers follow the arm down, not floating.
- Tri delta: ≈ +400 per character (≈ +200 per hand; 4 fingers × ~48 tris).
- amina expected tris: 19,744 (v4) → ≈ 20,140 (v5). Comfortably under
  the 26 000 budget. parker/sergeant expected under 26 000 even with hats
  and coats (their v4 tris were ≈ 24–25 k).

## Defect 2 — Hip crease at the trousers/leg junction

**v4 path:** In `build_outfit`'s trousers branch, the `prows` pelvis taper
ran from `z = 0.610` down to `z = 0.355` with the bottom row's rx/ry =
(0.040, 0.034). The trouser leg shells (`leg_part(cx, side, 0.062, 0.470,
0.008, 0.008)`) covered `z = 0.470` → `0.062`. The two surfaces overlapped
from `z = 0.470` → `0.355`, but the pelvis tapered down to a narrow bottom
row that ended with a visible silhouette step where the conical pelvis
ended against the cylindrical leg shells — read as a dark crease in the
side view (`s_amina.jpg`).

**v5 change:** Trousers `prows` is rebuilt to **end at `z = 0.470`** (top
of the leg shells) with rx ≥ 0.099 so the bottom row fully encloses the
flared top of the leg shells. The pelvis now reads as a short skirt from
waist to upper-hip, and the leg shells take over cleanly from there.

```
prows = [(0.610, 0.084, 0.059),
         (0.560, 0.095, 0.065),
         (0.510, 0.099, 0.067),
         (0.490, 0.099, 0.066),
         (0.470, 0.099, 0.060)]
```

The `leg_part` call is unchanged (still `0.062, 0.470, 0.008, 0.008`), so
the leg shells still flare from z = 0.470 and reach x ≈ ±0.099 at their
top — the new pelvis bottom row matches that.

### Verification expectation
- Side view (`s_*`): silhouette at the hip is a single smooth shape; no
  dark indentation between the pelvis taper and the legs.
- Front / back / 3-quarter: trouser top still sits at the waist and the
  hip coverage is unchanged from the wearer's POV (the pelvis bottom now
  lies hidden inside the leg shells).
- Tri delta: ≈ −180 per character (5-row pelvis vs 8-row). Helps offset
  the +400 from the hand fingers.

## Defect 3 — Arms still slightly long and thin

**v4 path:** `ARM` had x range 0.060 → 0.4060 (span 0.346). The forearm
narrowed to r = 0.0255 at `x = 0.2702` before flaring back to r = 0.0265 at
the wrist.

**v5 change:** `ARM` is shortened ≈ 5 % (shoulder unchanged at 0.060, wrist
moved inward to 0.3887) and the forearm is slightly thickened (r at the
thinnest point: 0.0255 → 0.0280). Wrist and hand radii kept close to v4 so
the hand still fits the wrist.

```
ARM = [
    (0.0600, 0.0260), (0.0953, 0.0340), (0.1395, 0.0320), (0.2058, 0.0300),
    (0.2597, 0.0280), (0.3030, 0.0270), (0.3516, 0.0210), (0.3887, 0.0185),
]
```

`ARM_Z = 0.755` unchanged, so the shoulder pivot used by `posed_verts` is
at the same height.

The new arm wrist (`x = 0.3887`) overlaps the new palm back (`x = 0.380`),
so the arm-palm junction stays closed. The palm's back cap and the arm's
wrist cap are both inside the overlap region and remain hidden.

### Verification expectation
- Back view (`b_*`): arm spans slightly less of the figure width (v4 wrist
  at 0.406 → v5 wrist at 0.389; ≈ 4 cm shorter at 1.7 m scale). Arms no
  longer read as exaggeratedly long.
- Side view (`s_*`): forearm silhouette thicker; no longer reads as a
  noodle.
- Posed view (`p_*`): arms hang slightly less far down (hand a few cm
  higher than v4) because the shorter arm rotates around the same
  shoulder.

## Defect 4 — Verify all 12 specs render cleanly

No spec-list changes in v5. Re-checked each spec ID:

| id             | height | outfit flags | v5 expectation |
|----------------|--------|--------------|----------------|
| amina          | 1.66   | game_attire, skirt, short sleeve | trousers only (skirt skipped by game flag). Hand fingers + new hip taper must show. |
| bakary         | 1.74   | game_attire, beard | trousers, beard. Hand fingers + new hip taper must show. |
| salim          | 1.72   | game_attire, beard | trousers, beard. |
| musa           | **1.86** ⚠ | game_attire, beard | ⚠ **Spec-vs-doc mismatch — see Spec Audit below.** |
| parker         | 1.78   | hat (kepi), glasses, coat | kepi + glasses + coat + trousers. Tris expected ≈ 24.5 k. |
| grant          | 1.76   | hat, beard, coat, double | full general uniform. Tris expected ≈ 24.7 k. |
| booth          | 1.80   | long hair, no coat | frock coat (top only — no `coat: true`), trousers, long hair. |
| sergeant       | 1.74   | hat, coat, double | cavalry uniform. Tris expected ≈ 24.6 k. |
| miep           | 1.58   | skirt, bun hair | skirt, bun. Hairline at temples still 0.16 — intentional bun reveal. |
| player_1865    | 1.76   | hat, coat | avatar default. |
| character-male-a | 1.72 | glasses | archivist NPC. |
| lofi           | —      | skip | unchanged. |

All 12 ids in the JSON dispatch through the same functions as v4; only
the three constants (`ARM`, `HAND`-as-dead-constant, `hand_parts`, and
the trousers `prows`) are touched. No spec dispatch changed.

## Spec audit — `charforge_specs.json` vs `CHARACTER_SPEC.md`

Heights in the JSON drift from CHARACTER_SPEC.md:

| id             | JSON | doc | delta |
|----------------|------|-----|-------|
| amina          | 1.66 | 1.66 | 0 |
| bakary         | 1.74 | 1.74 | 0 |
| salim          | 1.72 | 1.79 | −7 cm |
| **musa**       | **1.86** | **1.32** | **+54 cm** ⚠ |
| parker         | 1.78 | 1.78 | 0 |
| grant          | 1.76 | 1.73 | +3 cm |
| booth          | 1.80 | 1.85 | −5 cm |
| sergeant       | 1.74 | 1.78 | −4 cm |
| miep           | 1.58 | 1.66 | −8 cm |
| player_1865    | 1.76 | 1.75 | +1 cm |
| character-male-a | 1.72 | 1.78 | −6 cm |

**The musa height is a hard mismatch** — the doc tags him as a child
apprentice (1.32 m, "looker"), the JSON generates him as an adult
(1.86 m). This is not a v5-introduced regression — v4 used the same JSON
and produced an adult musa — but it is worth flagging here so the
operator decides whether to:

  a. update `charforge_specs.json` `musa.height` to `1.32` (children look
     small at scale), or
  b. leave the JSON as-is and update CHARACTER_SPEC.md to match (musa is
     a grown NPC, not a child apprentice).

I have **not** touched the JSON. The operator should decide.

The other deltas are 1–8 cm drift and read as fine-tuning; out of scope
for v5.

## Things I deliberately did NOT change

- All v4 improvements preserved: recessed eye domes (eye_white / eye_iris /
  eye_pupil / brow / lips materials), torso-anchored shoulder caps,
  trousers-leg silhouette, baked A-pose only for proof renders (exported
  GLB stays T-pose; the game's vertex-shader `armDown:auto` path handles
  the posed view).
- Material contract: `skin / skin_shade / eye_white / eye_iris / eye_pupil
  / brow / lips / shoes / clothes_top / clothes_bottom / clothes_accent`
  are all still present. Extras (`hair`, `beard`, `hat`, `glasses_frame`)
  are fine — the contract lists a subset, not a closed set.
- `eye_iris_ring` material is defined but never added to geometry in v4
  either; left as dead-code for compatibility.
- Game-attire dispatch (`game_attire = true` → no shirt, no skirt, only
  trousers) unchanged.
- CLI flags (`--spec`, `--outdir`, `--render`, `--pose`, `--only`)
  unchanged.

## How to verify

Operator, on the dev VM (`/data/home/his-tree`):

```
python charforge_v5.py \
  --spec inputs/charforge_specs.json \
  --outdir /data/home/out/v5 \
  --render --pose
```

Then inspect, per character id, in `/data/home/out/v5/faces/`:

- `f_<id>.png` — face. Eyes / brows / lips / chin must read clearly.
- `f3_<id>.png` — 3-quarter face. Same plus cheek shading.
- `b_<id>.png` — back. Hand fingers visible at the end of the arms;
  trousers/leg junction smooth (no horizontal step at the hip).
- `s_<id>.png` — side. Forearm no longer reads as a noodle; hip silhouette
  continuous.
- `k_<id>.png` — back-side.
- `p_<id>.png` — posed front. Arms hang down with fingers visible.
- `p3_<id>.png` — posed 3-quarter.

And `report.json` for tris / verts / glb_bytes per id.

**Expected gate (carried from v4 quality bar):**

- Height within ±1 cm of `spec.height`.
- Tris ≤ 26 000 per id.
- GLB ≤ 0.6 MB per id.
- For amina specifically: tris ≈ 20 000 ± 500, glb_bytes ≈ 380 kB ± 20 kB,
  height ≈ 1.649 ± 0.01.

If `musa` is regenerated, expect tris/glb unchanged but **height drops
from 1.86 m to 1.32 m** if you accept the JSON fix recommended above.
