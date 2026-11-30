# Contributing

## Workflow

1. Branch from `main` (`feature/<topic>` or `lesson/<S01E01>`).
2. Make the change. Keep the pipeline modular, with one responsibility per module.
3. Run the checks: `ruff check src tests && ruff format --check src tests && mypy && pytest`,
   then `cd video && npm run typecheck && npm test`.
4. Open a PR. CI must be green. Lesson PRs need a content review: read the narration and check
   every `documented` claim against its source.

## Rules

- Type hints everywhere (mypy strict). Use structured logging (`evf.logging`) and no `print` in library code.
- No secrets in code or Git. Configuration comes only from environment variables / GitHub Secrets.
- No rendered media in Git (`.gitignore` enforces it).
- No placeholder implementations presented as finished. Unimplemented paths raise
  `NotImplementedError` with the phase that delivers them.
- Urdu changes must keep `tests/test_urdu.py` and `video/src/text/bidi.test.ts` passing.
- Brand changes follow [docs/VIDEO_STYLE_GUIDE.md](docs/VIDEO_STYLE_GUIDE.md), especially the
  ERPNext trademark rules.

## Commit messages

Use the imperative mood with a scope prefix, for example `schema: add comparison tone`,
`video: opener light sweep`, `lesson(S02E01): tighten intro narration`.
