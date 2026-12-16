# HIS-TREE — Critique of live game code (HEAD `f7b9624`)

Source files read via `web_fetch` on 16 Dec 2026 from `raw.githubusercontent.com/Eijaronbi/his-tree/main/`. Items I did not actually open this round are flagged **unverified**.

Severity legend: **🔴 Blocker** (game-breaking or visibly wrong) · **🟠 High** (visible defect that ships as-is) · **🟡 Med** (degrades quality) · **🟢 Low** (cosmetic / housekeeping).

---

## A. Character forge (the visible "broken" cast)

The brief is: faces read as black eye sockets, serrated collars, faceted bodies, and Lofi's mesh has a stray pole baked in. This is fully consistent with the architecture I see.

### A1. No real eyes on the 12 cast — they are vertex-posing mesh shells 🔴

- `CharacterAnim.js` builds three vertex-attribute weights: `aArm`, `aLeg`, `aFlight`. No `aEye`, no eye geometry merge, no iris/sclera colour swap, no pupil tracking.
- `Materials.js` ships `metalMaterial`, `goldMaterial`, `clothMaterial`, but no `eyeMaterial`, no sclera/iris textures, no eyelash/eyebrow material.
- Cast.spec entries (12 of them) carry `file`, `position`, `rotation`, `scale` — no `eyeColor`, no `faceRig` flag, no rigged-facial-blendshape path.
- Result: characters blink by shader-bobbing `bones.head.rotation.z` and never look at the camera, the player, or each other. The "black eye sockets" the brief mentions are baked into the source GLBs because nothing in the runtime replaces them with sclera+iris spheres.
- **Fix path (Phase 1)**: char forge v3 must build procedural heads with sphere/plane sclera, ring iris, pupil, eyelash strip, brow strip, and lip/cheek tinting. Ship as a new `assets/textures/face/<id>_eye_*.webp` set and reference it in `castSpecs[].eye` in `story.js`/chapter data.

### A2. Collar / sleeve serration from arm weight rings 🟠

- `CharacterAnim.js` walks `armWeights` from the shoulder seed in three rings of softening (`[0.62, 0.36, 0.18]`). The intent is to "soften the shoulder seam" — the effect is the seam tears if the rig's torso half is measured wrong (e.g. for a chest plate, a buttoned vest, or a high collar).
- `collarGuard: spec.collarGuard === true` is opt-in per spec, but I see no chapter spec setting it. The Mali court cloth (djellaba + tagelmust) and Lincoln frock coat both have high collars — both should have `collarGuard: true`.
- **Fix path**: enable collarGuard on every Mali/Washington cast spec; in the rebuilt GLBs, define a clear torso silhouette so the seed gate (`Math.abs(x) < torsoHalf * 1.28`) snaps cleanly.

### A3. "Faceted bodies" — flat shading from cloned un-baked positions 🟠

- `CharacterAnim.js` reuses the **mesh's local-space positions** (`m.pos`) for the bake loop, then writes a fresh float `position` attribute and a re-computed `normal` attribute. The normal recompute only re-rotates the existing normal by the arm-pose rotation; it never re-derives from the new geometry. Combined with `MeshStandardMaterial` (smooth shading) and no smoothing-group hint, on coarse meshes this produces visible facets at the bake seams.
- **Fix path**: in char forge v3, prefer **fully smooth meshes** (sphere/cylinder/torus primitives, no flat box bodies) and make sure normals are authored correctly. Or, on shader bake, recompute normals via the geometry's `computeVertexNormals()` after attribute substitution. Either way: ship the bake loop **without** the existing normal pass, and rebuild normals on the JS side post-bake.

### A4. Stray pole in Lofi mesh — confirmed in code paths 🟠

