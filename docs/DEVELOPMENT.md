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
| `evf timeline <lesson.json> --out props.json [--audio manifest.json]` | Build frame-accurate Remotion props. Uses measured audio when given |
| `evf schema export` | Write JSON Schemas |
| `evf qa-video <file.mp4> [--duration S] [--no-require-audio] [--report r.json]` | Technical QA of a render |

## Adding a new lesson *(manual path until Phase 5 automates it)*

1. Add or confirm the entry in `content/course/course.yaml` (`lesson_id`, titles, official `source_urls`).
2. Create `content/lessons/<lesson_id>/lesson.json` following `schemas/lesson.schema.json`
   (editors such as VS Code autocomplete from the schema).
3. Run `evf validate content/lessons/<lesson_id>/lesson.json`.
4. Open a PR. Review and merge it to approve the script.

## Adding a new scene type *(from Phase 2)*

1. Add a `XxxVisual` model with a unique `template` literal to `schemas/lesson.py` and to the `Visual` union.
2. Export the schema and generate the types.
3. Add `video/src/scenes/XxxScene.tsx` and register it in the scene switch.
4. Add a fixture and a test.

## Unicode gotcha

Write Unicode control characters (LRI/PDI/RLM) and Arabic look-alike letters as escape
sequences in code (for example `"\u2066"`). Never paste them as raw characters: they are
invisible and impossible to review.

## Working with Urdu text

- Keep official ERPNext names in English: `Sales Invoice`, not a translation.
- Use the Urdu question mark `؟`, comma `،` and full stop `۔`.
- `evf validate` flags Arabic look-alike letters, narration that is mostly English, overlong
  on-screen text, glossary terms that are never spoken, chapter problems, and a missing trademark notice.
