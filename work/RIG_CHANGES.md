# Forge v7 — rigged cast with real animation clips

Run 6 (AgentRun `01a285d9-b897-7209-b183-4af64ba7468b`, cap $12 — cancelled at
the cap, but the deliverable is complete and was verified on the VM).

## What changed vs v6
1. `charforge_rig.py` (= `tools/charforge.py`) builds the same v6 meshes
   (faces/bodies unchanged) and then, for the 7 rigged characters
   (amina, bakary, salim, grant, booth, sergeant, player_1865):
   - creates the 65-bone Mixamo-named humanoid armature from the character's
     own geometry (not the 1.8 m mannequin);
   - weights all verts to 65 bones via nearest-bone-segment with falloff
     (max 4 influences), verified: 0 unweighted verts, PROBLEMS 0;
   - retargets the 7 vinish.dev clips (CC BY 4.0) into the same clips:
     `idle` (Idle, 2.0 s), `walk` (Walk, 1.0 s), `run` (Run, 0.66 s),
     `attack` (Punch, 0.5 s), `hit` (Hit Front, 0.4 s),
     `death` (Death Backward, 1.8 s), `talk` (Look Around, 1.6 s) —
     rename + time-scale + hips translation scale; clips stay in place
     (game moves the character itself);
   - exports a skinned GLB with the 7 animations, T-pose bind, feet y=0,
     `extras = {"noPose": true}`, all 7 clips with status OK.
   - misc naming: `eye_iris_ring` fragment alias renamed `eye_eye_iris`
     (eye_iris alias kept).
2. Static characters (musa, parker, miep, character-male-a) export exactly
   the v6 static mesh unchanged.
3. `rig_inputs.json` (65 bone names + rest positions + clip map),
   `verify_geometry.py`, `verify_glb.py` committed alongside the forge.

## Verified on the VM (export pass, no --render)
- 7 rigged chars: 65 bones, 65/65 used, max 4 influences, 0 unweighted,
  0 scale channels, hips translation 0 in x/z, small z bob in walk/run/
  death (death z -> -0.77 m, the source clip's natural recoil).
- tris <= 25,540, GLB 1.12–1.33 MB (under 1.5 MB), heights match specs.

## Known limitations (unverified here)
- Frame-by-frame skinning quality at render time is believed but NOT eyeballed
  in a final visual sign-off — the idle/walk/run/attack/hit/death frames were
  rendered (`out/rig/faces/<id>_<clip>_t*.png`, 8 views) for operator QA;
  the full-game browser check is still pending.
- Not run in the game viewer — the ship requires a live check.
- The 65-bone skeleton includes the finger chain; fingers visible at render
  resolution are minor.
