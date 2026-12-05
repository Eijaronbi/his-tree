# Free asset catalogue for historical scenes

Source: @theozguratillay (2026-12-03, Turkish) — 24 free sources; the ones named below are
the first 13 of his list plus the ones HIS-TREE actually needs. The thread continues with
more, so treat this as the working subset, not the full list.

## 0. Patch's own library first (before anything else)

```bash
pch assets search "market stall" --type model   # models, materials, HDRIs, sounds, music, sprites, splats, shaders
pch assets add <id> --dest assets/models         # pulls it into the project, licence and credit attached
```

Every asset in Patch's library has a licence Patch checked and a credit line ready to use —
it is the safest source for a project published on Patch, and it costs nothing. HIS-TREE
already uses `polyfork:market-stall-94937d` (CC-BY-4.0) from it. Patch also runs **Cloud
Blender** on the org's credits (`pch blender session start …`, `pch blender run`, `pch blender
render`), and `pch credits` shows the balance (this account: 500 starter credits).

## Surfaces (materials, props, scans)

| Source | What it gives | License | Use in HIS-TREE |
|---|---|---|---|
| **Quixel Megascans / Fab** | photogrammetry rocks, trees, soil, buildings, ruins, surfaces, whole environments | Fab terms — reportedly free again since 5 Nov 2026; **raw assets not redistributable** | foliage, rubble, timber, ground scatter |
| **Amazon Berkeley Objects** | ~8k open-licensed product models (furniture, décor, electronics) in GLB | open license, attribution expected | interior/domestic props, market stalls, household clutter |
| **Poly Haven** | high-quality PBR textures, HDRI, some 3D models (asphalt, concrete, stone, wood, metal, floors, nature) | **CC0** ✓ | safest default for a shipped game |
| **ambientCG** | PBR materials: asphalt, mud, snow, sand, wall, brick, metal, wood + normal/roughness/displacement | **CC0** ✓ | same as Poly Haven, faster look-dev |
| **ShareTextures** | wall/floor/wood/stone/fabric textures + décor models, up to 4K | **CC0** ✓ | alternative when Poly Haven lacks a material |
| **Sketchfab** | huge archive: vehicles, machines, buildings, historical objects, animals, characters | **per-model** — check each | period vehicles, machinery, tools |

## Low-poly / stylised packs (fastest way to fill a skyline)

| Source | What it gives | License | Use in HIS-TREE |
|---|---|---|---|
| **Kenney** | thousands of 2D+3D assets: vehicles, characters, environment kits, UI buttons, icons, SFX, ready-made game kits | **CC0** ✓ | props, UI, SFX, quick kits |
| **Quaternius** | free low-poly models: cities, buildings, cars, animals, characters, weapons, nature + animated packs | **CC0** ✓ | stylised towns, medieval/modular buildings |
| **Poly Pizza** | low-poly models: vehicles, buildings, trees, characters, furniture, small props — Three.js/Unity friendly | per-model (mostly CC0/CC-BY) | Three.js-native small props |
| **KayKit** | cohesive ready-made packs: RPG characters, dungeons, forests, medieval buildings, platformer props, weapons, character animations | free, attribution appreciated | stylised packs that *match each other* (important for coherence) |
| **Free Game Assets** | very wide independent archive: 2D characters, pixel art, 3D models, platformer packs, UI, icons, music, SFX | varies | filler + audio |
| **Unity Asset Store (free section)** | models, environments, animations, VFX, shaders, ready systems | varies per package | useful only as *reference* for Unity users; porting cost is real |

## Characters & motion

| Source | What it gives | License | Use in HIS-TREE |
|---|---|---|---|
| **Adobe Mixamo** | walk/run/jump/combat/dance clips + auto-rigging for humanoid characters | free with Adobe account; content not redistributable standalone | **the fix for unrigged characters** (Lofi avatar, NPCs) |
| **UniRig** | automatic skeleton + skin weights for any mesh | MIT | rig non-humanoid / scanned characters |
| **MDM** | text → human motion (SMPL) | MIT | one-off scripted beats |

## Engine/authoring side (not assets, but part of the same post's list)

- **three.js** — the runtime HIS-TREE already uses.
- **React Three Fiber** — scene authoring in React (tooling, not runtime).
- **postprocessing** — bloom, depth of field, film grain.
- **LYGIA** — copy-paste shader library (water, distortion, color grading).
- **Rapier** — physics for drops, bounces, collisions.
- **GaussianSplats3D** — photoreal scanned scenes in the browser (MIT).
- **Theatre.js** — keyframe timeline for any 3D scene.
- **model-viewer** — one tag to show a spinning model on any page (great for asset review pages).
- **Remotion** — render a 3D scene to MP4 from code (release clips, trailers).
- **Manim** — 3D math explainers, frame by frame (tutorial videos).

## Licensing policy for HIS-TREE (use this order)

1. **CC0 first** (Poly Haven, ambientCG, Kenney, Quaternius, ShareTextures) — zero attribution debt.
2. **Free-with-terms** (Fab/Megascans, KayKit, Mixamo) — usable in the game, not re-shippable
   as assets; read the terms before shipping and note them in `docs/TODO.md`.
3. **Per-model / per-dataset** (Sketchfab, Berkeley Objects, Poly Pizza) — record the
   license per imported asset in a credits file.
4. **Existing project credits stay**: "Horse/Donkey/Camel by Polyfork, CC BY 4.0".
5. Never ship an asset whose license you have not actually read — "it was on a free list"
   is not a license.

## Practical notes

- Decimate and re-UV everything; most free packs are authored for Unity/FBX and arrive with
  4K textures and 100k+ tris that will not fly in a streamed three.js scene.
- Normalise scale (metres), origin at the ground, +Z forward before importing.
- Keep a `assets/CREDITS.md` (or a section in `docs/TODO.md`) listing source + license per pack.
