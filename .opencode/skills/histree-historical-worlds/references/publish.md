# Publish runbook (HIS-TREE)

Source of truth: the claw workspace repo on the VM
`/data/workspace/claw-workspace/projects/his-tree` (git repo; remotes `origin` = GitHub,
`patch` = git.patch.gg). The phone copy `/mnt/sdcard/airdrop and work/HIS-TREE/` is a mirror.

## 0. Pre-flight

- Confirm the tree you are editing is the claw workspace (the old `/data/home/his-tree` was
  archived by the environment on 2026-11-26 — bundles/tarballs live in `/data/home/`).
- Confirm the VM can serve the build: `pkill -f "http.server 8100"` then
  `cd <tree>/dist && setsid nohup python3 -m http.server 8100 --bind 127.0.0.1 &`.
- Chromium on the VM needs `--use-gl=swiftshader --enable-unsafe-swiftshader --no-sandbox --disable-dev-shm-usage`.
  If Chromium dies, check `dmesg` for OOM kills — idle Gradle/Kotlin daemons are the usual culprit.

## 1. Build the dist

```bash
cd <tree> && python3 build_dist.py        # writes dist/ (≈1070 files, ≈84 MiB)
```
Sanity: `dist/index.html` must carry `main.js?v=N` and `dist/sw.js` must carry
`const VERSION = 'his-tree-vN'`.

## 2. Version bump (cache busting) — always together

| File | Change |
|---|---|
| `sw.js` | `const VERSION = 'his-tree-vN'` |
| `index.html` | `main.js?v=N` |
| `src/main.js` (and `main.js`) | `sw.js?v=N` |

Bump `N` on every ship; a stale `sw.js` is why clients keep an old build.

## 3. Verify the build before publishing

1. Load `http://127.0.0.1:8100` in headless Chromium.
2. Numeric check via `window.__game` / `window.__meshInfo` (bounds, counts, materials).
3. Screenshot gate from ≥3 angles with the in-game camera hook:
   `window.__cam = {p:[x,y,z], l:[x,y,z]}` (player-relative). POV mode (`#btnView`) hides the
   body — useless for pose checks.
4. Read the shots with the vision tool (retry on 429/503).
5. Confirm the SW cache name and `?v=` markers in the served files.

## 4. Commit and push (source repo)

```bash
cd <tree>
git add -A
git -c user.name=opencode -c user.email=opencode@local commit -m "..."
git push patch main        # git.patch.gg (works on the VM via the pch credential helper)
```
GitHub `main` from the VM has no credentials. Replicate the commit with the git-data API:
blob → tree chain (`base_tree`: leaf file → parent dir → root) → commit, then
`PATCH /repos/{owner}/{repo}/git/refs/heads/main`.
**The commit message must contain the same trailing newline as the local commit**, otherwise
the SHA differs and the two remotes diverge. Verify both remotes report the same SHA.

## 5. Publish the playable build (gh-pages mirror)

The mirror `https://eijaronbi.github.io/his-tree/` is the **freshest playable link**;
ModelScope's studio content lags until re-synced by hand.

```bash
git clone --branch gh-pages https://github.com/Eijaronbi/his-tree.git /tmp/opencode/ghpages
cd /tmp/opencode/ghpages
# copy the current dist over the branch (tar the file list, or sync files individually)
tar xzf /tmp/opencode/delta.tar.gz        # delta built from the CURRENT dist
rm -f <files no longer in the dist>       # keep .nojekyll — Pages needs it
git add -A && git commit -m "build: sync current dist"
git push origin gh-pages
```
**Trap:** a delta tarball created *before* your latest fix silently ships the old build.
Either rebuild the delta from the current `dist`, or diff `dist` against the branch
(`git diff --stat`) and push the changed files individually before committing.

After push: GitHub Pages runs its own build (check
`GET /repos/{owner}/{repo}/pages/builds/latest` → `status: built`, `commit: <sha>`),
then the CDN needs ~1–2 min. Verify with a cache-busting query:
`curl -sL "https://eijaronbi.github.io/his-tree/index.html?cb=$RANDOM" | grep -oE "main.js\?v=[0-9]+"`.

## 6. ModelScope studio (manual)

`https://www.modelscope.ai/studios/Airnomics/his-tree` — content is re-uploaded by hand;
it will lag behind the mirror until someone re-syncs it.

## 7. Publish on Patch (the real release path)

`pch` (Patch CLI, `@patchgg/cli`) is the supported way to ship a browser game on Patch. It is
signed in on the claw VM as `@airnomics` (API key, read+publish).

```bash
pch whoami                       # signed in?
pch init --project airnomics/his-tree --version 0.1.2 --files dist --channel public --force
pch validate                     # ✓ owner/slug@version · web_game · sandboxed · 1072 files, 84 MB
git add patch.json && git commit  # the release records its commit: publish refuses uncommitted files
pch publish --changelog "…player-facing words…"
```

What `pch publish` does: hashes the folder → uploads only what Patch lacks → tags the
commit (`v0.1.2`) → checks the files → goes live on the public channel. It needs the source
committed first (`uncommitted_changes` otherwise). It does **not** push to git — the source
push is separate (`git push` / `pch push` for >100 MB).

**A cover is required** (a game cannot go live without one):

```bash
pch covers make airnomics/his-tree --shape both --subject "<direction, ≤80 chars>" \
    --still frame1.png --still frame2.png --takes 3 --wait
pch covers set airnomics/his-tree <take-id> --as cover
pch covers set airnomics/his-tree <tall-take-id> --as tall_cover
```

Covers are free (Patch sponsors generation, 12 takes + 4 fixes per game) and are made from
**real frames of your own game** — no mockups, no key art that shows things the game lacks.
Capture clean stills by hiding every non-canvas element in the page, then let Patch compose.
Check each take's title letter by letter (garbled titles happen) and show every take to the
person before setting one.

After it goes live: `pch status` shows the release and its addresses; the game plays at
`https://patch.gg/play/<owner>/<slug>` and has its page at `https://patch.gg/games/<owner>/<slug>`.
The game host (`*.patchusercontent.com`) serves with `vary: Referer` and
`frame-ancestors https://patch.gg` — it only loads **inside the Patch player**, so a direct
fetch of the host URL 401s even for a published game. That is expected, not a broken build.

Credits: put them in `patch.json` → `recipe.credits` (`{files, license, author}`), so they show
on the game's page, and keep a `CREDITS.md` in the release.

## 8. Hand-off

- Sync the phone copy `/mnt/sdcard/airdrop and work/HIS-TREE/` with the shipped files
  (`src/`, `index.html`, `sw.js`, `docs/TODO.md`).
- Update `docs/TODO.md` (mark done items with how they were verified) and `HANDOVER.md`
  (current dist size, SW cache name, pose cache key, new rows in the fix table).
- Note: never commit secrets; do not message Kimi; do not touch theatre stage actors or the
  seated audience without consent; keep the Polyfork credit.

## Pre-ship checklist

- [ ] `dist` rebuilt from the current source (not a stale tarball)
- [ ] `sw.js` / `index.html` / `main.js` version markers aligned
- [ ] numeric + screenshot verification done on the served build
- [ ] source commit pushed; GitHub and patch.gg remotes on the same SHA
- [ ] gh-pages pushed and live site re-checked after the Pages build finished
- [ ] TODO.md + HANDOVER.md updated; phone copy synced
