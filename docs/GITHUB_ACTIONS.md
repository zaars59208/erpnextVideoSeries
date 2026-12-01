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

### `Render lesson` (`.github/workflows/render-video.yml`)
Renders one lesson to the final 1080p30 MP4. Start it from **Actions → Render lesson → Run workflow**.
Inputs: the lesson id, the number of parallel chunks, whether to burn in subtitles, and an
"unapproved preview" switch. A change to the workflow file itself re-renders S02E01 as a self-test.

1. **plan:** `evf render-plan` refuses lessons that are not `script_approved` in `course.yaml` or that
   have any validation issue. It then writes the render props, `chapters.txt` and the chunk matrix.
2. **render:** each chunk runner renders its frame range (`remotion render --frames=a-b`) in parallel.
3. **assemble:** `evf assemble` joins the chunks without re-encoding, then `evf qa-video` checks the
   spec and the **exact frame count**, and `evf qa-stills` builds per-scene stills and a contact sheet.
4. Artifact `lesson-<ID>-<sha>` (kept 30 days): `final.mp4`, `chapters.txt`, `qa.json`,
   `manifest.json` (sha256), the per-chunk timings and the stills.

Until Phase 6 adds narration, renders are silent and QA runs with `--no-require-audio`.

### `Generate lesson` (`.github/workflows/generate-lesson.yml`)
Drafts one lesson script with Groq (free plan) and opens a pull request. Start it from **Actions → Generate
lesson → Run workflow**, choosing the lesson id (it needs `source_urls` in `course.yaml`), the target
length and the effort.

Requirements: the repository secret `GROQ_API_KEY`, and **Settings → Actions → General →
Workflow permissions → "Allow GitHub Actions to create and approve pull requests"** turned on.

The pull request contains `lesson.json`, `REVIEW.md` and the `script_draft` status, plus the sources,
token usage, repairs and any reviewer warnings. A run takes about 15–30 minutes (requests are
paced to the free plan's 8,000 tokens per minute); about one lesson per day fits the free daily
allowance. Approve by setting `script_approved` and merging. The fetched pages
and the generation report are kept as a 14-day artifact.

### `Layout check` (`.github/workflows/layout-check.yml`)
Runs on every change to the video engine or the lessons (about 3 minutes). It renders one still per
scene for the scene gallery and every lesson, then force-pushes them to the `previews` branch: open
`https://github.com/<owner>/<repo>/tree/previews` to see them. The branch holds only JPEG stills,
never video, as a single commit.

## Workflows added in later phases

`generate-audio.yml` (6) ·
`record-demo.yml` (8) · `publish-youtube.yml` (9). Each is manual (`workflow_dispatch`) with
explicit inputs. Publishing runs in a protected `production` environment that needs your approval.

## Runner sizing

Everything runs on the standard `ubuntu-24.04` runner (4 vCPU, 16 GB), which is free for public
repositories. Measured in Phase 4:

| What | Result |
|---|---|
| Single-runner render (scene gallery, 2:30) | ~10 min (~4× real time) |
| S02E01 (5:49) as 4 parallel chunks | 3.5–6 min per chunk, ~9 min from start to finish (including queueing) |

Chunking divides the waiting time, but not the total runner minutes. On a private repository every
chunk counts against the monthly Actions minutes, so a ~6-minute lesson costs about 25 runner-minutes.
A larger paid runner is not needed.

## Conventions

- Pinned major versions of official actions. Caching for pip, npm and Remotion's browser.
- `timeout-minutes` on every job, and `concurrency` groups to cancel duplicate runs.
- `permissions: contents: read` by default. Write access is granted per job only when needed.
- Secrets are only ever referenced as `${{ secrets.NAME }}` and never echoed.
