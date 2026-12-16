# HIS-TREE — Character Rebuild Spec (12 cast + 8 avatars + Lofi)

> Per-character spec for the Phase 1 rebuild. Read by the operator before opening charforge.py v3. Each entry below is the canonical input to `castSpec` in the cast loader (`src/world/Characters.js` + `story.js`).

Source-of-truth id ordering follows the original cast file. Heights from historical records (interpreted — provenance tag `INTERPRETED`). Attire and palette per `REALISM.md` reference palette `#5F270D #A4531F #D75426 #EB9C51 #F7CD91` extended with chapter-specific accents.

---

## Per-character entries

### amina — Mali court, heroine
- **id**: `amina`
- **rig mode**: rigged
- **height**: 1.66 m
- **role**: lead quest-giver in `mali-1324`
- **attire**: indigo boubou + white tagelmust + leather sandals
- **palette**: `#3a2e6e #c9a14a #f4ead5 #8c5a2c`
- **face tag**: round, broad nose, kind eyes, gap-tooth smile
- **clips**: idle, walk, run, talk, attack, hit, death
- **provenance**: `FICTIONAL_CHARACTER` (Mansa Musa's court is real; Amina is not)

### bakary — Mali court, griot
- **id**: `bakary`
- **rig mode**: rigged
- **height**: 1.74 m
- **role**: narrator-ally
- **attire**: dark blue kaftan + white turban + wooden staff
- **palette**: `#1f2d5e #d8b46a #f7ecd0`
- **face tag**: tall forehead, deep-set eyes, beard
- **clips**: idle, walk, run, talk, attack, hit, death
- **provenance**: `FICTIONAL_CHARACTER`

### salim — Mali court, warrior
- **id**: `salim`
- **rig mode**: rigged
- **height**: 1.79 m
- **role**: combat ally / escort
- **attire**: leather cuirass + cloth wrap + metal cap
- **palette**: `#5a3a1e #d6a04a #2a1a0e`
- **face tag**: square jaw, scar on left cheek
- **clips**: idle, walk, run, attack, hit, death
- **provenance**: `FICTIONAL_CHARACTER`

### musa — Mali court, child apprentice
- **id**: `musa`
- **rig mode**: static
- **height**: 1.32 m
- **role**: child NPC, looker
- **attire**: short tunic + sandals
- **palette**: `#b89048 #f7ecd0 #5a3a1e`
- **face tag**: round face, large eyes, gap teeth
- **clips**: none (static; vertex-posed)
- **provenance**: `FICTIONAL_CHARACTER`

### parker — Ford's Theatre, doorman
- **id**: `parker`
- **rig mode**: static
- **height**: 1.78 m
- **role**: stage-side NPC, scripted to usher Booth
- **attire**: dark vest + bowler + trousers
- **palette**: `#1c1c1c #d0a060 #f0e6cc`
- **face tag**: lantern jaw, sideburns, slight scowl
- **clips**: none (static)
- **provenance**: `FICTIONAL_CHARACTER` (Ford's Theatre had no Parker; the doorman of the night is **disputed**)

### grant — Ford's Theatre, general-in-the-box
- **id**: `grant`
- **rig mode**: rigged
- **height**: 1.73 m
- **role**: VIP witness (history audience)
- **attire**: general's uniform + kepi
- **palette**: `#0f1a3c #b89048 #f7ecd0`
- **face tag**: full beard, sun-tanned, square brow
- **clips**: idle, walk, talk
- **provenance**: `VERIFIED` (Ulysses S. Grant was at Ford's Theatre that night; height is recorded)

### booth — Ford's Theatre, antagonist
- **id**: `booth`
- **rig mode**: rigged
- **height**: 1.85 m
- **role**: antagonist, scripted chase scene
- **attire**: black frock coat + white shirt + bow tie
- **palette**: `#0a0a0a #f7ecd0 #5a3a1e`
- **face tag**: sharp features, intense eyes, moustache
- **clips**: idle, walk, run, attack, hit, death
- **provenance**: `VERIFIED` (John Wilkes Booth; height disputed — 1.83–1.88 m)

### sergeant — Ford's Theatre, cavalry escort
- **id**: `sergeant`
- **rig mode**: rigged
- **height**: 1.78 m
- **role**: combat ally / pursuit
- **attire**: Union uniform + cavalry boots + sabre
- **palette**: `#1c3866 #d6a04a #2a1a0e`
- **face tag**: clean-shaven, square jaw
- **clips**: idle, walk, run, attack, hit, death
- **provenance**: `FICTIONALISED_DIALOGUE` (the pursuit was real; this sergeant is composite)

### miep — (placement unverified — see inventory §5)
- **id**: `miep`
- **rig mode**: static
- **height**: 1.66 m
- **role**: TBD (Miep Gies of Amsterdam, 1944, not 1917 — see `france-1917` chapter question)
- **attire**: simple wool dress + cloth coat
- **palette**: `#7a6650 #c2a878 #3a2a1a`
- **face tag**: short hair, kind eyes, soft jaw
- **clips**: none (static)
- **provenance**: `DISPUTED` (Miep Gies lived; placing her in 1917 Paris is alternate history)

### player_1865 — the player's avatar
- **id**: `player_1865`
- **rig mode**: rigged
- **height**: 1.75 m (default; picker allows 1.65–1.85)
- **role**: playable character in `washington-1865`
- **attire**: simple frock coat + trousers
- **palette**: `#2a1a0e #5a3a1e #c9a14a`
- **face tag**: gender-neutral, soft features
- **clips**: idle, walk, run, attack, hit, death, dash, talk
- **provenance**: `FICTIONAL_CHARACTER`

### character-male-a — Berlin anchor (placement unverified)
- **id**: `character-male-a`
- **rig mode**: static
- **height**: 1.78 m
- **role**: archivist NPC in `berlin-1989`
- **attire**: cardigan + slacks + glasses
- **palette**: `#3a3a3a #b8b8b8 #6e5040`
- **face tag**: receding hair, glasses, lined face
- **clips**: none (static)
- **provenance**: `FICTIONAL_CHARACTER`

### lofi — the Timekeeper
- **id**: `lofi`
- **rig mode**: rigged
- **height**: 1.55 m
- **role**: flight avatar, narrator carrier
- **attire**: white fur hoodie + jeans + slip-on sneakers; "LOFI" lettering on back (hidden in flight)
- **palette**: `#f7ecd0 #2a2a2a #5a3a1e`
- **face tag**: yeti, white fur, dark eyes, large round head
- **clips**: idle, walk, run, fly, talk
- **provenance**: `FICTIONAL_CHARACTER`

---

## Avatar picker (8 + Lofi, all wired today)

| id | name | era | rig mode | notes |
|---|---|---|---|---|
| frock | Augustin Roux | 1324 | static | Mali merchant |
| officer | Nathaniel Ward | 1865 | static | Washington officer |
| elegant | Clara Bellamy | 1865 | static | Washington singer |
| simple | Maren Holt | 1917 | static | Paris seamstress |
| worker | Silas Pike | 1893 | static | (era mismatch — see inventory) |
| soldier | Tommy Doyle | 1917 | static | Paris private |
| elder-m | Elias Crane | 1989 | static | Berlin archivist |
| elder-f | Agnes Pike | 1917 | static | Paris widow |
| lofi | Lofi | yet of time | rigged | uses `lofi.glb` rebuilt |

> Note: the worker avatar (1893) does not match any chapter. It is kept for backwards compatibility with saves; operator may flag for removal in Phase 2 with explicit consent.

## Quality bar (the same gate for every rebuilt character)

1. **Both eyes visible at 3 m**: sclera + iris render; no black voids.
2. **Brow + cheek tint** reads at 1080p.
3. **No baked-in hair plane** occludes the face.
4. **Collar boundary** clean (no serration) — `collarGuard: true` set on every Mali/Washington cast spec.
5. **Height** matches spec within ± 1 cm.
6. **Loop seam** < 2 mm on every looped clip.
7. **Proof artefacts filed** under `branches/proofs/proofs/v3/<id>/` before merge.

A failed gate = a failed step. Do not advance the phase on a partial pass.
