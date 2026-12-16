# HIS-TREE — Document Inventory

Read by the rebuild lead on 16 Dec 2026 from `inputs/`. Lists what each doc actually says, contradictions between docs, and gaps that the operator must fill before/during the rebuild.

Status key: ✅ read; ⚠️ read but contradictions; ❌ missing/incomplete.

---

## 1. Inputs received

| File | Status | One-line summary |
|---|---|---|
| `inputs/HANDOVER.md` | ✅ | Claw copy synced from live `/data/home/his-tree`. HEAD `f7b9624`. Git uncommitted. Verified flight, Lofi pose, portrait yaw. `/data` at 84% — 3.4 GiB free. |
| `inputs/AGENTS.md` | ✅ | Patch workflow rules: brief wins over BRIEF.md; `pch check/validate/publish/push`; strict headers, single-origin; `pch publish` only on owner's Windows PC. |
| `inputs/README.md` | ✅ | Three.js r169 vendored. Four episodes (Mali 1324 / Washington 1865 / Paris 1917 / Berlin 1989). Provenance tags: VERIFIED / INTERPRETED / DISPUTED / FICTIONAL_CHARACTER / FICTIONALISED_DIALOGUE / ALTERNATE_HISTORY. |
| `inputs/WIDE_SCOPE_SEED.md` | ✅ | Seed for wider scope. 6 goals. Hard constraints repeated. Current cast = 12 GLBs + theatre audience. |
| `inputs/context/Game for hackathon.txt` | ✅ | patch.gg 3D browser game design. Linux VM (Debian 13, 4 vCPU/8 GiB) + Blender 4.3.2 headless + gltf-transform. Cover from screenshots+AI. Publish as ours + own project. |
| `inputs/context/HIS-TREE_2.txt` | ✅ | Expansion: immersive campaigns + biblical experiences. Multi-mission campaigns. Player participates (military formation, march, missions, consequences). |
| `inputs/context/His-Tree.txt` | ✅ | Master spec. Genres: 3D hist adventure, time-travel, mission-based, alt-history. Rewrite History Mode. Timekeeper travels between eras. |
| `inputs/context/Histree fix.txt` | ✅ | Pre-release optimisation audit. Preserve visual identity. Mobile target. ~200 MB → 500 MB assets. Catalog every GLB. |
| `inputs/docs/PRD.md` | ✅ | Pillars P1–P5. Non-goals v1 (no combat-first, no multiplayer, no open-world, 120 m × 100 m stage). Realism bar from Lincoln portrait (warm cinematic still). |
| `inputs/docs/PROJECT_STATUS.md` | ✅ | Git on main `f7b9624`. `python3 http.server :8099` PID 2406. `node --check` passed. Baseline at `artifacts/baseline/`. Playwright headless pointer-lock fails. |
| `inputs/docs/ARCHITECTURE.md` | ✅ | Boot: load 4 base models → PostFX → chapter menu or `startChapter(id)`. World builders in `src/world/`. Two camera systems (ThirdPerson + cinematic). |
| `inputs/docs/ASSET-INVENTORY.md` | ✅ | 689 files / 214.6 MiB. 67 GLBs / 171.9 MiB. Unreferenced 27 files / 115.6 MiB. Largest unreferenced: `mali_house_zip.zip` (11 MiB), audience GLBs ~4–6 MiB, `lofi.glb` 4.81 MiB referenced by Flight.js + main.js for all 4 chapters. |
| `inputs/docs/CINEMATICS.md` | ✅ | Chapter intros: black frame → letterboxed video → title card → fade → HUD. `?chapter=X&cine=1`. Shots in `CHAPTERS[].cinematic.shots`. Record via `tools/record_game.py`. |
| `inputs/docs/PERF-BASELINE.txt` | ✅ | SwiftShader software rasterised FPS not representative of real GPU. Mali 22.95 MiB / Washington 55.21 MiB (worst, 1.88 M tris) / France 16.17 MiB / Berlin 9.51 MiB. |
| `inputs/docs/PIPELINE.md` | ✅ | VM tools table. Blender 4.3.2 headless. MPFB + MakeHuman. Real-ESRGAN/DDColor/rembg. Lux3D key at `/data/home/.config/lux3d/api_key` (off-git). ffmpeg host-only. |
| `inputs/docs/REALISM.md` | ✅ | Visual target = studio-lit cinematic bust (Lincoln portrait). Reference palette `#5F270D #A4531F #D75426 #EB9C51 #F7CD91`. Main gaps: flat orange light, no contact shadows, single-hue wash. |
| `inputs/docs/REALISM_SPEC.md` | ✅ | 24 measurable realism targets. Shadow floor RGB ≥ (12, 16, 22). Single-hue ≤ 65% frame. Grain below noise floor. FOV 40–55° gameplay / 28–35° dramatic. |
| `inputs/docs/TODO.md` | ✅ | Verified done: weight 195.7 MB → 65.2 MB (−66.7%, PSNR 45–54 dB); built dist 116.7 → 79.1 MiB; meshopt loaders; SW v4 + IDB cache ~220 MB; mobile tiers; render-scale 0.72/0.75/0.8; flight/POV/portraits/turn stability. Next: face texture cleanup. |
| `inputs/docs/TOOLING_RESEARCH.md` | ✅ | No fully automated zero-cost CPU-only image→3D pipeline. Recommended: CC0 scanned libraries (Smithsonian, Poly Haven, ambientCG, Quaternius, Kenney, Poly Pizza). TripoSR only for props/placeholders. |

