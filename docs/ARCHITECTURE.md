# Architecture: ERPNext Urdu Video Factory

**Producer:** WebPenter · **Series:** ERPNext اردو کورس · **Status:** Phases 1–5 complete

This document records the system design and the reasons behind it. Anything marked
*(Phase N)* is designed but not built yet.

---

## 1. System architecture

The system is a **pipeline of separate stages**. Each stage reads files from earlier
stages and writes new files. Two human approval gates sit between them. Every stage runs as
its own GitHub Actions workflow, so a failure in one stage never loses earlier work.

```mermaid
flowchart LR
    A[Official docs URL] --> B[Extract<br/>Phase 5]
    B --> C[Generate Urdu lesson JSON<br/>Groq · Phase 5]
    C --> D{{Validate<br/>schema + editorial}}
    D --> E[/Human review: script/]
    E -->|approved| F[Narration<br/>TTS or own voice · Phase 6]
    F --> G[Timeline<br/>audio-driven frames]
    G --> H[Render<br/>Remotion in Actions · Phase 4]
    H --> I[Mix + loudness + subtitles<br/>FFmpeg · Phase 6]
    I --> J{{Automated QA}}
    J --> K[(Cloudflare R2<br/>Phase 7)]
    K --> L[/Human review: video/]
    L -->|approved| M[YouTube upload<br/>private/unlisted · Phase 9]
    M --> N[/Human: make public in Studio/]
```

### Core design decisions

| Decision | Why |
|---|---|
| **Lesson JSON is the central contract.** Pydantic models in `src/evf/schemas/` export JSON Schema, and the TypeScript types in `video/src/generated/` are generated from that schema. | One source of truth. The LLM, the validator and the video engine cannot drift apart, and CI fails if they do. |
| **Authored content and derived data are kept apart.** `lesson.json` holds what was written and reviewed. Audio manifests, timelines, subtitles and renders are build artifacts. | Regenerating audio or re-rendering never rewrites a reviewed script. |
| **Narration drives timing.** Each scene lasts `lead-in + measured audio + pause`, but never less than its `min_duration_s` (`src/evf/timeline.py`). | This is your requirement: scenes are never forced into fixed lengths. |
| **Facts are separated from examples.** Each scene lists `claims`. A `documented` claim must cite one of the lesson's `sources`, and sources must be official hosts. | This blocks invented ERPNext features and makes review fast: the reviewer checks the cited claims. |
| **One React component per `visual.template`.** The schema is a discriminated union, so new scene types are added in one place. | Reusable scenes and no duplicated code. Hundreds of lessons share one engine. |
| **The CLI is the only entry point** (`evf …`). | Workflows and developers run the same commands. Workflows contain no hidden logic. |
| **Storage goes through an interface** (`StorageBackend`). Local storage now, R2 in Phase 7. | You can change provider later without touching the pipelines. |
| **Generation can never make a video public.** The schema only allows `private`/`unlisted`. | Publishing safety is enforced by the schema, not only by convention. |

### Component map

| Area | Location | Phase |
|---|---|---|
| Lesson/course schemas, validation, Urdu text utils | `src/evf/schemas`, `src/evf/validation.py`, `src/evf/text` | 1 ✅ |
| Audio-driven timeline + YouTube chapter rules | `src/evf/timeline.py` | 1 ✅ |
| Storage abstraction + layout `erpnext-urdu/season-XX/episode-YY/` | `src/evf/storage` | 1 ✅ (R2: 7) |
| Video QA (ffprobe: resolution/fps/codecs/duration/audio) | `src/evf/qa` | 1 ✅ |
| Brand system, fonts, bidi, opener, brand board | `video/src` | 1 ✅ |
| Scene components (14 templates) + overlays + `Lesson` composition | `video/src/scenes`, `video/src/overlays`, `video/src/lesson` | 2 ✅ |
| Doc extraction (Requests + BeautifulSoup) | `src/evf/extract` | 5 |
| LLM generation (Groq, JSON-schema output) | `src/evf/generate` | 5 |
| TTS + human voice ingest, loudness, subtitles | `src/evf/audio`, `src/evf/subtitles` | 6 |
| ERPNext demo recorder (Playwright) | `demos/`, `src/evf/demo` | 8 |
| YouTube publisher | `src/evf/publish` | 9 |

## 2. Technology choices

