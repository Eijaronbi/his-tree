# HIS-TREE — Implementation Plan (Phase 0 → Phase 5)

> Sequenced for an operator running on the dev VM (`/data/home/his-tree`, Blender 4.3.2 headless, ffmpeg host-only, lux3d key at `/data/home/.config/lux3d/api_key`). The rebuild lead on this hosted server plans, writes files, generates reference imagery with fal, and verifies visuals.

Effort scale: **S** = < 1 day operator · **M** = 1–3 days · **L** = 3–7 days · **XL** = > 1 week.

---

## Phase 0 — Docs + critique (DONE on this server)

| Deliverable | Status | Path |
|---|---|---|
| Doc inventory | ✅ | `work/INVENTORY.md` |
| Source critique, ranked | ✅ | `work/CRITIQUE.md` |
| Wide scope | ✅ | `work/WIDE_SCOPE.md` |
| Implementation plan (this file) | ✅ | `work/IMPLEMENTATION_PLAN.md` |
| Animation spec | ✅ | `work/ANIMATION_SPEC.md` |
| Character spec summary | ✅ | `work/CHARACTER_SPEC.md` |
| Commit hand-off | ✅ | `work/COMMIT.md` |

Gate: nothing else in Phase 0 is needed. Operator may begin Phase 1 on receipt.

---

## Phase 1 — Character forge v3

Goal: ship 12 cast GLBs (static or rigged per spec) with visible eyes, broken collars, broken silhouettes, no stray decoration on Lofi. Cast spec gains `rigMode`, `height`, `attire`, `eye` fields. The runtime cast loader honours them.

| Step | Deliverable | Effort | Dependency | Gate |
|---|---|---|---|---|
| 1.1 | Spec the per-character rebuild (12 entries + 8 avatars + Lofi) | S | Phase 0 (CHARACTER_SPEC.md done) | spec approved by owner |
| 1.2 | Generate reference face sheets via fal for each cast | S | API key, no model cost > $0.05 each | 12 sheets filed in `branches/proofs/proofs/v3/refs/` |
| 1.3 | charforge.py v3: head + eyes + attire + rig mode dispatch | L | Phase 0 SKILL.md read | dry run on 1 character renders clean |
| 1.4 | Rebuild all 12 cast GLBs in static mode | M | 1.3 | All 12 head-turntable renders clean |
| 1.5 | Rebuild all 12 cast GLBs in rigged mode (with clips per ANIMATION_SPEC) | L | 1.4 | Idle + walk loop render clean |
| 1.6 | Wire `castSpec.rigMode / height / attire / eye` in `Characters.js` + `Cast.js` + story data | M | 1.5 | Boot Mali + Washington, faces visible |
| 1.7 | Lofi mesh rebuild + flight pose proof | M | 1.3 | Lofi flight at uPose=3 shows no stray mesh |
| 1.8 | Drop-in commit + dist rebuild | S | 1.7 | dist ≤ 70 MiB (regression check) |

**Operator hand-off** (one per step): `work/PROOF_REQUEST_phase1_<step>.md` with the exact Blender CLI, fal command, and expected `branches/proofs/proofs/v3/<id>/` path.

**Out of scope this phase**: theatre actors / audience LODs / scale changes.

---

## Phase 2 — Playability polish (UX surface + lighting + materials)

Goal: titles, HUD, save/load, settings, menus, audio bus, gallery, SFX, pause, credits, mobile, perf, discovery all wired. Lighting lifts the cast out of the orange wash.

| Step | Deliverable | Effort | Dependency | Gate |
|---|---|---|---|---|
| 2.1 | Read `UI.js`, `Input.js`, `Quest.js`, `AudioManager.js`, `Narrator.js`, `Waypoint.js`, `WorldMap.js`, `AvatarPicker.js`, `Cinematic.js` on the VM | S | Phase 0 | contract notes added to INVENTORY §6 unverified list |
| 2.2 | Save/load contract finalised; in IDB + localStorage | M | 2.1 | 3 slots + autosave survive SW reset |
| 2.3 | Settings panel: graphics, audio bus, captions, motion, FOV | M | 2.1 | settings round-trip persists |
| 2.4 | Pause + credits + gallery pages | M | 2.1 | all 4 chapter galleries + global gallery show |
| 2.5 | Mobile touch controls (joystick + look-drag + interact) | M | 2.1 | Mali boots on iPhone 12 emulation |
| 2.6 | Audio bus (master/ambience/sfx/voice) + per-chapter ambient bed | L | 2.3 | each chapter plays ambient without clipping narrator |
| 2.7 | Env-map + 3-point cinematic light (RoomEnvironment + per-chapter HDR if avail) | L | 1.7 | hero face render at 3 m is lit cleanly |
| 2.8 | Contact shadow under cast + memoised clothMaterial | S | 1.6 | visible blob shadow at feet |
| 2.9 | Drop-in commit | S | all | dist ≤ 80 MiB |

**Out of scope this phase**: theatre actors / audience LODs.

---

