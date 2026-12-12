---
name: histree-historical-worlds
description: Use when building historical 3D towns, cities, or country/region "states" for a specific historical moment, sourcing free game assets (Fab/Megascans, Poly Haven, ambientCG, Kenney, Quaternius, Poly Pizza, KayKit, Sketchfab, Berkeley Objects), turning reference photos into 3D (Hunyuan3D 2, TRELLIS, TripoSR), rigging and animating characters (UniRig, Mixamo, MDM), generating motion from video (Scenario video-to-motion) or procedurally baking cities/props (Infinigen, BlenderProc, building_tools, sdf), or shipping/publishing a HIS-TREE build (patch.gg, gh-pages, ModelScope).
---

# HIS-TREE historical worlds & asset pipeline

Source of truth for building period-accurate 3D environments (towns, states, battlefields,
harbour cities, "the country as it stood on date X") for HIS-TREE, and for getting the
assets that fill them in without burning money.

The pipeline in one line:

**Reference → Mesh → Rig → Motion → Dress → Assemble → Light → Verify → Publish**

Upstream ideas drive this skill (all read via the X route):
- @simplifyinAI — "Blender + Google Maps = an entire 3D city in one click" (tile-by-tile
  street-level build from map data, 189 tiles in 18 s, zero modelling, zero API keys).
  See `references/image-to-3d.md` → *Tile-scraping a real place*.
- @0xwhrrari — "Photo → Mesh → Rig → Motion → Light → MP4" with 16 repos (Hunyuan3D 2,
  TRELLIS, TripoSR, Blender MCP, UniRig, MDM, Theatre.js, Rapier, three.js, R3F,
  postprocessing, LYGIA, GaussianSplats3D, model-viewer, Remotion, Manim).
- @theozguratillay — 24 free asset sources (Megascans/Fab free again Nov 5 2026, Berkeley
  Objects, Kenney, Quaternius, Poly Haven, ambientCG, Free Game Assets, Unity Asset Store,
  ShareTextures, Sketchfab, Poly Pizza, KayKit, Mixamo …).
- @exploraX_ — Scenario **"3D OS"** (`scenario-labs/skills`, MIT skill code): agent skills
  that drive Blender/Maya/ZBrush and generate assets — **video→motion mocap + auto-rig**,
  image/text→3D, skyboxes, tileable textures, Gaussian-splat worlds, via the Scenario MCP.
  Free to install, but the model calls bill Scenario credits. See
  `references/procedural-and-agent-toolchains.md`.
- @0x_kern — a whole city built from **Python/NumPy** (`future-city-walk`) plus the offline
  generators **Infinigen** (BSD-3), **BlenderProc** (GPL-3), **Sverchok** (GPL-3),
  **building_tools** (MIT), **sdf** (MIT). These are *offline bake factories* (Blender/Cycles),
  not runtime — export GLB/textures, never run them in the browser. Note `future-city-walk`
  has **no license** (reference only). See `references/procedural-and-agent-toolchains.md`.

## Decision matrix — which tool for which need