## 2. Game source (read via web_fetch from `raw.githubusercontent.com/Eijaronbi/his-tree/main/`)

| File | Status | Used for |
|---|---|---|
| `src/world/Characters.js` | ✅ | Cast loader (12 GLBs), per-instance shader patches, idle mixer fallback. |
| `src/world/CharacterAnim.js` | ✅ | Vertex-shader pose path (`VERT_PATCH`). Three pose modes: standing / `uPose=1` superman / `uPose=2` sit / `uPose=3` fly. Collar guard + flight-arm tube weight. |
| `src/world/Cast.js` | ✅ | Theatre cast (3 stage actors + 2 officers on stage at `z=-14.x`) sourced from `audience_lod/`. **Out of scope.** |
| `src/world/Materials.js` | ✅ | PBR material set (adobe/sand/wood/plaster/velvet/theatreWood/theatrePlaster/velvet/cloth/thatch/metal/gold/contactShadow/skyDome). |
| `src/core/GLTF.js` | ✅ | `makeGltfLoader` — MeshoptDecoder wired. ~16 LOC, clean. |
| `src/core/ThirdPersonController.js` | ✅ | ThirdPerson + POV; collider sweep (`collectColliders`); walk/run/idle/dash. Reads animation clips by name (`walk`/`run`/`idle`). |
| `build_dist.py` | ✅ | Asset pruning; reads `src/*.js` and `*.html` for `'./assets/...'` refs. Whitelists `audience_lod/`, `audience_far/`, `audience/`, `narration/`, `textures/`. |
| `src/main.js` (partial — 14620 of 51788 chars) | ✅ | Boot: player_1865 GLB first; AVATARS list (9 entries); chapter menu / WorldMap; narrator; quality controller; service worker. |

Files not re-fetched this round (deliberate, listed for traceability): `Flight.js`, `PostFX.js`, `CameraDirector.js`, `UI.js`, `WorldMap.js`, `AvatarPicker.js`, `Cinematic.js`, `Quest.js`, `Combat.js`, `Input.js`, `Narrator.js`, `AudioManager.js`, `Memory.js`, `Assets.js`, `AssetTiers.js`, `Quality.js`, `MaliTown.js`, `Hall1865.js`, `OtherEras.js`, `Attire.js`, `Environment.js`, `Mounts.js`, `story.js`, `Waypoint.js`, `frame.js`. All flagged **unverified** below where claims depend on them.

## 3. Per-character cast (12 GLBs referenced by main.js / chapter worlds)

| ID | Source path | Used by | Notes |
|---|---|---|---|
| `amina` | `assets/models/characters/amina.glb` | Mali court | Mali 1324 |
| `bakary` | `assets/models/characters/bakary.glb` | Mali court | Mali 1324 |
| `salim` | `assets/models/characters/salim.glb` | Mali court | Mali 1324 |
| `musa` | `assets/models/characters/musa.glb` | Mali court | Mali 1324 |
| `parker` | `assets/models/characters/parker.glb` | Ford's Theatre cast | Washington 1865 |
| `grant` | `assets/models/characters/grant.glb` | Ford's Theatre cast | Washington 1865 |
| `booth` | `assets/models/characters/booth.glb` | Ford's Theatre cast | Washington 1865 |
| `sergeant` | `assets/models/characters/sergeant.glb` | Ford's Theatre cast | Washington 1865 |
| `miep` | `assets/models/characters/miep.glb` | Amsterdam 1944 epilogue | (unverified placement) |
| `player_1865` | `assets/models/characters/player_1865.glb` | player body for ch.2 | main.js boot path |
| `character-male-a` | `assets/models/characters/character-male-a.glb` | (unverified — likely Berlin / archive) | **unverified** which chapter uses it |
| `lofi` | `assets/models/characters/lofi.glb` | flight/POV avatar, all 4 chapters | 4.81 MiB; Flight.js + main.js |

