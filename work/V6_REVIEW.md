# v6 review notes — what I checked, what still fails, what to do next

Author: HIS-TREE rebuild lead. Date: 2026-12-17.
Companion documents: `../V6_CHANGES.md` (per-defect change log),
`charforge_v6.py` (the builder), `VM_RUNBOOK.md` (the run sheet).

---

## 1. What was actually verified, and by what

| claim | how it was checked | evidence |
|-------|--------------------|----------|
| v5 triangle counts (baseline) | fetched `proofs/v5/report.json` from the `proofs` branch | parker 26 560 / grant 26 916 / sergeant 26 124 — v5's own note says *"tris over 26k for parker/grant/sergeant"* |
| v6 head / hair / beard triangle counts | the head grid, `hairline_z`, `hairline_curve`, `hair_cap`, `beardline`, `beard_back` and the `loft`/`ellipsoid` tri formulas were re-implemented in a separate checker and run against the same 44×28 head | hair 568 → 396, beard 418 → 486, kepi 1 176 → 616, button 80 → 36 per button |
| v6 file has no syntax/bracket/string errors | a bracket-and-string scanner over all 43 004 characters, 1 112 lines | 0 errors, no tabs, 57 defs, 6 imports |
| v6 keeps v5's protected geometry | function-by-function diff against `inputs/charforge_v5.py` | `cr`, `resample`, `frames`, `loft`, `ellipsoid`, `tube`, `head_deform`, `build_body`, `posed_verts`, `export_glb`, `make_mats`, `setup_render`, `shot`, `render_all`, `main` are **byte-identical** to v5 |
| v6 does not regress the CLI or the render pipeline | same diff | `main` (argparse), `setup_render` (CYCLES CPU / 120 samples / denoise off), `shot`, `render_all`, `export_glb` all identical |
| second pair of eyes on the new file | a separate review pass over the whole 1 112 lines | two findings raised (Catmull-Rom scalar×Vector, left-arm pose mirror); **both are false positives** — `cr` and `posed_verts` are byte-identical to v5, which demonstrably ran on the VM, and the mirror `side * (pvx + dx*ca + dz*sa)` is correct because `dx` is already the mirrored distance |
| v6 GLB size | not measured | projected from v5's bytes minus the trimmed triangles; **must be re-measured on the VM** |

**Not verified — and I will not pretend otherwise:** there is no Blender and no
sandbox box on this server, so **no v6 render exists**. I have not seen a single
v6 pixel. Every geometric claim above is arithmetic against v5's real
numbers, not an observation.

## 2. Repo and live state (checked 2026-12-17)

- Branches: `main` (source), `gh-pages` (static site), `proofs` (proof renders
  + `report.json`).
- Live cast: `gh-pages` → `assets/models/characters/<id>.glb`.
  **These are still the old, pre-forge assets**:

  | file | bytes on gh-pages | v5 forge GLB |
  |------|-------------------|--------------|
  | `bakary.glb` | 2 427 948 | 389 208 |
  | `booth.glb` | 1 430 724 | 488 372 |
  | `grant.glb` | 1 507 100 | 528 056 |
  | `miep.glb` | 1 761 524 | 461 016 |
  | `musa.glb` | 1 561 744 | 389 220 |
  | `parker.glb` | 2 263 460 | 522 104 |
  | `player_1865.glb` | 1 751 668 | 505 920 |
  | `salim.glb` | 2 336 888 | 389 200 |
  | `sergeant.glb` | 1 325 568 | 511 872 |
  | `lofi.glb` | 2 768 992 | (rigged, not forged) |

  So **v5 was never shipped live either** — the broken faces the operator
  complained about are the ones in the game right now. Shipping v6 is a
  straight file swap, and it should cut the cast's download weight by ~60 %
  as a side effect.
- `assets/textures/skins/<id>_albedo.png` (≈306 kB each) and `_rough.png`
  exist per character and are bound by material name at runtime. The v6 GLBs
  keep the same material names (`skin`, `skin_shade`, …), so the texture
  lookup should still bind — **but the forge GLBs carry flat colours, not
  the skin textures**, so this needs a decision from the operator: either the
  game keeps its own skin-texture pass, or the albedo is dropped for the
  forged cast.
- `audience_lod/` and `audience_far/` are untouched by this work, as
  instructed.
- `lofi.glb` is rigged and stays rigged. The stray pole is a fix on that
  existing GLB, not a re-forge; v6 does not touch it.

## 3. Face-quality criteria (the bar v6 is measured against)

These are the criteria, not the results. A face passes only if it passes
**all** of them in the `f_` (front) and `f3_` (3-quarter) shots.

**C1 — Eyes read.** Iris and pupil are both visible and centred; the
recessed dome does not fill with black; the upper lid covers the top of the
iris by no more than ~15 %. (v5 passed this; v6 must not regress it — the
eye code is byte-identical to v5.)

**C2 — Brows read as brows.** Both brows visible, sitting above the eye
socket, not merged into the hairline and not clipped by a hat band.

**C3 — Lips read.** The mouth is a mouth: lips visible, closed, with a
shadow line between them. **No black slot, no rectangle, no flat mask.**

