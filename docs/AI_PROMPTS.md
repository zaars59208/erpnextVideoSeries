# AI Prompts

The prompts are implemented in Phase 5 under `src/evf/prompts/` as versioned templates. This
document fixes the **editorial rules** those prompts must encode, so the reviewer and the model
share one standard.

## Model and output

- Provider: Claude via the official `anthropic` Python SDK. Model `claude-opus-5-5` (configurable
  with `EVF_LLM_MODEL`).
- Output: **structured JSON** constrained by `schemas/lesson.schema.json`, then re-validated with
  Pydantic and `evf validate`. Free-text output is never parsed.
- Grounding: the extracted doc snapshot is placed in the prompt, and the model may only state
  ERPNext facts found in it.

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
6. Every lesson has an intro and an outro, YouTube chapters (at least 3, each at least 10 s), 3–5
   quiz questions, and a description that includes the Frappe trademark notice.
7. On-screen text is short (70 characters or fewer). The narration carries the detail.
8. Narration is written to be spoken: short sentences, natural pauses, no bullet-speak.

## Pipeline prompts (Phase 5)

| Step | Prompt | Output |
|---|---|---|
| Plan | `plan_lesson` | Outline, objectives, glossary candidates, scene plan with templates |
| Write | `write_lesson` | Full `Lesson` JSON (schema-constrained) |
| Verify | `verify_claims` | For each documented claim: supported / unsupported, with a quote from the snapshot |

Prompt templates are versioned. Each generated lesson records the prompt version and the model
used, so results are reproducible and auditable.
