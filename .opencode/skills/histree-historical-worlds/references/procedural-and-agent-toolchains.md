# Procedural generators & agent toolchains (X finds, Dec 2026)

Sources (read via the X → Jina route):
- @exploraX_ — Scenario **"3D OS"**: `github.com/scenario-labs/skills` (MIT skill code, ~5k★).
- @0x_kern — Claude-built procedural city: `github.com/awesomeguy2323/future-city-walk`
  (14 Python files) + 5 free projects: `princeton-vl/infinigen`, `DLR-RM/BlenderProc`,
  `nortikin/sverchok`, `ranjian0/building_tools`, `fogleman/sdf`.
- @theoardley — **not 3D**: a viral AI-Shorts / ChatCut content playbook. Useful for
  HIS-TREE *promo shorts* (see `references/publish.md` for marketing), not for modelling.

The one thing to internalise: **HIS-TREE is a real-time three.js game.** Both finds are
*asset factories that run offline* (Blender / Scenario cloud), not runtime systems. Their
outputs (GLB + PBR textures + skyboxes) feed Blender → glTF → `src/`. Do not try to run
Infinigen, BlenderProc or a Cycles path-trace in the browser.

---

## A. Scenario "3D OS" — `scenario-labs/skills` (MIT)

An agent-skill pack (works in Claude Code / Codex / Cursor via the Scenario **MCP** server).
The skill *code* is MIT and free to install; the heavy models it calls bill **Scenario
credits**, so "free to install" ≠ "free to run". Discover models at run time — IDs vary by
team/region.

Most relevant sub-skills (each is `skills/<name>/SKILL.md`):

| Sub-skill | What it does | HIS-TREE use |
|---|---|---|
| `scenario-video-to-motion` | **Markerless mocap from a phone clip** → auto-rig your GLB/FBX or return motion on a Mixamo/MetaHuman skeleton; in-place locomotion, looping clips, facial capture; FBX export | **Best fix for our broken Walk/Run.** Film (or generate) a reference, capture, retarget onto the MPFB rig. See "Motion" in the main skill. |
| `scenario-3d` | text→3D / image→3D meshes, PBR-textured, auto-rig biped/quadruped, retarget, GLB/FBX/OBJ | new characters/props when MPFB/UniRig isn't enough |
| `scenario-3d-worlds` | navigable **Gaussian-splat** worlds (World Labs Marble, Hunyuan HY World, TripoSplat); some export to triangle/collider mesh | a walkable *background* splat (photoreal archive street) behind stylised actors; keep it decoupled from the gameplay mesh |
| `scenario-skyboxes` | seamless equirect 360 skybox / HDRI, seam-preserving upscale | **period sky/HDRI** per scene date — feeds stage 8 (Light) |
| `scenario-textures` | seamless/tileable PBR (brick, stone, wood, floor), mesh retexture | facade + ground materials for building kits |
| `scenario-game-assets` | sprites, tilesets/autotile, isometric buildings, props, UI, concept art, bg removal/upscale | city decals, minimap tiles, UI, market-stall props |
| `scenario-consistency` / `scenario-identity-library` | hold one character/style across generations (refs, control map, LoRA) | keep a named character on-model across scenes/poses |
| `dcc/blender`, `dcc/maya`, `dcc/zbrush`, `game-engines/{unity,unreal,godot,roblox}` | skill "teams" that drive the DCC/engine | Blender automation path already in our pipeline |

Wiring: Scenario MCP + `scenario` (connection/upload/jobs); the 3D families are
`scenario-meshy`, `scenario-rodin`, `scenario-sparc3d`. Treat `model_schema_get` as the
contract; unattended, bill only inside a task budget or report price and stop.

---

## B. Procedural city code — `future-city-walk` + 5 projects

`future-city-walk` builds a whole city **from pure Python/NumPy** (no downloaded assets):
per-stone paving with tilt/height + puddles, towers lofted floor-by-floor, recursive-branch
trees, SDF "math people" skinned to a tiny skeleton, ray-marched Perlin-Worley clouds as an
HDR sky, footstep-synced head bob, and synthesised Doppler audio. Rendered offline in Cycles
(450 frames @ 2560×1440, ~15.5 s/frame on cloud GPUs).

