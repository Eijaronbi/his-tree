# Photo → 3D: how it works and how to wire it into HIS-TREE

Source posts: @0xwhrrari (2026-12-03, "Photo → Mesh → Rig → Motion → Light → MP4"),
@simplifyinAI (2026-12-03, "Blender + Google Maps = an entire 3D city in one click").

## The three generators compared

| | **Hunyuan3D 2** (Tencent-Hunyuan/Hunyuan3D-2) | **TRELLIS** (microsoft/TRELLIS) | **TripoSR** (VAST-AI-Research/TripoSR) |
|---|---|---|---|
| Input | image (or text) | image or text | single image |
| Output | mesh + PBR texture | structured 3D (mesh + appearance) | mesh, fast |
| Speed | minutes on GPU | slowest, heaviest | **<1 s** |
| Texture | **best in class** (PBR) | very good | basic |
| License | Hunyuan community license (not OSI — check terms before shipping) | MIT | MIT |
| Use it for | hero buildings, close-ups, anything the player walks up to | hero assets when you can afford the time | mass props, blockout, previews |

### Why "perfect" looks perfect
A photo→3D model is not a scan: the model *hallucinates* the unseen side. What makes it
read as real is three things, in order of impact:
1. **Texture fidelity** — the generated albedo/normal/roughness carries the photo's lighting,
   colour and grime, so the silhouette being wrong is not noticed.
2. **Silhouette repair** — the generator fixes occluded edges; a human modeler does not.
3. **Context shots** — one well-lit hero asset among many mediocre ones reads worse than
   three great ones. Invest the GPU time in the 10% of assets the player gets close to.

So the real workflow is: **generate → clean in Blender → kit-bash → dress**, not
"generate → drop in".

## Full chain (from the post)

```
Photo → Mesh (Hunyuan3D 2 / TRELLIS / TripoSR)
      → Rig (UniRig, or Mixamo auto-rig)
      → Motion (Mixamo clips, or MDM for text→motion)
      → Light (Blender + HDRI)
      → MP4 (Remotion) / ship (three.js)
```

Supporting tools named in the post: **Blender MCP** (drive Blender from an agent),
**UniRig** (auto-skeleton for any mesh), **MDM** (GuyTevet/motion-diffusion-model, MIT,
text→SMPL motion), **Theatre.js** (keyframe timeline), **Rapier** (physics),
**three.js** (runtime), **React Three Fiber** (tooling UIs), **postprocessing**
(bloom/DoF/grain), **LYGIA** (shader library), **GaussianSplats3D** (mkkellogg, MIT —
photoreal scanned scenes in the browser), **model-viewer** (one-tag preview),
**Remotion** (3D→MP4 from code), **Manim** (3D explainers).

## Blender cleanup pass (do not skip)

1. Delete the ground plane / backdrop the generator adds.
2. Fill or cut holes; check for interior faces.
3. Weld by distance; report island count (HIS-TREE once had a character with 6177 islands).
4. Recompute normals outward; check hard edges.
5. Apply all transforms; scale to metres (generators emit arbitrary units).
6. Decimate (target ≤20–40k tris for hero props, ≤2k for background props).
7. Author UVs; bake texture to a single atlas, 2K for props / 4K for hero assets.
8. Export GLB with meshopt/Draco; **bake quantized attributes back to float** when the
   runtime animates vertices in a shader.

## Rigging notes

- UniRig: automatic skeleton + skin weights for any mesh — the cheapest route to a
  character that can walk, wave, hold a lantern.
- Mixamo: humanoids, auto-rig + retarget, huge clip library (walk/run/jump/dance).
  Content license: free to use in projects, not redistributable as a standalone asset pack.
- MDM: text → motion for a specific beat ("slow walk, stops, looks left").
  Output is SMPL — retarget to the game's rig.
- HIS-TREE: the Lofi avatar currently has **no rig** (hands are baked inside the coat
  pockets). Rigging it is the unlock for real arm/hand animation and would replace the
  vertex-shader approximation (`aFlight`) with real clips.

## Tile-scraping a real place ("Blender + Google Maps")

The technique from @simplifyinAI: pick a spot + radius on a map, send it to Blender, and
Blender streams **street-level tiles** into the viewport — terrain, buildings, roads and
aerial imagery — in seconds (189 tiles / 18 s for downtown SF), with no modelling and no
API keys. Then light, animate and render it in place.

**Why it does not directly solve historical states:** the data is *modern*. Google/OSM
imagery is today, not in 1423. Using it as the finished scene gives you a present-day city
with a period overlay, which reads wrong.

**What to steal from it (the transferable part):**
1. **Tile streaming, not one giant mesh** — HIS-TREE already streams tiles; author period
   assets to the same tile grid so they drop straight in.
2. **Terrain/imagery as a base layer, buildings as the period layer** — modern elevation +
   modern ortho imagery give a correct footprint and road network; replace the buildings
   with period kit-bashed archetypes and overlay period fields/walls/harbour from a
   georeferenced old map.
3. **Zero manual modelling for ground truth** — the reference geometry comes from data,
   and the creative work goes into the period layer where it matters.

Practical route for a historical moment:
```
modern DEM + ortho  ──┐
period map (geo-ref) ─┤→ tile grid → period building archetypes → props → characters → light
period photos ────────┘
```

## Hardware reality check

- Hunyuan3D 2 / TRELLIS need a real GPU (≥12 GB VRAM for comfort). The HIS-TREE VM has
  no NVIDIA GPU, so generation runs on the user's Windows PC (or a rented GPU box).
- TripoSR and UniRig are light enough to run anywhere.
- Blender itself (and Blender MCP) runs fine on the VM's CPU for cleanup/kit-bash.
- Batch generation on the Windows PC, sync results back to the claw workspace, then build
  and verify on the VM.
