# AI Prompts

The prompts live in `src/evf/generate/prompt.py`. This document states the **editorial rules**
they encode, so the reviewer and the model work to one standard.

## Model and output

- Provider: Claude via the official `anthropic` Python SDK (2.x). Model `claude-opus-5-5`
  (`EVF_LLM_MODEL`), effort `high` by default, streamed.
- Output: **structured JSON**. The `Lesson` Pydantic model is sent as the output schema
  (`output_config.format`, via the SDK's `transform_schema`), then re-validated with Pydantic and
  `evf validate`.
- Grounding: the official pages are fetched as Markdown and placed in the request. The model may
  only state ERPNext facts that appear in them.
- Caching: the system prompt (rules plus the approved S02E01 lesson as a reference) is the same for
  every lesson and is sent as one cached block.

## Teaching voice (system prompt rules)

1. Simple, conversational Urdu, the way a friendly senior colleague in Lahore or Karachi explains
   things. Avoid heavy Persian/Arabic vocabulary when an everyday word exists.
2. Keep official ERPNext terms in English and Latin script (`Sales Invoice`, `Stock Entry`,
   `Warehouse`). Explain each new term in Urdu the first time it appears, and add it to `glossary`.
3. Use Al-Madina Auto Parts (Lahore auto-parts business, PKR amounts) for every practical example.
   Mark each example as `claims[].kind = "example"`.
4. **Never invent ERPNext features, fields, menus or behaviour.** Every ERPNext fact is a
   `documented` claim with `source_ids`. If the docs do not say it, do not say it.
5. Analogies and general business teaching are `explanation` claims.
6. Every lesson has an intro and an outro, YouTube chapters (at least 3, each at least 10 s), 1–3
   quiz questions, and a description that includes the Frappe trademark notice.
7. On-screen text is short (70 characters or fewer). The narration carries the detail.
8. Narration is written to be spoken: short sentences, natural pauses, no bullet-speak.

## Generation pipeline

| Step | What happens |
|---|---|
| Fetch | `evf fetch-source`: official pages as Markdown (only docs.frappe.io, frappe.io, erpnext.com). Kept in `build/sources/` and the run artifact, **not committed**. |
| Write | One Claude request returns the full `Lesson` JSON. |
| Fix fields | Lesson id, catalogue title, source metadata (URL, `updated`, sha256, retrieval date) and `privacy_status: private` are set by code, not by the model. |
| Check | Schema, `evf validate` editorial rules, the next-lesson link, banned templates, and the **verbatim-quote check**: every quote on a `documented` claim must appear word for word in the cited page. |
| Repair | If any check fails, the problems are sent back in the same conversation. At most 2 repair rounds; then the run fails and nothing is written. |
| Review | `lesson.json` and `REVIEW.md` are committed with `status: script_draft` and opened as a pull request. Only a human sets `script_approved`. |

Claims are verified mechanically, with exact quotes, instead of by a second "verify" model call.
That is cheaper, and it cannot hallucinate agreement.

## Cost

Measured token usage and an estimated cost appear in every pull request and in the run summary.
Prices for `claude-opus-5-5` (checked 2026-12-01): $4 per million input tokens, $20 per million
output tokens, $0.20 per million cached-input tokens. The estimate is about $0.5–1.5 per lesson,
depending on repair rounds. Measured costs replace this estimate after the first runs.