> **License warning:** `future-city-walk` ships **no LICENSE file** → all rights reserved.
> Use it as **study/reference only**; re-implement the *techniques* in our own code, never
> paste its files into the repo. (Contrast the projects below, which are explicitly licensed.)

| Project | License | What it gives | HIS-TREE use |
|---|---|---|---|
| `princeton-vl/infinigen` (~7.5k★) | **BSD-3** | endless photoreal procedural worlds: nature, rooms, objects, materials | generate period rooms/interiors & nature clutter, **bake selected meshes/materials to glTF** |
| `DLR-RM/BlenderProc` (~3.8k★) | **GPL-3** (copyleft) | photoreal scene+material+light+camera renders from one Python script | batch **screenshots/dataset** generation and QA renders; use *outputs*, don't link code into a closed bundle |
| `nortikin/sverchok` (~2.6k★) | **GPL-3** | node-based parametric modelling with custom Python nodes | parametric building kits (floors/façades) → export GLB; same copyleft caveat |
| `ranjian0/building_tools` (~1.5k★) | **MIT** ✓ | Blender 4.0 addon: floors, doors, windows in a few clicks (scriptable) | fastest way to shell out **period building archetypes** |
| `fogleman/sdf` (~2k★) | **MIT** ✓ | 3D shapes from Python math | quick props/silhouettes (the "math people" trick), decals, simple statuary |

Reusable patterns to port into **three.js** (real-time, our engine):
- **Paving / cobbles**: one `InstancedMesh`, per-instance tilt/height/colour — same idea as
  `near.py`, but at runtime instead of baked. Cheap, tileable, fits the streaming-tile design.
- **Buildings**: loft floors procedurally into a `BufferGeometry`, or bake archetypes in
  Blender (building_tools) and kit-bash by material/rotation (main skill, stage 3).
- **Sky**: a shader sky + fog; or bake a seamless equirect (see `scenario-skyboxes`, Poly
  Haven CC0 HDRI) — no need for a ray-marcher in-browser.
- **Crowd**: don't path-trace; use our rigged NPCs + Mixamo/Scenario motion and instance them.
- **Splat backgrounds**: `GaussianSplats3D` (already in the skill matrix) for a photoreal,
  non-interactive backdrop; keep gameplay on real meshes.

---

## C. Verdict — what's actually possible for HIS-TREE

- **Characters (faces / bodies / walk-run):** the Scenario `video-to-motion` + `scenario-3d`
  path is the strongest *external* lever — especially for our current weak point (broken
  Walk/Run). Cheapest in-house fix first: repair the procedural clips (no download, ship-safe
  — this is what we did: pelvis aim was over-rotating the torso; sample a mid-cycle frame for
  QA). Keep mocap as the quality upgrade.
- **City / scenes:** do **not** expect real-time Infinigen/Cycles. Use them offline to **bake**
  GLB props, building archetypes and PBR/sky assets, then kit-bash and instance in three.js.
  `building_tools` (MIT) + `sdf` (MIT) are the two safe, directly-usable Blender/code tools;
  Infinigen (BSD-3) for baked interiors; BlenderProc/Sverchok (GPL-3) outputs only.
- **Skyboxes / textures / splats:** Scenario's skybox + texture skills and Poly Haven/ambientCG
  (CC0) cover stage 6 (Dress) and 8 (Light) with clean licences.
- **Promo:** @theoardley's AI-Shorts playbook is a *marketing* recipe (2-word yellow captions,
  new picture every 1.5 s, one true story, moral then dead stop) — use it for HIS-TREE shorts,
  not asset creation.

## D. Licence guardrails (HIS-TREE ships publicly)

- MIT / BSD-3 / CC0: safe to use and vendor (keep notices). → `building_tools`, `sdf`,
  `infinigen`, Scenario skill *code*, Poly Haven/ambientCG.
- GPL-3: separate-process outputs OK, linking code into our bundle is **not** clean →
  `BlenderProc`, `Sverchok`.
- No license = all rights reserved → `future-city-walk`: reference only, re-implement.
- Scenario generation output: check Scenario's terms per model before shipping; the skill
  code being MIT does not license the model weights/outputs.
