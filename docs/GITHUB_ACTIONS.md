# GitHub Actions

All heavy work (rendering, FFmpeg, TTS, AI generation, browser recording) runs here, never on a
laptop. The full workflow design is in [ARCHITECTURE.md § 6](ARCHITECTURE.md#6-github-actions-design).

## Workflows available now

### `CI` (`.github/workflows/ci.yml`)
Runs on every push to `main`, on every pull request, and on demand.

- **Python pipeline:** ruff (lint + format), mypy (strict), pytest (including an ffprobe
  integration test), course catalogue check, validation of all committed lessons, and a check that
  `schemas/` is up to date.
- **Video engine:** `npm ci`, a check that the generated TS types match the schema, `tsc`,
  bidi unit tests, and a Remotion webpack bundle.

### `Render preview` (`.github/workflows/render-preview.yml`)
Runs when the video engine, the fixtures or the timing code change on `main`, or manually
(**Actions → Render preview → Run workflow**).

1. Renders `BrandBoard` (PNG), which doubles as the Urdu rendering test card.
2. Renders `SeriesOpener` (7 s) and runs QA on it.
3. Renders the **scene gallery**: every scene template, with burned-in Urdu subtitles, at 1080p30.
   It records the render time and runs `evf qa-video`, which checks the duration against the timeline.
4. `evf qa-stills` extracts one review still per scene, taken once every element is on screen, and
   builds a contact sheet.
5. Uploads everything as `render-preview-<sha>` (kept 14 days). QA reports and render time appear
   in the run summary.

**To review:** open the run, scroll to **Artifacts**, download, and unzip.

## Workflows added in later phases

`generate-lesson.yml` (5) · `generate-audio.yml` (6) · `render-video.yml` (4) ·
`record-demo.yml` (8) · `publish-youtube.yml` (9). Each is manual (`workflow_dispatch`) with
explicit inputs. Publishing runs in a protected `production` environment that needs your approval.

## Runner sizing

The standard `ubuntu-24.04` runner is used for everything so far. Rendering time per episode will
be measured in Phase 4. Only then will we decide whether a larger (paid) runner or chunked rendering
is worth it.

## Conventions

- Pinned major versions of official actions. Caching for pip, npm and Remotion's browser.
- `timeout-minutes` on every job, and `concurrency` groups to cancel duplicate runs.
- `permissions: contents: read` by default. Write access is granted per job only when needed.
- Secrets are only ever referenced as `${{ secrets.NAME }}` and never echoed.
