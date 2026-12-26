Pull updated assets from Google Drive, check what changed, downscale, and rebuild the frame manifest.

## Steps

1. **Pull from Drive** — run `python3 tools/pull-drive.py --no-rebuild` and capture output. If it exits non-zero, report the error and stop.

2. **Check results** — run `git status assets/pants` and `git diff --stat assets/pants` to see what actually changed (new files, modified files). Report a short summary: how many files added/changed, which directories were affected.

3. **Downscale** — run `python3 tools/downscale.py` (3250px frames → 650px; skips already-scaled files) and report counts.

4. **Rebuild manifest** — run `python3 tools/build-manifest.py` and report the frame/folder counts.

5. **Summary** — one short paragraph: what changed from Drive, what got downscaled, manifest totals.

If any step fails, stop immediately and report the error output verbatim.