| Need | Tool | Notes |
|---|---|---|
| One photo → textured mesh | **Hunyuan3D 2** (Tencent) | best texture fidelity; non-OSI license, check terms |
| One photo → mesh, fast/cheap | **TripoSR** (VAST-AI) | <1 s, MIT, lower detail |
| Image *or* text → highest-quality asset | **TRELLIS** (Microsoft) | MIT, structured latents, slow/heavy |
| Automatic skeleton on any mesh | **UniRig** (VAST-AI) | MIT — this is the fix for "our avatar has no rig" |
| Walk / jump / dance clips | **Mixamo** (Adobe) | free with account; auto-rig + retarget; content license ≠ redistributable |
| Text → motion for one-off beats | **MDM** (GuyTevet) | MIT, SMPL; needs retargeting to the rig |
| Photogrammetry materials/props/trees | **Fab / Quixel Megascans** | free again (Nov 5 2026); Fab terms, no raw redistribution |
| PBR textures + HDRI | **Poly Haven**, **ambientCG** | CC0 ✓ safest for a shipped game |
| Stylised low-poly towns | **Kenney** (CC0), **Quaternius** (CC0), **KayKit**, **Poly Pizza** | fastest way to fill a skyline |
| Real-world props catalog | **Amazon Berkeley Objects** (~8k GLB), **Sketchfab** (per-model license!) | attribution may be required |
| Real modern terrain/streets | **Google-Maps-in-Blender** tile scrape | modern data only — see caveat below |
| Photoreal scanned scenery in-browser | **GaussianSplats3D** (three.js) | MIT; great for archive-photo crowd/scenery |
| Cutscene timeline / keyframes | **Theatre.js** | scene authoring in the browser |
| Physics (drops, debris) | **Rapier** | wasm, deterministic |
| Cutscene → MP4 for release posts | **Remotion** | renders 3D to video from code |
| Video/reference → character motion (walk/run) | **Scenario `video-to-motion`** (MCP) | markerless mocap from a clip → auto-rig or Mixamo/MetaHuman skeleton → FBX; **best fix for broken locomotion**; costs Scenario credits |
| Procedural city/rooms baked to glTF | **Infinigen** (BSD-3), **BlenderProc** (GPL-3), **building_tools** (MIT), **sdf** (MIT) | offline generators; bake → export GLB, don't run in-browser; building_tools = fastest period shells |
| Period skybox / HDRI | **Scenario `skyboxes`** (MCP), **Poly Haven** (CC0) | seamless equirect / HDRI per scene date |

## Stage-by-stage

### 1. Reference (ground truth)
Pick the *moment*: date, place, event. Gather period evidence, not modern approximations:
- Period maps (georeferenced) — settlement footprint, roads, fields, walls.
- Census / tax records — building counts, floor area, density.
- Period photographs / engravings / paintings — building faces, materials, dress, light.
  Wikimedia Commons + Library of Congress + Internet Archive are the practical sources.

### 2. Terrain & state shape
- Modern elevation/DEM as the base (SRTM/OpenTopoData), then bend it to period hydrology.
- Overlay the period map raster to cut the town plan (fields, walls, harbour, roads).
- Keep the whole thing tileable: HIS-TREE streams tiles, so author in **tiles**, not one mesh.

### 3. Mesh (buildings, props, characters)
- Photo → mesh with Hunyuan3D 2 / TRELLIS / TripoSR (see `references/image-to-3d.md`).
- Clean in Blender: remove ground plane, seal holes, weld seams, fix normals, decimate,
  apply transforms, scale to metres, author UVs, bake textures into one atlas.
- Kit-bash: build 3–5 archetypes per building type, vary with material/colour/rotation
  rather than making 100 unique meshes.
- **Trap (seen in HIS-TREE):** imported GLBs can arrive as thousands of disconnected
  fragments (a character mesh once had 6177 islands) — weld or re-export, and always
  report island counts before shipping.

### 4. Rig
- Auto-rig with **UniRig** (MIT) or Mixamo's auto-rig. Skeleton + skin weights only
  after this stage can a character actually walk, hold a tool, or be posed per pose.
- Rig the *narrative* characters only; scenery never needs a rig.

### 5. Motion
- Mixamo clips for common verbs; **MDM** for a one-off beat described in words.
- Bake to animation clips in the game's clip format; keep a clip name registry so the
  game code and the clip library stay in sync.

### 6. Dress (materials & props)
- CC0 first (Poly Haven, ambientCG, Kenney, Quaternius) → no attribution debt.
- Fab for photogrammetry rock/foliage/ruins; do not redistribute raw Fab assets.
- Keep Polyfork credit intact for the existing Lofi/Horse/Donkey/Camel models.

### 7. Assemble in engine
- three.js for the game (HIS-TREE is three.js); React Three Fiber only for tooling UIs.
- Export GLB, prefer meshopt or Draco compression, then **bake quantized attributes back
  to float** if the runtime needs exact positions (quantization drift is visible in
  vertex-shader animations).