- `CharacterAnim.js` detects `LOFI lettering` (textured mesh sitting on the hoodie's back) and hides it during flight (`for (const m of labelMeshes) m.visible = !airborne;`). This proves the dev knew there is at least one decorative mesh that breaks the flight pose.
- The flight-arm tube (`aFlight`) is built as a distance field around an axis `handZ = h * 0.06` going from shoulder to pocket — it warps the sleeve up over the head. If the source GLB has anything rigid parented to the pocket (a tool, a tail, a strap), the warp rotates it with the sleeve. **unverified** which GLB owns the pole; the brief calls it "stray pole baked into Lofi's mesh", which fits.
- **Fix path**: rebuild Lofi with char forge v3, model the sleeve as a separate tube and parent the tool/strap to the body root, not the sleeve. Also test the flight pose at `uPose=3` with a fresh render and confirm no decorative mesh pokes through.

### A5. Cast mounting is "fit into a 1.72 m box" — wrong scale for heroes 🟡

- `Cast.js` `add()` measures `robustBox`, scales `k = target / height` where `target = spec.height || 1.72`, and parents the GLB inside a holder. Heroes (Booth, Grant, Amina) should sit at their story-real heights (≈ 1.85 m Booth, ≈ 1.73 m Lincoln-era average) — not be flattened to a uniform 1.72.
- `target = 1.72` default flattens anyone taller than 1.72 by a non-trivial amount.
- **Fix path**: populate `spec.height` per character (Lincoln ≈ 1.93, Booth ≈ 1.85, Grant ≈ 1.73, average adult ≈ 1.70). Verify per-character in PROOF_REQUEST pass.

### A6. Mix of skinned + un-skinned cast — two animation systems race 🟠

- `Characters.js` checks `clips.length`. If any clip is in the GLB, it builds an `AnimationMixer` and plays the first clip matching `/idle/i`, **bypassing the vertex-shader pose path entirely** (`poseCharacter` returns early on `bump > 0` etc.).
- `CharacterAnim.js` `collectMeshes` **skips `SkinnedMesh`**. So a rigged GLB that contains SkinnedMesh nodes never gets `aArm`/`aLeg`/`aFlight` attributes — the meshes retain their bind-pose positions and the shader uniforms do nothing.
- **Implication**: whether a cast member animates at all depends on whether their GLB had a clip in it. There is no per-character contract.
- **Fix path**: in the rebuild, commit to one path per character:
  - **Static (vertex-posed)** for any background figure that only needs breathing + idle swing + flight. Ships as `noPose: false` plus no clips.
  - **Rigged (AnimationMixer-driven)** for heroes that need real walk/run/fight. Ships with walk / run / idle / attack / death clips on the standard mixer. The shader pose path is dead for these.
  - Document this in each cast spec under `rigMode: "static" | "rigged"`.

### A7. `pose.setPose('superman')` and `pose.setPose('fly')` overlap 🟡

- `uPose=1` ("superman") pitches the arms forward and tips the legs back slightly (`uPose > 1.5 && aLeg`). `uPose=3` ("fly") is for the rig-laid-flat flight; the shader must not pitch the body a second time.
- `setPose('fly')` sets `uPose.value = 3` and also hides label meshes. `setPose('superman')` sets `uPose.value = 1` and does NOT hide labels.
- The brief says flight was fixed (HANDOVER) — but `superman` pose is still in the code and may still tip the avatar head-down. **unverified** whether superman is still used anywhere.
- **Fix path**: grep `setPose\('superman'\)|'superman'` in the codebase. If unused, remove the branch. If used, decide between superman-as-t-pose or superman-as-fly.

### A8. `cast.spec.label` is a string, not a registry key 🟢

- The instance key on the cast map is `out[spec.id]`. If `spec.id` collides between chapter worlds, the second world silently overwrites the first. I see no collision today (12 unique ids), but the system is fragile.
- **Fix path**: namespace cast ids per chapter (`mali:amina`, `dc:booth`) when the chapters share runtime.

---

## B. Animation path

### B1. Walk/run/fight do not exist in the static-cast path 🔴

- `CharacterAnim.js`'s `setWalk(speed, phase)` only modulates a phase and an amplitude. There is no left-leg/right-leg alternation that would read as a walk cycle; the legs do sin oscillation but the body's hips don't counter-rotate, and there's no arm-leg coupling.
- `setPose('slam')` sets `uPose.value = 0.35` — a half-pose. There is no fight animation, no recoil, no hit, no death.
- For the 12 cast heroes, **walk/run/fight are not authored**. ThirdPersonController picks `walk`/`run`/`idle` clips by name from the player GLB only — NPCs never run a walk clip.
- **Fix path (Phase 3)**: char forge v3 ships each hero in **rigged mode** with clips: `idle`, `walk`, `run`, `attack`, `hit`, `death`, plus the existing flight-superman for Lofi. ANIMATION_SPEC.md captures the per-clip timing & loop rule.

### B2. `ThirdPersonController._pick` is order-dependent 🟠

- `_pick(['walk', 'walk_fwd_loop', 'walking', 'run'])` returns the **first match**. If the player GLB ships both `walk` and `walk_fwd_loop`, the GLB's authoring order decides which one wins. The same GLB then becomes the input mixer for *all* chapters that use it — there is no per-chapter retarget.
- **Fix path**: standardise clip names. Authoritative list lives in ANIMATION_SPEC.md. Add a hard fail in `boot()` if a clip is missing on the player GLB.

### B3. No facial animation, no eye blink, no lip-sync 🟠

- The cast cannot blink or look at a speaker. There is no `morphTargetInfluences` path anywhere in the read code.
- Narrator plays audio; the dialogue UI shows text; the speakers do not move their mouths.
- **Fix path**: char forge v3 ships face blendshapes (eyeL blink, eyeR blink, jawOpen, browUp) and a small `FaceController` class that drives them from the dialogue line + audio level. Phase 3 work.

### B4. Camera offset drifts in POV on pitch up 🟡

- `ThirdPersonController` POV mode adds `eye.addScaledVector(forward, this.povForward)` then `camera.lookAt(eye + view)`. On pitch up the camera lifts and the lookAt goes up — but the player body still rotates to face yaw, so the body and the lookAt diverge. Visible as a headless body floating below the camera.
- **Fix path**: when POV, also reduce `player.rotation.y` lerp factor, or hide the body more aggressively (`this.player.visible = !this.firstPerson;` already hides it — re-check, looks correct). **unverified**.

---

## C. Environment / materials

### C1. Single-hue orange wash is by design 🟠

- `Materials.js` `skyDome` mixes four colours (`topColor 0x2f6fb4`, `midColor 0x84b4dd`, `horizonColor 0xead2a6`, `groundColor 0xbe9663`). The sun light is `0xffe6c0` at intensity 3.1. The hemisphere is `0x9dc0ec / 0x9c8058` at 0.22.
- The dominant scene light is warm orange, the ground bounce is warm beige, the env intensity is `0.75`. With no env map and a low ambient, the result is the flat orange wash REALISM.md calls out.
- **Fix path (Phase 2)**: add an env map (RoomEnvironment built once, or per-chapter HDR cubemap). Re-balance sun/hemi/ambient for a 3-point cinematic light. Soften `envMapIntensity` per material. Patch the gap with a char-forge-driven lighting change first.

### C2. Contact shadow only as an opt-in material 🟡

- `Materials.js` `contactShadowMaterial` builds a 128 px radial-gradient canvas and returns a cached `MeshBasicMaterial`. Nothing in the read code applies it to the cast underfoot. The cast stands on the ground with no contact shadow.
- **Fix path**: add a per-character blob shadow as a small disk at `root.position + (0, 0.01, 0)` using `contactShadowMaterial`. Cheap, immediate quality bump.

### C3. `clothMaterial` builds a 256×256 canvas on first use, blocking 🟡

- Every call to `clothMaterial(color, stripe)` allocates a fresh `document.createElement('canvas')`, draws 2200 fills, and creates a `CanvasTexture`. With Mali court having 4 NPCs all dressed, that's 4 canvases on the first frame of Mali boot.
- **Fix path**: memoize by `(color, stripe)` key. Or preload the canvas at boot.

### C4. No spec-driven material swap for cast attire 🟠

- `Attire.js` (`dressMaliCourt`) is referenced by main.js but I haven't read it. **unverified** whether the Mali court cloth is actually swapped at runtime, or whether the cloth is baked into the GLB. The character spec surface does not include `attire`.
- **Fix path**: standardise `castSpec.attire = { torso: 'cloth', color, pattern }` and have the cast loader swap materials on mount.

---

## D. Build / asset pipeline

### D1. `build_dist.py` warns on missing referenced assets but exits 0 🟡

- The script prints `WARNING missing referenced assets` with the first 10 paths and continues. A missing texture causes a runtime fetch 404, not a build failure.
- **Fix path**: turn the warning into an error (exit non-zero) for assets under `assets/textures/` and `assets/models/characters/`. Skip the warning for `audience_lod/`, `audience_far/`, `audience/` (whitelist kept).

### D2. `audience_lod/` is whitelisted even when no chapter references the new ids 🟡

- `DYNAMIC_PREFIXES` includes `audience_lod/`. If a new avatar is added (AvatarPicker), its GLB lands in `audience_lod/` and is shipped to dist even if the avatar is unused.
- **Fix path**: keep the whitelist, but verify each new avatar GLB is referenced by either `AVATARS[]` or `theatreCast()` before commit.

### D3. No gltf-transform meshopt pass in `build_dist.py` 🟠

- TODO.md says meshopt loaders are wired, but the build script only does a `shutil.copy2`. There is no gltf-transform step.
- **Fix path**: chain `gltf-transform optimize <input> <output> --texture-compress webp --compress meshopt` in `build_dist.py` for each GLB before copy. PSNR budget from TODO.md is 45–54 dB — keep under that.

### D4. No size-budget gate 🟠

- The dist is built, the size is logged, but there is no fail condition (e.g. "if dist > 80 MiB, exit 1"). Mobile target was 200 MB → 500 MB historical; current 79.1 MiB is well under. With 12 new rebuilt characters at ~1 MiB each + new textures, the dist will grow.
- **Fix path**: add a soft budget (`--budget MiB`) flag; warn at +10%, error at +20%.

---

## E. UX surface (titles / HUD / save-load / settings / pause / credits / mobile / discovery / audio / gallery / SFX)

### E1. Save/load shape is unverified 🟠

- `Quest.js`, `loadSave()`, `safeStore` in main.js — I see `safeStore` is an in-memory fallback when `localStorage` throws. I have not read `Quest.js` to know the save schema. **unverified** whether saves survive SW v4 + IDB cache, whether avatar choice is saved, whether chapter completion is saved.
- **Fix path**: read `Quest.js` and `loadSave`; write the contract into `WIDE_SCOPE.md` Phase 2.

### E2. Settings panel is partially wired 🟡

- main.js wires narrator voice/mute, graphics quality. No mobile controls, no audio volume slider, no accessibility (subtitle size, contrast, motion reduce).
- **Fix path**: Phase 2 settings expansion (mobile touch, audio bus, captions).

### E3. Pause / credits / gallery missing 🟠

- I see `UI.js` is the source of all overlays but I have not read it. **unverified** which overlays exist. PRD calls for a gallery, credits, and a pause menu.
- **Fix path**: read `UI.js` on VM; list overlays present; plan deltas.

### E4. Mobile controls 🟠

- ThirdPersonController reads `Input.js`; I have not read `Input.js`. **unverified** whether a touch joystick is wired. **unverified** whether the renderer is sized to the viewport at boot (likely yes — `setSize(window.innerWidth, ...)`).
- **Fix path**: read `Input.js`; add touch joystick + camera-drag + interact button if missing.

### E5. Audio/SFX architecture 🟠

- `AudioManager`, `Narrator` are referenced; I have not read either. **unverified** whether per-chapter ambient/SFX buses exist. The brief lists audio as in-scope for Phase 2.
- **Fix path**: read both; plan a bus map (master / ambience / sfx / voice) with volume sliders.

### E6. Discovery / exploration hooks 🟡

- WorldMap.js exists. Waypoint.js exists. I have not read either. **unverified** whether chapters surface a chapter map vs a single map.
- **Fix path**: read on VM; decide per-chapter map.

---

## F. Cinematics & video capture

### F1. Chapter cinematic shots depend on `?chapter=X&cine=1` and on-disk assets 🟡

- CINEMATICS.md says record via `tools/record_game.py`. I have not read it. **unverified** whether the tool exists, what flags it accepts, and whether it can drive Playwright with a prebaked chapter save.
- **Fix path**: read on VM; if missing, draft the spec from CINEMATICS.md and have the operator install Playwright + Chromium + ffmpeg. Two pipelines: (a) **in-game cinematic** — captured from the live chapter with letterboxed frame, title card, and HUD fade; (b) **trailer** — offline render with cinematic camera path.

### F2. No mobile-grade cinematic 🟡

- Cinematics may assume desktop resolution; mobile may need a 16:9 letterboxed lower-res variant.
- **Fix path**: capture at two resolutions; let `PostFX.setResolutionScale` apply.

---

## G. Lux3d real places

### G1. Lux3d pipeline is documented but not plumbed 🟠

- TOOLING_RESEARCH.md and PIPELINE.md reference lux3d for image-to-3D. No source file imports a lux3d client. The API key is at `/data/home/.config/lux3d/api_key` (off-git, good).
- **Fix path**: design a small `tools/lux3d_place.py` (Python, calls lux3d REST with key) and a `src/world/Places.js` (loads `.glb` returned from lux3d per place). The API key stays in env, never in the repo. The Python script writes only the resulting GLB into `assets/models/places/<id>.glb`. Add a manifest `assets/models/places/manifest.json` listing each place id + story chapter + licence tag.

### G2. No place-id story registry 🟡

- For each of the four settings (Mali 1324, Washington 1865, Paris 1917, Berlin 1989) there should be 2–4 named real-world anchor locations (Mali: Niani, Timbuktu; Washington: Ford's Theatre, Petersen House; Paris: Belleville workshop, rue de la Roquette; Berlin: Bernauer Strasse, Brandenburg Gate).
- **Fix path**: WIDE_SCOPE.md Phase 4 names them; IMPLEMENTATION_PLAN.md schedules the lux3d calls and the resulting GLB integration.

---

## H. Publishing chain

### H1. GitHub Pages → Patch → ModelScope order 🟡

- Order is documented. Patch library entry needs a strict header set (single-origin, no `Cache-Control: no-store`, etc.). Patch publishes only on owner's Windows PC.
- **Fix path**: COMMIT.md captures the exact `git add`/`commit`/`git push` commands for gh-pages; the Patch entry is built locally and copied to the owner's PC by file transfer.

### H2. No ModelScope entry today 🟢

- ModelScope (third leg) requires the gh-pages bundle to be reviewable first. Plan for Phase 5 only after Patch publish is approved.

---

## I. Things I did not verify (mark all claims that depend on these)

- `src/main.js` continuation past `ensureLofi` (15K of ~52K chars).
- `src/core/Flight.js`, `PostFX.js`, `CameraDirector.js`, `Quality.js`, `Assets.js`, `AssetTiers.js`, `AudioManager.js`, `Narrator.js`, `Memory.js`.
- `src/world/MaliTown.js`, `Hall1865.js`, `OtherEras.js`, `Attire.js`, `Environment.js`, `Mounts.js`, `frame.js`.
- `src/ui/UI.js`, `WorldMap.js`, `AvatarPicker.js`, `AvatarPreview.js`, `Cinematic.js`, `Waypoint.js`.
- `src/core/Input.js`, `Quest.js`, `Ask.js`, `Combat.js`.
- `src/data/story.js`, `CHAPTERS`, `DIALOGUE`.
- `tools/record_game.py`.
- Anything under `branches/` and `artifacts/`.

These become **unverified** in WIDE_SCOPE.md / IMPLEMENTATION_PLAN.md where they appear.

---

## J. Defect ranking summary

| # | Defect | Severity | Where | Phase |
|---|---|---|---|---|
| A1 | No real eyes / sclera / iris on any cast | 🔴 Blocker | Character rebuild | 1 |
| A3 | Faceted body shading at bake seams | 🟠 High | Character rebuild | 1 |
| A4 | Stray pole in Lofi source mesh | 🟠 High | Lofi rebuild | 1 |
| A2 | Collar serration on high-collar cast | 🟠 High | Character rebuild (collarGuard) | 1 |
| A6 | Skinned vs un-skinned race on AnimationMixer vs shader pose | 🟠 High | Cast spec contract | 1 |
| A5 | Cast flattened to uniform 1.72 m | 🟡 Med | Cast spec | 1 |
| A7 | superman pose branch dead code risk | 🟡 Med | Cleanup | 1 |
| B1 | No walk/run/fight/death on cast | 🔴 Blocker | Animation spec | 3 |
| B3 | No facial animation / blink / lip-sync | 🟠 High | Animation spec | 3 |
| B2 | Clip-name picker order-dependent | 🟠 High | Animation spec | 3 |
| C1 | Single-hue orange wash | 🟠 High | Materials / lighting | 2 |
| C2 | No contact shadow under cast | 🟡 Med | Materials | 2 |
| C3 | `clothMaterial` allocates canvas per call | 🟡 Med | Materials | 2 |
| C4 | No runtime attire swap | 🟠 High | Attire contract | 1/2 |
| D3 | No gltf-transform pass in build | 🟠 High | build_dist.py | 5 |
| D4 | No dist size budget | 🟠 High | build_dist.py | 5 |
| D1 | Missing-asset warning non-fatal | 🟡 Med | build_dist.py | 5 |
| E1 | Save/load shape unverified | 🟠 High | read Quest.js | 2 |
| E2 | Settings panel incomplete | 🟡 Med | UI | 2 |
| E3 | Pause / credits / gallery missing or unverified | 🟠 High | UI | 2 |
| E4 | Mobile controls unverified | 🟠 High | Input | 2 |
| E5 | Audio bus unverified | 🟠 High | Audio | 2 |
| E6 | Discovery hooks unverified | 🟡 Med | WorldMap/Waypoint | 2 |
| F1 | record_game.py unverified | 🟡 Med | Tooling | 3 |
| F2 | No mobile cinematic variant | 🟡 Med | Cinematic | 3 |
| G1 | No lux3d client plumbed | 🟠 High | Tooling | 4 |
| G2 | No place-id story registry | 🟡 Med | Story | 4 |
| H1 | Publishing chain documented but manual | 🟡 Med | Operator flow | 5 |

Total: 28 ranked defects. 2 Blocker, 13 High, 13 Medium/Low. Phases 1–5 each own a slice.
