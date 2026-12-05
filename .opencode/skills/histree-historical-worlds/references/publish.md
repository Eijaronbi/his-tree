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

## 7. `pch publish` (Patch.gg project publish)

Only when the user explicitly asks, and only from the Windows PC (`pch` CLI is not usable
from the VM). Project page: `https://patch.gg/airnomics/his-tree`.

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
