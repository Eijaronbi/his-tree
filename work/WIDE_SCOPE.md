# HIS-TREE — Wide Scope (beyond the character forge)

> Beyond rebuilding the 12 cast members. Covers every gap between the current `f7b9624` build and a public, shippable, mobile-grade, story-complete release.

Out of scope: theatre stage actors + seated audience (the `audience_lod/`, `audience_far/` LODs and the `theatreCast()` block in `Cast.js`). These are **locked** unless the owner explicitly opens them. Polyfork credit on Horse / Donkey / Camel stays.

---

## 1. Cast rebuild (Phase 1)

12 cast GLBs: `amina, bakary, salim, musa, parker, grant, booth, sergeant, miep, player_1865, character-male-a, lofi`.

**Per-character requirements**:
- Sclera + iris + pupil spheres, eyelash + brow strips, lip + cheek tint.
- Eye contact with player (`faceTo`) at < 6 m, head-tracking with damping.
- Wearable **attire** defined in spec, not baked: `torso`, `legs`, `feet`, `headcover`, `props`, `palette`. Loader swaps materials on mount.
- One of two rig modes:
  - `static` (vertex-posed) for non-hero figures — uses `CharacterAnim.js` as-is.
  - `rigged` (AnimationMixer-driven) for the 12 named cast + player — ships with clips (see ANIMATION_SPEC.md).
- Height target per character, not a flat 1.72 m.
- Lofi rebuilt cleanly: no decorative mesh protruding in flight; sleeve as a separate tube; no stray pole.

**Quality bar** (the "looks like a face" gate, measured against the Lincoln-portrait reference in REALISM.md):
- Both eyes render as visible sclera+iris, never as black voids.
- Iris visible from 3 m distance.
- No baked-in hair plane that occludes the face.
- Brow + cheek tint reads at 1080p, not just 4K.

**Proof artefacts**: 12 head-turntable renders (front, 3/4, side) under `branches/proofs/proofs/v3/<id>/f_<id>.jpg` (PROOF_REQUEST hand-off).

## 2. UX surface (Phase 2)

### 2.1 Title screen
Animated title with HIS-TREE mark, "Press any key" hint, click/tap to enter. Skip on `?skipTitle=1` for dev.

### 2.2 HUD
- Top-left: chapter title + objective text (auto-fade after 8 s, persist if `?hud=1`).
- Top-right: mini-map placeholder (real map arrives in Phase 4 with lux3d places).
- Bottom-centre: dialogue box, with optional face-portrait panel on the left.
- Bottom-left: ability/dash cooldown indicator (idle by default).

### 2.3 Save / load
- Slot 0 = autosave on chapter exit; slot 1–3 = manual save.
- Schema: `{ chapter, x, y, z, yaw, pitch, hp, completed[], avatar, historyMode, quality, narratorVoice, narratorMute, settings }`.
- Survives SW v4 cache reset by storing in IDB (already used) plus localStorage for the active slot id.

### 2.4 Settings
- Graphics quality (auto / high / medium / low) — wired today.
- Mobile touch sensitivity slider.
- Audio bus volumes (master / ambience / sfx / voice).
- Narrator voice + mute — wired today.
- Captions: on/off + size (small/medium/large).
- Camera FOV bias (40–55° gameplay).
- Motion reduce toggle (disables shader swing / dash cam shake).

### 2.5 Menus
- Chapter select (wired via `UI.menu`).
- Avatar picker (8 historical + 1 Lofi = 9 slots, wired today; needs gallery faces — Phase 1).
- New game / continue.
- Quit to title.

### 2.6 Audio / SFX
- Master + ambience + sfx + voice buses.
- Per-chapter ambient bed: Mali = desert wind + market chatter; Washington = crowd + distant horses; Paris = shells + rain; Berlin = Trabis + Wall crowd.
- Footstep SFX per surface (wood / sand / cobble / mud).
- Dialogue "blip" SFX optional, off by default.
- Volume ducking while narrator speaks.

### 2.7 Gallery
- Unlocked illustrations per completed chapter.
- "Behind the scenes" page: rebuild history, palette swatches, licence list (Polyfork, lux3d images, CC0 textures).

