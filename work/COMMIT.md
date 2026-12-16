# HIS-TREE — Commit hand-off

> The rebuild lead on this hosted server cannot deploy (no git, no sandbox). The operator on the dev VM (`/data/home/his-tree`) runs the commands below. Each block ends with a checkpoint tag the rebuild lead can name back to.

Rules:
- Make a checkpoint commit **before** any destructive edit (large deletions, mesh replacement, story data rewrite).
- One commit per phase step. Keep the message short.
- Never commit: `lux3d/api_key`, `node_modules/`, `dist/` (it is rebuilt by `build_dist.py`), `artifacts/baseline/` (binary baselines are heavy).
- Theatre actors / audience LODs are never touched in this commit set.

---

## Phase 0 — docs

No commit needed yet. The `work/` folder is on the rebuild-lead's hosted server, not in the git tree.

When the operator wants to land the planning docs into the repo (for traceability):

```bash
cd /data/home/his-tree
git checkout -b docs/wide-scope-v1
mkdir -p work
# copy from the rebuild-lead's work/ directory into /data/home/his-tree/work/
# (operator action; the rebuild lead does not have shell)
git add work/INVENTORY.md work/CRITIQUE.md work/WIDE_SCOPE.md \
        work/IMPLEMENTATION_PLAN.md work/ANIMATION_SPEC.md \
        work/CHARACTER_SPEC.md
git status   # verify
git commit -m "docs: wide scope, critique, plan, specs (v1)"
git push origin docs/wide-scope-v1
```

Open a PR. Do **not** merge until Phase 1 begins, so the operator can amend.

---

## Phase 1 — character rebuild

The charforge output goes into `assets/models/characters/<id>.glb`. The cast spec data goes into `src/data/cast.js` (a new file). The loader wiring goes into `src/world/Characters.js`.

Per-step commit:

```bash
cd /data/home/his-tree
# 0. checkpoint
git checkout main && git pull
git tag pre-phase1      # local tag, not pushed
git checkout -b phase1/char-rebuild-v3

# 1. spec
git add src/data/cast.js
git commit -m "feat(cast): spec table with rigMode, height, attire, eye"

# 2. references (fal-generated face sheets are filed under branches/proofs, not committed)
git add branches/proofs/proofs/v3/refs/.gitkeep
git commit -m "chore(proofs): reserve refs/ folder"

# 3. charforge v3
git add tools/charforge.py
git commit -m "feat(charforge): v3 — eyes, attire, rig mode dispatch"

# 4-5. rebuilt GLBs (one commit per character — or one big commit if batched)
# example for amina:
git add assets/models/characters/amina.glb
git add branches/proofs/proofs/v3/amina/f_amina_front.jpg \
        branches/proofs/proofs/v3/amina/f_amina_3q.jpg \
        branches/proofs/proofs/v3/amina/f_amina_side.jpg
git commit -m "cast(amina): v3 rig with eyes + talk clip + 3-view proof"

# 6. loader wiring
git add src/world/Characters.js src/world/Cast.js
git commit -m "feat(cast): honour rigMode/height/attire/eye in loader"

# 7. Lofi + flight proof
git add assets/models/characters/lofi.glb
git add branches/proofs/proofs/v3/lofi/f_lofi_fly_face.jpg
git commit -m "cast(lofi): v3 rig, fly clip, no stray pole in flight"

# 8. dist rebuild
python3 build_dist.py --budget 70
git add dist/
git commit -m "build(dist): phase 1 rebuild — 70 MiB cap"
git push origin phase1/char-rebuild-v3
```

PR review: rebuild lead checks each proof image before approve.

---

## Phase 2 — UX + lighting + materials

```bash
cd /data/home/his-tree
git checkout main && git pull
git checkout -b phase2/playability-v1

# 2.1 contract read (no commit)
# 2.2 save/load
git add src/core/Quest.js src/core/Assets.js src/main.js
git commit -m "feat(save): 3 slots + autosave in IDB+localStorage"

# 2.3 settings
git add src/ui/UI.js src/main.js
git commit -m "feat(settings): graphics/audio/captions/motion/FOV"

# 2.4 pause + credits + gallery
git add src/ui/UI.js src/data/credits.js src/data/gallery.js
git commit -m "feat(ui): pause + credits + gallery"

# 2.5 mobile
git add src/core/Input.js src/ui/UI.js
git commit -m "feat(input): touch joystick + look-drag + interact"

# 2.6 audio bus
git add src/core/AudioManager.js src/data/ambient.js
git commit -m "feat(audio): bus + per-chapter ambient bed"

# 2.7 env light
git add src/world/Environment.js src/world/Materials.js
git commit -m "feat(light): RoomEnvironment + 3-point cinematic"

# 2.8 contact shadow + cloth memo
git add src/world/Materials.js src/world/Characters.js
git commit -m "feat(materials): contact shadow + memoised cloth"

# 2.9 dist rebuild
python3 build_dist.py --budget 80
git add dist/
git commit -m "build(dist): phase 2 — 80 MiB cap"
git push origin phase2/playability-v1
```