**C4 — No floating edges.** Every material that sits on skin (hair, beard)
must taper into the skin it lies on. A hair or beard edge that stands off the
face by more than ~1 mm reads as a floating lip and fails.

**C5 — No stepped boundaries.** Hair and beard boundaries must be smooth
curves. A boundary that steps at the tessellation interval fails. This is the
defect v6 exists to remove.

**C6 — Silhouette.** From the front and the 3-quarter, the head reads as a
head: no hard facet lines on the skull, no flat plane on the cheek, no
protruding shelf at the chin.

**C7 — Hat sits on the head.** The band contacts the skull all the way round,
the forehead is visible between the band and the brows, the peak is a visor
and not a plate over the eyes.

**C8 — No poke-through.** Hair under a kepi does not push through the crown;
the beard does not push through the jaw or the neck; the coat does not poke
through the torso.

## 4. Per-character spec (what to look at, and the budget)

| id | beard | hat | fringe | coat | buttons | v6 tris (projected) | extra checks |
|----|-------|-----|--------|------|---------|--------------------|--------------|
| amina | — | — | — | — | — | 19 152 | game_attire: bare torso + trousers only. Reference character for "nothing changed". |
| bakary | ✓ | — | — | — | — | 20 012 | beard only (no hair). C3 + C4 hard here. |
| salim | ✓ | — | — | — | — | 20 012 | beard, pale skin — check the beard reads against light skin. |
| musa | ✓ | — | — | — | — | 20 012 | beard. Height 1.86 m (still the spec-vs-doc mismatch flagged in v5). |
| parker | — | ✓ | ✓ | ✓ | 4 | 25 652 | **glasses**: the frames must clear the lifted band and not z-fight the brows. |
| grant | ✓ | ✓ | ✓ | ✓ double | 8 | 25 900 | **tightest budget** (100 tris of headroom) — beard + hat + hair + 8 buttons at once. |
| booth | — | — | ✓ | — | — | 24 848 | long-hair loft is unchanged: check the new cap meets the long hair without a gap or a double edge. |
| sergeant | — | ✓ | ✓ | ✓ double | 8 | 25 040 | kepi + short hair + double-breasted coat. |
| miep | — | — | ✓ | — | — | 23 436 | bun is unchanged: check the cap does not fight the bun, and the temple dip still reveals it. |
| player_1865 | — | ✓ | ✓ | ✓ | 4 | 24 896 | avatar default — the most-seen character in the game. |
| character-male-a | — | — | ✓ | — | — | 24 328 | plain short hair; the cleanest read of the new hairline. |
| lofi | — | — | — | — | — | — | **not forged.** Fix the pole by editing the rigged GLB. v6 does not touch it. |

## 5. Validation checklist (all must pass before anything is shipped)

**Build**

1. `python charforge_v6.py --spec inputs/charforge_specs.json --outdir out --render --pose` completes with no exception.
2. stdout contains **no** `TRIS OVER BUDGET` line.
3. `report.json` exists for all 11 forged ids.

**Numbers (per id)**

4. `tris` ≤ 26 000 — hard gate.
5. `glb_bytes` ≤ 614 400 (0.6 MB).
6. `minz` == 0 (feet on the floor) and `height` within ±0.01 m of `spec.height`.
7. `tris_by_material` present, and the material list contains all eleven
   contract materials: `skin, skin_shade, eye_white, eye_iris, eye_pupil,
   brow, lips, shoes, clothes_top, clothes_bottom, clothes_accent`.
8. No mesh named `Cube` or `Cube.001` (Cast.js hides those).

**Visual** (`f_`, `f3_`, `b_`, `s_`, `k_`, `p_`, `p3_` per id)

9. C1–C8 above, for every id in the table in §4.
10. The v5 behaviour that must **not** have changed: hands still show a palm +
    thumb + 4 fingers; the recessed eye domes still read; the hip has no
    crease; the arms have not changed length.

**In-game**

11. Load the new GLB through `Cast.js` / `Characters.js`: the character
    appears, the vertex-shader `armDown:'auto'` path still swings the arms,
    the skin textures still bind by material name, and the height on the
    stage is unchanged.
12. Swap one character on `gh-pages` first (`player_1865`), check the live
    page in a browser, then do the rest.

## 6. What still fails (honest list)

1. **No v6 render exists.** Every geometry claim is arithmetic. The beard
   region, the lifted kepi and the new hair cap are *reasoned* against the
   head's own dimensions — that is not the same as having looked at them.
2. **Grant has only ~100 tris of headroom** on the projection. If the VM run
   measures grant over 26 000, the next levers in order are: coat buttons
   6×4 → 5×3 (−24 each, −192 on grant), then kepi peak 12 → 10 segments
   (−28). Do **not** touch the head or eye tessellation — the face is the
   thing being fixed.
3. **The live game still ships the old cast.** v5 was never shipped; v6 has
   to do the swap itself. The skin-texture question in §2 is unresolved and
   is the operator's call.
4. **Lofi's pole is not fixed** by v6 and is out of the forge's reach.
5. **musa's height** (1.86 m vs the 1.32 m in `CHARACTER_SPEC.md`) is still
   the spec-vs-doc mismatch from the v5 audit. `charforge_specs.json` was
   deliberately left untouched.