- LYGIA shaders / postprocessing for look; Rapier for debris.
- Scene budgets: name every big contributor (texture size, triangle count, draw calls).

### 8. Light
- Sun azimuth/elevation for the actual date + latitude of the scene; HDRI from Poly Haven
  or procedural sky; fog/volumetrics for period mood.
- HIS-TREE: the game already has `camParam` ('box' | 'hall' | 'stage') for scene lighting
  presets — extend it rather than adding a second lighting system.

### 9. Verify (gates before any ship)
1. Numeric check of the asset in-engine (bounds, vertex counts, material slots).
2. Screenshot gate from ≥3 angles (front / side / top) using the in-game camera hook
   `window.__cam = {p:[x,y,z], l:[x,y,z]}` (player-relative) — POV mode hides the body and
   is useless for pose checks.
3. Read the screenshots with the vision tool (retries on 429/503).
4. Regression check: no new missing-texture/black-material/z-fighting in the old scenes.

### 10. Publish
See `references/publish.md` for the exact runbook (build dist → version bump → gh-pages →
patch.gg → ModelScope). Never publish a build whose `dist` differs from what was verified.

## Non-negotiables for HIS-TREE

- Source of truth = the claw workspace repo on the VM
  (`/data/workspace/claw-workspace/projects/his-tree`); the phone copy is a mirror, not an edit target.
- Every build needs the cache version bump trio: `sw.js` `VERSION`, `index.html` `?v=N`,
  `main.js` `sw.js?v=N`.
- Keep Polyfork credit ("Horse/Donkey/Camel by Polyfork, CC BY 4.0").
- Do not touch theatre stage actors or the seated audience without explicit consent.
- Do not message Kimi. `pch publish` only on request, and only from the Windows PC.
- Public links to hand out: `https://patch.gg/airnomics/his-tree` (project page),
  `https://eijaronbi.github.io/his-tree/` (playable mirror), `https://www.modelscope.ai/studios/Airnomics/his-tree`
  (studio — re-sync is manual, so its build lags; the mirror is the fresh one).

## Traps that cost real time here

- **Stale delta tarball**: a deploy tarball built before a fix silently ships the old build.
  Always rebuild the delta from the current `dist`, or diff `dist` vs the target branch before pushing.
- **GitHub `main` via API**: when `git push` from the VM is unavailable (no GitHub creds),
  replicate commits with the git-data API (blob → `base_tree` tree chain → commit). The commit
  message must include the trailing newline the local commit had, or the SHA will not match
  the local repo.
- **`gh-pages` is the fresh playable mirror**; ModelScope's studio content lags until re-synced.
- **VM resource pressure**: idle Gradle/Kotlin daemons starve Chromium (kernel OOM-kills it);
  `/data` and root run 90–96 % full; `instabox exec` caps ~60 s — background long jobs with
  `nohup … &` and poll a log file.
- **No ffmpeg on the VM** → capture frames and encode elsewhere.
- **Vision API** returns 429/503 intermittently → retry with backoff before concluding a bug.

## Reference files

- `references/image-to-3d.md` — how photo→3D actually works, the three generators compared,
  Blender cleanup + rigging + motion wiring, and the Google-Maps tile technique (with its
  historical-accuracy caveat).
- `references/asset-sources.md` — the free asset catalogue with license notes and what each
  source is good for in a historical scene.
- `references/procedural-and-agent-toolchains.md` — Scenario "3D OS" skill pack (video→motion,
  image→3D, skyboxes, textures, splat worlds) and the procedural-city generator stack
  (Infinigen, BlenderProc, Sverchok, building_tools, sdf), with licences and what is actually
  possible for a real-time three.js build.
- `references/publish.md` — build, version, deploy and publish runbook (dist, gh-pages,
  patch.gg, ModelScope) plus the verification checklist to run before shipping.