| Need | Choice | Reason / alternatives considered |
|---|---|---|
| Pipeline language | **Python 3.12+**, Pydantic v2, Typer | Strong typing and validation. The best ecosystem for scraping, LLM SDKs, Google APIs and audio. |
| LLM | **Groq free plan**, `openai/gpt-oss-120b` by default (configurable), via the official `groq` SDK with JSON-schema output | No cost. The free plan's 8,000 tokens-per-minute cap shapes the design: a lesson is planned in one request and written one scene per request, paced by the rate-limit headers. Pydantic re-validates everything, and quotes are checked mechanically. |
| Video engine | **Remotion 4** (React + TypeScript) | Video built from code and driven by data. Lessons are just props. Renders headless in CI. **Licence:** free for companies of up to 3 people; above that a paid company licence is required. Open-source alternatives if the licence is a problem: Motion Canvas or Revideo (MIT), at the cost of a smaller ecosystem. |
| Animation | Remotion `spring`/`interpolate` and SVG | Framer Motion is **not** used. It runs on wall-clock time, while Remotion renders frame by frame and needs every frame to be deterministic. Remotion's own primitives are the correct tool. |
| Fonts | **Noto Nastaliq Urdu** and **Inter** (both SIL OFL 1.1) | Nastaliq is the expected Urdu style. Both are free to use in commercial video. |
| Audio / muxing / QA | **FFmpeg / ffprobe** | Industry standard. Handles two-pass `loudnorm`, AAC encoding, subtitle muxing and contact sheets. |
| Urdu TTS | **Azure AI Speech** `ur-PK-UzmaNeural` / `ur-PK-AsadNeural` (default), ElevenLabs as an alternative | Native Pakistani-Urdu neural voices, SSML, and word-boundary timestamps (exact subtitle timing). Pluggable provider. |
| Browser demos | **Python Playwright** | Built-in video recording, reliable selectors, runs headless in Actions. |
| CI/CD | **GitHub Actions**, manual `workflow_dispatch` for production stages | Already where the code lives. Secrets management, artifacts and approvals through Environments. |
| Storage | **Cloudflare R2** | S3-compatible (boto3) with **no egress fees**, so reviewers can stream previews for free. |
| Publishing | **YouTube Data API v3** | The official API. Uploads stay private until a human approves. |

## 3. Repository structure

```
.
├── README.md  CONTRIBUTING.md  pyproject.toml  .env.example
├── content/
│   ├── course/course.yaml            # seasons + lesson backlog + status        ✅
│   └── lessons/S01E01/               # one folder per lesson                     (3)
│       ├── lesson.json               # reviewed script (source of truth)
│       ├── review.md                 # reviewer notes / approval record          (5)
│       └── sources/                  # extracted doc snapshots + hashes          (5)
├── schemas/                          # JSON Schema exported from Pydantic        ✅
├── src/evf/
│   ├── cli.py  config.py  logging.py                                             ✅
│   ├── schemas/  (common, lesson, course)                                        ✅
│   ├── text/urdu.py                  # normalise, bidi isolation, timing         ✅
│   ├── timeline.py  validation.py                                                ✅
│   ├── storage/  (base, local, r2)                                     ✅ / r2 (7)
│   ├── qa/  (probe ✅, contact sheet, frame checks (4))
│   ├── extract/  generate/  prompts/                                             (5)
│   ├── audio/  subtitles/                                                        (6)
│   ├── demo/                                                                     (8)
│   └── publish/                                                                  (9)
├── video/                            # Remotion engine
│   ├── public/brand/                 # webpenter-logo.webp, erpnext-logo.svg     ✅
│   └── src/
│       ├── theme/ (tokens, fonts)  brand/ (Logos)  text/ (bidi)                  ✅
│       ├── components/ (Background, Text, AccentLine, motion)                    ✅
│       ├── compositions/ (SeriesOpener ✅, BrandBoard ✅, Lesson (2))
│       ├── scenes/ (IntroScene … OutroScene)                                     (2)
│       └── generated/render-props.ts # generated from schemas/                  ✅
├── demos/                            # Playwright demo scripts per recording_id  (8)
├── tests/                                                                        ✅
├── docs/                                                                         ✅
└── .github/workflows/
    ├── ci.yml  render-preview.yml                                               ✅
    ├── generate-lesson.yml                                                       (5)
    ├── generate-audio.yml                                                        (6)
    ├── render-video.yml                                                          (4)
    ├── record-demo.yml                                                           (8)
    └── publish-youtube.yml                                                       (9)
```

