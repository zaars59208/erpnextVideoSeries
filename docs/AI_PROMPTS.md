# AI Prompts

The prompts live in `src/evf/generate/prompt.py`. This document states the **editorial rules**
they encode, so the reviewer and the model work to one standard.

## Model and output

- Provider: **Groq, free plan**, via the official `groq` Python SDK. Model `openai/gpt-oss-120b`
  (`EVF_LLM_MODEL`), reasoning effort `medium` by default. The repository secret is `GROQ_API_KEY`.
- Output: JSON that follows a JSON Schema (`response_format: json_schema`, best-effort mode), then
  re-validated with Pydantic and `evf validate`.
- Grounding: the official pages are fetched as Markdown and split into numbered sections
  (`src1#0`, `src1#1`, ...). The model may only state ERPNext facts that appear in them.

### Free-plan limits (measured with the project key, 2026-12-01)

| Limit | Value | Effect |
|---|---|---|
| Tokens per minute | 8,000 | A single request (prompt + reserved output) over this is rejected (HTTP 413), so a lesson is written in small steps and paced. |
| Requests per day | 1,000 | Not a constraint (a lesson takes about 20–30 requests). |
| Tokens per day | 200,000 (Groq documentation) | A lesson uses roughly 80,000–130,000 tokens, so plan on **about one lesson per day**. When the allowance is used up, the run stops with a clear message; run it again the next day. |

Models available to this key on the free plan: `openai/gpt-oss-120b` (default),
`openai/gpt-oss-20b`, `qwen/qwen3.8-27b`. Groq can change free-plan limits and models at any time;
the run log and the response headers show the current limits.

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
| Plan | One request returns the outline: summary, objectives, glossary, quiz, YouTube text, and for each scene its template, a one-line brief, its length in seconds and the source sections it uses. Checked (structure, chapters, quiz links, total length, section refs, YouTube limits) and repaired up to twice. |
| Scenes | One request per scene, in order. Each gets the rules, the lesson outline, the previous scene's narration, the **same template's scene from the approved S02E01** as the example, and only the source sections that scene cites. |
| Check each scene | Schema, Urdu share of the narration, narration length, on-screen text length, claim source ids, and the **verbatim-quote check**: every quote on a `documented` claim must appear word for word in the cited page. A failing scene is sent back with its problems, at most twice; then the run fails and nothing is written. |
| Fix fields | Lesson id, catalogue title, source metadata (URL, `updated`, sha256, retrieval date), chapter numbers, quiz links, the next-lesson link, the YouTube footer (sources, fictional-business note, Frappe trademark notice) and `privacy_status: private` are set by code, not by the model. Arabic look-alike letters are normalised to Urdu. |
| Lesson checks | `evf validate` on the assembled lesson. Errors fail the run; warnings (for example duration, or a glossary term that was never spoken, which is dropped) are listed in the pull request. |
| Review | `lesson.json` and `REVIEW.md` are committed with `status: script_draft` and opened as a pull request. Only a human sets `script_approved`. |

Claims are verified mechanically, with exact quotes, instead of by a second "verify" model call.
That cannot hallucinate agreement. What it cannot catch: an `explanation` line that slips in an
ERPNext fact the page does not state. The prompt forbids it, and the reviewer checks it.

## Cost

$0 on the Groq free plan. Every pull request shows requests, tokens (including reasoning tokens),
automatic repairs and run time. A run takes about 15–30 minutes because requests are paced to the
per-minute limit; GitHub Actions minutes are free for this public repository.
