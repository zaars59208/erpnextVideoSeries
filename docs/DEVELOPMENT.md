# Development

## Daily loop

```bash
ruff check src tests && ruff format src tests
mypy
pytest
cd video && npm run typecheck && npm test
```

## The schema is the contract

1. Edit the Pydantic models in `src/evf/schemas/`.
2. Run `evf schema export`, which rewrites `schemas/*.schema.json`.
3. Run `cd video && npm run gen:types`, which rewrites `video/src/generated/render-props.ts`.
4. Commit all three. CI fails if any of them is stale.

## CLI reference

| Command | Purpose |
|---|---|
| `evf course` | Show seasons, lessons and production status |
| `evf validate <lesson.json>... [--strict]` | Schema and editorial checks (`--strict` treats warnings as errors) |
| `evf normalize <lesson.json>` | Replace Arabic look-alike letters (ي ك ى) with Urdu ones (ی ک) |
| `evf timeline <lesson.json> --out props.json [--audio manifest.json] [--burn-subtitles] [--no-opener]` | Build frame-accurate Remotion props (timeline + subtitle cues). Uses measured audio when given |
| `evf schema export` | Write JSON Schemas |
| `evf qa-video <file.mp4> [--duration S or --props p.json] [--no-require-audio] [--report r.json]` | Technical QA of a render |
| `evf qa-stills <file.mp4> <props.json> [--out dir]` | One review still per scene + contact sheet |
| `evf render-plan <ID> [--chunks N] [--no-burn-subtitles] [--allow-unapproved]` | Approval gate + render props + chunk matrix (used by *Render lesson*) |
| `evf assemble <chunk.mp4…> --out final.mp4 [--manifest m.json]` | Lossless join of chunk renders |
| `evf fetch-source <url…> [--out-dir build/sources]` | Fetch official pages as Markdown (not committed) |
| `evf generate <ID> [--duration S] [--effort medium] [--out-dir build/generation] [--resume checkpoint.json] [--force]` | Draft a lesson with Groq (needs `GROQ_API_KEY`; normally run by the Generate lesson workflow); writes `lesson.json`, `REVIEW.md` and sets `script_draft`. Every request goes to `transcript.jsonl`; progress to `checkpoint.json`, which `--resume` reuses (finished scenes are kept, failed ones redone) |
| `evf review-frames <props.json>` | One review frame per scene (used by *Layout check*) |
| `evf review <lesson.json> [--out REVIEW.md]` | Human-readable script review sheet: narration, on-screen text, claims and sources per scene |

## Adding a new lesson *(manual path until Phase 5 automates it)*

1. Add or confirm the entry in `content/course/course.yaml` (`lesson_id`, titles, official `source_urls`).
2. Create `content/lessons/<lesson_id>/lesson.json` following `schemas/lesson.schema.json`
   (editors such as VS Code autocomplete from the schema).
3. Run `evf validate content/lessons/<lesson_id>/lesson.json`.
4. Open a PR. Review and merge it to approve the script.

## Adding a new scene type

1. Add a `XxxVisual` model with a unique `template` literal to `src/evf/schemas/lesson.py` and to the `Visual` union.
2. Run `evf schema export`, then `cd video && npm run gen:types`.
3. Add `video/src/scenes/XxxScene.tsx` and a `case` in `SceneRenderer.tsx`. TypeScript fails
   until you do, because the switch is checked for exhaustiveness.
4. Add a scene that uses it to `content/fixtures/scene-gallery.json` (a test fails until every
   template is covered), then regenerate the gallery props:
   `evf timeline content/fixtures/scene-gallery.json --out video/src/fixtures/scene-gallery.props.json`.

## Designing scenes

`npm run studio` (inside `video/`) opens Remotion Studio with the `Lesson` composition and the
gallery props. It plays the video in your browser and nothing is exported. Use **Render preview**
in Actions to get the real renders.

## Unicode gotcha

Write Unicode control characters (LRI/PDI/RLM) and Arabic look-alike letters as escape
sequences in code (for example `"\u2066"`). Never paste them as raw characters: they are
invisible and impossible to review.

## Working with Urdu text

- Keep official ERPNext names in English: `Sales Invoice`, not a translation.
- Use the Urdu question mark `؟`, comma `،` and full stop `۔`.
- `evf validate` flags Arabic look-alike letters, narration that is mostly English, overlong
  on-screen text, glossary terms that are never spoken, chapter problems, and a missing trademark notice.

## Writing and approving a lesson

1. Write or edit `content/lessons/<ID>/lesson.json`. The folder name must equal `lesson_id`.
2. `evf validate --strict content/lessons/<ID>/lesson.json`. Committed lessons must have **zero** issues.
3. `evf review content/lessons/<ID>/lesson.json` regenerates `REVIEW.md`. A test fails if it is stale.
4. Every content scene lists `claims`:
   - **documented**: stated by an official page, with `source_ids`;
   - **explanation**: our teaching wording;
   - **example**: Al-Madina Auto Parts (fictional). A `business_example` scene can never carry a documented claim.
5. The reviewer reads `REVIEW.md` against the source pages, then sets the lesson's `status` in
   `content/course/course.yaml` from `script_draft` to `script_approved`. Only approved scripts move on
   to narration and final rendering.