## Phase 3 — Animation + video

Goal: real walk/run/fight on cast. Two video pipelines (in-game cinematic + trailer).

| Step | Deliverable | Effort | Dependency | Gate |
|---|---|---|---|---|
| 3.1 | Author clips per ANIMATION_SPEC.md for all 12 cast + player | XL | Phase 1 rigged GLBs | clip names match the picker in ThirdPersonController |
| 3.2 | Face blendshapes (eyeL/eyeR/jawOpen/browUp) + FaceController | M | 3.1 | blinks every 3–6 s; mouth moves with narrator audio |
| 3.3 | ThirdPersonController._pick rewritten to fail-loud on missing clips | S | 3.1 | boot logs clip presence table |
| 3.4 | Combat (player melee) wired to `attack/hit/death` clips | M | 3.1 | one enemy takes 3 hits and dies with `death` clip |
| 3.5 | `tools/record_game.py` Playwright + ffmpeg in-game cinematic | M | 2.1 | Mali 30 s mp4 plays clean |
| 3.6 | `tools/trailer.py` cinematic camera path offline render | L | 2.7 | Washington 60 s mp4 plays clean |
| 3.7 | Drop-in commit | S | all | dist media/ ≤ 200 MiB; video files in `/media/cine/` + `/media/trailer/` |

---

## Phase 4 — Lux3d real places

Goal: 8 named real-world anchors as GLBs, parented at each chapter's story beat.

| Step | Deliverable | Effort | Dependency | Gate |
|---|---|---|---|---|
| 4.1 | `tools/lux3d_place.py` (Python, REST, key from env, never logged) | M | API key path known | first call returns GLB + thumbnail |
| 4.2 | Generate 2 places per chapter (8 total) | L | 4.1 | 8 GLBs under `assets/models/places/<id>/` + thumbs |
| 4.3 | `src/world/Places.js` loader + per-chapter manifest | M | 4.2 | places visible at correct story anchor in each chapter |
| 4.4 | World map update with place pins | M | 4.3 | chapter map shows 2 place pins |
| 4.5 | Drop-in commit | S | all | dist ≤ 85 MiB |

**Constraint**: API key never committed. `tools/lux3d_place.py` reads `os.environ['LUX3D_API_KEY']` or `/data/home/.config/lux3d/api_key`. Never echo the key. Never log request bodies that contain it.

---

## Phase 5 — QA + ship

Goal: gh-pages bundle passes the QA gate; Patch entry ready for owner's PC; optional ModelScope entry.

| Step | Deliverable | Effort | Dependency | Gate |
|---|---|---|---|---|
| 5.1 | gltf-transform meshopt pass added to `build_dist.py` | M | 1.8 | PSNR ≥ 45 dB on every rebuilt GLB |
| 5.2 | Dist size budget gate (soft warn +10%, hard error +20%) | S | 5.1 | `python3 build_dist.py --budget 90` exits 0 with current dist |
| 5.3 | Missing-asset gate (error on `assets/textures/` and `assets/models/characters/` missing) | S | 5.2 | intentionally-missing file fails the build |
| 5.4 | Smoke script: load each chapter, fly to flight pose, exit | M | 5.2 | all 4 chapters smoke green |
| 5.5 | Mobile emulation smoke (Chrome devtools, iPhone 12) | S | 5.4 | Mali + Washington boot on mobile emulation |
| 5.6 | `git commit` + `git push origin main` for gh-pages | S | 5.5 | site at `eijaronbi.github.io/his-tree` boots |
| 5.7 | Patch bundle assembly + `pch check --serve` + `pch validate` on VM | M | 5.6 | both pass; bundle copied to owner's PC |
| 5.8 | Optional ModelScope entry (after Patch approve) | S | 5.7 | ModelScope listing live |

**Constraint**: `pch publish` only on owner's Windows PC, only on request. The VM does not run it.

---

## Risk register

| Risk | Mitigation |
|---|---|
| Character rebuild slips budget | Per-character head-turntable render is the gate. Fail the step, not the phase. |
| Animation clip authoring takes longer than XL | Slip Phase 3.4 (combat) to a later phase; ship cast with walk/run only. |
| Lux3d returns low-poly output that breaks the realism bar | Retry with `--detail high`; if still failing, fall back to a CC0 placeholder GLB and flag it in the credits. |
| Mobile smoke fails on Mali due to draw-call count | Reduce Mali town instance count; reuse baked impostors for grass/sand. |
| gh-pages bundle grows past 90 MiB | Move heaviest cast to IDB cache + lazy-load on chapter enter (already partial). |
| `audience_lod/` scale change request surfaces | Refuse without explicit consent; quote WIDE_SCOPE §1 "Out of scope". |

---

## Stop / pause rules

- Do **not** start Phase N+1 until Phase N's gate passes.
- Do **not** delete any asset or code without explicit consent.
- Do **not** commit secrets (API keys, tokens).
- Do **not** publish to Patch without owner's request.
- Do **not** touch theatre actors / seated audience LODs.
