<p align="center">
  <img src="video/public/brand/webpenter-logo.webp" width="96" alt="WebPenter logo">
</p>

<h1 align="center">ERPNext Urdu Video Factory</h1>
<p align="center"><b>WebPenter</b> · ERPNext اردو کورس · an AI-assisted, cloud-rendered educational video pipeline</p>

---

This repository turns **official ERPNext documentation** into **professional Urdu video
lessons**. It extracts docs, writes reviewed Urdu teaching scripts, generates animated scenes,
adds AI or human narration and RTL subtitles, renders 1080p video **in GitHub Actions**, stores
the results in Cloudflare R2 and prepares YouTube uploads that need human approval.

> **Your laptop never renders video.** Local work is limited to editing code and content,
> running the fast unit tests, and reviewing. Everything heavy runs in GitHub Actions.

## Status

| Phase | Scope | Status |
|---|---|---|
| 1 | Architecture, repo structure, lesson schema, timeline engine, brand system, CI | **Done** |
| 2 | Professional Remotion template (all scene components) | **Done** |
| 3 | Hand-written sample lesson S02E01 (Al-Madina Auto Parts) | **Done** (approved) |
| 4 | Render the sample in GitHub Actions + QA | **Done** |
| 5 | Doc extraction + Urdu script generation (Groq, free plan) | **Done** (needs the `GROQ_API_KEY` secret) |
| 6 | Narration (Azure TTS / own voice) + subtitles | Next |
| 7 | Cloudflare R2 storage | Planned |
| 8 | Real ERPNext demo recordings (Playwright) | Planned |
| 9 | YouTube publishing with approval gate | Planned |
| 10 | Whole-course automation | Planned |

## Repository map

```
content/            Course catalogue + lesson JSON (the reviewed scripts)
src/evf/            Python pipeline: schemas, validation, timeline, storage, CLI
schemas/            JSON Schemas exported from Python (source of truth for TS types)
video/              Remotion (React/TypeScript) video engine + brand assets
.github/workflows/  CI and the cloud production workflows
docs/               Architecture, guides, style guide
tests/              Unit tests (incl. Urdu RTL/bidi tests)
```

## Quick start (development only)

```bash
py -3.13 -m venv .venv && .venv/Scripts/activate      # Windows; Python >= 3.12
pip install -e ".[dev]"
pytest                                               # fast, no rendering
evf course                                           # show the course catalogue
evf validate content/lessons/*/lesson.json           # check a lesson
evf review content/lessons/S02E01/lesson.json        # regenerate the script review sheet
cd video && npm ci && npm run typecheck              # type-check the video engine
```

Previews and renders, including the **scene gallery** that shows every scene template, are
produced by the **Render preview** workflow in GitHub Actions and downloaded as artifacts. See [docs/GITHUB_ACTIONS.md](docs/GITHUB_ACTIONS.md).

## Documentation

- [Architecture](docs/ARCHITECTURE.md): system design, choices, costs, risks, milestones
- [Installation](docs/INSTALLATION.md) · [Development](docs/DEVELOPMENT.md) · [Deployment](docs/DEPLOYMENT.md)
- [GitHub Actions](docs/GITHUB_ACTIONS.md) · [AI prompts](docs/AI_PROMPTS.md)
- [Video style guide & brand usage](docs/VIDEO_STYLE_GUIDE.md) · [Contributing](CONTRIBUTING.md)

## Trademarks and licences

ERPNext and the ERPNext logo are trademarks of Frappe Technologies Pvt. Ltd. This course is
produced independently by WebPenter and is **not affiliated with, sponsored or endorsed by
Frappe**. The ERPNext logo is used, unmodified, only to identify the subject of the course, as
Frappe's [trademark policy](https://docs.frappe.io/legal/others/license-and-trademark) allows.

The video engine uses [Remotion](https://www.remotion.dev/license). Remotion is free for
individuals and companies of up to 3 people; larger companies need a paid company licence.
Check this for WebPenter before publishing (see [Architecture § Costs](docs/ARCHITECTURE.md#5-cost-considerations)).
