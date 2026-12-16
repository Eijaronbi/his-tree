# HIS-TREE — Animation Spec

> Defines the animation contract for the rebuilt cast + player. Authored by the rebuild lead on 16 Dec 2026. Consumed by charforge.py v3 in Phase 1 step 1.5 and by `ThirdPersonController._pick` in Phase 3 step 3.3.

Status: **draft v1**, awaiting operator feedback.

---

## 1. Rig modes

A character is either **static** (vertex-posed by `CharacterAnim.js`) or **rigged** (skinned + `AnimationMixer`-driven).

| Cast member | Rig mode | Why |
|---|---|---|
| amina | rigged | Mali court hero — needs fight |
| bakary | rigged | Mali court hero — needs fight |
| salim | rigged | Mali court hero — needs fight |
| musa | static | Mali court background — breath + idle only |
| parker | static | Washington background — breath + idle only |
| grant | rigged | Washington hero — needs fight + reaction |
| booth | rigged | Washington hero — needs fight + reaction |
| sergeant | rigged | Washington hero — needs fight + reaction |
| miep | static | (placement unverified — see inventory §5) |
| player_1865 | rigged | Player — needs every clip incl. dash |
| character-male-a | static | (Berlin anchor — placement unverified) |
| lofi | rigged | Flight hero — needs fly clip |

Avatars in the picker (`AVATARS[]`): all 8 are `static` (background). Lofi avatar is rigged.

## 2. Clip catalogue (per rigged character)

| Clip name | Loop | Duration (s) | Frame rate | Root motion | Notes |
|---|---|---|---|---|---|
| `idle` | yes | 2.0 | 24 | none | Subtle weight shift. Loops cleanly. |
| `walk` | yes | 1.0 | 24 | 0.9 m/s | Stride 0.9 m. Arms swing opposite to legs. |
| `run` | yes | 0.66 | 24 | 4.5 m/s | Stride 1.5 m. Forward lean 12°. |
| `attack` | no | 0.5 | 30 | 0.0 m/s | Right-arm swing, ends at 0.45 s. |
| `hit` | no | 0.4 | 30 | 0.0 m/s | Recoil — head snap back + chest dip. |
| `death` | no | 1.8 | 30 | 0.0 m/s | Falls to ground, lands at 1.4 s. |
| `talk` | yes | 1.6 | 24 | 0.0 m/s | Idle body sway + jaw blendshape from audio. |
| `fly` | yes | 1.0 | 30 | 0.0 m/s | Lofi only. Arms forward, legs straight, gentle bob. |
| `dash` | no | 0.34 | 30 | 2.5 m | Player only. Forward lunge, lasts the controller dash. |

> **Naming rule**: lower-snake-case, no spaces. `ThirdPersonController._pick` reads `walk / walk_fwd_loop / walking / run` and `idle / idle_loop / standing`. If both `walk` and `walk_fwd_loop` exist, the order in the GLB decides. The picker in Phase 3 step 3.3 must **fail-loud** if the expected name is missing.

## 3. Skeleton contract

- Bones: `root`, `pelvis`, `spine01`, `spine02`, `spine03`, `neck`, `head`, `clavicle_l`, `clavicle_r`, `upperarm_l`, `upperarm_r`, `lowerarm_l`, `lowerarm_r`, `hand_l`, `hand_r`, `thigh_l`, `thigh_r`, `calf_l`, `calf_r`, `foot_l`, `foot_r`. Names are case-sensitive.
- Bind pose: T-pose, palms down. The cast loader reads bind pose; `CharacterAnim.setPose('superman')` is removed.
- For Lofi only: same skeleton + `wing_root_l`, `wing_tip_l`, `wing_root_r`, `wing_tip_r`. Flight clip drives wings (left/right out of phase by π).

## 4. Face blendshapes (Phase 3 step 3.2)

| Shape name | Range | Driven by |
|---|---|---|
| `eyeL_blink` | 0..1 | timer (random 3–6 s) |
| `eyeR_blink` | 0..1 | timer (synchronised with eyeL) |
| `jawOpen` | 0..1 | narrator audio level (RMS over 80 ms window) |
| `browUp` | 0..1 | "?" dialogue line tag (INTERROGATIVE in `story.js`) |
| `mouthSmile` | 0..1 | "!" dialogue line tag (EXCLAMATORY) |

All blendshapes live on a single `faceMesh` per character. The blendshape weight is set in `FaceController.update(dt, audio)`. CPU side, no morph targets texture.

## 5. Root motion policy

- Walk/run ship with root motion baked in. The locomotion system in `ThirdPersonController` must multiply by 0.9–1.1 m/s for walk, 4.5 m/s for run.
- Attack / hit / death / dash: root motion is **zero**. The controller positions the character.
- Fly (Lofi): root motion is zero. Flight.js drives position.

## 6. Loop seam rules

- Idle, walk, run, talk, fly: the last frame must equal the first frame to within 1 mm in world space.
- Test: play the clip twice; sum the position delta. If > 2 mm, fail the step.

## 7. Quality gates per cast

For each rigged cast member, the operator must produce:
- `branches/proofs/proofs/v3/<id>/idle.png` — 1 frame at clip time = 1.0 s
- `branches/proofs/proofs/v3/<id>/walk_mid.png` — 1 frame at clip time = 0.5 s
- `branches/proofs/proofs/v3/<id>/run_mid.png` — 1 frame at clip time = 0.33 s
- `branches/proofs/proofs/v3/<id>/attack.png` — 1 frame at clip time = 0.25 s
- `branches/proofs/proofs/v3/<id>/death.png` — 1 frame at clip time = 1.4 s

For Lofi: also `fly_mid.png` and `fly_face.png` (front view).

## 8. Open questions for the operator

- Does `walk` need a `walk_back` reverse variant? (unverified — current ThirdPersonController does not flip the clip on backward motion).
- Does the Mali cloth (djellaba + tagelmust) require a tailored `idle` to avoid the cloth penetrating the legs?
- For the Berlin chapter's anchor (unverified), does `character-male-a` need a "reading-glasses" prop animation, or is it pure `idle`?

These will be answered after Phase 1 step 1.1 (spec approve) and a single character pilot.