## 4. Cloud infrastructure

| Component | Service | Notes |
|---|---|---|
| Compute | GitHub-hosted runners `ubuntu-24.04` (4 vCPU / 16 GB on standard runners) | Max 6 h per job. About 14 GB of free disk, which is plenty for one episode. Larger runners are optional and paid. |
| Secrets | GitHub Actions **Secrets** + **Environments** | The `production` environment has required reviewers, which is the approval gate for publishing. |
| Object storage | Cloudflare R2 bucket `erpnext-urdu` | Keys follow `erpnext-urdu/season-01/episode-01/final.mp4`. A lifecycle rule expires `previews/` after 30 days. |
| Review links | R2 presigned URLs (time-limited) | Reviewers stream previews without making the bucket public. |
| ERPNext demo | **Recommended:** a throw-away ERPNext started with the official `frappe_docker` compose setup *inside* the recording job, seeded with Al-Madina Auto Parts fixtures. **Alternative:** a small hosted test site (Frappe Cloud or a VPS). | The throw-away instance is reproducible and costs nothing extra. It has no long-lived admin credentials, and every recording starts from identical data. The trade-off is startup time (to be measured in Phase 8). ERPNext needs MariaDB, Redis and Node, so it cannot simply be `pip install`ed on a runner. Docker handles that. |
| Publishing | YouTube Data API v3 (OAuth refresh token stored as a Secret) | See risks for OAuth and audit caveats. |

## 5. Cost considerations

Prices were checked on **2026-12-01**. They change, so re-check them before you commit money.