## 4. Contradictions found

1. **Visual bar mismatch**. REALISM/REALISM_SPEC demand a studio-lit cinematic look with measurable targets. PERF-BASELINE shows current state is flat orange (single-hue wash). PRD allows cinematic portrait but the broader system is not built for it. Resolution: treat as **gap** — character forge v3 must be the first deliverable to break the wash (face/eye quality carries the realism, even before env pass).
2. **`lofi.glb` referenced but flagged as unused in summary**. Inputs say it is referenced by Flight.js + main.js for all 4 chapters (4.81 MiB, in dist). Confirm with one more pass on Flight.js if the cast rebuild touches flight. **unverified** for Flight.js internals.
3. **Two animation systems coexist**. `CharacterAnim.js` does vertex-shader posing for un-skinned static meshes; `Characters.js` reads `clips` from the GLB and runs an `AnimationMixer` if any clips are present. If the rebuilt GLBs ship skinned meshes with clips, the static-cast path is bypassed and all baked uniforms stop mattering for that character. Decide per character whether to ship static (cheap, vertex posed) or rigged (rich motion, more bytes, must include walk/run/idle clips).
4. **`pch publish` location**. AGENTS.md says it runs on owner's Windows PC via Patch Desktop. The build/QA server (Linux VM) cannot run it. Plan must hand off the patch bundle, not publish it.
5. **Patch order**. WIDE_SCOPE_SEED.md says GitHub Pages first, Patch second, ModelScope third. AGENTS.md says `pch publish` only on request. So GitHub Pages is the always-on public surface; Patch is a curated library entry on demand.

## 5. Gaps (must be filled by operator or follow-up docs)

| Gap | Why it matters | How to fill |
|---|---|---|
| `assets/models/characters/character-male-a.glb` is not in any chapter I read | May be dead code, may be Berlin hero | Grep `src/` for `character-male-a` on the VM. If only `MaliTown.js`/`Hall1865.js`/`OtherEras.js` reference it, log it. Otherwise delete. |
| `miep` placement | WIDE_SCOPE_SEED names miep as part of the 12, but the four chapters don't list an Amsterdam 1944 chapter | Grep. If orphan, queue for deletion (consent required) or bind to a story scene. |
| `tools/record_game.py` | CINEMATICS.md names it; not present in the read set | Read on VM. Must integrate Playwright + ffmpeg for in-game clips vs trailers. |
| `src/world/Attire.js` (dressMaliCourt) | Cited by main.js; never read | Read on VM to know which meshes are bound to the Mali court cloth/cloth material swap. |
| `src/world/Environment.js` | Cited by main.js | Read on VM; needed for env light swap tied to chapter. |
| `src/core/PostFX.js`, `src/core/Quality.js`, `src/core/Assets.js`, `src/core/AssetTiers.js` | Cited by main.js | Read on VM if Phase 2 (post-FX pass) is approved. |
| PDF copy of `Lux3d game hackathon.txt` | Owner has it on phone; only an outline is in TOOLING_RESEARCH | Ask owner to paste contents into `inputs/context/` if lux3d is approved for places. |
| Owner email for gh-pages DNS | Branch name + custom domain | Confirm before `git push`. |
| Patch library profile (name, icon, description) | AGENTS.md requires strict headers | Draft for review before any `pch publish`. |
| `proofs/` folder on branches | branches/proofs/proofs/v3/<id>/f_<id>.jpg — operator saves the rendered proof | Render with charforge; operator files it. |
| `FrameMetrics.js` in claw copy | Cited as claw-only and unused | Safe to delete (consent needed for any deletion). |

## 6. Items I did NOT verify this round (mark "unverified" in CRITIQUE)

- `tools/record_game.py` exact CLI shape and ffmpeg flags
- Flight.js pose-swap timing, what state `uPose=3` is bound to during the boot flight
- AvatarPicker/AvatarPreview load order vs WorldMap
- Combat.js mounting sequence (called by main.js but not read)
- Cinematic.js shot timing relative to chapter world load
- All AudioManager / Narrator.js state-machine paths
- Actual content of `CHAPTERS` array in `story.js`

These are explicitly **unverified** in the critique below.