---

## Phase 3 — animation + video

```bash
cd /data/home/his-tree
git checkout main && git pull
git checkout -b phase3/animation-v1

# 3.1 clips per cast (one commit per character batch)
git add assets/models/characters/*.glb branches/proofs/proofs/v3/*/
git commit -m "cast: rig clips per ANIMATION_SPEC (v3.1)"

# 3.2 face blendshapes
git add src/core/FaceController.js src/world/Characters.js
git commit -m "feat(face): blendshapes + audio-driven jaw"

# 3.3 picker fail-loud
git add src/core/ThirdPersonController.js
git commit -m "feat(anim): fail-loud on missing clip"

# 3.4 combat
git add src/core/Combat.js src/main.js
git commit -m "feat(combat): attack/hit/death on melee"

# 3.5 in-game cinematic capture
git add tools/record_game.py
git commit -m "feat(tools): record_game.py Playwright+ffmpeg"

# 3.6 trailer
git add tools/trailer.py
git commit -m "feat(tools): trailer.py offline cinematic render"

# 3.7 dist rebuild + media
python3 build_dist.py --budget 100
git add dist/ media/
git commit -m "build(dist+media): phase 3 — 100 MiB cap; cine+trailer mp4s"
git push origin phase3/animation-v1
```

---

## Phase 4 — lux3d places

```bash
cd /data/home/his-tree
git checkout main && git pull
git checkout -b phase4/places-v1

# 4.1 lux3d client
git add tools/lux3d_place.py
git commit -m "feat(tools): lux3d_place.py (API key from env, never logged)"

# 4.2 generated GLBs
git add assets/models/places/ assets/textures/places/
git commit -m "feat(places): 8 lux3d anchors (Mali/DC/Paris/Berlin)"

# 4.3 Places.js
git add src/world/Places.js src/main.js src/data/places.js
git commit -m "feat(world): Places.js loader + per-chapter manifest"

# 4.4 world map
git add src/ui/WorldMap.js
git commit -m "feat(map): place pins per chapter"

# 4.5 dist
python3 build_dist.py --budget 85
git add dist/
git commit -m "build(dist): phase 4 — 85 MiB cap"
git push origin phase4/places-v1
```

**Secrets rule reminder**: `tools/lux3d_place.py` reads `os.environ['LUX3D_API_KEY']` or `/data/home/.config/lux3d/api_key`. The key never enters the repo. If the operator ever sees the key in `git diff`, abort and rotate the key.

---

## Phase 5 — QA + ship

```bash
cd /data/home/his-tree
git checkout main && git pull
git checkout -b phase5/ship-v1

# 5.1 meshopt pass
git add build_dist.py
git commit -m "build(dist): gltf-transform meshopt (PSNR budget 45 dB)"

# 5.2 dist size gate
git add build_dist.py
git commit -m "build(dist): size budget gate (--budget MiB)"

# 5.3 missing-asset gate
git add build_dist.py
git commit -m "build(dist): missing-asset error on textures+characters"

# 5.4 smoke
git add tools/smoke.py
git commit -m "test(smoke): load each chapter, fly, exit"

# 5.5 mobile smoke
git add tools/mobile_smoke.py
git commit -m "test(mobile): iPhone 12 emulation for Mali+DC"

# 5.6 gh-pages push
python3 build_dist.py --budget 90
git add dist/
git commit -m "ship(gh-pages): v1.0"
git push origin main
```

After `git push origin main`, gh-pages rebuilds at `eijaronbi.github.io/his-tree`.

### 5.7 Patch bundle (separate, NOT in this VM)

On owner's Windows PC:

```
# copy the bundle from the VM
scp operator@his-tree-vm:~/his-tree-patch-bundle.zip .

# extract into a working folder
unzip his-tree-patch-bundle.zip -d his-tree-patch
cd his-tree-patch

# run
pch check --serve
pch validate
pch publish         # ONLY on owner's explicit request
```

---

## Rollback

Every phase ended with a tag (`pre-phase1`, `pre-phase2`, …). If a phase fails its gate, the rollback is:

```bash
git checkout main
git reset --hard pre-phaseN
git push --force-with-lease origin main
```

If `git push --force-with-lease` is forbidden on the remote, the operator creates a revert PR instead:

```bash
git revert --no-edit HEAD~N..HEAD
git push origin main
```

---

## Final report format (operator → rebuild lead)

After each phase, the operator reports:

1. Tag name (`pre-phaseN`).
2. Phase gate result (pass/fail).
3. dist size in MiB.
4. Number of proofs filed.
5. Number of unverified items resolved vs still open.
6. Next single action.