| Item | Current pricing | Expected for this project |
|---|---|---|
| **GitHub Actions** | Free and unlimited standard runners for **public** repos. Private repos get the plan's included usage (the Free/Pro/Team allowance), then per-minute billing. Larger runners are always billed. [GitHub billing docs](https://docs.github.com/en/billing/concepts/product-billing/github-actions) | Render time per episode is unknown until Phase 4 measures it. Plan for about 15–40 runner-minutes per 7-minute episode. Making the repo public costs nothing. If it stays private, watch the included minutes. |
| **Remotion licence** | Free for individuals and companies of up to 3 people. Companies above that need a company licence (from about $25 per seat per month, or $0.01 per render with a $100/month minimum on the automation plan). [remotion.dev/license](https://www.remotion.dev/docs/license) | **Action for WebPenter:** if you have more than 3 employees, buy the licence before you publish. |
| **Cloudflare R2** | 10 GB-month free, then $0.015/GB-month. No egress fees. [R2 pricing](https://developers.cloudflare.com/r2/pricing/) | About 0.3–0.6 GB per episode with all deliverables. 100 episodes come to about 30–60 GB, or roughly **$0.30–$0.75/month**. |
| **Groq API** | Free plan: $0. Limits measured 2026-12-01: 8,000 tokens per minute, 1,000 requests per day; Groq documents 200,000 tokens per day. [Groq rate limits](https://console.groq.com/docs/rate-limits) | A lesson uses roughly 80–130k tokens, so about **one lesson per day** at no cost. The paid Developer tier is only needed for more per day. |
| **Azure TTS (Urdu)** | Billed per character. A free tier with a monthly character allowance exists. [Azure Speech pricing](https://azure.microsoft.com/pricing/details/speech/) | A 7-minute lesson is about 6k characters, so likely within the free tier at first. Confirm the ur-PK voice tier price on the pricing page. |
| **YouTube Data API** | Free, with a daily quota (10,000 units by default). Uploads use a large share of it. | Enough for a few uploads per day. You can request more quota. |
| **ERPNext demo** | Throw-away Docker instance: runner minutes only | No hosting cost with the recommended option. |

## 6. GitHub Actions design

Each stage is a separate workflow, started manually (`workflow_dispatch`) with inputs. A stage
records its result as an artifact and/or in R2, so later stages can resume without redoing work.

| Workflow | Trigger / inputs | Does | Status |
|---|---|---|---|
| `ci.yml` | push / PR | ruff, mypy, pytest, schema drift, TS typecheck/tests, Remotion bundle | ✅ |
| `render-preview.yml` | push to `video/**` or manual | Renders the brand board and opener, runs ffprobe QA, builds a contact sheet, uploads artifacts | ✅ |
| `generate-lesson.yml` | `doc_url`, `lesson_id` | extract → Groq (plan, then one request per scene) → validate → **opens a PR** with `content/lessons/<id>/lesson.json` (the PR review is the script approval gate) | Phase 5 |
| `generate-audio.yml` | `lesson_id`, `mode=tts\|human` | TTS per scene or ingest of uploaded WAVs → loudness normalisation → measured durations → audio manifest → R2 | Phase 6 |
| `render-video.yml` | `lesson_id`, `quality=preview\|final` | timeline → Remotion render → FFmpeg mix → subtitles → QA → R2 → posts the review link | Phase 4 |
| `record-demo.yml` | `recording_id` | starts the throw-away ERPNext, seeds data, Playwright recording → R2 | Phase 8 |
| `publish-youtube.yml` | `lesson_id` | **runs in the `production` environment (required reviewers)**, uploads as private/unlisted with metadata, thumbnail and captions | Phase 9 |

Every workflow pins action versions, caches npm/pip and Remotion's browser, sets
`timeout-minutes`, uses `concurrency` groups to avoid duplicate runs, and has
`permissions: contents: read` unless it must write.

## 7. AI generation pipeline (Phase 5)

1. **Extract:** fetch the page with Requests and parse it with BeautifulSoup. Keep headings, text, tables and image URLs. Store a snapshot plus its SHA-256 in `content/lessons/<id>/sources/`, so later doc changes are detectable.
2. **Plan:** a first Groq request produces an outline, objectives, glossary candidates and a scene plan, all grounded in the snapshot.
3. **Write:** one request per scene produces that scene's narration, visual and claims as JSON that follows the scene schema; code assembles the `Lesson`. The system prompt (in `docs/AI_PROMPTS.md`) carries the teaching voice, the Al-Madina Auto Parts universe, the rule to keep English terms, and the claim and citation rules.
4. **Verify:** Pydantic validation plus `evf validate` (editorial checks). An optional third LLM pass checks each `documented` claim against the snapshot and reports unsupported claims.
   Each scene is checked as soon as it is written (schema, Urdu script, word-for-word quotes) and repaired up to twice, then tried once more from scratch at full effort. A quote that is a near miss is corrected by code to the page's exact wording; a claim about Al-Madina is relabelled `example`. Both are listed for the reviewer.
   **Resilience:** a scene that still fails does not stop the run (only 3 failures in a row do). Every request and answer goes to `transcript.jsonl`, and the plan plus each finished scene to `checkpoint.json`, both in the run's artifact. Running the workflow again with `resume_run` reuses that run's plan, finished scenes and page snapshots, and writes only the scenes that failed, which keeps within the free plan's daily allowance.
5. **Human review:** the workflow opens a PR. A reviewer reads the narration and the cited claims, then merges. Merging is the script approval.

## 8. Video rendering pipeline (Phases 2, 4, 6)

1. `evf timeline` builds the `RenderProps` (lesson + frame timeline), using measured audio when available.
2. Remotion renders the `Lesson` composition: the series opener, then each scene component chosen by `visual.template`, with a progress indicator, lower thirds and an optional burned-in subtitle overlay. Output is 1920×1080, 30 fps, H.264, yuv420p.
3. FFmpeg mixes narration with music beds and sound effects, normalises to **−14 LUFS integrated / −1 dBTP** (two-pass `loudnorm`) and encodes AAC 48 kHz.
4. Subtitles: Urdu SRT and WebVTT (bidi-isolated lines), plus English SRT where provided.
5. QA (`evf qa-video` and Phase 4 additions): file size, streams, resolution, fps, codecs, duration against the timeline, audio present with sensible loudness, no black or frozen segments, subtitle files present, and a contact sheet for visual review.

## 9. Urdu narration strategy (Phase 6)

**Mode A, AI voice (Azure).** One SSML request per scene. `narration.pronunciations` become
substitutions so English terms are said clearly (for example `ERPNext` → “ای آر پی نیکسٹ”). Word-boundary
events give exact subtitle timings. Each clip is measured with ffprobe, and its duration feeds the
timeline.

**Mode B, your own voice.** Record one WAV per scene, named `<scene_id>.wav`. A short
recording script with the narration text is generated for you. Upload the files to the private R2
`inbox/<lesson_id>/` prefix with `evf audio upload`, a small upload command that does no
processing. Recordings never go into Git. The `generate-audio` workflow then denoises lightly
(optional), trims silence, normalises loudness, measures durations and writes the manifest.
Scenes stretch to fit the recording. Subtitle timing comes from sentence-level alignment
(proportional by default, with forced alignment as an upgrade).

**Mixed text rules:** keep official ERPNext terms in Latin script in the narration, normalise
Arabic look-alike letters (ی/ک), and wrap Latin runs in Unicode isolates for subtitles. All three
are implemented and tested in `src/evf/text/urdu.py` and `video/src/text/bidi.ts`.

## 10. Risks and technical limitations

| Risk | Impact | Mitigation |
|---|---|---|
| **Remotion licence** for a company of more than 3 people | Legal | Buy the company licence, or switch to Motion Canvas/Revideo (scene components would need to be ported). |
| **ERPNext trademark** misuse | Legal and brand | Follow Frappe's policy: the logo is unmodified, used only to identify the subject, never combined with WebPenter marks, and every video and description carries a non-affiliation notice. A validator check enforces the notice. |
| LLM invents features or misreads docs | Credibility | Documented claims must cite sources. The snapshot is fed to the model. An optional claim-verification pass. Mandatory human PR review. |
| Urdu TTS mispronounces English terms or sounds robotic | Quality | Pronunciation map. Voice choice per season. Mode B (your voice) for flagship lessons. |
| Nastaliq rendering problems in headless Chrome (clipping, wrong joins) | Quality | The brand board doubles as an Urdu rendering test card, rendered in CI on every change. Generous line-height tokens. Visual review of contact sheets. |
| Docs change after a lesson is made | Accuracy | Source snapshot hashes. A scheduled job (Phase 10) flags lessons whose sources changed. |
| ERPNext version/UI drift between lessons | Consistency | Pin the demo instance to one ERPNext major version per season, and state the version on screen. |
| GitHub Actions limits (6 h/job, disk, minutes on private repos) | Throughput | Preview renders at lower quality. Chunked rendering if needed. Measure in Phase 4. |
| YouTube API: uploads from unverified API projects may be locked private until an audit. Google OAuth refresh tokens expire after 7 days while the OAuth app is in **Testing** status. | Publishing | Upload as private anyway, and let a human make the video public in YouTube Studio (this is the approval). Set the OAuth consent screen to *In production*. Apply for an audit if automated public publishing is ever wanted. |
| Large media in Git | Repo bloat | `.gitignore` blocks media. Everything heavy lives in R2 or artifacts. |

## 11. Milestones

| Phase | Deliverable | Acceptance criteria |
|---|---|---|
| **1** ✅ | Architecture, repo, schemas, timeline, validation, storage interface, QA probe, brand system, CI | `pytest` (52 tests), ruff, mypy strict, TS typecheck/tests and Remotion bundle all green. `render-preview` produces the opener and brand board in Actions. |
| **2** ✅ | All scene components and the data-driven `Lesson` composition | The scene gallery (every template) renders in Actions, with QA, per-scene stills and a contact sheet. |
| **3** ✅ | Hand-written sample lesson (S02E01 “ERPNext کیا ہے؟”) | Passes `evf validate --strict` with zero issues. Every content scene has claims, and every documented claim cites the official page. The `REVIEW.md` sheet is generated and checked for drift. Awaiting your approval (`script_draft` → `script_approved`). |
| **4** ✅ | `render-video.yml` renders the sample in the cloud | S02E01 (5:49, 10,480 frames) rendered as 4 parallel chunks in 3.5–6 min each, joined losslessly. QA passed (spec + exact frame count), with stills and a contact sheet. About 9 min from start to finish. |
| **5** ✅ | Extraction and Groq generation, opening a PR | `Generate lesson` fetches the official Markdown, has Groq draft the lesson, verifies every documented claim with a word-for-word quote (2 repair rounds, then one fresh attempt per scene), keeps going past a failed scene, saves a transcript and a resumable checkpoint, and opens a review PR with the cost. Unit-tested with a fake client. Live runs 1-4 each exposed one problem, now fixed; awaiting a passing run. |
| 6 | TTS and your voice, loudness, SRT/VTT | Audio-synced render at −14 LUFS. Urdu subtitles verified in a player. |
| 7 | R2 backend and review links | Deliverables at `erpnext-urdu/season-XX/episode-YY/`. |
| 8 | Demo recordings (throw-away ERPNext + Playwright) | “Create Item” recorded with highlights and no credentials visible. |
| 9 | YouTube publishing behind the approval environment | Private upload with title, description, chapters, tags, thumbnail and captions. |
| 10 | Course automation | Batch generation from `course.yaml`, status tracking and doc-change detection. |