### 2.8 SFX
- Punch / kick / hit reactions tied to combat (Phase 3).
- Door open, drawer close, ambient animal calls (Mali: donkey / goat / camel — uses Polyfork models' sound if CC0 compatible, else substituted silence).

### 2.9 Pause
- Resume / save / settings / quit.

### 2.10 Credits
- Cast rebuild credits (polyfork horses, CC0 sources, lux3d images used for places).
- Open-source list: Three.js r169, gltf-transform, meshopt_decoder, real-esrgan (if used), rembg, DDColor-tiny, MPFB, MakeHuman, Blender 4.3.2.
- Build stamp (date, commit hash).

### 2.11 Mobile
- Touch joystick (left half), look-drag (right half), interact button (bottom-right).
- Pinch-zoom on the world map (Phase 4).
- Adaptive tier detects mobile GPU and pins quality to medium/low + render-scale 0.72.

### 2.12 Perf
- Render-scale ladder: 0.55 / 0.72 / 0.75 / 0.8 / 1.0.
- Asset-tier switching (LOD) — wired today.
- IDB cache + SW v4 — wired today.
- Pixel-ratio cap = 2 (wired today).

### 2.13 Discovery / exploration
- Chapter world map with named locations (Phase 4 supplies the locations).
- Optional waypoint arrow above the next quest objective (wired via `Waypoint.js`; verify).

## 3. Settings (4 episodes + title)

| Setting | Year | Chapter id | Cast present | Place candidates |
|---|---|---|---|---|
| Mali Empire (Mansa Musa's court) | 1324 | `mali-1324` | amina, bakary, salim, musa | Niani (real), Timbuktu (real) |
| Washington DC (Ford's Theatre night) | 1865 | `washington-1865` | parker, grant, booth, sergeant, player_1865 | Ford's Theatre, Petersen House, 10th St |
| Paris (Belleville shell workshop) | 1917 | (placeholder; cast: miep not Booth-era — verify placement) | tbd | Belleville workshop, rue de la Roquette |
| Berlin (Wall fall) | 1989 | `berlin-1989` | character-male-a (verify), narrator-only | Bernauer Strasse, Brandenburg Gate |

> **unverified**: `france-1917` chapter id and `miep` placement. Read `story.js` + `CHAPTERS` on VM before scheduling.

## 4. Animation path (Phase 3)

See ANIMATION_SPEC.md. The cast rebuild ships with:
- `idle` (loop, 2.0 s, 24 fps)
- `walk` (loop, 1.0 s, 24 fps)
- `run` (loop, 0.66 s, 24 fps)
- `attack` (one-shot, 0.5 s, 30 fps)
- `hit` (one-shot, 0.4 s, 30 fps)
- `death` (one-shot, 1.8 s, 30 fps)
- `talk` (loop, 1.6 s, 24 fps, drives jaw blendshape from audio level)
- `fly` (loop, 1.0 s, 30 fps, Lofi-only)

For the player GLB: same set + `dash` (one-shot, 0.34 s, 30 fps).

## 5. Cinematics & video capture (Phase 3)

Two pipelines:
- **In-game cinematic** — captured from the live chapter. Letterboxed, title card, fade to HUD. Authored in `Cinematic.js`. Capture via `tools/record_game.py` running Playwright headless against `localhost:8099`, recording the canvas with `--use-fake-ui-for-media-stream` and `ffmpeg` writing `media/cine/<chapter>.mp4`.
- **Trailer** — offline render of a cinematic camera path through the chapter, no HUD. Authored in `tools/trailer.py` (new). Output: `media/trailer/<chapter>.mp4`.

Both pipelines write to the gh-pages repo under `media/` and are linked from the chapter select screen.

## 6. Lux3d real places (Phase 4)

For each place id, run lux3d REST with the API key from `/data/home/.config/lux3d/api_key` (env, off-git). Output a GLB and a thumbnail, both written under `assets/models/places/<id>/`. The Python script logs every call's image source URL + licence tag for the credits screen.

Place list (initial):
- `niani_palace`, `timbuktu_market` (Mali)
- `fords_theatre`, `petersen_house` (Washington)
- `belleville_workshop`, `rue_de_la_roquette` (Paris — unverified chapter, see above)
- `bernauer_strasse`, `brandenburg_gate` (Berlin)

Each place GLB is loaded by `Places.js`, parented at the chapter's story anchor, scaled to fit a 5–10 m radius footprint, with `castShadow=true`. The IDB cache treats places as cacheable (lifetime = 30 days).

## 7. QA & ship gates (Phase 5)

Two-stage gate, both must pass:

1. **GitHub Pages bundle**:
   - `dist/` size < 90 MiB (after Phase 1 + Phase 3 + Phase 4 adds).
   - `node --check` on every `.js` in `dist/`.
   - Local serve `:8099`, manual smoke (title → chapter select → load each chapter → flight → exit).
   - All 12 cast head-turntable proofs filed at `branches/proofs/proofs/v3/<id>/`.
   - Mobile smoke (Chrome devtools mobile emulation) for Mali + Washington.

2. **Patch library bundle** (only on owner's request):
   - `pch check --serve` — strict headers, single-origin, no cache-bypass.
   - `pch validate` — patch.json + files.
   - `pch publish` — run on owner's Windows PC; not in this VM.

After Patch: optional ModelScope entry, same bundle, link target = Patch.

## 8. Operator hand-offs (PROOFS / commands / expected outputs)

Every phase produces a `PROOF_REQUEST_<id>.md` in `work/` with:
- The exact CLI commands the operator runs on the VM.
- The expected output paths under `branches/proofs/proofs/v3/<id>/`.
- The expected file size budgets.
- The git commit command that lands the change.

The rebuild lead cannot run Blender or Playwright from this server. Every visual proof is a hand-off.
